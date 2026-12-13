#!/usr/bin/env python3
"""Render status.json into dist/index.html (phone-first). Escapes every value from the data."""
import html, json, pathlib, sys
VERSION = "1.0.0"
data = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "status.json"))
out = pathlib.Path("dist"); out.mkdir(exist_ok=True)
e = lambda x: html.escape(str(x if x is not None else ""))

def badge(ok, text, title=""):
    cls = {True: "ok", False: "bad", None: "na"}[ok]
    return f'<span class="b {cls}" title="{e(title)}">{e(text)}</span>'

cards, n_bad = [], 0
for a in data["apps"]:
    probs = []
    rows = []
    if a.get("error"):
        probs.append(a["error"])
    for w in a.get("workflows", []):
        ok = None if w["status"] != "completed" else (w["conclusion"] == "success" if w["conclusion"] in ("success", "failure") else None)
        if ok is False: probs.append(f"{w['name']} failed")
        label = "running" if w["status"] != "completed" else (w["conclusion"] or "?")
        rows.append(f'<li>{badge(ok, label)} <a href="{e(w["url"])}">{e(w["name"])}</a> <small>{e(w["when"])}</small></li>')
    s = a.get("site")
    site_html = ""
    if s:
        if not s["ok"]: probs.append(f"site HTTP {s['http']}")
        parts = [badge(s["ok"], "site up" if s["ok"] else f"site {s['http']}")]
        if s.get("encrypted"): parts.append(badge(None, "password page"))
        else:
            parts.append(badge(s.get("about"), "About")); parts.append(badge(s.get("update_card"), "update card"))
            if s.get("about") is False: probs.append("no About popup")
            if s.get("update_card") is False: probs.append("no update card")
        if s.get("version"): parts.append(f'<span class="b na">v{e(s["version"])}</span>')
        site_html = f'<div class="row">{" ".join(parts)} <a class="lnk" href="{e(s["url"])}">open</a></div>'
    play_html = ""
    p = a.get("play")
    if p:
        if p.get("error"): play_html = f'<div class="row">{badge(None, "Play: " + p["error"])}</div>'
        else:
            tr = " ".join(f'<span class="b na">{e(k)} {e(",".join(map(str, v["codes"])))}{" " + e(v["name"]) if v.get("name") else ""}</span>' for k, v in sorted(p["tracks"].items()))
            play_html = f'<div class="row"><small>Play</small> {tr or badge(None, "no releases")}</div>'
    lc = a.get("last_commit")
    commit = f'<div class="cm"><small>{e(lc["when"])} · {e(lc["sha"])}</small> {e(lc["msg"])}</div>' if lc else ""
    if a.get("moved_to"): probs.append(f"repo moved to {a['moved_to']}")
    n_bad += bool(probs)
    head = badge(not probs, "OK" if not probs else "check")
    prob = f'<div class="pr">{"; ".join(e(x) for x in probs)}</div>' if probs else ""
    cards.append(f'<section class="card{" warn" if probs else ""}"><h2>{head} {e(a["name"])}</h2>{prob}{site_html}{play_html}<ul>{"".join(rows) or "<li><small>no workflow runs</small></li>"}</ul>{commit}</section>')

cards.sort(key=lambda c: 0 if ' warn"' in c else 1)
total = len(data["apps"])
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<meta name="app-version" content="{VERSION}+{e(data['generated'])}">
<title>Status · {n_bad} to check</title><link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon.svg">
<meta name="theme-color" content="#0b1220">
<style>
body{{margin:0;background:#0b1220;color:#e2e8f0;font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
header{{display:flex;align-items:center;gap:10px;padding:14px 14px 6px}} header img{{width:34px;height:34px;border-radius:9px;cursor:pointer}}
h1{{font-size:17px;margin:0}} .sub{{color:#94a3b8;font-size:12px}}
.sum{{margin:6px 14px 10px;padding:10px 12px;border-radius:12px;background:{'#3b1d24' if n_bad else '#0f2a1f'};font-weight:600}}
main{{padding:0 10px 30px;display:grid;gap:10px;max-width:760px;margin:auto}}
.card{{background:#111a2b;border:1px solid #1e293b;border-radius:14px;padding:10px 12px}} .card.warn{{border-color:#9f1239}}
h2{{font-size:15px;margin:0 0 6px}} ul{{list-style:none;margin:6px 0 0;padding:0}} li{{margin:3px 0}}
a{{color:#7dd3fc;text-decoration:none}} small{{color:#94a3b8}} .row{{margin:4px 0}} .lnk{{font-size:12px;margin-left:4px}}
.b{{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;margin-right:2px}}
.ok{{background:#064e3b;color:#6ee7b7}} .bad{{background:#4c0519;color:#fda4af}} .na{{background:#1e293b;color:#cbd5e1}}
.pr{{color:#fda4af;font-size:12.5px;margin-bottom:4px}} .cm{{font-size:12px;color:#cbd5e1;margin-top:6px;border-top:1px solid #1e293b;padding-top:5px}}
</style></head><body>
<header><img class="brand-icon" src="icon.svg" alt="Status"><div><h1>App status</h1><div class="sub">Updated {e(data['generated'])} · daily at about 6:47 AM ET</div></div></header>
<div class="sum">{'All ' + str(total) + ' apps OK' if not n_bad else f'{n_bad} of {total} apps need a look'}</div>
<main>{''.join(cards)}</main>
</body></html>"""
(out / "index.html").write_text(page, encoding="utf-8")
(out / "icon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0e7490"/><path d="M10 36h10l6-14 8 24 6-14h14" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>', encoding="utf-8")
(out / "manifest.webmanifest").write_text(json.dumps({"name": "App status", "short_name": "Status", "start_url": "./", "display": "standalone", "background_color": "#0b1220", "theme_color": "#0b1220", "icons": [{"src": "icon.svg", "sizes": "any", "type": "image/svg+xml"}]}), encoding="utf-8")
(out / "CNAME").write_text("status.darksiliconlabs.com\n")
(out / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
print("built", total, "apps,", n_bad, "to check; version", VERSION)
