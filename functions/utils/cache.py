"""
Caching utilities for Firestore data.
"""
from datetime import datetime, timezone
from typing import Optional, Dict, Any


def is_cache_valid(last_updated: Optional[datetime], ttl_seconds: int) -> bool:
    """
    Check if cached data is still valid based on TTL.

    Args:
        last_updated: Timestamp of when data was last updated
        ttl_seconds: Time-to-live in seconds

    Returns:
        True if cache is valid, False otherwise
    """
    if last_updated is None:
        return False

    # Ensure last_updated is timezone-aware
    if last_updated.tzinfo is None:
        last_updated = last_updated.replace(tzinfo=timezone.utc)

    current_time = datetime.now(timezone.utc)
    time_diff = (current_time - last_updated).total_seconds()

    return time_diff < ttl_seconds


def add_timestamp(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Add last_updated timestamp to data.

    Args:
        data: Dictionary to add timestamp to

    Returns:
        Data with added timestamp
    """
    data["last_updated"] = datetime.now(timezone.utc)
    return data


def get_timestamp_seconds_ago(seconds: int) -> datetime:
    """
    Get a timestamp from seconds ago.

    Args:
        seconds: Number of seconds in the past

    Returns:
        Datetime object
    """
    from datetime import timedelta
    return datetime.now(timezone.utc) - timedelta(seconds=seconds)
