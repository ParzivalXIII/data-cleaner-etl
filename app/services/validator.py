"""Standalone validation functions that work on plain dict records.

No SQLModel, FastAPI, or aiosqlite dependencies — safe to import
with only the base library installed.
"""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from app.rules import RuleEntry
from app.rules.base import Issue, IssueSeverity
from app.core.logging import get_logger

logger = get_logger(__name__)

UTC_TZ = ZoneInfo("UTC")


def validate_record(
    record: dict[str, Any],
    rules: list[RuleEntry],
    context: dict[str, Any] | None = None,
) -> list[Issue]:
    """Run all applicable rules against a single record.

    Args:
        record: A flat dict with keys matching the CSV schema.
        rules: Rules to apply (from ``get_rules_for_asset_class()``).
        context: Shared state dict (e.g. ``{"previous_record": ...}``).

    Returns:
        List of every issue found. Empty list = clean record.
    """
    all_issues: list[Issue] = []
    ctx = context or {}

    for rule in rules:
        try:
            issues = rule.fn(record, ctx)
            all_issues.extend(issues)
        except Exception as e:
            logger.warning("rule_execution_error", rule=rule.name, error=str(e))

    return all_issues


def has_critical_issues(issues: list[Issue]) -> bool:
    """Return True if any issue requires the row to be dropped."""
    return any(i.severity == IssueSeverity.ERROR for i in issues)


def transform_record(record: dict[str, Any]) -> dict[str, Any]:
    """Normalise timestamps to UTC and symbols to uppercase.

    Operates on a *copy* of the record so callers can keep the
    original raw values if needed.
    """
    transformed = record.copy()

    # ----- Timestamp normalisation ---------------------------------
    ts_raw = transformed.get("timestamp", "")
    if ts_raw:
        try:
            ts = datetime.fromisoformat(str(ts_raw).replace("Z", "+00:00"))
            if ts.tzinfo:
                ts = ts.astimezone(UTC_TZ)
            else:
                ts = ts.replace(tzinfo=UTC_TZ)
            transformed["timestamp"] = ts
        except (ValueError, AttributeError):
            transformed["timestamp"] = datetime.now(UTC_TZ)
    else:
        transformed["timestamp"] = datetime.now(UTC_TZ)

    # ----- Symbol normalisation -----------------------------------
    symbol = transformed.get("symbol")
    if symbol:
        transformed["symbol"] = str(symbol).upper().strip()

    return transformed