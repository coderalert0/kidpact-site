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
| `src/pages/home.html` | `index.html` |
| `src/pages/support.body.html` | `support.html` (App Store Support URL) |
| `src/pages/privacy.body.html` | `privacy.html` (Privacy Policy URL; the app and web client link it) |
| `src/pages/terms.body.html` | `terms.html` (Terms of Service; takes in Apple's standard EULA) |
| `src/pages/guides/*.md` | one sourced guide each (+ a Markdown copy) |
| `src/art/icon-1024.png` | the app icon (drawn by `kidpact-app/scripts/make_icon.swift`; the owner may replace it) |
