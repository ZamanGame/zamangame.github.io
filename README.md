# Zaman Games website (ألعاب زمان)

Static site served by GitHub Pages at https://zamangame.github.io/ . Plain HTML/CSS/JS, no build step.

- Pages: `index.html`, `downloads.html`, `features.html`, `systems.html`, `library.html`, `guide.html`, `faq.html`, `videos.html`, `legal.html`, `privacy.html`.
- `assets/latest.js` reads the latest release from `ZamanGame/zamangames-releases` (and the Android build from `ZamanGame/zaman-cores`) and updates the download buttons. If it fails, the hard-coded links in the pages keep working, so update those when a new version is published.
- Linux is still listed as Beta (1.0.22-linux.1) and Android and the converter now come from the single `zamangames-releases` repo (tags android-*, converter-*, linux-*, v*).

Other repos (ZamanGame): zamangames-windows, zamangames-linux, zamangames-android, zamangames-converter. No GitHub Actions.
