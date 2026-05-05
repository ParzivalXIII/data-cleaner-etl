"""Cleaning rules registry - exports all rules for the ETL pipeline."""

from app.rules.base import RuleEntry, IssueSeverity
from app.rules.timestamp import check_broken_timestamps, check_out_of_order
from app.rules.price import check_impossible_prices, check_ohlc_consistency
from app.rules.volume import check_negative_volume
from app.rules.duplicate import check_exact_duplicates
from app.rules.forex import check_forex_spread
from app.rules.session import check_stock_session


# Registry of all cleaning rules
# Each entry: (name, asset_classes, severity, function)
RULES: list[RuleEntry] = [
    # Timestamp rules (applies to all)
    RuleEntry(
        name="broken_timestamp",
        asset_classes=["forex", "crypto", "stock"],
        severity=IssueSeverity.ERROR,
        fn=check_broken_timestamps,
    ),
    RuleEntry(
        name="out_of_order_timestamp",
        asset_classes=["forex", "crypto", "stock"],
        severity=IssueSeverity.ERROR,
        fn=check_out_of_order,
    ),
    # Price rules (applies to all)
    RuleEntry(
        name="impossible_price",
        asset_classes=["forex", "crypto", "stock"],
        severity=IssueSeverity.ERROR,
        fn=check_impossible_prices,
    ),
    RuleEntry(
        name="ohlc_consistency",
        asset_classes=["forex", "crypto", "stock"],
        severity=IssueSeverity.ERROR,
        fn=check_ohlc_consistency,
    ),
    # Volume rules (stock/crypto only)
    RuleEntry(
        name="negative_volume",
        asset_classes=["crypto", "stock"],
        severity=IssueSeverity.ERROR,
        fn=check_negative_volume,
    ),
    # Duplicate rules (applies to all)
    RuleEntry(
        name="exact_duplicate",
        asset_classes=["forex", "crypto", "stock"],
        severity=IssueSeverity.ERROR,
        fn=check_exact_duplicates,
    ),
    # Forex rules (forex only)
    RuleEntry(
        name="forex_spread",
        asset_classes=["forex"],
        severity=IssueSeverity.ERROR,
        fn=check_forex_spread,
    ),
    # Session rules (stock only)
    RuleEntry(
        name="stock_session",
        asset_classes=["stock"],
        severity=IssueSeverity.ERROR,
        fn=check_stock_session,
    ),
]


def get_rules_for_asset_class(asset_class: str) -> list[RuleEntry]:
    """Get all rules that apply to a specific asset class."""
    return [rule for rule in RULES if asset_class in rule.asset_classes]


__all__ = [
    "RULES",
    "RuleEntry",
    "get_rules_for_asset_class",
    "check_broken_timestamps",
    "check_out_of_order",
    "check_impossible_prices",
    "check_ohlc_consistency",
    "check_negative_volume",
    "check_exact_duplicates",
    "check_forex_spread",
    "check_stock_session",
]