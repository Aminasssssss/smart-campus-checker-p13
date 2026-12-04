"""Tests for availability.check_availability against the shared contract."""

import copy
import json
import pathlib
import unittest

from availability import (
    ENDS_AFTER_MIDNIGHT, INVALID_DURATION, INVALID_START, OK, OVERLAP,
    PAST_START, ROOM_BLOCKED, VALIDATION_REASONS, check_availability,
)
from booking import can_book

HERE = pathlib.Path(__file__).parent
CONTRACT_PATH = next(
    p for p in (HERE / "shared" / "contract.json", HERE / "contract.json") if p.exists()
)
CONTRACT = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
NOW = CONTRACT["now"]


def contract_bookings():
    """Fictional bookings from the contract as (start, end) tuples."""
    return [(b["start"], b["end"]) for b in CONTRACT["bookings"]]


def result_label(result):
    """Map a result to the label used in the contract."""
    if result["available"]:
        return "Available"
    if result["reason"] in VALIDATION_REASONS:
        return "Validation error"
    return "Unavailable"


class TestSharedCases(unittest.TestCase):
    """Shared test cases T1-T8 from shared/contract.json."""

    def test_t1_to_t7(self):
        for case in CONTRACT["test_cases"][:7]:
            with self.subTest(case=case["id"]):
                result = check_availability(
                    case["start"], case["duration"], NOW, case["blocked"], contract_bookings()
                )
                self.assertIs(result["available"], case["expected_available"])
                self.assertEqual(result["reason"], case["expected_reason"])
                self.assertEqual(result_label(result), case["expected_result"])
                self.assertTrue(result["message"])

    def test_t8_bookings_unchanged_after_checks(self):
        existing = contract_bookings()
        snapshot = copy.deepcopy(existing)
        for case in CONTRACT["test_cases"][:7]:
            check_availability(case["start"], case["duration"], NOW, case["blocked"], existing)
        self.assertEqual(existing, snapshot)


class TestReasonsAndMessages(unittest.TestCase):
    """Every reason code is reachable and its message is specific."""

    def check(self, start, duration, blocked=False):
        return check_availability(start, duration, NOW, blocked, contract_bookings())

    def test_reason_codes(self):
        cases = [
            ("start missing", None, 30, False, INVALID_START),
            ("start as text", "13:30", 30, False, INVALID_START),
            ("start not whole minute", 600.5, 30, False, INVALID_START),
            ("start is bool", True, 30, False, INVALID_START),
            ("start 1440", 1440, 1, False, INVALID_START),
            ("start equals now", 540, 30, False, PAST_START),
            ("duration missing", 810, None, False, INVALID_DURATION),
            ("duration negative", 810, -5, False, INVALID_DURATION),
            ("duration float", 810, 1.5, False, INVALID_DURATION),
            ("duration exactly 120", 1100, 120, False, OK),
            ("ends after midnight", 1400, 60, False, ENDS_AFTER_MIDNIGHT),
            ("ends exactly 24:00", 1380, 60, False, OK),
            ("blocked and overlapping", 630, 60, True, ROOM_BLOCKED),
            ("invalid and blocked", 810, 0, True, INVALID_DURATION),
            ("overlap inside BK-3", 910, 30, False, OVERLAP),
        ]
        for name, start, duration, blocked, reason in cases:
            with self.subTest(case=name):
                self.assertEqual(self.check(start, duration, blocked)["reason"], reason)

    def test_messages(self):
        self.assertEqual(self.check(810, 60)["message"], "Available: 13:30 to 14:30 is free.")
        self.assertEqual(
            self.check(630, 60)["message"],
            "Unavailable: the request overlaps the existing booking 10:00 to 11:00.",
        )
        self.assertEqual(
            self.check(480, 30)["message"],
            "Start time must be later than the current time (09:00).",
        )


