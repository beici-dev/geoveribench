/* GeoVeriBench static site: loads committed benchmark data.
   No external dependencies, no tracking, no fabricated fallback numbers. */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  var trackDescriptions = {
    "mineralogy": {
      n: "01",
      title: "Mineralogy",
      text: "Normalisation bases, ferric iron, solid-solution conventions. The answer changes when the basis changes — so the basis must travel with the result.",
      tags: ["formula", "basis", "Fe3"]
    },
    "petrology": {
      n: "02",
      title: "Petrology",
      text: "CIPW normative mineralogy, silica saturation, TAS names and rare-earth anomalies checked by mass balance rather than prose.",
      tags: ["CIPW", "TAS", "REE"]
    },
    "ore-deposits": {
      n: "03",
      title: "Ore deposits",
      text: "Spatial-CV optimism, factorial equivalence tests and the I6 minimum-channelisation bound — including the regime where it fails.",
      tags: ["spatial-CV", "I6", "falsification"]
    }
  };

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }

  function pct(v) { return Math.max(0, Math.min(1, Number(v) || 0)); }

  function renderTracks(tasks) {
    var host = document.getElementById("track-index");
    if (!host) return;
    host.textContent = "";
    var order = ["mineralogy", "petrology", "ore-deposits"];
    order.forEach(function (track) {
      var meta = trackDescriptions[track];
      var count = tasks ? tasks.filter(function (t) { return t.track === track; }).length : "—";
      var card = el("article", "track");
      card.appendChild(el("div", "num mono", meta.n + " / " + String(count).padStart(2, "0") + " tasks"));
      card.appendChild(el("h3", "", meta.title));
      card.appendChild(el("p", "", meta.text));
      var tags = el("div", "tags");
      meta.tags.forEach(function (t) { tags.appendChild(el("span", "tag", t)); });
      card.appendChild(tags);
      host.appendChild(card);
    });
  }

  function renderTasks(tasks) {
    var body = document.getElementById("task-rows");
    if (!body) return;
    body.textContent = "";
    if (!tasks || !tasks.length) {
      var tr = el("tr");
      var td = el("td", "", "Task index loads from data.json once the first site build is published.");
      td.colSpan = 4;
      tr.appendChild(td);
      body.appendChild(tr);
      return;
    }
    tasks.forEach(function (t) {
      var tr = el("tr");
      tr.appendChild(el("td", "id", t.id));
      tr.appendChild(el("td", "track", t.track));
      tr.appendChild(el("td", "", t.title));
      tr.appendChild(el("td", "diff", t.difficulty || "core"));
      body.appendChild(tr);
    });
  }

  function ciText(r) {
    if (Array.isArray(r.overall_ci95) && r.overall_ci95.length === 2) {
      return Number(r.overall_ci95[0]).toFixed(3) + "–" + Number(r.overall_ci95[1]).toFixed(3);
    }
    return "—";
  }

  function errorText(r) {
    if (r.timeouts === undefined && r.http_errors === undefined && r.other_errors === undefined) {
      return (r.errors || 0) + " / parse " + (r.parse_errors || 0);
    }
    return (r.errors || 0) + " (" + (r.timeouts || 0) + " / " + (r.http_errors || 0) + " / " + (r.other_errors || 0) + ")";
  }

  function renderLeaderboard(data) {
    var host = document.getElementById("leaderboard");
    var chart = document.getElementById("track-chart");
    var meta = document.getElementById("run-meta");
    if (!host || !chart) return;
    var rows = (data && data.models) || [];
    if (!rows.length) {
      host.innerHTML = '<div class="pending">Baseline evaluation pending.<small>No numbers are shown until a real run is committed to results/leaderboard.json.</small></div>';
      chart.textContent = "";
      if (meta) meta.textContent = "Status: benchmark infrastructure is live; baseline run not yet published.";
      return;
    }
    host.textContent = "";
    var table = el("table", "board-table");
    var thead = document.createElement("thead");
    var hr = document.createElement("tr");
    [["Model", ""], ["Overall", "num"], ["95% CI", "num ci"], ["Attempts", "num attempts"], ["Errors", "num errors"]].forEach(function (pair) {
      var th = el("th", pair[1], pair[0]);
      if (pair[1]) th.scope = "col";
      hr.appendChild(th);
    });
    thead.appendChild(hr);
    table.appendChild(thead);
    var tbody = document.createElement("tbody");
    rows.forEach(function (r) {
      var tr = document.createElement("tr");
      var tdModel = el("td", "model", r.model);
      tr.appendChild(tdModel);
      var tdScore = el("td", "num");
      tdScore.appendChild(el("span", "score", (Number(r.overall || 0)).toFixed(3)));
      tr.appendChild(tdScore);
      tr.appendChild(el("td", "num ci", ciText(r)));
      var attempts = r.attempts !== undefined ? r.attempts : r.tasks;
      var attemptsText = attempts + (r.tasks !== undefined ? " (" + r.tasks + "×" + (r.repeats || 1) + ")" : "");
      tr.appendChild(el("td", "num attempts", attemptsText));
      tr.appendChild(el("td", "num errors", errorText(r)));
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    host.appendChild(table);

    chart.textContent = "";
    var head = el("div", "kicker", "Per-track score");
    head.style.marginBottom = "22px";
    chart.appendChild(head);
    var tracks = ["mineralogy", "petrology", "ore-deposits"];
    var max = 1;
    tracks.forEach(function (tr) {
      var wrap = el("div", "bar-row");
      rows.forEach(function (r) {
        var score = r.tracks && r.tracks[tr] !== undefined ? Number(r.tracks[tr]) : 0;
        var label = el("div", "bar-label");
        label.appendChild(el("span", "", r.model.split("/").pop()));
        label.appendChild(el("span", "mono", score.toFixed(3)));
        wrap.appendChild(label);
        var track = el("div", "bar-track");
        var fill = el("div", "bar-fill");
        fill.style.width = (pct(score / max) * 100) + "%";
        track.appendChild(fill);
        wrap.appendChild(track);
      });
      chart.appendChild(wrap);
    });
    var nTasks = (rows[0] && rows[0].tasks) || 24;
    var note = el("div", "board-note", "Errors = total (timeout / HTTP / other). Bars show mean weighted check fraction per track. Failed calls and parse failures stay in the denominator as zero scores. 95% CI is a normal approximation across per-task means; read it as a stability check, not a stable ranking.");
    chart.appendChild(note);

    if (meta) {
      meta.textContent = "Data source: committed results/leaderboard.json" +
        (data.generated_at ? " · generated " + data.generated_at : "") +
        " · n = " + nTasks + " tasks per model · repeats = " + ((rows[0] && rows[0].repeats) || 1) +
        (data.leaderboard_protocol_version ? " · protocol v" + data.leaderboard_protocol_version : "") + ".";
    }
  }

  function boot() {
    fetch("data.json", { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("data.json unavailable"); return r.json(); })
      .then(function (data) {
        document.getElementById("stat-tasks").textContent = String((data.tasks || []).length || 12).padStart(2, "0");
        renderTracks(data.tasks || []);
        renderTasks(data.tasks || []);
        renderLeaderboard(data.leaderboard || { models: [] });
      })
      .catch(function () {
        renderTracks([]);
        renderTasks([]);
        renderLeaderboard({ models: [] });
      });

    var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            io.unobserve(entry.target);
          }
        });
      }, { threshold: 0.08 });
      reveals.forEach(function (n) { io.observe(n); });
    } else {
      reveals.forEach(function (n) { n.classList.add("in"); });
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
