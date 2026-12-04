/* Runs the shared test cases in the browser and shows expected vs observed. */
(function () {
  "use strict";

  var rules = window.BookingRules;
  var rowsBody = document.getElementById("rows");

  function addRow(cells, passed) {
    var row = document.createElement("tr");
    cells.forEach(function (text) {
      var cell = document.createElement("td");
      cell.textContent = text;
      row.appendChild(cell);
    });
    var status = document.createElement("td");
    status.textContent = passed ? "PASS" : "FAIL";
    status.className = passed ? "pass" : "fail";
    row.appendChild(status);
    rowsBody.appendChild(row);
  }

  function run(contract) {
    var bookings = contract.bookings.map(function (b) { return [b.start, b.end]; });
    var before = JSON.stringify(bookings);
    var passed = 0;
    var cases = contract.test_cases;

    cases.slice(0, 7).forEach(function (c) {
      var r = rules.check(c.start, c.duration, contract.now, c.blocked, bookings);
      var label = rules.resultLabel(r);
      var ok = r.available === c.expected_available && r.reason === c.expected_reason &&
        label === c.expected_result;
      if (ok) passed++;
      addRow([
        c.id,
        c.description,
        "start " + c.start_hhmm + ", duration " + c.duration + ", blocked " + c.blocked,
        c.expected_result + " (" + c.expected_reason + ")",
        label + " (" + r.reason + "): " + r.message
      ], ok);
    });

    var after = JSON.stringify(bookings);
    var unchanged = before === after;
    if (unchanged) passed++;
    addRow([
      "T8", cases[7].description, "bookings after T1-T7",
      cases[7].expected_result,
      unchanged ? "Identical (" + bookings.length + " bookings)" : "Changed"
    ], unchanged);

    document.getElementById("summary").textContent = passed + " / 8 passed";

    var mismatches = 0;
    var total = 0;
    [0, contract.now, 1438].forEach(function (now) {
      [false, true].forEach(function (blocked) {
        for (var s = -5; s <= 1445; s++) {
          for (var d = -2; d <= 122; d++) {
            total++;
            if (rules.check(s, d, now, blocked, bookings).available !== rules.canBook(s, s + d, now, blocked, bookings)) {
              mismatches++;
            }
          }
        }
      });
    });
    document.getElementById("parity").textContent =
      "Parity with baseline rules (canBook port of booking.py): " + total.toLocaleString("en-US") +
      " combinations checked, " + mismatches + " mismatches.";
  }

  function loadContract() {
    var embedded = document.getElementById("contract-data");
    if (embedded) return Promise.resolve(JSON.parse(embedded.textContent));
    return fetch("../shared/contract.json").then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }

  loadContract()
    .then(run)
    .catch(function () {
      document.getElementById("summary").textContent =
        "Could not load shared/contract.json. Open through a web server or the live demo link.";
    });
})();
