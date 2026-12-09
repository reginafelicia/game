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
```

Force visuals or moods with tags in your text: `[rocket, stars]`, `[joy]`, `[calm]`, `[sad]`, `[energy]`.
See `.claude/skills/prompt-to-animation/references/motifs.md` for the full motif list.

> Note: browsers don't let pages record speech-synthesis audio, so the `.webm` export contains the visuals and soundtrack but not the voice.
