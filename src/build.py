#!/usr/bin/env python3
"""Builds Kidpact's site from src/ into the repo root (GitHub Pages would serve main from the root at
https://coderalert0.github.io/kidpact-site/). Standard library only; icon sizes come from `sips` (macOS).

    python3 src/build.py && python3 src/check.py

Static pages that read fine without JavaScript. Each page gets a unique title, meta description, canonical URL,
Open Graph and Twitter tags and JSON-LD (SoftwareApplication with offers + Organization on the home page, FAQPage
where a page has questions, BreadcrumbList everywhere but home, Article or HowTo on guides). Also written:
sitemap.xml, robots.txt (search and AI crawlers allowed), llms.txt and llms-full.txt, the IndexNow key file, 404.html.

Sources: src/pages/home.html, pricing.html and the *.body.html legal/support pages; guides are src/pages/guides/*.md
with a small front matter (title, description, type: Article|HowTo, crumb) and a Markdown subset: #/##/### headings,
paragraphs, "- " and "1. " lists, | tables |, **bold**, [links](url) and {{schedule:<template>}} diagrams. A "## Questions"
section with "### question" + answer paragraphs becomes FAQPage data. Set APP_ID once the App Store record exists.
"""
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
PAGES = SRC / "pages"
BASE = "https://coderalert0.github.io/kidpact-site/"
APP_ID = ""  # App Store Apple ID (digits), set by the owner after the record exists
APP = f"https://apps.apple.com/us/app/id{APP_ID}" if APP_ID else ""
NAME = "Kidpact"
APP_NAME = "Co-Parenting App: Kidpact"
EMAIL = "laddothis@gmail.com"
UPDATED = "2026-12-12"
INDEXNOW_KEY = "7c1d4f0b9a2e48d6b35e0f6a8c9d2e71"
STORE = (f'<p><a class="button" href="{APP}">Download on the App Store</a></p>' if APP else
         '<p class="status"><b>Coming soon to the App Store.</b> Kidpact is in development; prices below are the planned US prices.</p>')
NAV = [("index.html", "Home"), ("pricing.html", "Pricing"), ("guides.html", "Guides"), ("support.html", "Support")]
SCHEDULES = {"alternating-weeks": ("Alternating weeks", "AAAAAAABBBBBBB"), "2-2-3": ("2-2-3", "AABBAAABBAABBB"),
             "2-2-5-5": ("2-2-5-5", "AABBAAAAABBBBB"), "3-4-4-3": ("3-4-4-3", "AAABBBBAAAABBB"),
             "every-other-weekend": ("Every other weekend", "AAAABBBAAAAAAA")}
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
ORG = {"@type": "Organization", "name": NAME, "url": BASE, "logo": BASE + "img/icon-512.png",
       "email": EMAIL, "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": EMAIL}}
