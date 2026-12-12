#!/usr/bin/env python3
"""Builds Kidpact's site from src/ into the repo root (GitHub Pages would serve main from the root at
https://coderalert0.github.io/kidpact-site/). Standard library only; the icon sizes come from `sips` (macOS).

    python3 src/build.py && python3 src/check.py

Pages: home (src/pages/home.html), support, privacy and terms (src/pages/*.body.html), and the guides
(src/pages/guides/*.md, a small Markdown subset: #/## headings, paragraphs, - lists, [links](url), **bold**).
Set APP_ID once the App Store record exists; until then pages say "Coming soon to the App Store".
"""
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "src" / "pages"
BASE = "https://coderalert0.github.io/kidpact-site/"
APP_ID = ""  # App Store Apple ID (digits), set by the owner after the record exists
APP = f"https://apps.apple.com/us/app/id{APP_ID}" if APP_ID else ""
NAME = "Kidpact"
APP_NAME = "Co-Parenting App: Kidpact"
EULA = "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/"
UPDATED = "2026-12-12"
STATUS = (f'<a class="button" href="{APP}">Download on the App Store</a>' if APP else
          '<p class="status">Coming soon to the App Store.</p>')
NAV = [("index.html", "Home"), ("guides.html", "Guides"), ("support.html", "Support"), ("privacy.html", "Privacy"),
       ("terms.html", "Terms")]


def md(text: str) -> str:
    out, para, items = [], [], []

    def inline(s):
        s = html.escape(s, quote=False)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>"); para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"); items.clear()
    for line in text.splitlines():
        if not line.strip():
            flush()
        elif line.startswith("## "):
            flush(); out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            flush(); out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        elif items and line.startswith("  "):
            items[-1] += " " + line.strip()
        else:
            para.append(line.strip())
    flush()
    return "\n".join(out)


def page(slug: str, title: str, description: str, body: str, schema: dict | None = None) -> None:
    cur = ' aria-current="page"'
    nav = " ".join(f'<a href="{h}"{cur if h == slug else ""}>{t}</a>' for h, t in NAV)
    ld = f'<script type="application/ld+json">{json.dumps(schema)}</script>' if schema else ""
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{BASE}{'' if slug == 'index.html' else slug}"><link rel="stylesheet" href="style.css">
<link rel="icon" href="favicon-32.png"><meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}"><meta property="og:image" content="{BASE}img/icon-512.png">{ld}
</head><body><header><a class="brand" href="index.html"><img src="icon.png" alt="" width="36" height="36"> {NAME}</a><nav>{nav}</nav></header>
<main>{body}</main>
<footer><p>{APP_NAME} · <a href="support.html">Support</a> · <a href="privacy.html">Privacy Policy</a> · <a href="terms.html">Terms of Service</a></p>
<p>Support: <a href="mailto:laddothis@gmail.com">laddothis@gmail.com</a>. Kidpact is a record-keeping and communication tool, not legal advice, and isn't affiliated with any court or with the apps named on this site.</p>
<p class="muted">Updated {UPDATED}.</p></footer></body></html>
"""
    (ROOT / slug).write_text(doc)


def build():
    guides = []
    for g in sorted((PAGES / "guides").glob("*.md")):
        text = g.read_text()
        title = re.search(r"^# (.+)$", text, re.M).group(1)
        desc = re.search(r"^description: (.+)$", text, re.M).group(1)
        body = md(re.sub(r"^description: .+\n", "", text, flags=re.M))
        slug = g.stem + ".html"
        page(slug, f"{title} | {NAME}", desc, f'<article class="guide">{body}</article>',
             {"@context": "https://schema.org", "@type": "Article", "headline": title, "dateModified": UPDATED,
              "author": {"@type": "Organization", "name": NAME}})
        (ROOT / (g.stem + ".md")).write_text(text)
        guides.append((slug, title, desc))
    home = (PAGES / "home.html").read_text().replace("{{STATUS}}", STATUS)
    page("index.html", f"{APP_NAME}: messages, custody calendar, expenses", "One plan covers both parents. Tamper-evident "
         "messages, the custody calendar with swap requests, expenses with receipts, and free PDF exports for your lawyer "
         "or mediator. The co-parent can use any browser.", home,
         {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": APP_NAME, "operatingSystem": "iOS, web",
          "applicationCategory": "LifestyleApplication",
          "offers": [{"@type": "Offer", "price": "11.99", "priceCurrency": "USD", "description": "Kidpact Family monthly"},
                     {"@type": "Offer", "price": "89.99", "priceCurrency": "USD", "description": "Kidpact Family yearly"}]})
    page("guides.html", f"Guides | {NAME}", "Guides for co-parents: choosing a co-parenting app, custody schedules and records.",
         "<h1>Guides</h1><ul>" + "".join(f'<li><a href="{s}">{html.escape(t)}</a><br><span class="muted">{html.escape(d)}</span></li>'
                                       for s, t, d in guides) + "</ul>")
    for slug, title, desc in (("support.html", "Support", "Get help with Kidpact: email support, common questions, safety."),
                              ("privacy.html", "Privacy Policy", "What Kidpact stores, where, who can see it, and how to delete it."),
                              ("terms.html", "Terms of Service", "Kidpact's terms, the Kidpact Family subscription, and Apple's standard EULA.")):
        page(slug, f"{title} | {NAME}", desc, (PAGES / slug.replace(".html", ".body.html")).read_text().replace("{{EULA}}", EULA))
    page("404.html", f"Not found | {NAME}", "Page not found.", '<h1>Not found</h1><p><a href="index.html">Kidpact home</a></p>')
    urls = ["index.html", "guides.html", "support.html", "privacy.html", "terms.html"] + [s for s, _, _ in guides]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{BASE}{'' if u == 'index.html' else u}</loc><lastmod>{UPDATED}</lastmod></url>\n" for u in urls)
                                      + "</urlset>\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
    icon = ROOT / "src" / "art" / "icon-1024.png"
    for size, out in ((512, "img/icon-512.png"), (72, "icon.png"), (32, "favicon-32.png")):
        subprocess.run(["sips", "-z", str(size), str(size), str(icon), "--out", str(ROOT / out)], capture_output=True, check=True)
    print("built", len(urls), "pages")


if __name__ == "__main__":
    build()
