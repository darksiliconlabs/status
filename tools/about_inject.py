#!/usr/bin/env python3
"""Insert or refresh the standard About popup (hub rule 4) in a one-page web app.
Usage: about_inject.py FILE APP_NAME VERSION [TRIGGER_CSS_SELECTOR]
The trigger (top-left app icon) opens a popup with version, build date and build/deploy time (ET, set now).
The block sits between <!-- about-popup:start --> and <!-- about-popup:end --> before </body>; an existing block is replaced."""
import html, pathlib, re, sys, datetime, zoneinfo

f, name, version = sys.argv[1], sys.argv[2], sys.argv[3]
sel = sys.argv[4] if len(sys.argv) > 4 else ".brand-icon"
now = datetime.datetime.now(zoneinfo.ZoneInfo("America/New_York"))
e = html.escape
block = f"""<!-- about-popup:start (standard About popup, hub rule 4; keep this block, bump APP_VERSION on every release) -->
<div id="aboutDlg" role="dialog" aria-modal="true" aria-labelledby="aboutTitle" hidden
  style="position:fixed;inset:0;z-index:2147482000;background:rgba(2,6,23,.6);display:flex;align-items:center;justify-content:center;padding:16px">
  <div style="width:100%;max-width:340px;background:#0f1b2d;color:#e2e8f0;border:1px solid rgba(148,163,184,.35);border-radius:16px;padding:18px 18px 14px;font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:0 16px 40px rgba(0,0,0,.5)">
    <div id="aboutTitle" style="font-weight:700;font-size:16px;color:#fff;margin-bottom:10px">About {e(name)}</div>
    <div style="display:grid;grid-template-columns:auto 1fr;gap:4px 14px;font-size:13px">
      <span style="color:#94a3b8">Version</span><b id="aboutVer">{e(version)}</b>
      <span style="color:#94a3b8">Build date</span><b>{now:%Y-%m-%d}</b>
      <span style="color:#94a3b8">Build / deploy time</span><b>{now:%Y-%m-%d %H:%M} ET</b>
    </div>
    <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:14px">
      <button type="button" id="aboutCheck" style="background:none;border:0;color:#67e8f9;font:600 12.5px system-ui,sans-serif;padding:7px 8px;cursor:pointer">Check for updates</button>
      <button type="button" id="aboutClose" style="background:#334155;border:0;color:#fff;font:600 12.5px system-ui,sans-serif;padding:7px 16px;border-radius:10px;cursor:pointer">Close</button>
    </div>
  </div>
</div>
<script>
(function () {{
  var dlg = document.getElementById('aboutDlg'), trig = document.querySelector({sel!r});
  if (!dlg || !trig) return;
  function open() {{ dlg.hidden = false; dlg.style.display = 'flex'; document.getElementById('aboutClose').focus(); }}
  function close() {{ dlg.hidden = true; dlg.style.display = 'none'; }}
  dlg.style.display = 'none';
  trig.style.cursor = 'pointer'; trig.setAttribute('role', 'button'); trig.setAttribute('tabindex', '0');
  trig.setAttribute('aria-label', 'About this app'); trig.title = 'About';
  trig.addEventListener('click', open);
  trig.addEventListener('keydown', function (ev) {{ if (ev.key === 'Enter' || ev.key === ' ') {{ ev.preventDefault(); open(); }} }});
  document.getElementById('aboutClose').addEventListener('click', close);
  dlg.addEventListener('click', function (ev) {{ if (ev.target === dlg) close(); }});
  document.addEventListener('keydown', function (ev) {{ if (ev.key === 'Escape' && !dlg.hidden) close(); }});
  document.getElementById('aboutCheck').addEventListener('click', function () {{
    var b = this;
    if (!window.checkAppUpdateNow) {{ b.textContent = 'Up to date'; return; }}
    b.textContent = 'Checking\\u2026';
    window.checkAppUpdateNow(true).then(function (r) {{ b.textContent = r === 'available' ? 'Update available' : 'Up to date'; if (r === 'available') close(); }});
  }});
}})();
</script>
<!-- about-popup:end -->"""
p = pathlib.Path(f); s = p.read_text(encoding="utf-8")
B = re.compile(r"<!-- about-popup:start.*?<!-- about-popup:end -->", re.S)
if B.search(s):
    s = B.sub(lambda m: block, s, count=1)
else:
    i = s.find("<!-- update-card:start")
    if i < 0: i = s.lower().rfind("</body>")
    s = s[:i] + block + "\n" + s[i:]
p.write_text(s, encoding="utf-8")
print("about popup", version, now.strftime("%Y-%m-%d %H:%M"), "->", f)
