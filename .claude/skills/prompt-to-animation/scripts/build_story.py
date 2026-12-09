#!/usr/bin/env python3
"""Build an interactive animated STORY (characters, settings, dialogue voices).

Two inputs:
  --story storyboard.json   hand-authored storyboard (best quality; see references/storyboard.md)
  --text / --text-file      plain story text; the page adapts it automatically
                            (detects characters, dialogue speakers, settings, actions)

AI voices (baked into the file, so they're in recorded videos; needs --story):
  --voices elevenlabs|piper|system   [--voice narrator=VOICE_ID --voice man=VOICE_ID …] [--model eleven_v3]
  ElevenLabs reads the key from the ELEVENLABS_API_KEY environment variable.

Examples:
  python3 build_story.py --story ../assets/examples/clock-story.json --player -o clock.html
  python3 build_story.py --text-file story.txt --title "The Clock" -o story.html
  ELEVENLABS_API_KEY=… python3 build_story.py --story clock.json --voices elevenlabs -o clock-voiced.html
"""
import os
import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "story.html"
MARKER = "/*__STORY_CONFIG__*/null"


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
    """Return the story-mode HTML. cfg: story (dict) or text, plus title, mode, autoAdvance, rate, music, narration."""
    full = {
        "mode": "player" if cfg.get("mode") == "player" else "studio",
        "autoAdvance": bool(cfg.get("autoAdvance", True)),
        "rate": max(0.7, min(1.4, float(cfg.get("rate") or 1))),
        "music": bool(cfg.get("music", True)),
        "narration": bool(cfg.get("narration", True)),
        "title": cfg.get("title") or "",
    }
    full["width"], full["height"] = parse_size(cfg.get("size") or (cfg.get("width") and (cfg.get("width"), cfg.get("height"))))
    if cfg.get("story"):
        story = cfg["story"]
        if not isinstance(story, dict) or not story.get("scenes"):
            raise ValueError("storyboard has no scenes")
        full["story"] = story
        title = story.get("title", "")
    else:
        text = (cfg.get("text") or "").strip()
        if not text:
            raise ValueError("story text is empty")
        full["text"] = text
        title = full["title"]
    clips = cfg.get("voiceClips")
    if clips:
        if not isinstance(clips, dict) or not all(isinstance(v, dict) and str(v.get("a", "")).startswith("data:audio/") for v in clips.values()):
            raise ValueError("voiceClips must map 'who|text' to {a: data:audio/… URI, w: [word times]}")
        full["voiceClips"] = clips
    html = TEMPLATE.read_text(encoding="utf-8")
    if MARKER not in html:
        raise RuntimeError(f"template marker missing in {TEMPLATE}")
    html = html.replace(MARKER, json.dumps(full, ensure_ascii=False).replace("</", "<\\/"), 1)
    if title:
        esc = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = html.replace("<title>Story Animator</title>", f"<title>{esc}</title>", 1)
    return html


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
    ap.add_argument("--voices", choices=["elevenlabs", "piper", "system"], help="Bake AI voices into the file (needs --story)")
    ap.add_argument("--voice", action="append", default=[], metavar="WHO=VOICE", help="Pick a voice: narrator=… or <character id>=… (repeatable)")
    ap.add_argument("--model", help="ElevenLabs model id (default eleven_multilingual_v2; eleven_v3 understands emotion tags)")
    ap.add_argument("--size", default="landscape", help=f"Canvas size: {', '.join(SIZES)} or WIDTHxHEIGHT (e.g. 1080x1920)")
    a = ap.parse_args()

    cfg = {"mode": "player" if a.player else "studio", "autoAdvance": not a.tap, "rate": a.rate,
           "music": not a.no_music, "narration": not a.no_voices, "title": a.title, "size": a.size}
    if a.story:
        cfg["story"] = json.loads(pathlib.Path(a.story).read_text(encoding="utf-8"))
    else:
        cfg["text"] = a.text if a.text is not None else (sys.stdin.read() if a.text_file == "-" else pathlib.Path(a.text_file).read_text(encoding="utf-8"))
    if a.voices:
        if not a.story:
            ap.error("--voices needs --story. Convert text with the dashboard's 'Turn into editable storyboard' first.")
        import importlib.util
        spec = importlib.util.spec_from_file_location("voices", HERE / "voices.py")
        V = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(V)
        opts = {"provider": a.voices, "voices": dict(x.split("=", 1) for x in a.voice if "=" in x), "model": a.model,
                "speed": a.rate, "elevenlabs_key": os.environ.get("ELEVENLABS_API_KEY")}
        try:
            res = V.bake(cfg["story"], opts, pathlib.Path.home() / ".cache" / "prompt-to-animation" / "voices",
                         pathlib.Path.home() / ".cache" / "prompt-to-animation" / "piper",
                         progress=lambda i, n: print(f"\r🎙 voicing line {i}/{n}", end="", file=sys.stderr))
        except V.VoiceError as e:
            ap.error(str(e))
        print("", file=sys.stderr)
        cfg["voiceClips"] = res["clips"]
        print("voices: " + ", ".join(f"{k}={v}" for k, v in res["casting"].items()), file=sys.stderr)
    try:
        html = render_html(cfg)
    except (ValueError, RuntimeError) as e:
        ap.error(str(e))

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)//1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
