#!/usr/bin/env python3
"""Checks the built site: every page has a unique title and meta description, a canonical URL, Open Graph and Twitter
tags and JSON-LD that parses; internal links and anchors resolve; images have alt text; the sitemap lists every page
(404 excepted); robots.txt allows search and AI crawlers; llms.txt, llms-full.txt and the IndexNow key file exist;
Terms, Privacy and the support email are in every footer; the terms take in Apple's standard EULA; and no page says
"court-admissible"."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://coderalert0.github.io/kidpact-site/"
bad = []
pages = sorted(p for p in ROOT.glob("*.html") if not p.name.startswith("google"))
titles, descs = {}, {}
for p in pages:
    t = p.read_text()
    m = re.search(r"<title>([^<]{10,})</title>", t)
    d = re.search(r'<meta name="description" content="([^"]{50,})"', t)
    if not m: bad.append(f"{p.name}: title missing or short")
    else: titles.setdefault(m.group(1), []).append(p.name)
    if not d: bad.append(f"{p.name}: description missing or short")
    else: descs.setdefault(d.group(1), []).append(p.name)
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', t)
    want = BASE + ("" if p.name == "index.html" else p.name)
    if not canon or canon.group(1) != want: bad.append(f"{p.name}: canonical {canon and canon.group(1)} != {want}")
    for tag in ('property="og:title"', 'property="og:description"', 'property="og:image"', 'name="twitter:card"'):
        if tag not in t: bad.append(f"{p.name}: missing {tag}")
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
    if p.name != "404.html" and not blocks: bad.append(f"{p.name}: no JSON-LD")
    for b in blocks:
        try:
            json.loads(b)
        except ValueError as e:
            bad.append(f"{p.name}: JSON-LD doesn't parse ({e})")
    if "<script" in re.sub(r'<script type="application/ld\+json">.*?</script>', "", t, flags=re.S):
        bad.append(f"{p.name}: has a script (pages must read without JavaScript)")
    for href in re.findall(r'href="([^"#:?]+\.(?:html|md|txt|xml|css|png))(#[^"]*)?"', t):
        target = ROOT / href[0]
        if not target.exists(): bad.append(f"{p.name}: broken link {href[0]}")
        elif href[1] and target.suffix == ".html" and f'id="{href[1][1:]}"' not in target.read_text():
            bad.append(f"{p.name}: missing anchor {href[0]}{href[1]}")
    for img in re.findall(r"<img [^>]*>", t):
        if not re.search(r'alt="[^"]+"', img): bad.append(f"{p.name}: image without alt text")
    for need in ("privacy.html", "terms.html", "mailto:laddothis@gmail.com"):
        if need not in t: bad.append(f"{p.name}: footer missing {need}")
    if re.search(r"court[- ]admissib", t, re.I): bad.append(f"{p.name}: says court-admissible")
for k, v in titles.items():
    if len(v) > 1: bad.append(f"duplicate title {k!r}: {v}")
for k, v in descs.items():
    if len(v) > 1: bad.append(f"duplicate description: {v}")
sm = (ROOT / "sitemap.xml").read_text()
for p in pages:
    if p.name != "404.html" and (BASE + ("" if p.name == "index.html" else p.name)) + "<" not in sm:
        bad.append(f"sitemap.xml: missing {p.name}")
robots = (ROOT / "robots.txt").read_text()
for bot in ("Googlebot", "Bingbot", "GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended"):
    if f"User-agent: {bot}\nAllow: /" not in robots: bad.append(f"robots.txt: {bot} not allowed")
if "Sitemap: " + BASE + "sitemap.xml" not in robots: bad.append("robots.txt: no sitemap line")
for f in ("llms.txt", "llms-full.txt"):
    if not (ROOT / f).exists() or len((ROOT / f).read_text()) < 500: bad.append(f"{f} missing or short")
keys = [k for k in ROOT.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}\.txt", k.name)]
if not keys or keys[0].read_text().strip() != keys[0].stem: bad.append("IndexNow key file missing or wrong")
if "stdeula" not in (ROOT / "terms.html").read_text(): bad.append("terms.html: Apple's standard EULA missing")
print("\n".join(bad) or f"ok: {len(pages)} pages, sitemap, robots, llms.txt, IndexNow key")
sys.exit(1 if bad else 0)
