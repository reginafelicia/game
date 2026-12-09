---
name: prompt-to-animation
description: Convert prompt text into an interactive animation with a voice generator and motion graphics. STORY MODE turns a short story into an animated storytelling film where illustrated characters act it out in scenes (shop, street, home, reflection), each character speaks in their own voice with speech bubbles, and viewers engage through clickable objects, character thoughts, polls and an ending reflection. MOTION MODE turns a pitch, poem, slogan or lesson into kinetic typography with procedural motion graphics. Use when the user asks to animate text or a story, make a narrated or animated video from text, add voices or voice-over to text, create characters that act out a story, or build an interactive "text to animation" or storytelling experience.
---

# Prompt → Animation

Each mode produces one self-contained HTML file. It works offline, needs no API keys, and uses the browser's built-in speech voices.

| Use | Mode | Engine | Build script |
|---|---|---|---|
| A **story** with characters, places, dialogue or a moral | **Story mode** | `assets/story.html` | `scripts/build_story.py` |
| A pitch, poem, slogan, quote or lesson (no characters) | **Motion mode** | `assets/studio.html` | `scripts/build_animation.py` |

If you're unsure, pick story mode whenever the text has people doing things or talking.

---

## Story mode (animated storytelling)

What viewers get:
- Illustrated settings for any place in the story. Four are hand-drawn (shop, street, home desk, reflection). A place composer builds over 30 more from layered parts: park, forest, beach, lake, mountains, farm, desert, campsite, station, rooftop, castle, lighthouse, classroom, office, hospital, library, kitchen, bedroom, museum, chapel, theatre, airport, train, cave and others. A place it doesn't know (such as "the abandoned factory") becomes a generic indoor or outdoor scene named after it. Details mentioned in a sentence are added to the scene (a campfire on the beach, a bench in the park), and weather shows as rain, snow, storm, fog or falling leaves. Each scene has a time of day, a location card, clickable details, lamp glow and dust motes.
- Puppet characters that walk in, hold and hand over objects, sit at the desk, smile, laugh, think, look surprised, or hold their hands out. Their mouths move while they speak.
- **Voices**: a narrator plus a separate voice for each character, with pitch and speed set by gender and age. Dialogue appears in speech bubbles, and narration appears as subtitles, word by word.
- Cinematic camera zooms, scene transitions, a soundtrack that follows the mood, and sound effects (shop bell, ticking, heartbeat).
- **Engagement**:
  - Glowing objects open description cards that the narrator reads aloud.
  - Clicking a character shows their thoughts in a bubble.
  - A "details found" counter rewards exploring.
  - A poll asks the viewer a question about themselves.
  - Optional tap-to-continue pacing.
  - The ending screen has a reflection question, shows watch time and discoveries, and saves the viewer's answer on their device.

### Workflow
1. **Read the story** and plan the beats. One paragraph or one dialogue exchange is one scene. Keep the user's wording for the narration and dialogue.
2. **Write a storyboard JSON.** This gives the best result: follow `references/storyboard.md` and use `assets/examples/clock-story.json` as the model. Add *descriptions based on the story*:
   - `card` location and time labels such as "Old Market Street|Tuesday, 4:12 PM".
   - `hotspots` and `hotspotText` that describe objects in the world of the story.
   - Character `thoughts`, and scene `thought`s that show what each person is feeling.
   - A `poll` at the scene most relatable to the viewer, and an `ending` question that ties the moral back to the viewer.
   - Camera moves on emotional beats. Actions should match the verbs, for example walked in → `from`/`to`, bought or handed → `hold` events, placed → `addProp`, laughed → `pose:"laugh"`, noticed → `surprised` plus a zoom.
   - Lines without characters (we, you, maybe…) become `reflection` scenes.