LLMS_PAGES: list[tuple[str, str, str, str]] = []   # (url, title, description, plain text)


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def schedule_svg(key: str) -> str:
    """Two weeks of a custody pattern as an accessible SVG (Parent A dark, Parent B light), plus a text row."""
    label, pattern = SCHEDULES[key]
    cell, gap = 40, 4
    w = 7 * (cell + gap) + 70
    rects = []
    for i, p in enumerate(pattern):
        wk, d = divmod(i, 7)
        x, y = 70 + d * (cell + gap), 22 + wk * (cell + gap)
        fill = "#2F6F5E" if p == "A" else "#F2C98A"
        ink = "#FFFFFF" if p == "A" else "#1D2421"
        rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="6" fill="{fill}"/>'
                     f'<text x="{x + cell / 2}" y="{y + cell / 2 + 5}" text-anchor="middle" font-size="15" fill="{ink}">{p}</text>')
    heads = "".join(f'<text x="{70 + d * (cell + gap) + cell / 2}" y="15" text-anchor="middle" font-size="12" fill="currentColor">{n}</text>'
                    for d, n in enumerate(DAYS))
    weeks = "".join(f'<text x="0" y="{22 + k * (cell + gap) + cell / 2 + 5}" font-size="12" fill="currentColor">Week {k + 1}</text>' for k in range(2))
    desc = "; ".join(f"week {k + 1}: " + ", ".join(f"{DAYS[d]} {pattern[k * 7 + d]}" for d in range(7)) for k in range(2))
    a_days = pattern.count("A")
    svg = (f'<svg role="img" aria-labelledby="t-{key} d-{key}" viewBox="0 0 {w} {22 + 2 * (cell + gap)}" width="{w}" '
           f'class="sched"><title id="t-{key}">{esc(label)} custody schedule, two weeks</title><desc id="d-{key}">{esc(desc)}</desc>'
           f'{heads}{weeks}{"".join(rects)}</svg>')
    table = ("<table class=\"sched-table\"><caption>" + esc(label) + f": A = Parent A ({a_days} of 14 nights), B = Parent B "
             f"({14 - a_days} of 14 nights)</caption><tr><th scope=\"col\">Week</th>" + "".join(f"<th scope=\"col\">{d}</th>" for d in DAYS)
             + "</tr>" + "".join("<tr><th scope=\"row\">" + str(k + 1) + "</th>" + "".join(f"<td>{pattern[k * 7 + d]}</td>" for d in range(7))
                                 + "</tr>" for k in range(2)) + "</table>")
    return f'<figure class="schedule">{svg}{table}</figure>'


def inline(s: str) -> str:
    s = esc(s).replace("&#x27;", "'")
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)


def md(text: str) -> tuple[str, list[tuple[str, str]], list[tuple[str, str]]]:
    """(html, faq pairs, h2 sections as (heading, first paragraph) for HowTo steps)."""
    out, para, items, ordered, table = [], [], [], [], []
    faq, sections = [], []
    in_q, cur_q, cur_h2 = False, None, None

    def flush():
        nonlocal cur_q, cur_h2
        if para:
            text_ = " ".join(para)
            out.append(f"<p>{inline(text_)}</p>")
            if cur_q:
                faq.append((cur_q, text_)); cur_q = None
            if cur_h2 is not None and cur_h2[1] == "":
                cur_h2[1] = text_
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"); items.clear()
        if ordered:
            out.append("<ol>" + "".join(f"<li>{inline(i)}</li>" for i in ordered) + "</ol>"); ordered.clear()
        if table:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table if not re.match(r"^\|[\s|:-]+\|$", r.strip())]
            out.append("<table><tr>" + "".join(f'<th scope="col">{inline(c)}</th>' for c in rows[0]) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</table>")
            table.clear()

    for line in text.splitlines():
        m = re.match(r"^\{\{schedule:([\w-]+)\}\}$", line.strip())
        if m:
            flush(); out.append(schedule_svg(m.group(1))); continue
        if not line.strip():
            flush(); continue
        if line.startswith("### "):
            flush()
            out.append(f"<h3>{inline(line[4:])}</h3>")
            if in_q:
                cur_q = line[4:]
        elif line.startswith("## "):
            flush()
            h = line[3:]
            sid = re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")
            out.append(f'<h2 id="{sid}">{inline(h)}</h2>')
            in_q = h.lower() == "questions"
            cur_h2 = [h, ""]
            sections.append(cur_h2)
        elif line.startswith("# "):
            flush(); out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("|"):
            if para: flush()
            table.append(line)
        elif line.startswith("- "):
            if para: flush()
            items.append(line[2:])
        elif re.match(r"^\d+\. ", line):
            if para: flush()
            ordered.append(re.sub(r"^\d+\. ", "", line))
        elif (items or ordered) and line.startswith("  "):
            (items or ordered)[-1] += " " + line.strip()
        else:
            para.append(line.strip())
    flush()
    return "\n".join(out), faq, [(h, p) for h, p in sections if h.lower() != "questions"]


def plain(htm: str) -> str:
    t = re.sub(r"<(svg|figure)[\s\S]*?</\1>", " ", htm)
    t = re.sub(r"<li>", "\n- ", t)
    t = re.sub(r"<h[1-3][^>]*>", "\n\n## ", t)
    t = re.sub(r"<(p|tr|table)[^>]*>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", t)).strip()


