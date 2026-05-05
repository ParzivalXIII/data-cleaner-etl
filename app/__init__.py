"""data-cleaner-etl — Financial market data cleaning ETL.

Use with server extras::

    uv add "data-cleaner-etl[server]"
    uvicorn app.main:app

Use as a library (base install)::

    uv add data-cleaner-etl
    from app.rules import RULES, get_rules_for_asset_class
    from app.services.validator import validate_record, transform_record
"""

from app.rules import RULES, RuleEntry, get_rules_for_asset_class
from app.rules.base import Issue, IssueSeverity, CleaningAction
from app.services.validator import validate_record, transform_record, has_critical_issues
from app.core.exceptions import AppError, ValidationError, NotFoundError

__all__ = [
    # Rules registry
    "RULES",
    "RuleEntry",
    "get_rules_for_asset_class",
    # Types
    "Issue",
    "IssueSeverity",
    "CleaningAction",
    # Validation
    "validate_record",
    "transform_record",
    "has_critical_issues",
    # Errors
    "AppError",
    "ValidationError",
    "NotFoundError",
]
