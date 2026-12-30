
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone


def normalize_timestamp(
    original_timestamp: str,
    clock_offset_seconds: int,
) -> str:
    """
    Calculate the normalized UTC timestamp.

    Formula:
        Normalized Time = Original Time + Clock Offset

    The original timestamp is never modified.

    Args:
        original_timestamp: ISO 8601 timestamp with timezone information.
        clock_offset_seconds: Camera clock correction in whole seconds.

    Returns:
        Normalized ISO 8601 UTC timestamp ending in Z.
    """
    if not isinstance(original_timestamp, str) or not original_timestamp.strip():
        raise ValueError("Original timestamp must be a non-empty string.")

    if (
        not isinstance(clock_offset_seconds, int)
        or isinstance(clock_offset_seconds, bool)
    ):
        raise TypeError("Clock offset must be an integer number of seconds.")

    timestamp_text = original_timestamp.strip()

    # Support both standard UTC notation and explicit UTC offsets.
    if timestamp_text.endswith(("Z", "z")):
        timestamp_text = timestamp_text[:-1] + "+00:00"

    try:
        parsed_timestamp = datetime.fromisoformat(timestamp_text)
    except ValueError as exc:
        raise ValueError(
            "Original timestamp must be a valid ISO 8601 timestamp."
        ) from exc

    # A naive datetime has no timezone, so treating it as UTC
    # would introduce an unsupported assumption.
    if (
        parsed_timestamp.tzinfo is None
        or parsed_timestamp.utcoffset() is None
    ):
        raise ValueError(
            "Original timestamp must include timezone information."
        )

    try:
        utc_timestamp = parsed_timestamp.astimezone(timezone.utc)

        normalized = utc_timestamp + timedelta(
            seconds=clock_offset_seconds
        )
    except OverflowError as exc:
        raise ValueError(
            "Normalized timestamp is outside the supported date range."
        ) from exc

    return normalized.isoformat().replace("+00:00", "Z")


def normalize_timeline_event(
    event: Mapping,
    clock_offset_seconds: int,
) -> dict:
    """
    Return a normalized copy of an event.

    The original_timestamp field is retained unchanged.
    A separate normalized_timestamp field is added.
    """
    if "original_timestamp" not in event:
        raise ValueError("Timeline event is missing original_timestamp.")

    result = dict(event)

    result["normalized_timestamp"] = normalize_timestamp(
        event["original_timestamp"],
        clock_offset_seconds,
    )

    return result