def crumbs(slug: str, title: str, parent: tuple[str, str] | None = None) -> dict:
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE}]
    if parent:
        items.append({"@type": "ListItem", "position": 2, "name": parent[1], "item": BASE + parent[0]})
    items.append({"@type": "ListItem", "position": len(items) + 1, "name": title, "item": BASE + slug})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def faq_ld(pairs: list[tuple[str, str]]) -> dict:
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", a)}}
        for q, a in pairs]}


def page(slug: str, title: str, description: str, body: str, schema: list[dict], *, og_type="website", llms=True):
    cur = ' aria-current="page"'
    nav = " ".join(f'<a href="{h}"{cur if h == slug else ""}>{t}</a>' for h, t in NAV)
    canonical = BASE + ("" if slug == "index.html" else slug)
    ld = "".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schema)
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{NAME}"><meta property="og:url" content="{canonical}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}">
<meta property="og:image" content="{BASE}img/icon-512.png"><meta property="og:image:alt" content="Kidpact app icon: two houses and a heart">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{BASE}img/icon-512.png">
<link rel="stylesheet" href="style.css"><link rel="icon" href="favicon-32.png" sizes="32x32"><link rel="apple-touch-icon" href="icon.png">
{ld}
</head><body>
<header><a class="brand" href="index.html"><img src="icon.png" alt="Kidpact icon" width="36" height="36"> {NAME}</a><nav aria-label="Main">{nav}</nav></header>
<main>{body}</main>
<footer><p><a href="support.html">Support</a> · <a href="privacy.html">Privacy Policy</a> · <a href="terms.html">Terms of Service</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p>{APP_NAME}. Kidpact is a communication and record-keeping tool, not legal advice. It isn't affiliated with any court or with the other apps named on this site.</p>
<p class="muted">Facts on this page were checked on {UPDATED}.</p></footer>
</body></html>
"""
    (ROOT / slug).write_text(doc)
    if llms:
        LLMS_PAGES.append((canonical, title, description, plain(body)))


def build():
    LLMS_PAGES.clear()
    guides = []
    for g in sorted((PAGES / "guides").glob("*.md")):
        raw = g.read_text()
        fm, text = raw.split("\n---\n", 1)
        meta = dict(re.findall(r"^(\w+): (.+)$", fm, re.M))
        body, faq, sections = md(text)
        slug = g.stem + ".html"
        crumb = ("compare.html", "Comparisons") if meta.get("crumb") == "compare" else ("guides.html", "Guides")
        art = {"@context": "https://schema.org", "@type": "Article", "headline": meta["title"], "description": meta["description"],
               "dateModified": UPDATED, "datePublished": UPDATED, "author": ORG, "publisher": ORG,
               "mainEntityOfPage": BASE + slug, "image": BASE + "img/icon-512.png"}
        schema = [art, crumbs(slug, meta["title"], crumb)]
        numbered = [(h, p) for h, p in sections if re.match(r"^\d+\.", h)]
        sections = numbered or sections
        if meta.get("type") == "HowTo":
            schema.append({"@context": "https://schema.org", "@type": "HowTo", "name": meta["title"], "description": meta["description"],
                           "step": [{"@type": "HowToStep", "position": i + 1, "name": re.sub(r"^\d+\.\s*", "", h),
                                     "text": re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", p) or h} for i, (h, p) in enumerate(sections)]})
        if faq:
            schema.append(faq_ld(faq))
        crumb_html = f'<p class="crumbs"><a href="index.html">Home</a> › <a href="{crumb[0]}">{crumb[1]}</a></p>'
        page(slug, f"{meta['title']} | {NAME}", meta["description"], f'{crumb_html}<article class="guide">{body}</article>', schema,
             og_type="article")
        (ROOT / (g.stem + ".md")).write_text(f"# {meta['title']}\n\n{meta['description']}\n\n" + re.sub(r"^# .+\n", "", text.strip()) + "\n")
        guides.append((slug, meta["title"], meta["description"], meta.get("crumb", "guide")))

    home_src = (PAGES / "home.html").read_text().replace("{{STORE}}", STORE)
    home_body, home_faq, _ = md_home(home_src)
    app_ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": APP_NAME, "alternateName": NAME,
              "operatingSystem": "iOS 17 or later; web browser for the co-parent", "applicationCategory": "LifestyleApplication",
              "description": "Co-parenting app: messages that can't be edited, custody calendar with swap requests, shared expenses, "
                             "children's info, and free PDF records. One subscription covers both parents.",
              "offers": [{"@type": "Offer", "name": "Kidpact Family (monthly)", "price": "11.99", "priceCurrency": "USD",
                          "description": "Covers both parents; 14-day free trial for new subscribers"},
                         {"@type": "Offer", "name": "Kidpact Family (yearly)", "price": "89.99", "priceCurrency": "USD",
                          "description": "Covers both parents; 14-day free trial for new subscribers"},
                         {"@type": "Offer", "name": "Free", "price": "0", "priceCurrency": "USD",
                          "description": "Messages, the custody schedule, notifications and every PDF export, for both parents"}],
              "publisher": ORG}
    if APP:
        app_ld["downloadUrl"] = APP
    page("index.html", "Co-Parenting App: Kidpact | One plan covers both parents",
         "Co-parenting app with messages that can't be edited, a custody calendar with swap requests, shared expenses and free PDF "
         "records. One subscription covers both parents; the co-parent joins from any browser.",
         home_body, [app_ld, {"@context": "https://schema.org", **ORG}, faq_ld(home_faq)])

    pricing_body, pricing_faq, _ = md_home((PAGES / "pricing.html").read_text().replace("{{STORE}}", STORE))
    page("pricing.html", "Kidpact pricing: one co-parenting plan for both parents",
         "Kidpact Family is $11.99 a month or $89.99 a year in the US and covers both parents. Messages, the schedule and PDF exports "
         "are free. Compared with per-parent prices of other co-parenting apps.",
         pricing_body, [crumbs("pricing.html", "Pricing"), faq_ld(pricing_faq)])

    def listing(kind):
        return "<ul class=\"cards\">" + "".join(f'<li><a href="{s}">{esc(t)}</a><br><span class="muted">{esc(d)}</span></li>'
                                              for s, t, d, k in guides if (k == "compare") == (kind == "compare")) + "</ul>"
    page("guides.html", "Co-parenting guides: schedules, records, expenses | Kidpact",
         "Guides for separated parents: custody schedule templates with diagrams, keeping records a lawyer can use, splitting child "
         "expenses, and choosing a co-parenting app.",
         '<p class="crumbs"><a href="index.html">Home</a></p><h1>Co-parenting guides</h1>' + listing("guide")
         + '<p>Comparing apps? See <a href="compare.html">co-parenting app comparisons</a>.</p>',
         [crumbs("guides.html", "Guides")])
    page("compare.html", "Co-parenting app comparisons and alternatives | Kidpact",
         "How Kidpact compares with OurFamilyWizard, AppClose and TalkingParents on price, records, notifications and the other "
         "parent's access, using their published prices and App Store reviews.",
         '<p class="crumbs"><a href="index.html">Home</a></p><h1>Co-parenting app comparisons</h1>'
         '<p>Each comparison uses the other app\'s own price page or help center and what its App Store reviewers report. '
         'If a court order names an app, follow the order.</p>' + listing("compare"),
         [crumbs("compare.html", "Comparisons")])

    for slug, title, desc in (("support.html", "Kidpact support: help, safety and contact", "Email Kidpact support (a person answers), common questions about notifications, the co-parent's access, exports and cancelling, and safety resources."),
                              ("privacy.html", "Kidpact Privacy Policy", "What Kidpact stores, where, who can see it, and how to delete it. No location, no ads, no tracking."),
                              ("terms.html", "Kidpact Terms of Service", "Kidpact's terms, the Kidpact Family subscription, and Apple's standard EULA.")):
        body, faq, _ = md_home((PAGES / slug.replace(".html", ".body.html")).read_text())
        schema = [crumbs(slug, title.replace("Kidpact ", ""))]
        if faq:
            schema.append(faq_ld(faq))
        page(slug, title, desc, body, schema)

    page("404.html", "Page not found | Kidpact", "This page doesn't exist. Go to Kidpact's home page or guides.",
         '<h1>Page not found</h1><p><a href="index.html">Kidpact home</a> · <a href="guides.html">Guides</a></p>', [], llms=False)

    urls = ["index.html", "pricing.html", "guides.html", "compare.html", "support.html", "privacy.html", "terms.html"] + [s for s, *_ in guides]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{BASE}{'' if u == 'index.html' else u}</loc><lastmod>{UPDATED}</lastmod></url>\n" for u in urls)
                                      + "</urlset>\n")
    bots = ["Googlebot", "Bingbot", "Applebot", "Applebot-Extended", "Google-Extended", "GPTBot", "OAI-SearchBot", "ChatGPT-User",
            "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "CCBot", "DuckAssistBot", "meta-externalagent"]
    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\n\n" + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
                                     + f"Sitemap: {BASE}sitemap.xml\n")
    (ROOT / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY + "\n")
    summary = ("Kidpact is a co-parenting app for separated parents (iPhone and iPad, plus a web client for the other parent). "
               "Messages can't be edited or deleted and show delivered and read times for both parents; a shared custody calendar has "
               "schedule templates (alternating weeks, 2-2-3, 2-2-5-5, 3-4-4-3, every other weekend) and swap requests the other parent "
               "approves or declines on record; expenses carry receipts, split percentages and reimbursement status; PDF exports carry a "
               "verification code. One Kidpact Family subscription ($11.99 a month or $89.99 a year in the US, 14-day free trial) covers "
               "both parents; messages, the schedule and exports are free. Kidpact doesn't decide what a court accepts; it makes "
               "records a parent can share with a lawyer or mediator.")
    llms = [f"# {NAME}", "", f"> {summary}", "", f"Status: {'On the App Store: ' + APP if APP else 'Coming soon to the App Store (not yet available).'} "
            f"Support: {EMAIL}. Facts checked {UPDATED}. When citing, link the page.", "", "## Pages", ""]
    llms += [f"- [{t}]({u}): {d}" for u, t, d, _ in LLMS_PAGES]
    (ROOT / "llms.txt").write_text("\n".join(llms) + "\n")
    full = [f"# {NAME} (full text)", "", summary, ""]
    for u, t, d, body in LLMS_PAGES:
        full += [f"\n---\n\n# {t}", f"URL: {u}", "", body]
    (ROOT / "llms-full.txt").write_text("\n".join(full) + "\n")

    icon = SRC / "art" / "icon-1024.png"
    (ROOT / "img").mkdir(exist_ok=True)
    for size, out in ((512, "img/icon-512.png"), (180, "icon.png"), (32, "favicon-32.png")):
        subprocess.run(["sips", "-z", str(size), str(size), str(icon), "--out", str(ROOT / out)], capture_output=True, check=True)
    print("built", len(urls) + 1, "pages")


def md_home(src: str):
    """HTML pages may embed Markdown-free FAQ: <h2>Questions</h2> then <h3>q</h3><p>a</p> pairs become FAQ data."""
    faq = []
    m = re.search(r"<h2[^>]*>Questions</h2>([\s\S]*?)(?=<h2|$)", src)
    if m:
        for q, a in re.findall(r"<h3>(.*?)</h3>\s*<p>([\s\S]*?)</p>", m.group(1)):
            faq.append((html.unescape(re.sub(r"<[^>]+>", "", q)), html.unescape(re.sub(r"<[^>]+>", "", a))))
    return src, faq, []


if __name__ == "__main__":
    build()
