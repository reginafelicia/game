#!/usr/bin/env python3
"""Turn prompt text into a self-contained, interactive animated HTML file.

The output is a single HTML file (no network needed) with kinetic typography,
procedural motion graphics, browser text-to-speech narration, a generated
soundtrack, click/drag interactivity and .webm export.

Examples:
  python3 build_animation.py --text "A rocket dreams of the stars." -o rocket.html
  python3 build_animation.py --text-file story.txt --title "My Story" --theme neon --player -o story.html
"""
import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "studio.html"
MARKER = "/*__PTA_CONFIG__*/null"
THEMES = ["auto", "neon", "sunset", "ocean", "pastel", "mono"]
STYLES = ["auto", "pop", "rise", "drop", "zoom", "spin", "wave", "glitch", "typewriter"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="Prompt text to animate")
    src.add_argument("--text-file", help="Read prompt text from this file ('-' for stdin)")
    ap.add_argument("-o", "--out", required=True, help="Output .html path")
    ap.add_argument("--title", default="", help="Title shown on the play card and in the corner")
    ap.add_argument("--theme", default="auto", choices=THEMES, help="Color theme (auto picks by mood per scene)")
    ap.add_argument("--style", default="auto", choices=STYLES, help="Kinetic text animation style")
    ap.add_argument("--voice", default="", help="Preferred voice name substring, e.g. 'Samantha', 'Google UK'")
    ap.add_argument("--rate", type=float, default=1.0, help="Speech rate 0.6-1.6")
    ap.add_argument("--pitch", type=float, default=1.0, help="Speech pitch 0.5-1.8")
    ap.add_argument("--no-music", action="store_true", help="Start with soundtrack/FX muted")
    ap.add_argument("--no-narration", action="store_true", help="Start with voice narration off")
    ap.add_argument("--player", action="store_true", help="Hide the editor panel (presentation/player mode)")
    a = ap.parse_args()

    if a.text is not None:
        text = a.text
    elif a.text_file == "-":
        text = sys.stdin.read()
    else:
        text = pathlib.Path(a.text_file).read_text(encoding="utf-8")
    text = text.strip()
    if not text:
        ap.error("prompt text is empty")

    cfg = {
        "text": text,
        "title": a.title,
        "theme": a.theme,
        "style": a.style,
        "voice": a.voice,
        "rate": max(0.6, min(1.6, a.rate)),
        "pitch": max(0.5, min(1.8, a.pitch)),
        "music": not a.no_music,
        "narration": not a.no_narration,
        "mode": "player" if a.player else "studio",
    }
    payload = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")

    html = TEMPLATE.read_text(encoding="utf-8")
    if MARKER not in html:
        print(f"template marker not found in {TEMPLATE}", file=sys.stderr)
        return 1
    html = html.replace(MARKER, payload, 1)
    if a.title:
        esc = a.title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = html.replace("<title>Prompt → Animation Studio</title>", f"<title>{esc}</title>", 1)

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)//1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
