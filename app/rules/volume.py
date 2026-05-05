"""Volume validation rules - negative/zero volume for stocks and crypto."""

from typing import Any

from app.rules.base import Issue, IssueSeverity


def check_negative_volume(record: dict[str, Any], context: dict[str, Any]) -> list[Issue]:
    """
    Check for negative or zero volume.
    Only applies to stock and crypto (forex volume is often not available).
    """
    issues = []
    asset_class = record.get("asset_class", "")
    volume = record.get("volume")

    # Only check volume for stock and crypto
    if asset_class not in ("stock", "crypto"):
        return issues

    if volume is not None:
        if volume < 0:
            issues.append(
                Issue(
                    rule_name="negative_volume",
                    severity=IssueSeverity.ERROR,
                    message=f"Negative volume: {volume}",
                    can_fix=False,
                )
            )
        elif volume == 0:
            # Zero volume is a warning for stock/crypto - might indicate no trading
            issues.append(
                Issue(
                    rule_name="zero_volume",
                    severity=IssueSeverity.WARNING,
                    message="Zero volume - no trading activity",
                    can_fix=False,
                )
            )

    return issues