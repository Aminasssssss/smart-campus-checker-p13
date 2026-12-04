// Node tests for web/rules.js. Run: node --test tests_js/rules.test.js
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const rules = require("../web/rules.js");

const contract = JSON.parse(
  fs.readFileSync(path.join(__dirname, "..", "shared", "contract.json"), "utf8")
);
const pairs = () => contract.bookings.map((b) => [b.start, b.end]);

test("shared cases T1-T7", () => {
  for (const c of contract.test_cases.slice(0, 7)) {
    const r = rules.check(c.start, c.duration, contract.now, c.blocked, pairs());
    assert.equal(r.available, c.expected_available, c.id);
    assert.equal(r.reason, c.expected_reason, c.id);
    assert.equal(rules.resultLabel(r), c.expected_result, c.id);
  }
});

test("T8 bookings unchanged after checks", () => {
  const bookings = pairs();
  const snapshot = JSON.stringify(bookings);
  for (const c of contract.test_cases.slice(0, 7)) {
    rules.check(c.start, c.duration, contract.now, c.blocked, bookings);
  }
  assert.equal(JSON.stringify(bookings), snapshot);
});

test("available flag equals baseline canBook for every request", () => {
  const bookings = pairs();
  let mismatches = 0;
  for (const now of [0, contract.now, 1438]) {
    for (const blocked of [false, true]) {
      for (let s = -5; s <= 1445; s++) {
        for (let d = -2; d <= 122; d++) {
          const a = rules.check(s, d, now, blocked, bookings).available;
          const b = rules.canBook(s, s + d, now, blocked, bookings);
          if (a !== b) mismatches++;
        }
      }
    }
  }
  assert.equal(mismatches, 0);
});

test("non-number inputs are validation errors", () => {
  for (const start of [null, undefined, "810", NaN, true, 810.5]) {
    const r = rules.check(start, 60, contract.now, false, []);
    assert.equal(r.available, false);
    assert.equal(r.reason, "INVALID_START");
  }
  for (const duration of [null, "60", NaN, false, 1.5]) {
    const r = rules.check(810, duration, contract.now, false, []);
    assert.equal(r.reason, "INVALID_DURATION");
  }
});

test("messages match the Python implementation", () => {
  assert.equal(rules.check(810, 60, 540, false, pairs()).message, "Available: 13:30 to 14:30 is free.");
  assert.equal(
    rules.check(630, 60, 540, false, pairs()).message,
    "Unavailable: the request overlaps the existing booking 10:00 to 11:00."
  );
  assert.equal(
    rules.check(480, 30, 540, false, pairs()).message,
    "Start time must be later than the current time (09:00)."
  );
});

test("Issue #1/#2: 121 minutes shows the too-long message; 0 and 1.5 keep the generic one", () => {
  const b = pairs();
  const r = rules.check(1020, 121, contract.now, false, b);
  assert.equal(r.available, false);
  assert.equal(r.reason, "INVALID_DURATION");
  assert.equal(r.message,
    "Duration is too long: 121 minutes. The maximum is 120 minutes (2 hours). Choose 120 minutes or less.");
  assert.equal(rules.check(600, 500, contract.now, false, b).message,
    "Duration is too long: 500 minutes. The maximum is 120 minutes (2 hours). Choose 120 minutes or less.");
  assert.match(rules.check(1020, 1e21, contract.now, false, b).message, /more than 120 minutes/);
  for (const d of [0, 1.5, 121.5, "121"]) {
    assert.equal(rules.check(810, d, contract.now, false, b).message,
      "Duration must be a whole number from 1 to 120 minutes.");
  }
  assert.equal(rules.check(1100, 120, contract.now, false, b).reason, "OK");
});
