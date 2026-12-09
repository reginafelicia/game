# Prompt → Animation

A Claude Code skill that turns prompt text into **interactive, narrated animations**. It has two modes:

- 📖 **Story mode**: illustrated characters act out your story in shops, streets and homes. A narrator and each character speak in their own voice, with speech bubbles, location cards, camera moves, clickable descriptions, character thoughts, polls and a reflective ending.
- ✨ **Motion mode**: kinetic typography with procedural motion graphics, described below.

- 🎬 Every sentence becomes a scene, with mood-based palettes and cinematic transitions
- ✨ 20 procedural motion-graphics motifs picked automatically from keywords (rocket, rain, city, ocean, lightning, flowers…)
- 🔤 Kinetic typography in 8 styles, synced word by word to the narration
- 🗣 Voice generator (Web Speech API): pick a voice and set speed, pitch and volume, with live word highlighting
- 🎵 Generated soundtrack, beat-reactive visuals, chimes, whooshes and thunder
- 🖱 Interactive: click or drag for particle bursts, click words, mouse parallax, timeline and scene jumping
- ⏺ Export to `.webm`, share links, fullscreen

## 🖥 Local dashboard: generate on your own

Run the generator on your own computer, with no Claude, no internet and no accounts. All you need is **Python 3** (already installed on macOS and Linux; on Windows, get it from python.org).

1. Download this repository (**Code → Download ZIP**, or `git clone`) and unzip it.
2. Start the dashboard:
   - **Windows:** double-click `dashboard/start-dashboard.bat`
   - **macOS:** double-click `dashboard/start-dashboard.command` (the first time, right-click → Open)
   - **Any OS:** run `python3 dashboard/server.py` in a terminal
3. Your browser opens **http://localhost:8765**. Write or paste, pick a mode and a size, then press **▶ Preview** or **💾 Generate & save**.

What you can do in the dashboard:
- **📖 Story mode**: paste a story and it is adapted automatically. Press *Turn into editable storyboard* to fine-tune scenes, descriptions, character thoughts, polls and the ending as JSON, or load the hand-crafted clock storyboard as a starting point.
- **✨ Motion mode**: kinetic typography with motion graphics, themes, text styles, voice, speed and pitch.
- **Sizes**: Landscape 16:9, Vertical 9:16 (Reels, TikTok, Shorts), Square 1:1, Portrait 4:5, or any custom size from 320 to 3840 px. The size is also the resolution of recorded videos.
- **Library**: every saved animation is a standalone `.html` file in `dashboard/library/`. You can play, open, edit again, download or delete it, and the files work offline or when shared with anyone.
- Your draft is saved automatically. Shortcuts: <kbd>Ctrl</kbd>+<kbd>Enter</kbd> to preview, <kbd>Ctrl</kbd>+<kbd>S</kbd> to save.

### 🎙 AI voices (like ElevenLabs) and videos with voice

In the Story tab, the **Voice studio** chooses who speaks your story:

| Engine | Sound | Cost | Setup |
|---|---|---|---|
| **ElevenLabs** | Most natural and expressive | Uses your ElevenLabs credits | Paste your API key (elevenlabs.io → Developers → API keys) and press **Save key** |
| **Piper AI** | Natural neural voices | Free, offline | Run `pip install piper-tts` once, then restart the dashboard. Each voice downloads once (~60 MB). |
| **System** | Basic | Free, offline | Nothing on macOS or Windows. On Linux: `sudo apt install espeak-ng` |
| **Browser** | Varies | Free | Nothing, but it can't be recorded into a video |

1. Pick an engine and press **🎭 Cast voices**. You get a voice for the narrator and each character, matched by gender and age. Press ▶ to hear one, or pick a different one.
2. For ElevenLabs, also choose a **model** and set **stability**, **similarity** and **style**. With a v3 model, lines like “she whispered” or “he laughed” are performed that way.
3. Press **▶ Preview** or **💾 Generate & save**. The voices are generated once and baked into the `.html` file, so it plays with these voices anywhere, even offline.
4. In the player, press **⏺** to record. It plays the whole story and saves a video with picture, voices and soundtrack. Chrome and Edge save an `.mp4`; other browsers save a `.webm`.

