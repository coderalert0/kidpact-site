#!/usr/bin/env python3
"""Checks the built site: every page has a title and description, internal links and the terms/privacy/support links
resolve, the terms take in Apple's standard EULA, and the support address is on every page."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
bad = []
pages = sorted(ROOT.glob("*.html"))
for p in pages:
    t = p.read_text()
    if not re.search(r"<title>[^<]{5,}</title>", t):
        bad.append(f"{p.name}: no title")
    if 'name="description"' not in t:
        bad.append(f"{p.name}: no description")
    for href in re.findall(r'href="([^"#:]+\.html)"', t):
        if not (ROOT / href).exists():
            bad.append(f"{p.name}: broken link {href}")
    for need in ("privacy.html", "terms.html", "laddothis@gmail.com"):
        if need not in t:
            bad.append(f"{p.name}: missing {need}")
if "stdeula" not in (ROOT / "terms.html").read_text():
    bad.append("terms.html: Apple's standard EULA missing")
print("\n".join(bad) or f"ok: {len(pages)} pages")
sys.exit(1 if bad else 0)
