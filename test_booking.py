"""Unit tests for booking.can_book (fictional data only)."""

import copy
import unittest

from booking import can_book

BASE_NOW = 540
BASE_BLOCKED = False


def base_existing():
    """Fresh copy of the base booking list for each call."""
    return [(600, 660)]


def call(start, end, now=BASE_NOW, blocked=BASE_BLOCKED, existing=None):
    """Call can_book with base data unless overridden."""
    if existing is None:
        existing = base_existing()
    return can_book(start, end, now, blocked, existing)


class TableTestCase(unittest.TestCase):
    """Runs (case_id, kwargs, expected) rows through subTest."""

    def run_table(self, cases):
        for case_id, kwargs, expected in cases:
            with self.subTest(case=case_id, **{k: repr(v) for k, v in kwargs.items()}):
                self.assertIs(call(**kwargs), expected)


class TestOverlap(TableTestCase):
    """AC4: overlap rejected, touching endpoints allowed."""

    def test_overlap_cases(self):
        self.run_table([
            ("T1 touches end of existing", dict(start=660, end=720), True),
            ("T2 touches start of existing", dict(start=570, end=600), True),
            ("T3 overlaps end", dict(start=630, end=690), False),
            ("T4 overlaps start", dict(start=570, end=630), False),
            ("T5 inside existing", dict(start=610, end=650), False),
            ("T6 contains existing", dict(start=590, end=670), False),
            ("T7 identical interval", dict(start=600, end=660), False),
            ("T8 no bookings", dict(start=600, end=660, existing=[]), True),
        ])


class TestMultipleBookings(TableTestCase):
    """AC4 with several existing bookings."""

    MULTI = [(600, 660), (720, 780), (900, 960)]

    def test_multiple_cases(self):
        self.run_table([
            ("T9 fills gap, touches both",
             dict(start=660, end=720, existing=list(self.MULTI)), True),
            ("T10 overlaps second booking",
             dict(start=700, end=730, existing=list(self.MULTI)), False),
            ("T11 exactly 120, touches both",
             dict(start=780, end=900, existing=list(self.MULTI)), True),
            ("T12 overlaps last booking",
             dict(start=950, end=1000, existing=list(self.MULTI)), False),
            ("T13 unsorted list",
             dict(start=660, end=720, existing=[(900, 960), (600, 660)]), True),
            ("T13b unsorted list, overlap after later booking",
             dict(start=630, end=690, existing=[(900, 960), (600, 660)]), False),
        ])


class TestBlocked(TableTestCase):
    """AC3: every request rejected when the room is blocked."""

    def test_blocked_cases(self):
        self.run_table([
            ("T14 otherwise valid", dict(start=660, end=720, blocked=True), False),
            ("T15 no bookings",
             dict(start=660, end=720, blocked=True, existing=[]), False),
            ("T16 blocked plus reversed times",
             dict(start=720, end=660, blocked=True), False),
        ])


class TestDuration(TableTestCase):
    """AC2: duration at most 120 minutes."""

    def test_duration_cases(self):
        self.run_table([
            ("T17 exactly 120", dict(start=720, end=840), True),
            ("T18 121 minutes", dict(start=720, end=841), False),
            ("T19 1 minute", dict(start=720, end=721), True),
        ])


class TestNow(TableTestCase):
    """AC1: start strictly after now."""

    def test_now_cases(self):
        self.run_table([
            ("T20 starts exactly at now", dict(start=540, end=570), False),
            ("T21 first valid minute", dict(start=541, end=571), True),
            ("T22 in the past", dict(start=500, end=530), False),
            ("T23 last possible slot",
             dict(start=1439, end=1440, now=1438, existing=[]), True),
            ("T24 no valid slot remains",
             dict(start=1439, end=1440, now=1439, existing=[]), False),
        ])


class TestDayBounds(TableTestCase):
    """AC1: 0 <= start < end <= 1440."""

    # The lower bound is implied by AC1 under the valid-now assumption (start > now >= 0).
    def test_bounds_cases(self):
        self.run_table([
            ("T25 reversed", dict(start=720, end=660), False),
            ("T26 start equals end", dict(start=720, end=720), False),
            ("T27 start 0, rejected by start > now", dict(start=0, end=60), False),
            ("T28 end exactly 1440", dict(start=1320, end=1440), True),
            ("T29 end 1441", dict(start=1321, end=1441), False),
            ("T30 negative start, rejected by start > now", dict(start=-10, end=30), False),
        ])


class TestTypes(TableTestCase):
    """AC1: start and end must be int, not bool, float, str or None."""

    def test_type_cases(self):
        self.run_table([
            ("T31 float start", dict(start=660.0, end=720), False),
            ("T32 float end", dict(start=660, end=720.5), False),
            ("T33 bool start",
             dict(start=True, end=60, now=0, existing=[]), False),
            ("T34 string times", dict(start="660", end="720"), False),
            ("T35 None start", dict(start=None, end=720), False),
        ])


class TestNoMutation(unittest.TestCase):
    """AC5: existing bookings are not modified."""

    def test_t36_true_path_leaves_existing_unchanged(self):
        existing = [(600, 660)]
        snapshot = copy.deepcopy(existing)
        self.assertIs(can_book(660, 720, BASE_NOW, BASE_BLOCKED, existing), True)
        self.assertEqual(existing, snapshot)
        self.assertEqual(len(existing), len(snapshot))

    def test_t37_false_path_leaves_existing_unchanged(self):
        existing = [(600, 660)]
        snapshot = copy.deepcopy(existing)
        self.assertIs(can_book(630, 690, BASE_NOW, BASE_BLOCKED, existing), False)
        self.assertEqual(existing, snapshot)

    def test_t38_unsorted_order_preserved(self):
        existing = [(900, 960), (600, 660)]
        snapshot = copy.deepcopy(existing)
        self.assertIs(can_book(660, 720, BASE_NOW, BASE_BLOCKED, existing), True)
        self.assertEqual(existing, snapshot)

    def test_t39_repeated_calls_same_result(self):
        existing = [(600, 660)]
        first = can_book(660, 720, BASE_NOW, BASE_BLOCKED, existing)
        second = can_book(660, 720, BASE_NOW, BASE_BLOCKED, existing)
        self.assertIs(first, True)
        self.assertIs(second, first)


if __name__ == "__main__":
    unittest.main()
