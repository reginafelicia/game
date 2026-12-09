#!/usr/bin/env python3
"""Build an interactive animated STORY (characters, settings, dialogue voices).

Two inputs:
  --story storyboard.json   hand-authored storyboard (best quality; see references/storyboard.md)
  --text / --text-file      plain story text; the page adapts it automatically
                            (detects characters, dialogue speakers, settings, actions)

Examples:
  python3 build_story.py --story ../assets/examples/clock-story.json --player -o clock.html
  python3 build_story.py --text-file story.txt --title "The Clock" -o story.html
"""
import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "story.html"
MARKER = "/*__STORY_CONFIG__*/null"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--story", help="Storyboard JSON file")
    src.add_argument("--text", help="Story text")
    src.add_argument("--text-file", help="Story text file ('-' for stdin)")
    ap.add_argument("-o", "--out", required=True, help="Output .html path")
    ap.add_argument("--title", default="", help="Title (text mode; JSON uses its own title)")
    ap.add_argument("--player", action="store_true", help="Hide the editor panel (viewer mode)")
    ap.add_argument("--tap", action="store_true", help="Wait for a tap between scenes instead of auto-advancing")
    ap.add_argument("--rate", type=float, default=1.0, help="Speaking speed 0.7-1.4")
    ap.add_argument("--no-music", action="store_true", help="Start with the soundtrack muted")
    ap.add_argument("--no-voices", action="store_true", help="Start with voices off (subtitles only)")
    a = ap.parse_args()

    cfg = {
        "mode": "player" if a.player else "studio",
        "autoAdvance": not a.tap,
        "rate": max(0.7, min(1.4, a.rate)),
        "music": not a.no_music,
        "narration": not a.no_voices,
        "title": a.title,
    }
    if a.story:
        story = json.loads(pathlib.Path(a.story).read_text(encoding="utf-8"))
        if not story.get("scenes"):
            ap.error("storyboard has no scenes")
        cfg["story"] = story
        title = story.get("title", "")
    else:
        text = a.text if a.text is not None else (sys.stdin.read() if a.text_file == "-" else pathlib.Path(a.text_file).read_text(encoding="utf-8"))
        if not text.strip():
            ap.error("story text is empty")
        cfg["text"] = text.strip()
        title = a.title

    html = TEMPLATE.read_text(encoding="utf-8")
    if MARKER not in html:
        print(f"template marker missing in {TEMPLATE}", file=sys.stderr)
        return 1
    html = html.replace(MARKER, json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/"), 1)
    if title:
        esc = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = html.replace("<title>Story Animator</title>", f"<title>{esc}</title>", 1)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)//1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