3. **Quick alternative:** pass the raw text and the page adapts it automatically. It detects characters such as "a man" or "the shopkeeper" (or names), works out who is speaking each quote, picks the place from phrases such as "walked into the hospital", "at the station" or "on the beach" (inventing a scene for unknown places), adds weather and extra details, lets characters sit on any bench, sofa or log, sets poses from verbs, and adds montage, poll and ending. This is good for a fast draft. The storyboard is better for polish.
4. **Build:**
   ```bash
   python3 .claude/skills/prompt-to-animation/scripts/build_story.py --story story.json --player -o out/story.html
   python3 .claude/skills/prompt-to-animation/scripts/build_story.py --text-file story.txt --title "The Clock" -o out/story.html
   ```
   Flags: `--player` hides the editor panel, `--tap` waits for a tap between scenes, `--rate 0.7–1.4`, `--no-music`, `--no-voices`.
5. **Verify:** load the page with Playwright, call `STORY.goto(i); STORY.play()` for a few scenes, take screenshots of `#stage`, and check for console errors. Read `STORY.state.scenes` to confirm the cast, settings and speakers. `window.STORY` also exposes `next()`, `pause()`, `load(storyboard)` and `textToStory(text)`.
6. **Deliver** the file (or publish it), and tell the user how many scenes and characters there are, which interactions exist, and that voices depend on the browser (Chrome and Edge have the most).

---

## Motion mode (kinetic typography)

Each sentence becomes a scene of animated words with keyword-driven motion graphics (rockets, rain, city, ocean, lightning and more; see `references/motifs.md`), mood palettes, a beat-synced soundtrack, a TTS narrator, click and drag particle effects, and `.webm` export.

```bash
python3 .claude/skills/prompt-to-animation/scripts/build_animation.py --text "Your text." --title "Title" --player -o out/animation.html
node .claude/skills/prompt-to-animation/scripts/preview.cjs out/animation.html out/preview 4 1800
```
Force visuals or a mood with inline tags such as `[rocket, stars]` or `[calm]`. Options: `--theme auto|neon|sunset|ocean|pastel|mono`, `--style auto|pop|rise|drop|zoom|spin|wave|glitch|typewriter`, `--voice`, `--rate`, `--pitch`, `--no-music`, `--no-narration`.

---

## Size, for both modes
Pass `--size landscape|hd|vertical|vertical-hd|square|portrait|wide` or `--size 1080x1920`. Story scenes keep their 1280×720 world layout and the camera reframes them. Vertical and square formats show the scene in the middle, with bubbles above and captions below. Motion mode lays out the text for the chosen size. The size is also the resolution of the recorded video.

## Local dashboard
`dashboard/server.py` in the repository root (Python standard library only) serves a local UI for both modes. It has preview, size presets, storyboard editing and a library of saved files. Point users there when they want to generate animations themselves.

## Notes for both modes
- Browsers cannot record speech-synthesis audio. Motion mode's ⏺ export captures the visuals and music only. For a voiced video, screen-record the page.
- Headless browsers have no voices, so the pages fall back to timed subtitles. This is expected in automated checks.
- Keep the config markers (`/*__PTA_CONFIG__*/null` and `/*__STORY_CONFIG__*/null`) intact when editing the engines.

## AI voices and video export (story mode)

`scripts/voices.py` bakes real audio clips for every line into the page (`CFG.voiceClips`, keyed `who|text`, with optional word timings). Baked voices play with word-synced captions and are captured by the player's ⏺ Record button (canvas + soundtrack + voices → MP4 in Chrome/Edge, WebM elsewhere). The engines are:
- `elevenlabs`: ElevenLabs API with timestamps. The key comes from `ELEVENLABS_API_KEY` or the dashboard. A line's `emotion` (whisper, shout, laugh, cry, sigh) becomes an audio tag for v3 models.
- `piper`: free offline neural voices (`pip install piper-tts`). Models download once from Hugging Face.
- `system`: macOS `say`, Windows SAPI, or espeak-ng.

Voices are cast automatically by gender and age, or chosen per speaker. Clips are cached on disk. CLI: `build_story.py --story sb.json --voices elevenlabs|piper|system [--voice who=ID] [--model ID]`. Never put an API key into a generated file.

