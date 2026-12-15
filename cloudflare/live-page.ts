// The live preview page (one self-contained HTML string, served at /live/<token>). Phone first.
// Design: a calm slate workshop. The Activity tab is a real timeline (the events ARE a sequence); amber means running,
// teal means done, coral means failed. No other accent colour.
// String.raw keeps backslashes; the page script uses no template literals.
export const LIVE_PAGE = String.raw`<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<title>DocuVideo live</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{--ink:#16202C;--panel:#1F2C3B;--raise:#26364A;--line:#31445A;--text:#E7EDF4;--mute:#8FA3B8;--run:#F2B84B;--ok:#52C2A8;--err:#EC6A5E;color-scheme:dark}
*{box-sizing:border-box}
[hidden]{display:none!important}
html,body{height:100%;margin:0}
body{background:var(--ink);color:var(--text);font:15px/1.45 "Instrument Sans",system-ui,-apple-system,"Noto Sans Bengali",sans-serif;display:flex;flex-direction:column;-webkit-text-size-adjust:100%}
header{display:flex;align-items:center;gap:12px;padding:calc(10px + env(safe-area-inset-top)) 16px 10px;border-bottom:1px solid var(--line)}
header h1{font-size:16px;font-weight:700;margin:0}
.sp{flex:1}
.link{display:flex;align-items:center;gap:8px;color:var(--mute);font-size:13px}
.dot{width:9px;height:9px;border-radius:50%;background:var(--err)}
.link[data-on="1"] .dot{background:var(--ok)}
#sha{font:12px ui-monospace,SFMono-Regular,Menlo,monospace}
main{flex:1;min-height:0;position:relative}
section{position:absolute;inset:0;display:none;flex-direction:column;min-height:0}
section.on{display:flex}
nav{display:grid;grid-template-columns:repeat(3,1fr);background:var(--panel);border-top:1px solid var(--line);padding-bottom:env(safe-area-inset-bottom)}
nav button{background:none;border:0;border-top:3px solid transparent;color:var(--mute);padding:13px 0 14px;font:600 14px inherit;font-family:inherit;display:flex;justify-content:center;align-items:center;gap:8px;cursor:pointer}
nav button[aria-selected="true"]{color:var(--text);border-top-color:var(--text)}
:focus-visible{outline:2px solid var(--text);outline-offset:2px}
.badge{background:var(--run);color:#16202C;border-radius:9px;min-width:18px;padding:0 5px;font-size:12px;font-weight:700;line-height:18px;text-align:center}
.bar{display:flex;gap:8px;padding:10px 12px;border-bottom:1px solid var(--line)}
.bar input{flex:1;min-width:0;background:var(--panel);border:1px solid var(--line);color:var(--text);border-radius:8px;padding:10px 12px;font:13px ui-monospace,SFMono-Regular,Menlo,monospace}
.bar button,.pick{background:var(--raise);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:0 14px;font:600 14px inherit;font-family:inherit;cursor:pointer}
.pick{display:block;width:100%;text-align:left;padding:10px 12px;margin-top:8px;font:13px ui-monospace,SFMono-Regular,Menlo,monospace;overflow-wrap:anywhere}
iframe{flex:1;min-height:0;border:0;width:100%;background:#fff}
.note{padding:8px 14px;font-size:12px;color:var(--mute);border-top:1px solid var(--line)}
.empty{padding:24px 20px;color:var(--mute)}
#none{flex:1;overflow:auto}
.feed{list-style:none;margin:0;padding:8px 16px 28px 22px;overflow:auto;flex:1}
.ev{position:relative;display:grid;grid-template-columns:62px 1fr auto;gap:0 10px;padding:11px 0 11px 20px;border-left:2px solid var(--line)}
.ev::before{content:"";position:absolute;left:-7px;top:16px;width:12px;height:12px;border-radius:50%;background:var(--ink);border:2px solid var(--mute)}
.ev.ok::before{border-color:var(--ok);background:var(--ok)}
.ev.err::before{border-color:var(--err);background:var(--err)}
.ev.run::before{border-color:var(--run);background:var(--run);animation:pulse 1.3s ease-out infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(242,184,75,.55)}100%{box-shadow:0 0 0 10px rgba(242,184,75,0)}}
@media (prefers-reduced-motion:reduce){.ev.run::before{animation:none}}
.t,.ms{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--mute);padding-top:3px}
.nm{font-weight:700}
.sm{color:var(--mute);font-size:13px;overflow-wrap:anywhere}
.ev.run .ms{color:var(--run)}
.ev.err .ms{color:var(--err)}
.jobs{padding:12px 16px 28px;overflow:auto;flex:1;display:grid;gap:12px;align-content:start}
.run{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.run h3{font-size:14px;margin:0 0 4px;overflow-wrap:anywhere}
.meta{color:var(--mute);font-size:12px}
.prog{height:6px;background:var(--line);border-radius:3px;margin:10px 0 8px;overflow:hidden}
.prog i{display:block;height:100%;background:var(--run)}
.run.ok .prog i{background:var(--ok)}
.run.err .prog i{background:var(--err)}
.run a{color:var(--text);font-size:13px}
</style>
</head>
<body>
<header>
  <h1>DocuVideo live</h1><span class="sp"></span>
  <span class="link" id="link" data-on="0"><span class="dot"></span><span id="linktxt">Connecting</span><span id="sha"></span></span>
</header>
<main>
  <section id="preview" class="on">
    <div class="bar">
      <input id="path" list="files" placeholder="projects/hello/index.html" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" aria-label="File to preview">
      <button id="go">Load</button>
    </div>
    <datalist id="files"></datalist>
    <div id="none" class="empty">Pick a file to preview. It reloads by itself when Claude saves a change on dev.<div id="picks"></div></div>
    <iframe id="frame" title="Preview" sandbox="allow-scripts" hidden></iframe>
    <div class="note" id="stamp">No file loaded</div>
  </section>
  <section id="activity"><ul class="feed" id="feed"></ul></section>
  <section id="jobs"><div class="jobs" id="runs"></div></section>
</main>
<nav>
  <button data-tab="preview" aria-selected="true">Preview</button>
  <button data-tab="activity" aria-selected="false">Activity<span class="badge" id="b-activity" hidden></span></button>
  <button data-tab="jobs" aria-selected="false">Jobs<span class="badge" id="b-jobs" hidden></span></button>
</nav>
<script>
(function () {
  var T = "__TOKEN__", B = "/live/" + T;
  var $ = function (s) { return document.querySelector(s); };
  var events = [], sha = "", path = "", ws = null;
  var COMMIT = { repo_commit: 1, gh_commit: 1, ship: 1 };
  try { path = localStorage.getItem("lp") || ""; } catch (e) {}
  var qp = new URLSearchParams(location.search).get("p");
  if (qp) path = qp;

  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
  function clock(t) { return new Date(t).toLocaleTimeString([], { hour12: false }); }
  function dur(ms) { return ms == null ? "" : ms < 1000 ? ms + " ms" : (ms / 1000).toFixed(1) + " s"; }
  function badge(name, n) { var b = $("#b-" + name); b.hidden = !n; b.textContent = n; }

  var tabs = document.querySelectorAll("nav button");
  function show(name) {
    document.querySelectorAll("section").forEach(function (s) { s.classList.toggle("on", s.id === name); });
    tabs.forEach(function (b) { b.setAttribute("aria-selected", b.dataset.tab === name ? "true" : "false"); });
  }
  tabs.forEach(function (b) { b.addEventListener("click", function () { show(b.dataset.tab); }); });

  /* preview */
  function reload() {
    var f = $("#frame");
    if (!path) { f.hidden = true; $("#none").hidden = false; return; }
    $("#none").hidden = true; f.hidden = false;
    f.src = B + "/file/" + path.split("/").map(encodeURIComponent).join("/") + "?v=" + Date.now();
    $("#stamp").textContent = "Updated " + clock(Date.now());
  }
  function setPath(p) {
    p = p.trim();
    while (p.charAt(0) === "/") p = p.slice(1);
    path = p; $("#path").value = p;
    try { localStorage.setItem("lp", p); } catch (e) {}
    reload();
  }
  $("#go").addEventListener("click", function () { setPath($("#path").value); });
  $("#path").addEventListener("keydown", function (e) { if (e.key === "Enter") setPath($("#path").value); });

  function loadList() {
    fetch(B + "/list", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
      var dl = $("#files"), picks = $("#picks"); dl.textContent = ""; picks.textContent = "";
      (d.files || []).forEach(function (f, i) {
        var o = document.createElement("option"); o.value = f; dl.appendChild(o);
        if (i < 8) { var b = el("button", "pick", f); b.addEventListener("click", function () { setPath(f); }); picks.appendChild(b); }
      });
    }).catch(function () {});
  }

  function poll() {
    if (document.hidden) return;
    fetch(B + "/head", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
      if (d.sha && d.sha !== sha) { var first = !sha; sha = d.sha; $("#sha").textContent = sha.slice(0, 7); if (!first) reload(); }
    }).catch(function () {});
  }

  /* activity */
  function renderFeed() {
    var ul = $("#feed"); ul.textContent = "";
    var list = events.slice().sort(function (a, b) { return b.t - a.t; });
    if (!list.length) ul.appendChild(el("li", "empty", "No activity yet. Every tool call Claude makes in this server shows up here."));
    var running = 0;
    list.forEach(function (e) {
      var stale = e.status === "run" && Date.now() - e.t > 600000;
      if (e.status === "run" && !stale) running++;
      var li = el("li", "ev " + (stale ? "err" : e.status));
      li.appendChild(el("span", "t", clock(e.t)));
      var body = el("div", "body"); body.appendChild(el("div", "nm", e.name));
      if (e.summary) body.appendChild(el("div", "sm", e.summary));
      li.appendChild(body);
      li.appendChild(el("span", "ms", stale ? "no result" : e.status === "run" ? "running" : dur(e.ms)));
      ul.appendChild(li);
    });
    badge("activity", running);
  }
  function upsert(e) {
    var i = events.findIndex(function (x) { return x.id === e.id; });
    if (i < 0) events.push(e); else events[i] = e;
    if (events.length > 200) events = events.slice(-200);
  }
  function setLive(on) { $("#link").dataset.on = on ? "1" : "0"; $("#linktxt").textContent = on ? "Live" : "Reconnecting"; }
  function connect() {
    try { ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + B + "/ws"); }
    catch (e) { setTimeout(connect, 3000); return; }
    ws.onopen = function () { setLive(true); };
    ws.onmessage = function (m) {
      var d; try { d = JSON.parse(m.data); } catch (e) { return; }
      if (d.type === "hello") { events = d.events || []; renderFeed(); }
      else if (d.type === "event") {
        upsert(d.event); renderFeed();
        if (d.event.status === "ok" && COMMIT[d.event.name]) setTimeout(reload, 1200);
      }
    };
    ws.onclose = function () { setLive(false); setTimeout(connect, 2500); };
    ws.onerror = function () { try { ws.close(); } catch (e) {} };
  }
  setInterval(function () { try { if (ws && ws.readyState === 1) ws.send("ping"); } catch (e) {} }, 30000);

  /* jobs */
  function renderRuns(runs) {
    var box = $("#runs"); box.textContent = "";
    if (!runs.length) box.appendChild(el("div", "empty", "No recent runs."));
    var running = 0;
    runs.forEach(function (r) {
      var live = r.status !== "completed"; if (live) running++;
      var cls = live ? "run" : r.conclusion === "success" ? "ok" : "err";
      var card = el("div", "run " + cls);
      card.appendChild(el("h3", "", r.title));
      var pct = live ? (r.total ? Math.round(100 * r.done / r.total) : 0) : 100;
      var meta = live ? (r.status === "queued" ? "queued" : "running, " + r.done + " of " + r.total + " steps so far") : (r.conclusion || "done") + " in " + dur(Math.max(0, r.updated - r.started));
      var prog = el("div", "prog"); var bar = document.createElement("i"); bar.style.width = pct + "%"; prog.appendChild(bar);
      card.appendChild(prog);
      card.appendChild(el("div", "meta", (r.branch ? r.branch + " | " : "") + meta + " | started " + clock(r.started)));
      var a = el("a", "", "Open on GitHub"); a.href = r.url; a.target = "_blank"; a.rel = "noopener"; card.appendChild(a);
      box.appendChild(card);
    });
    badge("jobs", running);
  }
  function pollRuns() {
    if (document.hidden) return;
    fetch(B + "/runs", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) { renderRuns(d.runs || []); }).catch(function () {});
  }

  document.addEventListener("visibilitychange", function () { if (!document.hidden) { poll(); pollRuns(); } });
  $("#path").value = path;
  reload(); loadList(); connect(); poll(); pollRuns();
  setInterval(poll, 4000); setInterval(pollRuns, 6000);
})();
</script>
</body>
</html>`;
