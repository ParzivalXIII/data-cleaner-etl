"""Session-aware validation rules for stock market hours."""

from datetime import datetime, time, date
from typing import Any
from zoneinfo import ZoneInfo

from app.rules.base import Issue, IssueSeverity

# US market session (hardcoded for v1)
US_MARKET_OPEN = time(9, 30)  # 9:30 AM ET
US_MARKET_CLOSE = time(16, 0)  # 4:00 PM ET
US_MARKET_TZ = ZoneInfo("America/New_York")

# US market holidays 2025 (minimal set)
US_HOLIDAYS_2025 = {
    date(2025, 1, 1),  # New Year's
    date(2025, 1, 20),  # MLK Day
    date(2025, 2, 17),  # Presidents' Day
    date(2025, 4, 18),  # Good Friday
    date(2025, 5, 26),  # Memorial Day
    date(2025, 6, 19),  # Juneteenth
    date(2025, 7, 4),  # Independence Day
    date(2025, 9, 1),  # Labor Day
    date(2025, 11, 27),  # Thanksgiving
    date(2025, 12, 25),  # Christmas
}


def check_stock_session(record: dict[str, Any], context: dict[str, Any]) -> list[Issue]:
    """
    Check if stock timestamp falls within US market hours.
    - Must be Mon-Fri
    - Must be between 9:30 AM and 4:00 PM ET
    - Must not be on a US market holiday
    """
    issues = []
    asset_class = record.get("asset_class", "")

    # Only applies to stocks
    if asset_class != "stock":
        return issues

    timestamp_str = record.get("timestamp", "")
    if not timestamp_str:
        return issues

    # Parse timestamp
    try:
        # Try ISO format first
        ts = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        # Convert to US Eastern time
        ts_et = ts.astimezone(US_MARKET_TZ)
    except (ValueError, AttributeError):
        return issues  # Already caught by broken_timestamp rule

    # Check weekday (Monday=0, Sunday=6)
    if ts_et.weekday() >= 5:  # Saturday or Sunday
        issues.append(
            Issue(
                rule_name="stock_session",
                severity=IssueSeverity.ERROR,
                message=f"Timestamp is on weekend: {ts_et.strftime('%A')}",
                can_fix=False,
            )
        )

    # Check market hours
    current_time = ts_et.time()
    if current_time < US_MARKET_OPEN or current_time >= US_MARKET_CLOSE:
        issues.append(
            Issue(
                rule_name="stock_session",
                severity=IssueSeverity.ERROR,
                message=f"Timestamp outside US market hours ({US_MARKET_OPEN}-{US_MARKET_CLOSE}): {current_time}",
                can_fix=False,
            )
        )

    # Check holidays
    if ts_et.date() in US_HOLIDAYS_2025:
        issues.append(
            Issue(
                rule_name="stock_session",
                severity=IssueSeverity.ERROR,
                message=f"Timestamp is on US market holiday: {ts_et.date()}",
                can_fix=False,
            )
        )

    return issues