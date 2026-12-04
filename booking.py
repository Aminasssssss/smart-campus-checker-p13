"""Smart Campus room availability check (fictional data only)."""

MINUTES_PER_DAY = 1440
MAX_DURATION = 120


def _is_int(value):
    """True for int values, excluding bool (bool is a subclass of int)."""
    return isinstance(value, int) and not isinstance(value, bool)


def can_book(start, end, now, blocked, existing):
    """Check whether the interval [start, end) can be booked.

    start, end, now: integer minutes after midnight (now assumed 0-1439).
    blocked: True when the room is blocked.
    existing: list of (start, end) tuples of existing bookings (trusted data).

    Returns True only when the request is valid. Intervals that touch at an
    endpoint do not overlap. No input is modified, and no booking is created.
    """
    if not _is_int(start) or not _is_int(end):
        return False
    if not (0 <= start < end <= MINUTES_PER_DAY):
        return False
    if start <= now:
        return False
    if end - start > MAX_DURATION:
        return False
    if blocked:
        return False
    for booked_start, booked_end in existing:
        if start < booked_end and booked_start < end:
            return False
    return True
