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


SIZES = {  # name -> (width, height) of the animation canvas (also the exported video resolution)
    "landscape": (1280, 720), "hd": (1920, 1080), "vertical": (720, 1280), "vertical-hd": (1080, 1920),
    "square": (1080, 1080), "portrait": (1080, 1350), "wide": (1680, 720),
}


def parse_size(value) -> tuple:
    """'vertical', '1080x1920' or (w, h) -> (w, h), clamped to 320..3840."""
    if isinstance(value, (list, tuple)) and len(value) == 2:
        w, h = value
    elif not value:
        w, h = SIZES["landscape"]
    elif str(value).lower() in SIZES:
        w, h = SIZES[str(value).lower()]
    else:
        try:
            w, h = (int(x) for x in str(value).lower().replace("×", "x").split("x"))
        except ValueError:
            raise ValueError(f"size must be one of {', '.join(SIZES)} or WIDTHxHEIGHT, got {value!r}")
    return max(320, min(3840, int(w))), max(320, min(3840, int(h)))


def render_html(cfg: dict) -> str:
    """Return the motion-mode HTML for a config dict (text, title, theme, style, voice, rate, pitch, music, narration, mode)."""
    text = (cfg.get("text") or "").strip()
    if not text:
        raise ValueError("prompt text is empty")
    theme = cfg.get("theme") or "auto"
    style = cfg.get("style") or "auto"
    if theme not in THEMES:
        raise ValueError(f"unknown theme {theme!r}")
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}")
    full = {
        "text": text,
        "title": cfg.get("title") or "",
        "theme": theme,
        "style": style,
        "voice": cfg.get("voice") or "",
        "rate": max(0.6, min(1.6, float(cfg.get("rate") or 1))),
        "pitch": max(0.5, min(1.8, float(cfg.get("pitch") or 1))),
        "music": bool(cfg.get("music", True)),
        "narration": bool(cfg.get("narration", True)),
        "mode": "player" if cfg.get("mode") == "player" else "studio",
    }
    full["width"], full["height"] = parse_size(cfg.get("size") or (cfg.get("width") and (cfg.get("width"), cfg.get("height"))))
    html = TEMPLATE.read_text(encoding="utf-8")
    if MARKER not in html:
        raise RuntimeError(f"template marker not found in {TEMPLATE}")
    html = html.replace(MARKER, json.dumps(full, ensure_ascii=False).replace("</", "<\\/"), 1)
    if full["title"]:
        esc = full["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = html.replace("<title>Prompt → Animation Studio</title>", f"<title>{esc}</title>", 1)
    return html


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
    ap.add_argument("--size", default="landscape", help=f"Canvas size: {', '.join(SIZES)} or WIDTHxHEIGHT (e.g. 1080x1920)")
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

    try:
        html = render_html({"text": text, "title": a.title, "theme": a.theme, "style": a.style, "voice": a.voice,
                            "rate": a.rate, "pitch": a.pitch, "music": not a.no_music, "narration": not a.no_narration,
                            "mode": "player" if a.player else "studio", "size": a.size})
    except (ValueError, RuntimeError) as e:
        print(e, file=sys.stderr)
        return 1

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)//1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
