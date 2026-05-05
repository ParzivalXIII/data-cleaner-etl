"""Forex-specific validation rules."""

from typing import Any

from app.rules.base import Issue, IssueSeverity, MAX_FOREX_SPREAD


def check_forex_spread(record: dict[str, Any], context: dict[str, Any]) -> list[Issue]:
    """
    Check forex spread validity:
    - Spread (ask - bid) must be positive
    - Spread must not exceed maximum reasonable (100 pips)
    """
    issues = []
    asset_class = record.get("asset_class", "")

    # Only applies to forex
    if asset_class != "forex":
        return issues

    bid = record.get("bid")
    ask = record.get("ask")
    spread = record.get("spread")

    # Calculate spread if not provided
    calculated_spread = None
    if ask is not None and bid is not None:
        calculated_spread = ask - bid
    elif spread is not None:
        calculated_spread = spread

    if calculated_spread is None:
        # No spread info - could be a quote without bid/ask
        return issues

    # Check spread <= 0
    if calculated_spread <= 0:
        issues.append(
            Issue(
                rule_name="forex_spread",
                severity=IssueSeverity.ERROR,
                message=f"Non-positive spread: {calculated_spread}",
                can_fix=False,
            )
        )

    # Check spread too large (in pips - need to know the pair scale)
    # For simplicity, we check if spread is > max in absolute terms
    # This is a rough check - proper implementation would need pair-specific scales
    if calculated_spread > MAX_FOREX_SPREAD:
        issues.append(
            Issue(
                rule_name="forex_spread",
                severity=IssueSeverity.ERROR,
                message=f"Excessive spread: {calculated_spread}",
                can_fix=False,
            )
        )

    return issues