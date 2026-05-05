"""Base types for cleaning rules - Issue dataclass and rule type definitions."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from app.core.logging import get_logger

logger = get_logger(__name__)


class IssueSeverity(str, Enum):
    """Severity level for cleaning issues."""

    ERROR = "error"  # Must drop the row
    WARNING = "warning"  # Can potentially fix


class CleaningAction(str, Enum):
    """Action taken during cleaning."""

    KEPT = "kept"
    CORRECTED = "corrected"
    IMPUTED = "imputed"
    DROPPED = "dropped"


@dataclass(frozen=True)
class Issue:
    """Represents a single validation issue found in a record."""

    rule_name: str
    severity: IssueSeverity
    message: str
    can_fix: bool = False
    fixed_value: Any = None


# Type for a cleaning rule function
CleaningRuleFn = Callable[
    [dict[str, Any], dict[str, Any]],  # (record, context)
    list[Issue],  # returns list of issues
]


# Type for the registry entry
@dataclass
class RuleEntry:
    """Entry in the rules registry."""

    name: str
    asset_classes: list[str]  # Which asset classes this rule applies to
    severity: IssueSeverity
    fn: CleaningRuleFn


# Domain constants
MAX_PRICE: dict[str, float] = {
    "forex": 1_000_000.0,
    "crypto": 10_000_000.0,
    "stock": 1_000_000.0,
}

# Minimum reasonable prices (anything below is suspicious)
MIN_PRICE: dict[str, float] = {
    "forex": 0.0001,  # Very small for forex (like USD/JPY ~ 150)
    "crypto": 0.01,   # Very small for crypto
    "stock": 0.01,    # Penny stocks exist
}

# Maximum reasonable spread for forex (pips, roughly)
MAX_FOREX_SPREAD = 100.0  # 100 pips is very high, typical is < 10

# Typical minimum volume for stocks/crypto
MIN_VOLUME = 0.0  # Can be zero, but negative is invalid

# Maximum reasonable volume
MAX_VOLUME = 1_000_000_000_000.0  # 1 trillion - absurdly high cap