(function () {
  "use strict";
  var reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var csrf = ($("meta[name=csrf-token]") || {}).content || "";

  /* ---------- Theme ---------- */
  function toggleTheme() {
    var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("theme", next); } catch (e) {}
  }
  var themeBtn = $("#theme-toggle");
  if (themeBtn) themeBtn.addEventListener("click", toggleTheme);

  /* ---------- Modals & confirm ---------- */
  function openModal(el) {
    el.hidden = false;
    var field = $("input:not([type=hidden]):not([type=radio]), textarea", el);
    if (field) { field.focus(); if (field.select) field.select(); }
  }
  function closeModals() { $$(".modal:not([hidden])").forEach(function (m) { m.hidden = true; }); }
  document.addEventListener("click", function (e) {
    var open = e.target.closest("[data-open]");
    if (open) { openModal(document.getElementById(open.dataset.open)); return; }
    if (e.target.closest("[data-close]") || e.target.classList.contains("modal")) { closeModals(); return; }
    var edit = e.target.closest("[data-edit]");
    if (edit) {
      $("#edit-form").action = edit.dataset.url;
      $("#edit-text").value = edit.dataset.text;
      $("#edit-priority").value = edit.dataset.priority;
      $("#edit-due").value = edit.dataset.due || "";
      openModal($("#edit-modal"));
    }
  });

  var pendingForm = null;
  document.addEventListener("submit", function (e) {
    var form = e.target;
    if (form.dataset.confirm && !form.dataset.confirmed) {
      e.preventDefault();
      pendingForm = form;
      $("#confirm-text").textContent = form.dataset.confirm;
      openModal($("#confirm-modal"));
      $("#confirm-yes").focus();
      return;
    }
    if (form.dataset.ajax) { e.preventDefault(); ajaxAction(form); }
  });
  var yes = $("#confirm-yes");
  if (yes) yes.addEventListener("click", function () {
    var form = pendingForm; pendingForm = null; closeModals();
    if (!form) return;
    if (form.dataset.ajax) ajaxAction(form); else { form.dataset.confirmed = "1"; form.submit(); }
  });

  /* ---------- AJAX toggle / delete ---------- */
  function post(url, body, headers) {
    return fetch(url, { method: "POST", body: body, credentials: "same-origin",
      headers: Object.assign({ "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": csrf }, headers || {}) });
  }
  function ajaxAction(form) {
    var kind = form.dataset.ajax, row = form.closest(".task-row");
    post(form.action, new FormData(form)).then(function (r) {
      if (!r.ok) throw new Error("bad status");
      return r.json();
    }).then(function (data) {
      if (kind === "toggle") applyToggle(row, data); else applyDelete(row, data);
      updateStats(data.stats);
    }).catch(function () { form.dataset.ajax = ""; form.submit(); }); // graceful fallback to a normal page load
  }
  function visibleInFilter(isDone) {
    var f = new URLSearchParams(location.search).get("filter") || "all";
    return f === "all" || (f === "done") === isDone;
  }
  function applyToggle(row, data) {
    var list = $("#task-list"), btn = $(".check", row), done = data.is_done;
    row.classList.toggle("done", done);
    btn.classList.toggle("checked", done);
    btn.textContent = done ? "✓" : "";
    btn.setAttribute("aria-pressed", done ? "true" : "false");
    btn.classList.remove("pop"); void btn.offsetWidth; btn.classList.add("pop");
    var chip = $(".chip[data-date]", row);
    if (chip) {
      var late = data.overdue, today = data.due_today;
      chip.className = "chip " + (late ? "late" : today ? "today" : "soon");
      chip.textContent = (late ? "Overdue · " : today ? "Today · " : "") + chip.dataset.date;
    }
    row.classList.toggle("overdue", !!data.overdue);
    if (!visibleInFilter(done)) {
      row.classList.add("removing");
      setTimeout(function () { row.remove(); if (!$(".task-row", list)) location.reload(); }, 260);
      return;
    }
    // done tasks sink to the bottom; reopened ones return above the first done task
    if (done) list.appendChild(row);
    else { var firstDone = $(".task-row.done", list); list.insertBefore(row, firstDone); }
  }
  function applyDelete(row, data) {
    row.classList.add("removing");
    setTimeout(function () { var list = row.parentNode; row.remove(); if (!$(".task-row", list)) location.reload(); }, 260);
  }

  /* ---------- Progress ---------- */
  var lastPercent = $("#progress-card") ? Number($("#progress-card").dataset.percent) : 0;
  function animateNumber(el, from, to) {
    if (reduceMotion || from === to) { el.textContent = to; return; }
    var start = performance.now(), dur = 600;
    (function frame(now) {
      var t = Math.min(1, (now - start) / dur);
      el.textContent = Math.round(from + (to - from) * (1 - Math.pow(1 - t, 3)));
      if (t < 1) requestAnimationFrame(frame);
    })(start);
  }
  function updateStats(s) {
    if (!s || !$("#pc-fill")) return;
    $("#pc-fill").style.setProperty("--w", s.percent + "%");
    $("#pc-bar").setAttribute("aria-valuenow", s.percent);
    animateNumber($("#pc-percent"), Number($("#pc-percent").textContent) || 0, s.percent);
    $("#pc-message").textContent = s.message;
    $("#st-open").textContent = s.open;
    $("#st-done").textContent = s.done;
    $("#st-overdue").textContent = s.overdue;
    $("#st-overdue-wrap").hidden = !s.overdue;
    if (s.percent === 100 && s.total > 0 && lastPercent < 100) confetti();
    lastPercent = s.percent;
    // keep the "Clear completed" link in sync without reloading
    var clear = $(".clear-form"); if (clear) clear.hidden = !s.done;
  }

  /* ---------- Confetti ---------- */
  function confetti() {
    if (reduceMotion) return;
    var canvas = $("#confetti"), ctx = canvas.getContext("2d");
    canvas.width = innerWidth; canvas.height = innerHeight;
    var colors = ["#6558d3", "#a69ef0", "#299b79", "#f2b64a", "#ef6a78", "#5fdcb5"];
    var bits = Array.from({ length: 140 }, function () {
      return { x: innerWidth / 2 + (Math.random() - .5) * 200, y: innerHeight * .35,
        vx: (Math.random() - .5) * 14, vy: -Math.random() * 13 - 3, s: Math.random() * 7 + 4,
        r: Math.random() * 6, vr: (Math.random() - .5) * .4, c: colors[Math.floor(Math.random() * colors.length)] };
    });
    var t0 = performance.now();
    (function frame(now) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      bits.forEach(function (b) {
        b.vy += .35; b.x += b.vx; b.y += b.vy; b.r += b.vr; b.vx *= .99;
        ctx.save(); ctx.translate(b.x, b.y); ctx.rotate(b.r); ctx.fillStyle = b.c;
        ctx.fillRect(-b.s / 2, -b.s / 3, b.s, b.s * .6); ctx.restore();
      });
      if (now - t0 < 2800) requestAnimationFrame(frame); else ctx.clearRect(0, 0, canvas.width, canvas.height);
    })(t0);
  }
  window.taskflowConfetti = confetti;

  /* ---------- Drag & drop / keyboard reordering ---------- */
  var list = $("#task-list"), saveTimer = null;
  function saveOrder() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(function () {
      var ids = $$(".task-row", list).map(function (r) { return Number(r.dataset.id); });
      post(list.dataset.reorderUrl, JSON.stringify({ order: ids }), { "Content-Type": "application/json" });
    }, 250);
  }
  function sameGroup(a, b) { return a && b && a.classList.contains("done") === b.classList.contains("done"); }
  if (list && list.hasAttribute("data-sortable")) {
    list.addEventListener("pointerdown", function (e) {
      var handle = e.target.closest("[data-handle]");
      if (!handle) return;
      var row = handle.closest(".task-row");
      row.classList.add("dragging");
      handle.setPointerCapture(e.pointerId);
      function move(ev) {
        var prev = row.previousElementSibling, next = row.nextElementSibling;
        var pr = prev && prev.getBoundingClientRect(), nr = next && next.getBoundingClientRect();
        var moved = false;
        if (prev && sameGroup(row, prev) && ev.clientY < pr.top + pr.height / 2) { list.insertBefore(row, prev); moved = true; }
        else if (next && sameGroup(row, next) && ev.clientY > nr.top + nr.height / 2) { list.insertBefore(next, row); moved = true; }
        // re-parenting can release pointer capture, so grab it again
        if (moved) { try { handle.setPointerCapture(e.pointerId); } catch (err) {} }
      }
      function up() {
        row.classList.remove("dragging");
        handle.removeEventListener("pointermove", move);
        handle.removeEventListener("pointerup", up);
        handle.removeEventListener("pointercancel", up);
        saveOrder();
      }
      handle.addEventListener("pointermove", move);
      handle.addEventListener("pointerup", up);
      handle.addEventListener("pointercancel", up);
      e.preventDefault();
    });
    list.addEventListener("keydown", function (e) {
      var handle = e.target.closest("[data-handle]");
      if (!handle || (e.key !== "ArrowUp" && e.key !== "ArrowDown")) return;
      e.preventDefault();
      var row = handle.closest(".task-row");
      var other = e.key === "ArrowUp" ? row.previousElementSibling : row.nextElementSibling;
      if (!sameGroup(row, other)) return;
      if (e.key === "ArrowUp") list.insertBefore(row, other); else list.insertBefore(other, row);
      handle.focus();
      saveOrder();
    });
  }

  /* ---------- Misc ---------- */
  $$("[data-autosubmit]").forEach(function (el) { el.addEventListener("change", function () { el.form.submit(); }); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { closeModals(); pendingForm = null; return; }
    if (e.metaKey || e.ctrlKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) return;
    if ($(".modal:not([hidden])")) return;
    var k = e.key.toLowerCase();
    if (k === "d") toggleTheme();
    else if (k === "n" && $("#new-task")) { e.preventDefault(); $("#new-task").focus(); }
    else if (k === "/" && $("#search")) { e.preventDefault(); $("#search").focus(); }
  });
  $$(".message").forEach(function (m) {
    setTimeout(function () { m.classList.add("fade"); setTimeout(function () { m.remove(); }, 600); }, 4500);
  });
  $$("[data-count]").forEach(function (el) { animateNumber(el, 0, Number(el.dataset.count)); });
})();
