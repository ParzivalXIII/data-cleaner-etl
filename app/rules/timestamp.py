"""Timestamp validation rules."""

from datetime import datetime, timedelta
from typing import Any

from app.rules.base import Issue, IssueSeverity


def check_broken_timestamps(record: dict[str, Any], context: dict[str, Any]) -> list[Issue]:
    """
    Check for broken/unparseable timestamps.
    - Must be parseable as datetime
    - Year must be >= 1900
    - Timestamp must not be too far in the future (> 1 day)
    """
    issues = []
    timestamp_str = record.get("timestamp", "")

    if not timestamp_str:
        issues.append(
            Issue(
                rule_name="broken_timestamp",
                severity=IssueSeverity.ERROR,
                message="Missing timestamp",
                can_fix=False,
            )
        )
        return issues

    # Try to parse
    try:
        # Try ISO format first
        parsed = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        try:
            # Try common formats
            for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"]:
                try:
                    parsed = datetime.strptime(timestamp_str, fmt)
                    break
                except ValueError:
                    continue
            else:
                raise ValueError("Could not parse")
        except ValueError:
            issues.append(
                Issue(
                    rule_name="broken_timestamp",
                    severity=IssueSeverity.ERROR,
                    message=f"Cannot parse timestamp: {timestamp_str}",
                    can_fix=False,
                )
            )
            return issues

    # Check year
    if parsed.year < 1900:
        issues.append(
            Issue(
                rule_name="broken_timestamp",
                severity=IssueSeverity.ERROR,
                message=f"Year too old: {parsed.year}",
                can_fix=False,
            )
        )

    # Check not too far in future (allow 1 day grace for timezone issues)
    now = datetime.now()
    future_limit = now.replace(hour=0, minute=0, second=0, microsecond=0)
    future_limit = future_limit + timedelta(days=1)

    # Remove timezone for comparison if present
    if parsed.tzinfo:
        parsed = parsed.replace(tzinfo=None)

    if parsed > future_limit:
        issues.append(
            Issue(
                rule_name="broken_timestamp",
                severity=IssueSeverity.ERROR,
                message=f"Timestamp too far in future: {timestamp_str}",
                can_fix=False,
            )
        )

    return issues


def check_out_of_order(
    record: dict[str, Any], context: dict[str, Any]
) -> list[Issue]:
    """
    Check if timestamp is out of order compared to previous record.
    Only applies within same symbol.
    """
    issues = []
    timestamp_str = record.get("timestamp", "")
    symbol = record.get("symbol", "")

    if not timestamp_str or not symbol:
        return issues

    # Get previous record from context
    prev_record = context.get("previous_record")
    prev_timestamp_str = prev_record.get("timestamp") if prev_record else None
    prev_symbol = prev_record.get("symbol") if prev_record else None

    # Only check if same symbol
    if prev_symbol != symbol or not prev_timestamp_str:
        return issues

    try:
        current_ts = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        prev_ts = datetime.fromisoformat(prev_timestamp_str.replace("Z", "+00:00"))

        # Remove timezone for comparison
        if current_ts.tzinfo:
            current_ts = current_ts.replace(tzinfo=None)
        if prev_ts.tzinfo:
            prev_ts = prev_ts.replace(tzinfo=None)

        if current_ts <= prev_ts:
            issues.append(
                Issue(
                    rule_name="out_of_order_timestamp",
                    severity=IssueSeverity.ERROR,
                    message=f"Timestamp {timestamp_str} <= previous {prev_timestamp_str}",
                    can_fix=False,
                )
            )
    except (ValueError, AttributeError):
        pass  # Already handled by broken_timestamp check

    return issues