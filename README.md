# Prompt → Animation

A Claude Code skill and studio that turns prompt text into an **interactive, narrated motion-graphics animation**.

- 🎬 Every sentence becomes a scene, with mood-based palettes and cinematic transitions
- ✨ 20 procedural motion-graphics motifs picked automatically from keywords (rocket, rain, city, ocean, lightning, flowers…)
- 🔤 Kinetic typography in 8 styles, synced word by word to the narration
- 🗣 Voice generator (Web Speech API): pick a voice and set speed, pitch and volume, with live word highlighting
- 🎵 Generated soundtrack, beat-reactive visuals, chimes, whooshes and thunder
- 🖱 Interactive: click or drag for particle bursts, click words, mouse parallax, timeline and scene jumping
- ⏺ Export to `.webm`, share links, fullscreen

## Try it
Open `index.html` in Chrome, Edge or Safari, type your prompt and press **Generate**.

## Use the skill
In Claude Code, ask something like *"turn this into an animation: …"*. The skill is in `.claude/skills/prompt-to-animation/`.

```bash
python3 .claude/skills/prompt-to-animation/scripts/build_animation.py \
  --text "A tiny rocket dreams of the stars. Then it launches!" \
  --title "Rocket Dream" --theme auto --player -o rocket.html
```

Force visuals or moods with tags in your text: `[rocket, stars]`, `[joy]`, `[calm]`, `[sad]`, `[energy]`.
See `.claude/skills/prompt-to-animation/references/motifs.md` for the full motif list.

> Note: browsers don't let pages record speech-synthesis audio, so the `.webm` export contains the visuals and soundtrack but not the voice.
