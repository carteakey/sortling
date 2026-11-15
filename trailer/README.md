# sortling trailer

A 34-second walkthrough, made in code: `scene.html` draws every frame as a pure function of time
(`window.__seek(t)`), headless Chromium renders it, and `tools/mix.py` mixes a generated chiptune score with
sound effects synthesised from the scene's own event list. The look and the numbers are in
[direction.md](direction.md).

It lives in `trailer/` in this repository and reads sortling's art from the checkout above it (`build.mjs`
serves the repo root, so the scene's `/assets/` paths resolve; set `SORTLING` if the trailer is checked out
elsewhere). The finished cut is committed to sortling as `assets/trailer.mp4`. The tooling is borrowed from
`~/repos/k-squared` (Playwright, the Python venv, the Gemini helpers), found through `K2`.

## Rebuild

```bash
node build.mjs --at 2,8.5,19,31            # stills to look at -> build/stills/
node build.mjs                              # frames -> build/video.mp4 (5 workers, ~2 min) and build/sfx.json
~/repos/k-squared/.venv/bin/python tools/mix.py --stems   # score + effects -> build/mix.wav (-14 LUFS)
node build.mjs --mux                        # -> build/sortling-trailer.mp4
```

**The wake variant, the one in sortling's `assets/trailer.mp4`** (PLAN.md's original opening: the wizard naps while
the pile grows; a file bonks it at 2.0 into a battle-screen flash: two flashes, striped bars, a red-eyed close-up,
"A wild 1,284 FILES appeared!"; the bars sweep out and it vanishes in a puff at 4.0 and reappears, wand up).
Everything after 4 s is the same cut; every output gets `-wake`:

```bash
node build.mjs --variant wake
~/repos/k-squared/.venv/bin/python tools/mix.py --sfx build/sfx-wake.json --out build/mix-wake.wav
node build.mjs --variant wake --mux        # -> build/sortling-trailer-wake.mp4
```

The repo copy is that master re-encoded at CRF 20 (9.0 MB, SSIM 0.998 against the master):
`ffmpeg -i build/sortling-trailer-wake.mp4 -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -c:a copy -movflags +faststart ../assets/trailer.mp4`.

Open `scene.html` through any static server at the repo root (`/trailer/scene.html`) to scrub it live;
`?t=19` jumps to a moment.

## Outputs (`build/`, not committed)

| file | what |
|---|---|
| `sortling-trailer.mp4` | the master: 1920×1080, 60 fps, 34.0 s, −14.1 LUFS, −1.9 dBTP |
| `sortling-trailer-wake.mp4` | the wake variant (the committed one): same format, −14.08 LUFS, −2.08 dBTP |
| `readme-loop.gif` / `.mp4` | the six face reactions (17.55–23.5 s), 640 px GIF 0.9 MB / 960 px MP4 0.3 MB |
| `poster.png`, `social-preview.png` | the title frame, 1920×1080 and GitHub's 1280×640 |

## Generated material

- **Score:** `music/eleven-s22.flac`, from `tools/music.py` (ElevenLabs Music, `music_v2_5`), plan `music/plan.json`,
  seed 22. Kept in the repo because re-running gives a different take; the picture is cut to this one's measured
  hits (`tools/measure.py`).
- **Thumbnails** in `media/`: `tools/thumbs.sh` (Nano Banana Pro on AI Studio, the character sheet as
  the style reference).
- **The red-eyed head** (`media/head-awake.png`): `tools/redeyes.py` repaints the eyes of sortling's
  `head-angry.png`.
- **Fonts** in `fonts/`: Fredoka, Silkscreen, Pixelify Sans, JetBrains Mono, all SIL Open Font License,
  from Google Fonts.

## Checked on the battle flash (2026-10-17)

- The current cut is unchanged by it: the same sound events, and its mix differs by 0.0.
- The battle sting peaks at −15.3 LUFS momentary, under the drop's −13.1 (it was −11.8 before a 4–5 dB trim).
- Two flashes in 0.15 s: under the direction sheet's 3-a-second limit.
- A watching pass, asked a neutral question, named the convention itself ("classic Pokémon wild battle
  encounter") and said it lands.

## Checked on cut 3 (2026-10-14)

- The wake variant leaves the cut alone: 7 stills across 0–5 s pixel-identical and the same sound list, before
  and after adding it. Its bonk's first peak lands 17 ms after the hit on screen; a watching pass described
  "sleeps peacefully… wakes up with wide, shocked eyes" unprompted.
- Sync in the decoded MP4: beats land 15 ms after each cut (one frame); every planned cut changes on its frame.
- Loudness: −14.08 LUFS, true peak −1.94 dBTP; phone band (200 Hz–6 kHz) −16.8 LUFS.
- Effects against the score, first 60 ms: reactions about +3 dB, menu select +2, cards +5, ticks −5
  (cut 1 had the UI sounds 12–18 dB under the score).
- A watching pass (Gemini, AI Studio) scored cut 1 8.2/10. Its three clipping claims were refuted at full
  size (it sampled mid-wipe frames); its density note on the mode cards held, and they were cut to one line each.