Your API key stays on your computer in `dashboard/.secrets.json`. It is never written into generated files or committed to git. Generated lines are cached in `dashboard/.voice-cache/`, so making the same story again doesn't spend credits.

From the command line (storyboard JSON only): `ELEVENLABS_API_KEY=… python3 .claude/skills/prompt-to-animation/scripts/build_story.py --story my-story.json --voices elevenlabs -o my-story.html` (or `--voices piper` / `--voices system`, plus `--voice narrator=VOICE_ID`).

**Browser voices** use your browser's built-in speech engine, the same as in the generated files, so there's nothing to install. Chrome and Edge offer the most voices, and some of the most natural-sounding ones (such as "Google …" or "… Online (Natural)") need an internet connection. The dashboard only listens on your own computer (`127.0.0.1`), so nobody else on the network can reach it.

## Try it
- **`story.html`**: *Where My Time Goes*, an animated, voiced and interactive version of the antique-shop clock story. Characters act it out, each speaks in their own voice, and viewers can click objects and characters, answer a poll and finish with a reflection. Paste any short story into the side panel and press **Animate story** to adapt it automatically.
- **`index.html`**: motion mode, which turns a pitch, poem or slogan into kinetic typography with motion graphics.

Open them in Chrome or Edge for the widest choice of voices.

## Use the skill

```bash
# story mode: from a storyboard (best) or from plain text (automatic)
python3 .claude/skills/prompt-to-animation/scripts/build_story.py --story .claude/skills/prompt-to-animation/assets/examples/clock-story.json --player -o story.html
python3 .claude/skills/prompt-to-animation/scripts/build_story.py --text-file my-story.txt --title "My Story" -o my-story.html
```

In Claude Code, ask something like *"turn this into an animation: …"*. The skill is in `.claude/skills/prompt-to-animation/`.

```bash
python3 .claude/skills/prompt-to-animation/scripts/build_animation.py \
  --text "A tiny rocket dreams of the stars. Then it launches!" \
  --title "Rocket Dream" --theme auto --player -o rocket.html

# any size: landscape, hd, vertical, vertical-hd, square, portrait, wide, or WIDTHxHEIGHT
python3 .claude/skills/prompt-to-animation/scripts/build_story.py --story my-story.json --size vertical -o reel.html
```

Force visuals or moods with tags in your text: `[rocket, stars]`, `[joy]`, `[calm]`, `[sad]`, `[energy]`.
See `.claude/skills/prompt-to-animation/references/motifs.md` for the full motif list.

> Note: browsers don't let pages record their own live speech. To get voices in a video, use an AI voice engine from the Voice studio (see above): those voices are real audio and are recorded with the ⏺ button.

## What other stories look like

The automatic mode reads any short story and picks the settings, characters, voices and effects itself. Here are three examples (their texts are in `examples/stories/`):

![Three different stories animated](docs/other-stories.png)

The scenes follow the story, so you don't need to list the places. Write "walked into the hospital", "sat on a bench in the park", "boarded the train to the mountains" or "climbed up to the rooftop", and each scene is built to match.

- **Places:** over 30 built-in places (park, forest, beach, lake, mountains, farm, desert, campsite, station, rooftop, castle, lighthouse, classroom, office, hospital, library, kitchen, bedroom, museum, chapel, theatre, airport, train, cave, shop, café, street, home…).
- **Unknown places:** a place it doesn't know ("the abandoned factory", "the old mill") still gets a fitting indoor or outdoor scene with its name on it.
- **Details:** details in a sentence are added to the scene ("a campfire on the beach"), and characters sit on benches, sofas and logs.
- **Weather and time of day:** rain, snow, storms, fog and autumn leaves show up, and morning, evening and night change the light.
- **Characters:** names, roles ("the keeper", "a robot", "the doctor") and titles ("Mr. Tan") become characters with their own voices. "He", "she" and "they" are worked out from context.

![More stories, more places](docs/places.png)

Characters use the same puppet style with different clothes, hair and voices. For full control (exact scenes, poses, props, polls), click **Turn into editable storyboard** in the dashboard and edit the JSON.
