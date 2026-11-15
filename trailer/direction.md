# sortling trailer: direction sheet

34 s, 1920×1080, 60 fps. A quick feature walkthrough cut to one generated chiptune score (ElevenLabs
`music_v2_5`, plan `music/plan.json`, seed 22). Every frame is a pure function of time (`window.__seek(t)`
in `scene.html`); `build.mjs` renders it, `tools/mix.py` mixes the score with sound effects placed by the
same schedule.

## Audience and promise

Developers who live in a terminal and have a Downloads folder they're ashamed of. The film promises one
thing: a tiny wizard sorts your files, safely, from one Python file. It must work muted: big words carry it.

## What may not change

- The wizard's art: poses and heads from `assets/`, unedited, scaled smoothly (they're HD, not a strict grid).
- The real UI: menu titles, option rows, `Classify [###…]`, mood captions, `Plan for N files in …`,
  `Move the files now (y/N):`, `undo with:` lines are sortling 0.3.0's strings, from `sortling.py`.
- Numbers on screen add up: 1,284 files = docs 212 + screenshots 431 + photos 274 + memes 157 + files 146
  + _delete 38 + _duplicates 19 + _review 7.

## Palette (one accent: star gold)

| token | hex | use |
|---|---|---|
| ink | `#17152b` | night background |
| ink-2 | `#221f3d` | cards, surfaces |
| ink-3 | `#0e0d1c` | terminal body |
| line | `#34305c` | borders |
| cream | `#f6ecd6` | text on ink, title and end-card background |
| mute | `#a9a3c9` | secondary text on ink |
| mute-cream | `#6b6488` | secondary text on cream |
| gold | `#f6c445` | the accent: active step, the "!" , the undo underline |
| cyan | `#72d6e3` | terminal colour 36 (banner, selection) |
| red / blue / green / yellow / grey | `#e0473c` / `#2f74d0` / `#58a83e` / `#f2b630` / `#8b8fa3` | file kinds, from the art |

## Type

- Wordmark: Pixelify Sans 700, the i drawn as ı with a 9×9 pixel star.
- Display: Fredoka 600, tracking −0.02 em. 168 px (counts), 150 px (finale), 88–96 px (scene words).
- Pixel labels: Silkscreen 400, 26 px, tracking 0.12 em, uppercase.
- Terminal: JetBrains Mono 500/700, 20–24 px by shot, line-height 1.42.

## Motion

- Easing: reveals ease-out-expo `0.16,1,0.3,1`; entrances ease-out-quint `0.22,1,0.36,1`;
  moves ease-in-out-quart `0.76,0,0.24,1`; exits ease-in-expo `0.7,0,0.84,0`, 45% shorter than the entrance.
- Springs (closed form, damping ratio ζ): poses and cards ζ 0.55, ω 18 rad/s; the title slam ζ 0.6;
  folder bumps ζ 0.45. Position and scale may bounce; opacity never does.
- One hero move per shot. Secondary moves start 150 ms later at 60% of the travel. Ambient bob on the
  wizard: 1.5% of its height, 0.5 Hz, never stops.
- Beat grid: 120 BPM, 30 frames a beat. Cuts land on beats; the score's hits are measured, not assumed:
  drop 8.0 s, phrase breaks 20.0 / 23.5 / 26.0 / 28.0, final chord 30.0 (`tools/measure.py`).
- A sound effect's first peak lands one frame after its picture.
- Holds: 0.3 s a word + 0.5 s where a line must be read; the end card holds 4 s.
- Signature transition (used twice, nowhere else): an 8×8 Bayer pixel dissolve in 24 px blocks, 15 frames.

## Shot list

| t (s) | shot | hero move |
|---|---|---|
| 0.0–4.0 | **The mess.** `~/DOWNLOADS`, a count racing to 1,284; files rain into a pile; the overwhelmed pose | the pile grows |
| 0.0–4.0 (`?v=wake`) | **The nap.** Asleep on the boxes, breathing, z's drifting out of the art's own Zzz; `setup (3).dmg` lands on the hat at 2.0 (bonk, squash 5 frames), the wizard wakes buried (boing, hop); at 4.0 it vanishes in a puff | the bonk |
| 2.08–4.0 (`?v=wake`) | **The battle flash.** Two flashes (2.08, 2.18), striped bars in (2.23), a red-eyed close-up slammed in with shake over rotating focus lines, a `DOWNLOADS Lv99` plate, "A wild 1,284 FILES appeared!" typed in a dialogue box (2.5–3.7); the bars back out (3.7–4.0). The score ducks 7 dB under it | the close-up slam |
| 4.0–7.75 | **The magic.** The wizard pops in, wand up; five folders pop; every file arcs into its folder | files fly |
| 7.75–8.0 | dissolve to cream | |
| 8.0–10.5 | **Title** on the drop: the pixel wordmark slams, hero pops, tagline wipes in | wordmark slam |
| 10.5–13.0 | **One Python file.** `curl -O …`, `python3 sortling.py`, banner prints | typing |
| 13.0–17.5 | **Three questions**: What to tidy / How to sort / Which model, real menus | the gold step marker |
| 17.5–23.5 | **The face.** Six files, six reactions on the beat: meme, pet, duplicate, receipt, unsure, junk | the face |
| 23.5–26.0 | **Dry run.** The plan scrolls, `(y/N): y`, `✓ moved 1284 files`, the undo line | the undo underline |
| 26.0–28.5 | **⚡ fast · 🐢 thorough · ⚡🐢 hybrid** cards | cards land on 8ths |
| 28.5–29.75 | **all sorted!** with the success pose | pose pop |
| 29.75–30.0 | dissolve to cream | |
| 30.0–34.0 | **End card** on the final chord: wordmark, tagline, the `curl` line, github.com/carteakey/sortling | hold |

## Banned (named, extended after each render)

Glow, bloom, lens flares, any gradient, blurred drop shadows (shadows are hard: 0 8–10 px, no blur),
decorative ambient particles (sparkles only at the magic moments, ≤ 12 a burst; the wake variant's escape puff and the wand's burst share the 4.0 beat), everything fading in
at once, fade-and-slide-up on every element, centring everything, text that moves while it's read,
macOS traffic-light dots, more than 3 flashes a second.

Added after the renders: the figlet banner at display size (it reads spindly at 1080p; it stays in the terminal,
where sortling prints it, and the cards use a Pixelify Sans wordmark with the hat's star as the i's dot); an
empty first frame (the counter and a falling pile are on frame 0); counters that jump a file's worth at a time;
more than one short line of copy per card when a shot lasts 2.5 s.

## Generated material

- Score: ElevenLabs Music `music_v2_5`, seed 22 of plan v1 (`build/music/eleven-s22.wav`). Picked over
  four other ElevenLabs takes (drops at 5.6–16 s, vocal chops, a 96 BPM drift) and one Lyria RealTime
  take (20% percussive, sagged at 21–28 s).
- Thumbnails the wizard reacts to: Nano Banana Pro (`gemini-3-pro-image-preview`, AI Studio), with
  `assets/character-sheet.png` as the style reference. Prompts in `tools/thumbs.sh`.
