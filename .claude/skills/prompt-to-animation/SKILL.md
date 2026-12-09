---
name: prompt-to-animation
description: Convert prompt text (a story, pitch, poem, lesson, script or slogan) into an interactive animated video page with kinetic typography, procedural motion graphics, a text-to-speech voice narrator and a generated soundtrack. Use when the user asks to animate text, turn a prompt/script/story into an animation or motion graphic, make an animated explainer or narrated video from text, add a voice-over/voice generator to text, or build a "text to video"/"text to animation" experience.
---

# Prompt → Animation

Turns plain text into a single self-contained HTML file that plays like a short narrated motion-graphics video and stays interactive:

- **Scenes**: each sentence (or line) becomes a scene with its own palette, motion style and transition (circle wipe, light-bar slide, zoom, fade).
- **Motion graphics**: keywords are mapped to animated canvas motifs. For example, "rocket" launches a rocket with a smoke trail, "rain" adds clouds, rain and splashes, and "city" builds a skyline with flickering windows. See `references/motifs.md`.
- **Kinetic typography**: words appear as they are spoken (pop, rise, drop, zoom, spin, wave, glitch or typewriter). Keywords glow in accent gradients and the current word is highlighted.
- **Voice generator**: the browser's Web Speech API (no API key needed). It offers voice, speed, pitch and volume controls, and highlights each word as it is spoken. Without voices it falls back to timed playback.
- **Soundtrack & FX**: a WebAudio pad chord follows each scene's mood. A beat on energetic or joyful scenes also pulses the visuals. Keywords play chimes, transitions play whooshes and lightning plays thunder.
- **Interactive**: click or drag the stage for particle bursts. Click a word to make it jump (and hear it when paused). The background parallaxes with the mouse. You can jump to a scene with the timeline or scene list, change theme or style live, record a `.webm` video, copy a share link, or go fullscreen.

## Workflow

1. **Get the text.** Use the user's prompt as given. If they gave only a topic ("an animation about saving money"), write 3–7 short, vivid sentences first. Concrete nouns trigger visuals, and short sentences animate best (6–14 words each).
2. **Enrich (optional).** Add bracket tags wherever the automatic keyword match would miss what the user wants. Tags are stripped before narration:
   - motifs: `[rocket]`, `[stars, ocean]`, any name from `references/motifs.md`
   - mood/palette: `[joy]`, `[calm]`, `[sad]`, `[energy]`, `[neutral]`
   - A tag on its own line applies to the next sentence.
3. **Build** the HTML:
   ```bash
   python3 .claude/skills/prompt-to-animation/scripts/build_animation.py \
     --text "Your prompt text here." --title "Title" -o out/animation.html
   ```
   Options: `--text-file story.txt` (or `-` for stdin), `--theme auto|neon|sunset|ocean|pastel|mono`, `--style auto|pop|rise|drop|zoom|spin|wave|glitch|typewriter`, `--voice "Samantha"` (voice-name substring), `--rate 0.6–1.6`, `--pitch 0.5–1.8`, `--player` (hides the editor and shows only the stage), `--no-music`, `--no-narration`.
   Use `--player` when the user wants a finished piece to share. Leave it out when they want to keep editing (the studio has an editor, examples and scene list).
4. **Verify**, if you have a browser. This plays the file headlessly in silent mode and saves screenshots:
   ```bash
   node .claude/skills/prompt-to-animation/scripts/preview.cjs out/animation.html out/preview 4 1800
   ```
   It prints console errors and the detected scenes (motifs, mood, style), then exits non-zero on errors. Look at the PNGs. If a scene picked the wrong visuals, add bracket tags and rebuild.
5. **Deliver** the HTML file, or publish it as an artifact if the environment supports that. Tell the user:
   - which scenes and visuals were detected,
   - that narration uses their browser's voices, so voices differ between Chrome, Edge and Safari and the "☁" voices are higher quality,
   - that **⏺ Record** exports a `.webm` with visuals and soundtrack, but browsers do not let pages capture TTS audio. For a voiced video file they can screen-record, or add a voice track in an editor.

## Customising the engine

Everything lives in `assets/studio.html` (a single file with no dependencies). Common edits:
- **New motif**: add a `M.name = S => ({update(dt,t){…}, draw(c,t){…}})` factory, then add its trigger words to `MOTIFS` and an emoji to `EMOJI`. Draw in logical 1280×720 coordinates. `S.acc` and `S.bg` hold the scene palette. `ENG.pulse` (word reveals) and `ENG.beat` (soundtrack beat) can drive audio-reactive motion.
- **Palettes/moods**: `PALETTES`, `THEMES`, `MOOD_WORDS`, `STYLE_BY_MOOD`, `CHORDS`.
- **Timing**: `perWord()` sets the pace when the voice engine gives no word-boundary events.
- `window.PTA` exposes `state`, `play()`, `pause()`, `next()`, `prev()` and `generate(autoplay)` for automation.

Keep the `/*__PTA_CONFIG__*/null` marker intact, because the build script injects config there. Pages also accept a `#p=<base64 json>` share hash.