class TestConsistencyWithBaseline(unittest.TestCase):
    """The available flag must equal the frozen can_book for every request."""

    def test_exhaustive_sweep(self):
        existing = contract_bookings()
        mismatches = []
        checked = 0
        for now in (0, NOW, 1438):
            for blocked in (False, True):
                for start in range(-5, 1446):
                    for duration in range(-2, 123):
                        new = check_availability(start, duration, now, blocked, existing)["available"]
                        old = can_book(start, start + duration, now, blocked, existing)
                        checked += 1
                        if new is not old:
                            mismatches.append((now, blocked, start, duration))
        self.assertGreater(checked, 1_000_000)
        self.assertEqual(mismatches, [])

    def test_type_inputs_never_available(self):
        for start in (None, "810", 810.0, True):
            for duration in (None, "60", 60.0, False, 60):
                with self.subTest(start=repr(start), duration=repr(duration)):
                    result = check_availability(start, duration, NOW, False, [])
                    self.assertIs(result["available"], False)
                    self.assertIn(result["reason"], VALIDATION_REASONS)


class TestDurationFeedback(unittest.TestCase):
    """Issue #1 / #2: clear feedback for a duration over 120 minutes; decisions unchanged."""

    # Expected texts come from shared/contract.json, the same source as the JS tests.
    CASES = {c["id"]: c for c in CONTRACT["test_cases"]}
    TOO_LONG_121 = CASES["T9"]["expected_message"]
    GENERIC = CASES["T10"]["expected_message"]

    def test_shared_message_cases_t9_t10(self):
        for cid in ("T9", "T10"):
            c = self.CASES[cid]
            with self.subTest(case=cid):
                r = self.check(c["start"], c["duration"], c["blocked"])
                self.assertIs(r["available"], c["expected_available"])
                self.assertEqual(r["reason"], c["expected_reason"])
                self.assertEqual(r["message"], c["expected_message"])

    def check(self, start, duration, blocked=False, existing=None):
        return check_availability(start, duration, NOW, blocked,
                                  contract_bookings() if existing is None else existing)

    def test_121_minutes_regression(self):
        r = self.check(1020, 121)
        self.assertIs(r["available"], False)
        self.assertEqual(r["reason"], INVALID_DURATION)
        self.assertEqual(r["message"], self.TOO_LONG_121)

    def test_other_values_over_max_show_the_entered_value(self):
        r = self.check(600, 500)
        self.assertIs(r["available"], False)
        self.assertEqual(r["reason"], INVALID_DURATION)
        self.assertEqual(r["message"], "Duration is too long: 500 minutes. The maximum is 120 minutes. "
                                       "Choose 120 minutes or less.")
        self.assertIn("122 minutes", self.check(600, 122)["message"])

    def test_huge_duration_does_not_raise_and_is_not_echoed(self):
        r = self.check(1020, 10 ** 5000)
        self.assertEqual(r["reason"], INVALID_DURATION)
        self.assertIn("more than 120 minutes", r["message"])

    def test_check_order_with_121_minutes(self):
        self.assertEqual(self.check(480, 121)["reason"], PAST_START)
        late = self.check(1380, 121)
        self.assertEqual(late["reason"], INVALID_DURATION)
        self.assertIn("121 minutes", late["message"])

    def test_120_minutes_still_available(self):
        r = self.check(1100, 120)
        self.assertIs(r["available"], True)
        self.assertEqual(r["reason"], OK)

    def test_zero_negative_and_non_integer_keep_generic_message(self):
        for duration in (0, -5, 1.5, 121.5, None, True):
            with self.subTest(duration=repr(duration)):
                r = self.check(810, duration)
                self.assertEqual(r["reason"], INVALID_DURATION)
                self.assertEqual(r["message"], self.GENERIC)

    def test_overlap_blocked_and_adjacent_unchanged(self):
        self.assertEqual(self.check(630, 60)["reason"], OVERLAP)
        self.assertEqual(self.check(810, 60, blocked=True)["reason"], ROOM_BLOCKED)
        self.assertEqual(self.check(660, 60)["reason"], OK)

    def test_bookings_unchanged_after_duration_checks(self):
        existing = contract_bookings()
        snapshot = copy.deepcopy(existing)
        for duration in (0, 120, 121, 500):
            check_availability(1020, duration, NOW, False, existing)
        self.assertEqual(existing, snapshot)


if __name__ == "__main__":
    unittest.main()
