"""ETL Pipeline - orchestrates the data cleaning flow."""

from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
from sqlmodel import Session

from app.core.exceptions import ProcessingError
from app.core.logging import get_logger
from app.models.run import Run
from app.models.raw_record import RawRecord
from app.models.cleaned_record import CleanedRecord
from app.models.quality_report import QualityReport
from app.rules import get_rules_for_asset_class
from app.rules.base import Issue, IssueSeverity, CleaningAction

logger = get_logger(__name__)

# UTC timezone
UTC_TZ = ZoneInfo("UTC")


class ETLPipeline:
    """Orchestrates the ETL pipeline: parse → validate → transform → write → report."""

    def __init__(self, session: Session, run_id: int):
        self.session = session
        self.run_id = run_id
        self.run = self.session.get(Run, run_id)
        if not self.run:
            raise ProcessingError(f"Run {run_id} not found")

        self.issue_counts: dict[str, int] = {}
        self.issue_breakdown: dict[str, list[dict[str, Any]]] = {}
        self.previous_record: dict[str, Any] | None = None

    def run(self) -> None:
        """Execute the full ETL pipeline."""
        try:
            # Update status to parsing
            self._update_status("parsing", started_at=True)

            # Get the input file path
            input_path = Path(self.run.input_file_path)
            if not input_path.exists():
                raise ProcessingError(f"Input file not found: {input_path}")

            # Parse CSV and stage raw records
            df = pd.read_csv(input_path)
            self._stage_raw_records(df)
            total_rows = len(df)

            # Update status to validating
            self._update_status("validating", total_rows=total_rows)

            # Process each row through validation and transformation
            cleaned_records = self._process_records(df)

            # Update status to writing
            self._update_status("writing", valid_rows=len(cleaned_records))

            # Write cleaned records
            if cleaned_records:
                self.session.add_all(cleaned_records)
                self.session.flush()

            # Generate quality report
            self._generate_report(total_rows, len(cleaned_records))

            # Mark complete
            self._update_status("completed")
            logger.info("etl_pipeline_completed", run_id=self.run_id, total=total_rows, valid=len(cleaned_records))

        except Exception as e:
            logger.error("etl_pipeline_failed", run_id=self.run_id, error=str(e))
            self._update_status("failed", error_message=str(e))
            raise

    def _stage_raw_records(self, df: pd.DataFrame) -> None:
        """Stage raw CSV data into raw_records table."""
        records = []
        for idx, row in df.iterrows():
            record = RawRecord(
                run_id=self.run_id,
                row_index=idx,
                timestamp=str(row.get("timestamp", "")),
                symbol=str(row.get("symbol", "")),
                asset_class=str(row.get("asset_class", "")),
                open=float(row["open"]) if pd.notna(row.get("open")) else None,
                high=float(row["high"]) if pd.notna(row.get("high")) else None,
                low=float(row["low"]) if pd.notna(row.get("low")) else None,
                close=float(row["close"]) if pd.notna(row.get("close")) else None,
                volume=float(row["volume"]) if pd.notna(row.get("volume")) else None,
                bid=float(row["bid"]) if pd.notna(row.get("bid")) else None,
                ask=float(row["ask"]) if pd.notna(row.get("ask")) else None,
                spread=float(row["spread"]) if pd.notna(row.get("spread")) else None,
                adjusted_close=float(row["adjusted_close"]) if pd.notna(row.get("adjusted_close")) else None,
                source=str(row.get("source", "")) if pd.notna(row.get("source")) else None,
                venue=str(row.get("venue", "")) if pd.notna(row.get("venue")) else None,
            )
            records.append(record)

        self.session.add_all(records)
        self.session.flush()
        logger.info("raw_records_staged", run_id=self.run_id, count=len(records))

    def _process_records(self, df: pd.DataFrame) -> list[CleanedRecord]:
        """Process each record: validate, transform, write."""
        cleaned_records = []
        self.issue_counts = {}
        self.issue_breakdown = {}

        asset_class = df["asset_class"].iloc[0] if len(df) > 0 else "forex"
        applicable_rules = get_rules_for_asset_class(asset_class)

        for idx, row in df.iterrows():
            # Convert row to dict
            record = row.to_dict()
            record["row_index"] = idx

            # Validate against rules
            issues = self._validate_record(record, applicable_rules)

            # Decide action
            if self._has_critical_issues(issues):
                # Drop the record
                cleaned_record = self._create_cleaned_record(
                    record,
                    CleaningAction.DROPPED,
                    f"Issues: {', '.join([i.message for i in issues])}"
                )
            else:
                # Transform and keep
                transformed = self._transform_record(record)
                cleaned_record = self._create_cleaned_record(
                    transformed,
                    CleaningAction.KEPT,
                    None
                )

            cleaned_records.append(cleaned_record)
            self.previous_record = record

        return cleaned_records

    def _validate_record(
        self, record: dict[str, Any], rules: list
    ) -> list[Issue]:
        """Validate a record against all applicable rules."""
        all_issues = []
        context = {"previous_record": self.previous_record}

        for rule in rules:
            try:
                issues = rule.fn(record, context)
                for issue in issues:
                    self._track_issue(issue)
                    all_issues.append(issue)
            except Exception as e:
                logger.warning("rule_execution_error", rule=rule.name, error=str(e))

        return all_issues

    def _track_issue(self, issue: Issue) -> None:
        """Track issue for quality report."""
        self.issue_counts[issue.rule_name] = self.issue_counts.get(issue.rule_name, 0) + 1
        if issue.rule_name not in self.issue_breakdown:
            self.issue_breakdown[issue.rule_name] = []
        self.issue_breakdown[issue.rule_name].append({
            "message": issue.message,
            "severity": issue.severity.value,
        })

    def _has_critical_issues(self, issues: list[Issue]) -> bool:
        """Check if any issues are critical (must drop)."""
        return any(i.severity == IssueSeverity.ERROR for i in issues)

    def _transform_record(self, record: dict[str, Any]) -> dict[str, Any]:
        """Transform/normalise record fields."""
        transformed = record.copy()

        # Normalize timestamp to UTC
        timestamp_str = transformed.get("timestamp", "")
        if timestamp_str:
            try:
                ts = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                if ts.tzinfo:
                    ts_utc = ts.astimezone(UTC_TZ)
                else:
                    # Assume UTC for naive timestamps
                    ts_utc = ts.replace(tzinfo=UTC_TZ)
                transformed["timestamp"] = ts_utc
            except (ValueError, AttributeError):
                transformed["timestamp"] = datetime.now(UTC_TZ)
        else:
            transformed["timestamp"] = datetime.now(UTC_TZ)

        # Normalize symbol (uppercase, strip whitespace)
        if transformed.get("symbol"):
            transformed["symbol"] = transformed["symbol"].upper().strip()

        return transformed

    def _create_cleaned_record(
        self,
        record: dict[str, Any],
        action: CleaningAction,
        reason: str | None,
    ) -> CleanedRecord:
        """Create a cleaned record from a processed record dict."""
        timestamp = record.get("timestamp")
        if isinstance(timestamp, str):
            try:
                ts = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                timestamp = ts.replace(tzinfo=UTC_TZ) if ts.tzinfo else ts
            except (ValueError, AttributeError):
                timestamp = datetime.now(UTC_TZ)

        return CleanedRecord(
            run_id=self.run_id,
            row_index=record.get("row_index", 0),
            timestamp=timestamp,
            symbol=record.get("symbol", ""),
            asset_class=record.get("asset_class", ""),
            open=record.get("open"),
            high=record.get("high"),
            low=record.get("low"),
            close=record.get("close"),
            volume=record.get("volume"),
            bid=record.get("bid"),
            ask=record.get("ask"),
            spread=record.get("spread"),
            adjusted_close=record.get("adjusted_close"),
            source=record.get("source"),
            venue=record.get("venue"),
            cleaning_action=action.value,
            cleaning_reason=reason,
        )

    def _generate_report(self, total_rows: int, valid_rows: int) -> None:
        """Generate quality report for the run."""
        report = QualityReport(
            run_id=self.run_id,
            summary={
                "total_rows": total_rows,
                "valid_rows": valid_rows,
                "invalid_rows": total_rows - valid_rows,
                "issue_counts": self.issue_counts,
            },
            issue_breakdown=self.issue_breakdown,
        )
        self.session.add(report)
        self.session.flush()
        logger.info("quality_report_generated", run_id=self.run_id)

    def _update_status(
        self,
        status: str,
        error_message: str | None = None,
        started_at: bool = False,
        total_rows: int | None = None,
        valid_rows: int | None = None,
    ) -> None:
        """Update run status and optional statistics."""
        self.run.status = status
        if error_message:
            self.run.error_message = error_message
        if started_at:
            self.run.started_at = datetime.utcnow()
        if status == "completed":
            self.run.completed_at = datetime.utcnow()
        if total_rows is not None:
            self.run.total_rows = total_rows
        if valid_rows is not None:
            self.run.valid_rows = valid_rows
            if total_rows is not None:
                self.run.invalid_rows = total_rows - valid_rows

        self.session.flush()


def run_etl_pipeline(session: Session, run_id: int) -> None:
    """Entry point to run the ETL pipeline."""
    pipeline = ETLPipeline(session, run_id)
    pipeline.run()