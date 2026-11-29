(function () {
  var root = document.documentElement;
  var btn = document.querySelector("[data-theme-toggle]");

  function syncTheme() {
    if (!btn) return;
    var dark = root.getAttribute("data-theme") === "dark";
    btn.setAttribute("aria-pressed", dark ? "true" : "false");
    var label = dark ? btn.getAttribute("data-to-light") : btn.getAttribute("data-to-dark");
    if (label) btn.setAttribute("aria-label", label);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", dark ? "#080c10" : "#eef2ec");
  }

  if (btn) {
    btn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
      syncTheme();
    });
  }
  syncTheme();

  var moon = document.querySelector("[data-moon]");
  var data = document.getElementById("phase-events");
  if (moon && data) paintMoon(moon, JSON.parse(data.textContent));

  document.querySelectorAll("[data-this-month]").forEach(function (link) {
    var now = new Date();
    var y = now.getFullYear();
    var m = now.getMonth() + 1;
    if (y !== 2026 && y !== 2027) return;
    var href = link.getAttribute("href") || "";
    var base = href.replace(/\d{4}\/\d{2}\/$/, "");
    link.setAttribute("href", base + y + "/" + String(m).padStart(2, "0") + "/");
  });

  document.querySelectorAll(".cal[data-year]").forEach(function (grid) {
    var now = new Date();
    if (now.getFullYear() !== +grid.dataset.year || now.getMonth() + 1 !== +grid.dataset.month) return;
    var cell = grid.querySelector('.day[data-day="' + now.getDate() + '"]');
    if (!cell) return;
    cell.classList.add("is-today");
    cell.setAttribute("aria-current", "date");
    var today = grid.dataset.today || "";
    var label = cell.getAttribute("aria-label") || "";
    if (today && label.indexOf(today) === -1) cell.setAttribute("aria-label", label + " · " + today);
  });

  function paintMoon(node, events) {
    var now = Date.now();
    var angle = angleAt(events, now);
    var lit = (1 - Math.cos(angle * Math.PI / 180)) / 2;
    var names = (node.getAttribute("data-phases") || "").split("|");
    var name = names[phaseIndex(angle)] || "";
    var waxing = angle % 360 < 180;
    var cycle = waxing ? node.getAttribute("data-wax") : node.getAttribute("data-wane");
    var stage = node.querySelector("[data-moon-stage]");
    if (stage) {
      stage.innerHTML = moonSvg(angle);
      var svg = stage.querySelector("svg");
      if (svg) {
        svg.setAttribute("role", "img");
        svg.setAttribute("aria-label", name);
      }
    }
    setText(node, "[data-moon-phase]", name);
    setText(node, "[data-moon-illum]", Math.round(lit * 100) + "%");
    setText(node, "[data-moon-cycle]", cycle || "");
    var pill = node.querySelector("[data-moon-pill]");
    if (pill) {
      pill.classList.toggle("is-wax", waxing);
      pill.classList.toggle("is-wane", !waxing);
    }
    var next = nextEvent(events, now);
    var slot = node.querySelector("[data-moon-next]");
    if (next && slot) {
      var when = new Date(next[0]);
      var formatted = new Intl.DateTimeFormat(root.lang || undefined, {
        dateStyle: "medium",
        timeStyle: "short"
      }).format(when);
      var qName = names[next[1] * 2] || "";
      var local = node.getAttribute("data-local") || "";
      slot.textContent = (node.getAttribute("data-next") || "") + " · " + qName + " · " + formatted + (local ? " (" + local + ")" : "");
    }
  }

  function setText(rootNode, sel, text) {
    var el = rootNode.querySelector(sel);
    if (el) el.textContent = text;
  }

  function angleAt(events, ms) {
    if (!events.length) return 0;
    var i = 0;
    while (i < events.length - 1 && events[i + 1][0] <= ms) i++;
    if (i >= events.length - 1) i = events.length - 2;
    if (i < 0) i = 0;
    var t0 = events[i][0], q0 = events[i][1], t1 = events[i + 1][0];
    var f = t1 === t0 ? 0 : (ms - t0) / (t1 - t0);
    return (q0 * 90 + f * 90) % 360;
  }

  function nextEvent(events, ms) {
    for (var i = 0; i < events.length; i++) if (events[i][0] > ms) return events[i];
    return null;
  }

  function phaseIndex(angle) {
    var a = angle % 360;
    if (a < 22.5 || a >= 337.5) return 0;
    if (a < 67.5) return 1;
    if (a < 112.5) return 2;
    if (a < 157.5) return 3;
    if (a < 202.5) return 4;
    if (a < 247.5) return 5;
    if (a < 292.5) return 6;
    return 7;
  }

  function moonSvg(angle) {
    angle = ((angle % 360) + 360) % 360;
    var mirror = angle > 180;
    var phi = (mirror ? 360 - angle : angle) * Math.PI / 180;
    var R = 46, cx = 50, cy = 50, steps = 48;
    var right = [], term = [], i, y, h, x1, x2;
    for (i = 0; i <= steps; i++) {
      y = -R + (2 * R * i) / steps;
      h = Math.sqrt(Math.max(0, R * R - y * y));
      x1 = cx + h;
      x2 = cx + Math.cos(phi) * h;
      if (mirror) { x1 = 2 * cx - x1; x2 = 2 * cx - x2; }
      right.push(x1.toFixed(2) + " " + (cy + y).toFixed(2));
      term.push(x2.toFixed(2) + " " + (cy + y).toFixed(2));
    }
    term.reverse();
    var d = "M " + right.concat(term).join(" L ") + " Z";
    return '<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="48" fill="#1c2633" stroke="#d5deea" stroke-width="1.25"/><path fill="#f4f0e4" d="' + d + '"/></svg>';
  }
})();
