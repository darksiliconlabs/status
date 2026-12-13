#!/usr/bin/env python3
import pathlib, re, sys
SNIP = (pathlib.Path(__file__).parent / "update_card_snippet.html").read_text(encoding="utf-8").strip()
p = pathlib.Path(sys.argv[1]); s = p.read_text(encoding="utf-8")
B = re.compile(r"<!-- update-card:start.*?<!-- update-card:end -->", re.S)
s = B.sub(lambda m: SNIP, s, count=1) if B.search(s) else s.replace("</body>", SNIP + "\n</body>", 1)
p.write_text(s, encoding="utf-8")
