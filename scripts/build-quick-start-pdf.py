#!/usr/bin/env python3
"""Build assets/guides/quick-start.pdf from the live text of guide.html.

The guide page is the source of truth: this script reads its step headings and
paragraphs, renders a print sheet with the site's Cairo font, and prints it to
PDF with headless Chrome. Run it after any change to the guide steps:

    python3 scripts/build-quick-start-pdf.py
"""
import html
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUIDE = ROOT / "guide.html"
OUT = ROOT / "assets" / "guides" / "quick-start.pdf"
TMP = ROOT / "scripts" / ".quick-start.html"

AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"

CSS = """
@font-face{font-family:Cairo;src:url(../assets/fonts/cairo-arabic.woff2) format("woff2");font-weight:400 900;font-display:block}
@font-face{font-family:Cairo;src:url(../assets/fonts/cairo-latin.woff2) format("woff2");font-weight:400 900;font-display:block;unicode-range:U+0000-00FF}
@page{size:A4;margin:0}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
html,body{margin:0;padding:0}
body{width:210mm;height:297mm;background:#0f1a2b;color:#e8eef7;font-family:Cairo,"Segoe UI",Tahoma,sans-serif;padding:11mm 12mm 8mm;direction:rtl}
.brand{display:flex;align-items:center;gap:6px;justify-content:flex-start;font-size:12px;font-weight:700;color:#cfe0f5}
h1{font-size:27px;margin:6px 0 2px;font-weight:800;color:#fff}
.sub{font-size:11.5px;color:#9fb4cf;margin:0 0 7mm}
.step{display:flex;gap:9px;align-items:flex-start;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.06);border-radius:12px;padding:3.4mm 4mm;margin-bottom:2.6mm}
.num{flex:0 0 9mm;width:9mm;height:9mm;border-radius:50%;background:#2b8ff5;color:#fff;font-weight:800;font-size:12px;display:flex;align-items:center;justify-content:center}
.step h2{font-size:13.5px;margin:0 0 1.2mm;font-weight:800;color:#7cc4ff}
.step p{margin:0;font-size:10.8px;line-height:1.62;color:#dbe6f4}
.legal{margin-top:5mm;font-size:8.6px;line-height:1.6;color:#8fa4bf;text-align:center}
"""

def legal_line() -> str:
    """Reuse the site footer's legal line so the PDF cannot drift from it."""
    source = (ROOT / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<p class="foot-legal">(.*?)</p>', source, re.S)
    text = strip_tags(match.group(1)) if match else ""
    if not text:
        sys.exit("no foot-legal paragraph found in index.html")
    return text + "<br>zamangames.eg@gmail.com"


def strip_tags(fragment: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", fragment)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def read_steps():
    source = GUIDE.read_text(encoding="utf-8")
    found = re.findall(
        r'<div class="step reveal"><div class="step-n">(\d+)</div><div><h3>(.*?)</h3><p>(.*?)</p>',
        source,
        re.S,
    )
    steps = [(strip_tags(h), strip_tags(p)) for _, h, p in found]
    if not steps:
        sys.exit("no steps found in guide.html — did the markup change?")
    return steps


def build_html(steps) -> str:
    count = "".join(AR_DIGITS[int(d)] for d in str(len(steps)))
    cards = "\n".join(
        '<div class="step"><div class="num">{n}</div><div><h2>{h}</h2><p>{p}</p></div></div>'.format(
            n=AR_DIGITS[i + 1], h=html.escape(h), p=html.escape(p)
        )
        for i, (h, p) in enumerate(steps)
    )
    return (
        '<!doctype html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="utf-8">\n'
        f"<style>{CSS}</style>\n</head>\n<body>\n"
        '<div class="brand">Z ألعاب زمان</div>\n'
        "<h1>دليل البداية السريعة</h1>\n"
        f'<p class="sub">من التحميل لأول لعبة في {count} خطوات · ويندوز 10 أو 11 · مفيش تثبيت</p>\n'
        f"{cards}\n"
        f'<p class="legal">{legal_line()}</p>\n'
        "</body>\n</html>\n"
    )


def main():
    steps = read_steps()
    TMP.write_text(build_html(steps), encoding="utf-8")
    try:
        subprocess.run(
            [
                "google-chrome", "--headless", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={OUT}", f"file://{TMP}",
            ],
            check=True,
            capture_output=True,
        )
    finally:
        TMP.unlink(missing_ok=True)
    pages = subprocess.run(["pdfinfo", str(OUT)], capture_output=True, text=True).stdout
    page_count = re.search(r"^Pages:\s+(\d+)", pages, re.M)
    print(f"built {OUT.relative_to(ROOT)} — {len(steps)} steps, {page_count.group(1) if page_count else '?'} page(s)")


if __name__ == "__main__":
    main()
