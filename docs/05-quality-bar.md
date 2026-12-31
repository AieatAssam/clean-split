# Quality bar: no AI slop

**Aim:** work that is specific, correct and finished. This is about quality, not hiding how it was made. If AI-made content ships to players, we disclose it where the store asks.

**Fail one line and the asset, screen or text goes back.** `python3 tools/slop_check.py` covers the lines marked *auto*. A person checks the rest. The checker reads quoted strings in the game’s C++ source, including the rule tables. It ignores comments. Run `python3 -m unittest discover -s tests` after changing its patterns.

For each screen, ask what the player can decide from the text. A delivery page should show the cargo, shortfall and payout. Remove sentences that repeat the heading or describe the button below. In a scene, keep details that tell us what happened or what the speaker cares about. Check subtitles against the recording before editing spoken lines.

## Assets and textures

| Signal | Test | From gate |
|---|---|---|
| Placeholder AI art left in a release. [Crimson Desert](https://www.engadget.com/gaming/crimson-desert-developer-apologizes-and-promises-to-replace-ai-generated-art-183716439.html) had to apologise for this | *auto* Every file in the game's Content folder is listed in `art/manifest.csv` with source, tool, licence and status. A release build fails on anything not `final` | 0 |
| Concept images used as game art | *auto* Nothing from `art/concepts` or `art/rejected` is in Content. Unreal repacks files on import, so this relies on an honest `source` entry in the manifest | 0 |
| [Lighting baked into the colour texture](https://gamedeveloper.com/art/how-devs-can-spot-ai-generated-3d-models) | *auto* for uneven brightness across the tile. By eye: turn the sun a full circle; no painted shadow stays put | 0 |
| Visible seams or repeats | *auto* for seams. By eye: tile 4 by 4 at play distance; no stone is recognisable twice | 0 |
| Flat, plastic surfaces | Real height, normal, roughness and metal maps, compared with a photo of the real material | 0 |
| [Fused, featureless meshes, jumbled UVs, wasteful triangle counts](https://gamedeveloper.com/art/how-devs-can-spot-ai-generated-3d-models) | Written triangle budget, clean UVs, separate moving parts. No raw image-to-3D output | 0 |
| Random detail with no purpose | Point at any part of a ship and say what it does. If nobody can, delete it | 0 |
| Garbled lettering | All signs, labels and decals are typeset by hand. Never generated as pixels | 0 |

**Codex images** are allowed as concept art and as raw material for a texture. They never ship as they come out: every shipped map is rebuilt, corrected and tested. Prefer free scans and NASA or USGS data for real places.

## Space that behaves like space

These are the faults we found in our own concept frames.

| Signal | Test |
|---|---|
| Smoke, mist or swirling dust | Loose material is solid grains on straight paths |
| Visible beams and light shafts | None in vacuum. A cutting beam shows only at the rock and in debris crossing it |
| Things hanging or pouring | No dangling charms, open mugs or loose cloth in free fall |
| Pretty but false materials | Compare with photos. Broken meteorite iron is torn and dull; its crystal pattern shows only when cut, polished and etched |
| Evenly spaced, equal chunks | One break gives unequal pieces along an uneven plane |
| Amber glow on everything | Colour comes from a named source. White work lamps by default |
| Same hero angle every time | No two store or trailer shots share a camera angle |

## Unreal defaults

This list is our own judgment.

- Set exposure, bloom, flare, vignette, motion blur and tone mapping ourselves, and record the values. Start with flare, vignette and motion blur off.
- No template level, Starter Content, default sky, default font, default icon or splash screen.
- Fast debris on black is the worst case for ghosting. Check it frame by frame.
- No purple or cyan glow, glass panels or gradient buttons in the interface.
- Every action has its own sound, camera response and failure response.

### What the game ships with

Chosen side by side on 25 December 2026. The values live in `tools/build_play.py` and `Game/Config/DefaultEngine.ini`.

| Setting | Value | Why |
|---|---|---|
| Sun | 9.5, slightly warm, disc 0.24° wide, four shadow cascades to 220 m | One hard light, as in vacuum |
| Light off the planet | 0.22, near neutral | Dark sides stay readable. It casts shadows, or it would light cracks from inside the rock |
| Exposure | Manual, 0 | Never drifts when the Sun comes into view |
| Contrast | 1.12, with Unreal's own filmic curve | Deeper blacks without crushing the rock |
| Bloom, flare, vignette, motion blur, film grain | 0 in play | Only the opening film uses a little of some of these |
| Contact shadows | Off | They speckled the crane |
| Soft-edged shadows | Off | 2 to 4 ms a frame for little gain |
| Edge smoothing | Temporal (TAA), drawn at 80% size | Unreal's costlier smoothing (TSR) could not hold 60 frames a second in the late yard. The film still uses it |

## Names, story and text

| Signal | Test |
|---|---|
| [Stock AI names such as Elara Voss and Aris Thorne](https://maxread.substack.com/p/who-is-elara-voss) | *auto* Banned list |
| One surname from each continent, each with a job and a cute quirk | Names come from who settled the place (below) |
| Grand names for ordinary things | Companies sound like companies. Rocks have catalogue numbers and rude nicknames |
| [Stock phrasing: "testament to", "not just X but Y", groups of three](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) | *auto* Fails on clusters, not on one word |
| Speeches that explain the theme | Read it aloud. People at work talk about work |
| Synthetic voices | None without the owner's explicit decision |

**Who settled Ceres.** The first crews were contract miners from Kiruna in Sweden, Antofagasta in Chile and Jharkhand in India. Most families still carry those names. Newcomers are the exception and people remark on it.

## Honest shop window

- Screenshots and trailers are captured from the running game. Concept art is never shown as gameplay.
- [Steam requires disclosure](https://partner.steamgames.com/doc/gettingstarted/contentsurvey) of AI-made art, sound, story or translation that ships. The manifest is the record we answer from.
- Apple [rejects placeholder content](https://developer.apple.com/app-store/review/guidelines/) and misleading marketing.

## Sign-off at every gate

1. `python3 tools/slop_check.py` passes, and `--release` before any public build.
2. Engine captures sit beside **real reference photos**: Bennu and Ryugu surfaces, ISS and Apollo hardware in hard sun, broken iron meteorites. Concept frames guide composition only.
3. The owner looks at the captures and says yes. We cannot judge our own work reliably.
4. Someone who has not seen the game plays it and is asked, "What looks or feels cheap?"

No check can promise that nobody will ever call something slop. These catch the known causes before players do.

### Voyage frame timing, Mac 0.30

Run `FROM=8 TO=100 NOSHOT=1 RES=1280x720 tools/play.sh hands` without a fixed frame rate or another running game instance. Check both the pilot summary and the engine's `OREPAUSE` events. The pilot samples only part of the sequence.

The development run at ad0d0bd passed with 6,041 sampled frames, an 8.5 ms median and a 9.3 ms 99th percentile. No pause was logged on the ownership papers. The render thread still took 322 ms on a 338 ms frame at voyage start and 305 ms on arrival under the fade. Recheck both transitions in the shipping app before closing the stall issue.

### Investigation routes

Run `FROM=0 TO=200 RES=1280x720 OREX="-benchmark -fps=24 -OreInquiry" tools/play.sh hands` with a fresh pilot save. Add `-OreReverse` inside OREX for the other replies. The pilot supplies missing materials for some jobs. Use the pacing tests for the cost of earning them.

Check each question and answer capture. Both replies must show what the player receives and the deadline. A shipment that completes the first material on the current order brings a second report. A new interview should remember the preceding decision. The pilot signs for the city or Water and Power, then opens the archive to check the outcome. The ordinary pilot leaves correspondence alone.

The rules tests cover all sixteen reply combinations with each of the three water holders, including a save and reload after each answer. They also check incomplete deliveries, malformed records and attempts to claim a reward twice.

### Packaged factory route on Mac

Seed 4242, Shipping, 1280 × 720 offscreen, audio disabled. Each run started with an empty save and ended with a signed claim. The pilot supplied four full orders, launched the sail and installed the rig without a rescue, emergency fuel or ore top-up. Times below use the game clock. The frame counters use wall time.

| Build | Trips | Time | Clean / attempts | Flight frames over 50 ms | Dock | Film | Fade |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 26123009 | 47 | 73m 22s | 120 / 151 | 28 | 2 | 6 | 1 |
| 26123010 | 40 | 61m 17s | 122 / 143 | 67 | 1 | 12 | 0 |
| 26123011 | 43 | 66m 30s | 117 / 141 | 87 | 15 | 8 | 0 |
| 26123013 | 35 | 50m 34s | 137 / 137 | 66 | 3 | 7 | 0 |

Build 26123013 reached the Drift on trip 6 and the repair dock order on trip 14. The pilot waits 70–158 ms after its release cue. Use the separate 250 ms reaction check at 24, 30, 60 and 120 fps for ordinary cuts. The 100-seed factory benchmark uses a different route. With earned starter fees and ore reservations it reached the Drift in 9–13 trips, median 11.

| Scene | Frames | p99 (ms) | Worst (ms) |
| --- | ---: | ---: | ---: |
| Startup | 59 | 143.9 | 143.9 |
| Film | 19,435 | 16.5 | 144.6 |
| Dock | 34,090 | 16.3 | 126.5 |
| Flight | 274,701 | 16.5 | 619.4 |

Flight frames over 50 ms stayed near 24 per 100,000 across both builds. The worst cluster on 26123013 occurred during the second consecutive trip to site 42 on the Mirror order. Frame 285830 took 619.4 ms with 3.0 ms game, 267.9 ms render and 11.8 ms GPU samples. Those counters can refer to different pipeline stages. Keep screenshots and Instruments captures out of the wall-time comparison.

A separate run with Instruments finished in 37 trips with 128 clean releases and one burst. The second and third visits to site 42 ended before the seventh strain sample. A five-second Metal System Trace on the following Mirror leg at site 56 recorded 3,886,399,488 bytes allocated throughout, a longest GPU interval of 6.7 ms and a longest command-buffer submission of 110.7 ms. This trace does not establish the cause of the site 42 stall. On the next capture, trigger when the pilot arrives at the site and align frame timestamps with Instruments.

### Mac build 26123102

Both real-time Shipping runs used the same seed and offscreen settings above. Both signed the claim with four unshared orders and no assistance. Neither passed the frame budget.

| Run | Trips | Clean | Flight frames | Over 50 ms | p99 | Worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Packaged | 38 | 138/139 | 210,850 | 2,683 | 55.3 ms | 4,000.1 ms |
| Installed | 34 | 123/126 | 205,175 | 2,253 | 53.2 ms | 4,504.8 ms |

On the installed run, the longest pause occurred at site 0 on job 12. The Mirror order had 317 flight frames over 50 ms, peaking at 1,540 ms at site 20 with the cutter off. Dock and film had 210 and 254 frames over 50 ms respectively. The Mac's one-minute load average exceeded 300 during testing. Repeat both builds under matched load before attributing the difference to the game.

The installed run updated 446.2 dust and pebble slots per flight frame on average, down from 1,480. On 11.4% of frames it updated none. Burst preparation now uses two outer workers during play and stops scheduling pieces when the cut is discarded. Frame reports include elapsed wall time, site, cutter state, completed cuts and slot count.

Before these changes a six-second Metal System Trace on trip 33 at site 42 during the Mirror order recorded 3,879,534,592 bytes allocated throughout. The longest GPU interval was 2.55 ms, the longest application submission 15.35 ms and the longest gap between submissions 105.18 ms. A separate CPU sample during job 17 caught mesh winding tests across workers and drawable waits on the RHI thread. The trace did not capture the multi-second pauses.

Keep Metal's default presentation path. The intermediate back buffer experiment on 26123101 reached 56.2 GiB of resident IOSurfaces during offscreen playback and was stopped. Two-minute samples of the replacement process stayed below 7 GiB through the packaged campaign.

### Earlier measurements

Build 26123011 recorded p99 frame times of 16.4 ms in flight, 16.3 ms at dock and 16.2 ms in film. The worst dock frame took 463.6 ms during the Mirror job, including a 228.5 ms render thread sample. Capture a Metal trace around the last delivery legs and the earlier sail job before attributing the stalls to a particular rendering operation. Restoring the earlier rock worker settings did not consistently reduce the hitch count.
