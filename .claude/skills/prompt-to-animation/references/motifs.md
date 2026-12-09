# Motif library

Each scene shows up to 3 motifs. Forced `[tags]` come first, then keywords in the order they appear. When nothing matches, the `abstract` motif (floating geometric shapes) is used. Plurals and the -s, -es, -ing, -ed and -y forms of a trigger also match.

| Motif | Visual | Example trigger words |
|---|---|---|
| `stars` ✨ | twinkling starfield + shooting stars | star, galaxy, space, night, dream, wish, planet |
| `rain` 🌧 | drifting clouds, rain streaks, splashes | rain, storm, cry, tear, umbrella, gray |
| `snow` ❄️ | swaying snowflakes, snowy ground | snow, winter, cold, ice, frozen, christmas |
| `fire` 🔥 | flickering flame wall + rising embers | fire, burn, flame, hot, passion, dragon |
| `ocean` 🌊 | layered moving waves | ocean, sea, wave, water, beach, river, boat |
| `sun` ☀️ | glowing sun with rotating, pulsing rays | sun, morning, sunrise, summer, bright, warm |
| `moon` 🌙 | glowing cratered moon | moon, midnight, sleep, quiet |
| `hearts` ❤️ | floating, beating hearts | love, heart, kiss, friend, together, lonely |
| `rocket` 🚀 | rocket launch with flame and smoke trail | rocket, launch, soar, startup, mission, future |
| `tree` 🌳 | fractal trees that grow and sway | tree, forest, grow, nature, plant, seed |
| `city` 🏙 | two-layer skyline, flickering windows | city, building, street, office, business |
| `music` 🎵 | beat-reactive equalizer + floating notes | music, song, sing, dance, beat, party |
| `idea` 💡 | pulsing light bulb with rays | idea, think, brain, learn, creative, imagine, ai |
| `money` 💰 | spinning falling coins | money, gold, rich, coin, profit, treasure |
| `clock` ⏰ | ticking clock with fast hands | time, clock, hour, wait, deadline, tomorrow |
| `birds` 🕊 | flock of flapping birds | bird, freedom, free, wing, sky, fly |
| `flowers` 🌸 | flowers that grow and bloom | flower, bloom, spring, rose, blossom |
| `lightning` ⚡ | bolts, screen flash, camera shake, thunder | lightning, thunder, power, energy, electric, fast |
| `mountain` ⛰ | layered snow-capped mountain range | mountain, climb, peak, adventure, journey |
| `abstract` 🔷 | floating geometric shapes (fallback) | (none) |

## Moods

A mood is picked per scene from word sentiment ("!" adds energy) or set with a `[mood]` tag. It sets the palette (unless a fixed `--theme` is used), the soundtrack chord, the text-motion mix and whether a beat plays.

| Mood | Palette | Chord | Text motion mix | Beat |
|---|---|---|---|---|
| `joy` | purple → rose → peach | C major | pop, wave, drop | yes |
| `energy` | deep violet → magenta | E power | pop, glitch, drop, spin | yes (faster) |
| `calm` | teal blues | Fmaj7 | rise, zoom, wave | no |
| `sad` | midnight indigo | A minor | typewriter, rise, zoom | no |
| `neutral` | slate blue | Dsus2 | rise, pop, zoom, wave | no |
