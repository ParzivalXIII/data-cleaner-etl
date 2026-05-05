"""Duplicate detection rules."""

from typing import Any

from app.rules.base import Issue, IssueSeverity


def check_exact_duplicates(record: dict[str, Any], context: dict[str, Any]) -> list[Issue]:
    """
    Check if record is an exact duplicate of the previous record.
    Only checks consecutive duplicates (within same symbol).
    """
    issues = []
    prev_record = context.get("previous_record")

    if not prev_record:
        return issues

    # Compare all fields that matter for uniqueness
    fields_to_compare = [
        "timestamp",
        "symbol",
        "asset_class",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "bid",
        "ask",
    ]

    is_duplicate = True
    for field in fields_to_compare:
        current_val = record.get(field)
        prev_val = prev_record.get(field)
        if current_val != prev_val:
            is_duplicate = False
            break

    if is_duplicate:
        issues.append(
            Issue(
                rule_name="exact_duplicate",
                severity=IssueSeverity.ERROR,
                message="Exact duplicate of previous record",
                can_fix=False,
            )
        )

    return issues