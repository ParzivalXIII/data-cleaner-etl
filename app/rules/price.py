"""Price validation rules - impossible prices and OHLC consistency."""

from typing import Any

from app.rules.base import Issue, IssueSeverity, MAX_PRICE, MIN_PRICE


def check_impossible_prices(record: dict[str, Any], context: dict[str, Any]) -> list[Issue]:
    """
    Check for impossible prices:
    - Any price <= 0
    - Any price exceeds maximum for asset class
    """
    issues = []
    asset_class = record.get("asset_class", "")
    max_price = MAX_PRICE.get(asset_class, MAX_PRICE["stock"])
    min_price = MIN_PRICE.get(asset_class, MIN_PRICE["stock"])

    price_fields = ["open", "high", "low", "close", "bid", "ask", "adjusted_close"]

    for field in price_fields:
        value = record.get(field)
        if value is not None:
            if value <= 0:
                issues.append(
                    Issue(
                        rule_name="impossible_price",
                        severity=IssueSeverity.ERROR,
                        message=f"{field} is non-positive: {value}",
                        can_fix=False,
                    )
                )
            elif value > max_price:
                issues.append(
                    Issue(
                        rule_name="impossible_price",
                        severity=IssueSeverity.ERROR,
                        message=f"{field} exceeds maximum {max_price}: {value}",
                        can_fix=False,
                    )
                )
            elif value < min_price and field in ["close", "open", "high", "low"]:
                # Only flag suspiciously low for main OHLC fields
                issues.append(
                    Issue(
                        rule_name="suspiciously_low_price",
                        severity=IssueSeverity.WARNING,
                        message=f"{field} is suspiciously low: {value}",
                        can_fix=False,
                    )
                )

    return issues


def check_ohlc_consistency(record: dict[str, Any], context: dict[str, Any]) -> list[Issue]:
    """
    Check OHLC consistency:
    - Low <= High
    - Open and Close must be within [Low, High]
    """
    issues = []

    open_price = record.get("open")
    high_price = record.get("high")
    low_price = record.get("low")
    close_price = record.get("close")

    # Skip if not all OHLC fields are present
    if not all(x is not None for x in [open_price, high_price, low_price, close_price]):
        return issues

    # Check Low <= High
    if low_price > high_price:
        issues.append(
            Issue(
                rule_name="ohlc_consistency",
                severity=IssueSeverity.ERROR,
                message=f"Low ({low_price}) > High ({high_price})",
                can_fix=False,
            )
        )

    # Check Open within [Low, High]
    if open_price < low_price or open_price > high_price:
        issues.append(
            Issue(
                rule_name="ohlc_consistency",
                severity=IssueSeverity.ERROR,
                message=f"Open ({open_price}) outside [Low, High]=[{low_price}, {high_price}]",
                can_fix=False,
            )
        )

    # Check Close within [Low, High]
    if close_price < low_price or close_price > high_price:
        issues.append(
            Issue(
                rule_name="ohlc_consistency",
                severity=IssueSeverity.ERROR,
                message=f"Close ({close_price}) outside [Low, High]=[{low_price}, {high_price}]",
                can_fix=False,
            )
        )

    return issues