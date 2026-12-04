/*
 * UI layer: reads form input, calls BookingRules.check, displays the result.
 * All dynamic text is written with textContent (no innerHTML) to avoid XSS.
 */
(function () {
  "use strict";

  var rules = window.BookingRules;
  var state = { now: null, bookings: [], snapshot: "" };

  var el = {
    form: document.getElementById("check-form"),
    start: document.getElementById("start"),
    duration: document.getElementById("duration"),
    blocked: document.getElementById("blocked"),
    startError: document.getElementById("start-error"),
    durationError: document.getElementById("duration-error"),
    result: document.getElementById("result"),
    resultLabel: document.getElementById("result-label"),
    resultMessage: document.getElementById("result-message"),
    resultReason: document.getElementById("result-reason"),
    dataCheck: document.getElementById("data-check"),
    now: document.getElementById("now"),
    room: document.getElementById("room"),
    bookingsBody: document.getElementById("bookings-body"),
    loadError: document.getElementById("load-error")
  };

  /* "HH:MM" -> minutes after midnight, or null when empty or malformed. */
  function parseTime(text) {
    var match = /^(\d{2}):(\d{2})$/.exec(text.trim());
    if (!match) return null;
    var h = Number(match[1]);
    var m = Number(match[2]);
    if (h > 23 || m > 59) return null;
    return h * 60 + m;
  }

  /* Duration text -> number, or null when empty or not numeric. */
  function parseDuration(text) {
    var t = text.trim();
    if (!/^-?\d+(\.\d+)?$/.test(t)) return null;
    return Number(t);
  }

  function bookingPairs() {
    return state.bookings.map(function (b) { return [b.start, b.end]; });
  }

  function setFieldError(input, box, message) {
    box.textContent = message || "";
    if (message) {
      input.setAttribute("aria-invalid", "true");
    } else {
      input.removeAttribute("aria-invalid");
    }
  }

  function renderBookings() {
    el.bookingsBody.textContent = "";
    state.bookings.forEach(function (b) {
      var row = document.createElement("tr");
      [b.id, rules.toHHMM(b.start) + " to " + rules.toHHMM(b.end), b.title].forEach(function (text) {
        var cell = document.createElement("td");
        cell.textContent = text;
        row.appendChild(cell);
      });
      el.bookingsBody.appendChild(row);
    });
  }

  function showResult(result) {
    var label = rules.resultLabel(result);
    var kind = result.available ? "ok" : (label === "Validation error" ? "invalid" : "busy");
    el.result.className = "result result--" + kind;
    el.result.hidden = false;
    el.resultLabel.textContent = label === "Validation error" ? "Invalid input" : label;
    el.resultMessage.textContent = result.message;
    el.resultReason.textContent = "Reason code: " + result.reason;

    var startReasons = [rules.REASONS.INVALID_START, rules.REASONS.PAST_START];
    var durationReasons = [rules.REASONS.INVALID_DURATION, rules.REASONS.ENDS_AFTER_MIDNIGHT];
    setFieldError(el.start, el.startError, startReasons.indexOf(result.reason) !== -1 ? result.message : "");
    setFieldError(el.duration, el.durationError, durationReasons.indexOf(result.reason) !== -1 ? result.message : "");

    var unchanged = JSON.stringify(state.bookings) === state.snapshot;
    el.dataCheck.textContent = "Existing bookings unchanged after check: " + (unchanged ? "yes" : "NO");
  }

  function onSubmit(event) {
    event.preventDefault();
    var result = rules.check(
      parseTime(el.start.value),
      parseDuration(el.duration.value),
      state.now,
      el.blocked.checked,
      bookingPairs()
    );
    showResult(result);
  }

  function init(contract) {
    state.now = contract.now;
    state.bookings = Object.freeze(contract.bookings.map(function (b) { return Object.freeze(b); }));
    state.snapshot = JSON.stringify(state.bookings);
    el.now.textContent = rules.toHHMM(state.now);
    el.room.textContent = contract.room;
    renderBookings();
    el.form.addEventListener("submit", onSubmit);
    el.form.querySelector("button").disabled = false;
  }

  /* Single-file build embeds the contract; the multi-file version fetches it. */
  function loadContract() {
    var embedded = document.getElementById("contract-data");
    if (embedded) return Promise.resolve(JSON.parse(embedded.textContent));
    return fetch("../shared/contract.json").then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    });
  }

  loadContract()
    .then(init)
    .catch(function () {
      el.loadError.hidden = false;
      el.loadError.textContent =
        "Fictional data could not be loaded. Open this page through a web server " +
        "(for example: python3 -m http.server, then /web/index.html) or the live demo link.";
    });
})();
