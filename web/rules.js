/*
 * Booking rules for the Smart Campus checker (fictional data only).
 * Validation and availability calculation only; no DOM access here.
 * Mirrors booking.py (can_book) and availability.py (check_availability).
 */
(function (root) {
  "use strict";

  var MINUTES_PER_DAY = 1440;
  var MAX_DURATION = 120;
  var MAX_ECHO = 99999; // largest duration repeated back in a message

  var REASONS = Object.freeze({
    OK: "OK",
    OVERLAP: "OVERLAP",
    ROOM_BLOCKED: "ROOM_BLOCKED",
    INVALID_START: "INVALID_START",
    PAST_START: "PAST_START",
    INVALID_DURATION: "INVALID_DURATION",
    ENDS_AFTER_MIDNIGHT: "ENDS_AFTER_MIDNIGHT"
  });

  var VALIDATION_REASONS = Object.freeze([
    REASONS.INVALID_START,
    REASONS.PAST_START,
    REASONS.INVALID_DURATION,
    REASONS.ENDS_AFTER_MIDNIGHT
  ]);

  function isInt(value) {
    return typeof value === "number" && Number.isInteger(value);
  }

  function pad(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function toHHMM(minutes) {
    return pad(Math.floor(minutes / 60)) + ":" + pad(minutes % 60);
  }

  /* Port of the frozen baseline booking.can_book, used for parity checks. */
  function canBook(start, end, now, blocked, existing) {
    if (!isInt(start) || !isInt(end)) return false;
    if (!(0 <= start && start < end && end <= MINUTES_PER_DAY)) return false;
    if (start <= now) return false;
    if (end - start > MAX_DURATION) return false;
    if (blocked) return false;
    for (var i = 0; i < existing.length; i++) {
      if (start < existing[i][1] && existing[i][0] < end) return false;
    }
    return true;
  }

  function validate(start, duration, now) {
    if (!isInt(start) || start < 0 || start >= MINUTES_PER_DAY) return REASONS.INVALID_START;
    if (start <= now) return REASONS.PAST_START;
    if (!isInt(duration) || duration < 1 || duration > MAX_DURATION) return REASONS.INVALID_DURATION;
    if (start + duration > MINUTES_PER_DAY) return REASONS.ENDS_AFTER_MIDNIGHT;
    return null;
  }

  /* Touching endpoints do not overlap. Returns [start, end] or null. */
  function findConflict(start, end, existing) {
    for (var i = 0; i < existing.length; i++) {
      if (start < existing[i][1] && existing[i][0] < end) return [existing[i][0], existing[i][1]];
    }
    return null;
  }

  function buildMessage(reason, start, duration, now, conflict) {
    switch (reason) {
      case REASONS.OK:
        return "Available: " + toHHMM(start) + " to " + toHHMM(start + duration) + " is free.";
      case REASONS.OVERLAP:
        return "Unavailable: the request overlaps the existing booking " +
          toHHMM(conflict[0]) + " to " + toHHMM(conflict[1]) + ".";
      case REASONS.ROOM_BLOCKED:
        return "Unavailable: the room is blocked, so no time can be booked.";
      case REASONS.INVALID_START:
        return "Enter a valid start time (HH:MM).";
      case REASONS.PAST_START:
        return "Start time must be later than the current time (" + toHHMM(now) + ").";
      case REASONS.INVALID_DURATION:
        if (isInt(duration) && duration > MAX_DURATION) {
          var shown = duration <= MAX_ECHO ? duration + " minutes" : "more than 120 minutes";
          return "Duration is too long: " + shown + ". The maximum is " + MAX_DURATION +
            " minutes (" + (MAX_DURATION / 60) + " hours). Choose " + MAX_DURATION + " minutes or less.";
        }
        return "Duration must be a whole number from 1 to 120 minutes.";
      default:
        return "The booking must end by 24:00 (midnight).";
    }
  }

  /* existing: array of [start, end] pairs. It is read only, never modified. */
  function check(start, duration, now, blocked, existing) {
    var conflict = null;
    var reason = validate(start, duration, now);
    if (reason === null) {
      if (blocked) {
        reason = REASONS.ROOM_BLOCKED;
      } else {
        conflict = findConflict(start, start + duration, existing);
        reason = conflict ? REASONS.OVERLAP : REASONS.OK;
      }
    }
    return Object.freeze({
      available: reason === REASONS.OK,
      reason: reason,
      message: buildMessage(reason, start, duration, now, conflict)
    });
  }

  function resultLabel(result) {
    if (result.available) return "Available";
    if (VALIDATION_REASONS.indexOf(result.reason) !== -1) return "Validation error";
    return "Unavailable";
  }

  var api = Object.freeze({
    MINUTES_PER_DAY: MINUTES_PER_DAY,
    MAX_DURATION: MAX_DURATION,
    REASONS: REASONS,
    VALIDATION_REASONS: VALIDATION_REASONS,
    toHHMM: toHHMM,
    canBook: canBook,
    validate: validate,
    findConflict: findConflict,
    check: check,
    resultLabel: resultLabel
  });

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.BookingRules = api;
  }
})(this);
