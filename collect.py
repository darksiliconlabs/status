#!/usr/bin/env python3
"""Daily status collector for status.darksiliconlabs.com.

Reads the app list from the STATUS_APPS secret (one app per line: "owner/repo [android.package]"),
so no repo names live in this public repo. For each app it records:
  - the newest run of each GitHub Actions workflow on the default branch (pass / fail / running),
  - the newest commit (date + first line),
  - the live site (HTTP status, About popup present, in-app update card present),
  - Google Play track versions (if a package and GOOGLE_PLAY_SERVICE_ACCOUNT_JSON are given).
Writes status.json. Never fails the job because one app can't be read: that app shows the error."""
import json, os, re, sys, time, urllib.request, urllib.error, datetime, zoneinfo

GH = "https://api.github.com"
TOKEN = os.environ.get("STATUS_GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
ET = zoneinfo.ZoneInfo("America/New_York")

def http(url, headers=None, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "status-collector", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", url
    except Exception as e:
        return 0, str(e), url

def gh(path):
    st, body, _ = http(GH + path, {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"} if TOKEN else {"Accept": "application/vnd.github+json"})
    return st, (json.loads(body) if body.startswith(("{", "[")) else {})

def et(iso):
    if not iso: return ""
    return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(ET).strftime("%Y-%m-%d %H:%M")

def site_url(owner, repo):
    if repo.lower().endswith(".github.io"): return f"https://{repo.lower()}/"
    return f"https://{owner.lower()}.github.io/{repo}/"

def check_site(url):
    st, html, final = http(url)
    if st != 200: return {"url": final, "http": st, "ok": False}
    encrypted = "staticrypt" in html.lower()
    about = bool(re.search(r"about-popup:start|id=[\"']about|>\s*About\b|aria-label=[\"']About", html, re.I))
    card = "update-card:start" in html or "playUpdateCard" in html or "In-app update" in html
    ver = re.search(r'<meta\s+name=["\']app-version["\']\s+content=["\']([^"\']+)', html, re.I)
    return {"url": final, "http": st, "ok": True, "encrypted": encrypted,
            "about": None if encrypted else about, "update_card": None if encrypted else card,
            "version": ver.group(1) if ver else None}

def play_tracks(pkg, creds_json):
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
    except ImportError:
        return {"error": "google-auth not installed"}
    try:
        creds = service_account.Credentials.from_service_account_info(json.loads(creds_json), scopes=["https://www.googleapis.com/auth/androidpublisher"])
        s = AuthorizedSession(creds); base = f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{pkg}"
        e = s.post(base + "/edits", timeout=30)
        if e.status_code != 200: return {"error": f"Play HTTP {e.status_code}"}
        eid = e.json()["id"]
        t = s.get(f"{base}/edits/{eid}/tracks", timeout=30).json()
        s.delete(f"{base}/edits/{eid}", timeout=30)
        out = {}
        for tr in t.get("tracks", []):
            rel = [r for r in tr.get("releases", []) if r.get("status") in ("completed", "inProgress", "draft", "halted")]
            if rel:
                r = rel[0]; out[tr["track"]] = {"codes": r.get("versionCodes", []), "name": r.get("name", ""), "status": r.get("status")}
        return {"tracks": out}
    except Exception as ex:
        return {"error": type(ex).__name__}

def main():
    apps_txt = os.environ.get("STATUS_APPS", "").strip()
    if not apps_txt: sys.exit("STATUS_APPS secret is empty")
    play_creds = os.environ.get("GOOGLE_PLAY_SERVICE_ACCOUNT_JSON", "").strip()
    apps = []
    for line in apps_txt.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line: continue
        parts = line.split(); full = parts[0]; pkg = parts[1] if len(parts) > 1 else None
        owner, repo = full.split("/", 1)
        app = {"repo": full, "name": repo, "package": pkg}
        st, info = gh(f"/repos/{full}")
        if st != 200:
            app["error"] = f"GitHub HTTP {st} (private repo? add STATUS_GH_TOKEN)"; apps.append(app); continue
        branch = info.get("default_branch", "main"); app["private"] = info.get("private"); app["moved_to"] = info.get("full_name") if info.get("full_name", "").lower() != full.lower() else None
        st, runs = gh(f"/repos/{full}/actions/runs?branch={branch}&per_page=40")
        latest = {}
        for r in runs.get("workflow_runs", []):
            if r["name"] not in latest: latest[r["name"]] = r
        app["workflows"] = [{"name": n, "status": r["status"], "conclusion": r.get("conclusion"), "when": et(r.get("updated_at")), "url": r.get("html_url")} for n, r in sorted(latest.items())]
        st, commits = gh(f"/repos/{full}/commits?sha={branch}&per_page=1")
        if isinstance(commits, list) and commits:
            c = commits[0]; app["last_commit"] = {"when": et(c["commit"]["committer"]["date"]), "msg": c["commit"]["message"].split("\n", 1)[0][:110], "sha": c["sha"][:7]}
        if info.get("has_pages") or repo.lower().endswith(".github.io"):
            app["site"] = check_site(site_url(owner, repo))
        if pkg and play_creds:
            app["play"] = play_tracks(pkg, play_creds)
        apps.append(app); time.sleep(0.3)
    now = datetime.datetime.now(ET)
    json.dump({"generated": now.strftime("%Y-%m-%d %H:%M ET"), "apps": apps}, open("status.json", "w"), indent=1)
    bad = sum(1 for a in apps if a.get("error") or any(w["conclusion"] == "failure" for w in a.get("workflows", [])) or (a.get("site") and not a["site"]["ok"]))
    print(f"{len(apps)} apps, {bad} need attention")

if __name__ == "__main__":
    main()
