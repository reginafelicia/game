# Storyboard JSON (story mode)

`assets/story.html` plays a storyboard: characters (vector puppets) act each beat of a story in illustrated settings. A narrator and each character speak in their own voices. Viewers can click characters, objects and polls to interact. A full example is in `assets/examples/clock-story.json`.

The stage is 1280×720 world units, and the floor is at `y = 592`. Characters are about 300 units tall. A character's `x` is where their feet stand.

```jsonc
{
  "title": "Where My Time Goes",
  "subtitle": "shown on the play card",
  "main": "man",                         // protagonist id; used by montage/seconds effects
  "shopName": "ANTIQUES",                // sign/board text. ANTIQUE/CLOCK/WATCH names give a clock shop; otherwise a menu-board shop
  "clockShop": true,                     // optional override
  "boardLines": ["Fresh today", "…"],    // optional menu-board lines (non-clock shops)
  "narrator": { "voice": "Daniel", "pitch": 1, "rate": 0.95 },
  "characters": {
    "man": {
      "name": "The Man", "gender": "m",            // m|f picks a matching voice when available
      "age": "adult",                               // adult|old|kid (kid is drawn smaller with a higher voice; old has a lower, slower voice)
      "color": "#8ecae6",                           // name tag / speech-bubble label
      "voice": { "name": "Google UK", "pitch": 0.9, "rate": 1 },   // all optional
      "look": { "skin": "#e8b98f", "hair": "#3a2a1e", "hairStyle": "short|long|bun|bald",
                "coat": "#3d5a80", "shirt": "#ece6da", "pants": "#2b2f3a", "shoes": "#1c1a18",
                "tie": "#8a3b3b", "apron": "#c9b48a", "glasses": true, "beard": "#555", "mustache": "#ddd", "watch": true },
      "thoughts": ["shown when the viewer clicks the character"]
    }
  },
  "hotspotText": { "sh-wall": { "label": "…", "text": "…" } },   // re-word the built-in objects (ids below)
  "scenes": [ /* see below */ ],
  "ending": { "title": "…", "question": "reflection question", "chips": ["quick answers"] }
}
```

## Scene

```jsonc
{
  "setting": "street|shop|home|reflection",
  "tod": "morning|day|afternoon|evening|night",     // sky, window and wall lighting
  "card": "Location title|Subtitle line",           // film-style location card
  "mood": "joy|calm|sad|tense|neutral",             // soundtrack chord
  "lines": [                                        // spoken one after another
    { "who": "narrator", "text": "The shopkeeper asked," },
    { "who": "shopkeeper", "text": "Why do you need another one?",
      "do": [{ "who": "man", "pose": "look" }],     // actions when this line starts
      "camera": { "zoom": 1.3, "x": 880, "y": 330 }, "pause": 0.6 }
  ],
  "cast": {                                         // characters on stage (others are hidden)
    "man": { "x": 540, "face": 1, "pose": "stand", "hold": "clock", "seated": false,
             "from": -150, "to": 690,               // walk in from offscreen
             "behind": true,                        // draw behind the shop counter
             "thought": "scene-specific thought bubble" }
  },
  "props": [{ "type": "clock", "x": 965, "y": 450, "s": 1 }],
  "events": [{ "t": 2.2, "who": "man", "hold": "clock", "sound": "pop" }],   // timed actions (seconds)
  "camera": { "zoom": 1.2, "x": 760, "y": 330 },
  "effects": ["…"],
  "followText": "“A line that follows the character”",
  "hotspots": [{ "id": "watch", "x": 625, "y": 395, "label": "His wristwatch", "text": "description card + narration" }],
  "poll": { "question": "…", "options": ["…"], "responses": { "option": "reply", "*": "default reply" } },
  "delay": 0.6, "hold": 1.0,                        // seconds before the first line and after the last one
  "sound": "bell", "door": 0
}
```

Characters keep their position between scenes in the same setting. Give `x` again to move them, and they walk there. Back and next jumps rebuild the state for you.

### Poses and actions
- `pose`: `stand`, `walk` (walks in place, used with `scroll`), `smile`, `laugh`, `think`, `look`, `surprised`, `sad`, `open` (hands held out, giving away), `wave`.
- Character state: `seated` (sits on the home desk chair at x≈595), `hold` (`clock`, `watch`, `phone`, `book`, `cup`, `letter`, `key`, `flower`, or `null`), `face` (1 = right, -1 = left).
- Speaking characters get mouth movement and hand gestures automatically.
- Action keys for `events` and line `do`: `who`, `pose`, `seated`, `hold`, `face`, `to` (walk), `x` (teleport), `alpha` (0 to fade out, e.g. going through a door), `jump`, `thought`.
- World keys: `addProp`, `removeProp`, `door` (0–1 opens the street shop door), `freeze` and `unfreeze` (stop the desk clock), `sound` (`bell`, `pop`, `thump`), `camera`.

### Effects
| effect | what it does |
|---|---|
| `scroll` | street scrolls past while the character walks in place |
| `timelapse` | sky and lighting cycle through the day; clock hands spin |
| `montage` | activity cards (emails, meetings, social media, plans, work, TV) pop up around the main character as those words are spoken |
| `clockPulse`, `loudTick` | clocks glow and tick louder (tension) |
| `strange` | darkening vignette pulse, heartbeat thumps, glowing clock |
| `freeze` | the desk clock's second hand stops and the ticking falls silent |
| `secondsAway` | glowing "1s" particles drift away from the character |
| `floatingClocks`, `calendar`, `bokeh` | backgrounds for reflection scenes |

### Built-in clickable objects
- `street`: `st-window`, `st-sign`
- `shop`: `sh-wall`, `sh-gf`, `sh-reg` for clock shops; `sh-board`, `sh-case`, `sh-reg` otherwise
- `home`: `hm-window`, `hm-laptop`, `hm-clock` (only when a clock is on the desk)

### Layout cheat-sheet
- **Shop**: customer at x≈540 facing right. Shopkeeper at x≈900 facing left with `behind:true`. The counter covers x 730–1090.
- **Home**: the chair is at x≈595 (`seated:true`). The desk top is at y=450. Put desk props at x 740–980, y 450. The laptop is at about x 835.
- **Street**: the shop door is at x≈690. A walk-in is `from:-150, to:690`, then `{door:1}` and `{alpha:0}` events.
- **Reflection**: no characters. The narration is shown as large animated text.
