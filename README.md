# Kidpact website (local)

The site for **Kidpact** ("Co-Parenting App: Kidpact"). Planned home: https://coderalert0.github.io/kidpact-site/ (GitHub
Pages from `main`, root). **Not published**: the owner creates the GitHub repo and turns on Pages.

```
python3 src/build.py && python3 src/check.py
```

Standard library only (icons are sized with `sips`, so macOS). Edit `src/` and `style.css`; every `.html`, `.md`,
`sitemap.xml`, `robots.txt`, `icon.png`, `favicon-32.png` and `img/icon-512.png` in the root is generated. Set `APP_ID`
in `src/build.py` once the App Store record exists.

| Source | Page |
|---|---|
| `src/pages/home.html` | `index.html` (SoftwareApplication with offers, Organization, FAQPage) |
| `src/pages/pricing.html` | `pricing.html` (prices, competitor per-parent prices with sources, FAQ) |
| `src/pages/support.body.html`, `privacy.body.html`, `terms.body.html` | support (App Store Support URL), Privacy Policy, Terms (Apple's standard EULA) |
| `src/pages/guides/*.md` | guides (Article, HowTo where steps are numbered, FAQPage, BreadcrumbList) and comparisons (`crumb: compare`); a Markdown copy beside each |
| generated | `guides.html`, `compare.html`, `404.html`, `sitemap.xml`, `robots.txt` (search + AI crawlers), `llms.txt`, `llms-full.txt`, the IndexNow key file, icons |
| `src/art/icon-1024.png` | the app icon (drawn by `kidpact-app/scripts/make_icon.swift`; the owner may replace it) |

`src/check.py` fails on: missing/duplicate titles or descriptions, wrong canonical, missing Open Graph/Twitter tags,
JSON-LD that doesn't parse, any script other than JSON-LD, broken links or anchors, images without alt text, pages
missing from the sitemap, robots.txt not allowing Googlebot/Bingbot/GPTBot/ClaudeBot/PerplexityBot/Google-Extended,
missing llms files or IndexNow key, footers without Terms/Privacy/support email, and the words "court-admissible".
Every fact on the pages carries its source link or comes from `kidpact-app/docs/competitors.md` (review counts) and
was checked on the date in `UPDATED`. After publishing, ping IndexNow with the key in `src/build.py`.
