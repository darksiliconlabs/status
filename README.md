# Status page

Daily status of the studio's apps (builds, live sites, About popup and update card checks, Google Play tracks),
published at https://status.darksiliconlabs.com behind a password.

- `collect.py` gathers the data in GitHub Actions; `build.py` renders a phone-first page; StatiCrypt locks it.
- The app list, the page password and any tokens are Actions secrets; this public repo holds only code.
