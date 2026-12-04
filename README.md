# Smart Campus Room Availability Checker

Checks whether a fictional campus room can be booked for a requested time.
It does not create or confirm bookings. All data is fictional.

## Acceptance criteria

- AC1: start time is in the future.
- AC2: duration is > 0 and <= 120 minutes.
- AC3: overlapping bookings are unavailable.
- AC4: blocked room is unavailable.
- AC5: result is clear; bookings remain unchanged.
- AC6: invalid inputs show understandable feedback.

## Structure

| Path | Content |
|---|---|
| `booking.py`, `test_booking.py` | Baseline rule engine `can_book` and its tests |
| `availability.py`, `test_availability.py` | Reason codes and messages; shared cases T1-T8; parity sweep with `can_book` |
| `shared/contract.json` | Acceptance criteria, fictional bookings, shared test cases |
| `web/` | Browser app: `rules.js` (rules), `app.js` (UI), `tests.html` (browser test run) |
| `tests_js/rules.test.js` | Node tests for `web/rules.js` |
| `build_single_file.py` | Builds `dist/smart-campus-checker.html` (one file, opens from disk) |

## Setup

Requirements: Python 3.10+ and Node.js 18+. No packages to install (standard library only).

## Run the tests

```bash
python3 -m unittest -v                  # Python tests
node --test tests_js/rules.test.js      # JavaScript tests
```

## Run the app

```bash
python3 -m http.server 8000             # then open http://localhost:8000/web/
# or build one file that opens by double click:
python3 build_single_file.py            # creates dist/smart-campus-checker.html
```

## Team workflow

1. Create an issue before changing code (problem, current/expected behaviour, acceptance criteria, owner, labels).
2. Create a branch from `main`, for example `fix/duration-feedback`.
3. Commit with a message that references the issue (`Fixes #1`).
4. Push the branch and open a pull request into `main`. Never push directly to `main`.
5. A teammate reviews the PR. The author does not approve their own PR.
6. Merge only when tests pass and the reviewer has approved.
