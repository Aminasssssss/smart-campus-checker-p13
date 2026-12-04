"""Availability check with reason codes (Practice #12, fictional data only).

booking.can_book is the frozen baseline and is not changed. This module uses
the same limits and the same overlap rule, and adds a reason code and a
visible message for each result. test_availability.py checks that the
available flag always equals can_book for the same request.
"""

from booking import MAX_DURATION, MINUTES_PER_DAY, _is_int

OK = "OK"
OVERLAP = "OVERLAP"
ROOM_BLOCKED = "ROOM_BLOCKED"
INVALID_START = "INVALID_START"
PAST_START = "PAST_START"
INVALID_DURATION = "INVALID_DURATION"
ENDS_AFTER_MIDNIGHT = "ENDS_AFTER_MIDNIGHT"

# Largest duration value repeated back in a message (longer values are not echoed).
MAX_ECHO = 99999

VALIDATION_REASONS = frozenset(
    {INVALID_START, PAST_START, INVALID_DURATION, ENDS_AFTER_MIDNIGHT}
)


def to_hhmm(minutes):
    """Format minutes after midnight as HH:MM (1440 becomes 24:00)."""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def validate(start, duration, now):
    """Return a validation reason code, or None when the input is valid."""
    if not _is_int(start) or not 0 <= start < MINUTES_PER_DAY:
        return INVALID_START
    if start <= now:
        return PAST_START
    if not _is_int(duration) or not 1 <= duration <= MAX_DURATION:
        return INVALID_DURATION
    if start + duration > MINUTES_PER_DAY:
        return ENDS_AFTER_MIDNIGHT
    return None


def find_conflict(start, end, existing):
    """Return the first existing (start, end) that overlaps, or None.

    Intervals that only touch at an endpoint do not overlap.
    """
    for booked_start, booked_end in existing:
        if start < booked_end and booked_start < end:
            return (booked_start, booked_end)
    return None


def build_message(reason, start, duration, now, conflict):
    """Return the visible message for a reason code."""
    if reason == OK:
        return f"Available: {to_hhmm(start)} to {to_hhmm(start + duration)} is free."
    if reason == OVERLAP:
        return ("Unavailable: the request overlaps the existing booking "
                f"{to_hhmm(conflict[0])} to {to_hhmm(conflict[1])}.")
    if reason == ROOM_BLOCKED:
        return "Unavailable: the room is blocked, so no time can be booked."
    if reason == INVALID_START:
        return "Enter a valid start time (HH:MM)."
    if reason == PAST_START:
        return f"Start time must be later than the current time ({to_hhmm(now)})."
    if reason == INVALID_DURATION:
        if _is_int(duration) and duration > MAX_DURATION:
            # Echo the value only when it is short; huge integers are not converted to text.
            shown = f"{duration} minutes" if duration <= MAX_ECHO else "more than 120 minutes"
            return (f"Duration is too long: {shown}. The maximum is {MAX_DURATION} minutes "
                    f"({MAX_DURATION // 60} hours). Choose {MAX_DURATION} minutes or less.")
        return "Duration must be a whole number from 1 to 120 minutes."
    return "The booking must end by 24:00 (midnight)."


def check_availability(start, duration, now, blocked, existing):
    """Check a request and return {"available", "reason", "message"}.

    start, now: integer minutes after midnight (now assumed 0-1439).
    duration: integer minutes.
    blocked: True when the room is blocked.
    existing: list of (start, end) tuples (trusted data, not modified).
    """
    conflict = None
    reason = validate(start, duration, now)
    if reason is None:
        if blocked:
            reason = ROOM_BLOCKED
        else:
            conflict = find_conflict(start, start + duration, existing)
            reason = OVERLAP if conflict else OK
    return {
        "available": reason == OK,
        "reason": reason,
        "message": build_message(reason, start, duration, now, conflict),
    }
