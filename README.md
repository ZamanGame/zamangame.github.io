# Zaman Games website (ألعاب زمان)

Static site served by GitHub Pages at https://zamangame.github.io/ . Plain HTML/CSS/JS, no build step.

- Pages: `index.html`, `downloads.html`, `features.html`, `systems.html`, `library.html`, `guide.html`, `faq.html`, `videos.html`, `legal.html`, `privacy.html`.
- `assets/latest.js` reads release versions, sizes and download URLs exclusively from `ZamanGame/zamangames-releases`. It refreshes on page entry, return and every visible minute. If the API is unavailable, it uses `assets/releases.json`, the snapshot committed with each release.
- A release reaches the page by committing its version, size, SHA-256 fingerprint and links into `downloads.html` and `index.html` (with the `assets/releases.json` snapshot) and pushing to `main`. GitHub Pages serves the branch directly, so publishing needs no Actions runner. `.github/workflows/checks.yml` keeps the branch in step by itself: every ten minutes it rewrites the download values from the newest published release, commits them and asks Pages for a rebuild, so a release reaches the page without anyone asking. A push made with the workflow token does not start a Pages build, which is why the job requests the build explicitly.
- Linux is still listed as Beta (1.0.22-linux.1) and Android and the converter now come from the single `zamangames-releases` repo (tags android-*, converter-*, linux-*, v*).

Other repos (ZamanGame): zamangames-windows, zamangames-linux, zamangames-android, zamangames-converter. No GitHub Actions.
