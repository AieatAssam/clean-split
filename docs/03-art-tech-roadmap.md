# Look, technology and roadmap

## What makes it look AAA

Space helps us: most of the frame is black, there is one key light and few objects. Spend everything on a few hero assets instead of spreading it thin.

1. **One sun, no fill.** Hard shadows, physical light units, auto-exposure that blinds you leaving shadow. Stars fade when a bright rock fills the view.
2. **Sunlight falls with distance.** Relative to Earth: about 13% at Ceres, 4% at Jupiter, 1% at Saturn. Your floodlights matter more the further out you go.
3. **Scale by contrast.** Always keep something human-sized near something enormous. Leave at least half of an open-space frame empty.
4. **No movie asteroid fields.** Real belts are empty. A rock is a destination. Saturn's rings and debris you made are the dense exceptions.
5. **Cold outside, warm inside.** Space is neutral and nearly colourless. Colour, voices and music come from places people live, and each has a visible source.
6. **Sound follows contact.** Outside is silent. You hear what travels through the hull: the beam's hum, gravel ticking, the crack arriving through the arm.
7. **Dust has no air.** Particles fly straight and never billow or swirl.

### Making distance felt without boredom

Transit takes 2 to 6 minutes of real time with time compression: burn, flip, coast, arrive. The destination starts as a point and takes up the sky. On the way you repair, refine, read assays, talk to crew or listen to Gunnel's log. Routes you have already flown can be skipped. Messages from Ceres to Earth arrive with real light delay, roughly 13 to 33 minutes each way.

## Engine: Unreal Engine 5.9

**Rules from the brief:** the latest release only, nothing deprecated, free to build and free to play, runs on macOS, and iPad and iPhone if possible.

| | Unreal 5.9 | Unity 6 | Godot 4.8 |
|---|---|---|---|
| Deprecation | Current release | HDRP ruled out: [deprecated from Unity 7.0](https://discussions.unity.com/t/the-path-to-a-single-render-pipeline-in-unity-7/1737908). URP is safe but in 6.6 [lacks volumetric fog, screen-space reflections and real-time area lights](https://docs.unity.com/en-us/engine/6000.6/manual/render-pipelines/choose-a-render-pipeline/feature-comparison) | Current release |
| Look on Mac | Strongest: Lumen software ray tracing; [Nanite and virtual shadow maps in beta](https://dev.epicgames.com/documentation/unreal-engine/macos-development-requirements-for-unreal-engine) | Good with URP, more built by hand | Good, more built by hand |
| Breaking rock | Chaos geometry collections built in | Build our own | Build our own on Jolt |
| iPad and iPhone | Yes, but [no Lumen](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-lumen-global-illumination-on-mobile-in-unreal-engine), and Nanite is not listed as supported | Yes | Yes |
| Cost for a free game | None: [no seat fee under $10M revenue; 5% royalty only past $1M per product](https://www.unrealengine.com/news/whats-changing-in-the-unreal-engine-eula-with-5-9) | Free tier | Free |

**Fallback: Godot 4.8**, if Unreal will not package on this Mac, will not fit on the disk, or misses the frame-rate gate.

### Rules for using Unreal

- **Beta and experimental features are optional extras.** The game must look right without Nanite, virtual shadow maps or MegaLights. MegaLights on Mac is experimental, so it stays off.
- **No legacy ray-traced shadows.** Unreal 5.9 deprecates them. Treat every deprecation warning in our own code as an error.
- **One look, two paths.** Space needs one hard sun and almost no bounced light, so direct lighting carries most scenes on both Mac and iPad. Lumen improves cabins and habitats on Mac; iPad uses baked light there.
- **iPad budgets from day one:** ordinary mesh detail levels, fewer live fragments, 44-point touch targets, twin-stick and controller input.

### Known risks on this Mac

- It runs macOS 27.2.1 and Xcode 27.3. The installed 5.9.0 SDK file accepts Xcode 15.2 to 27.9, and a blank project opens and closes cleanly from the command line. Packaging works too, once Apple's Metal Toolchain is installed (`xcodebuild -downloadComponent MetalToolchain`). Unreal 5.8 [failed at this step with Xcode 27](https://forums.unrealengine.com/t/ue5-8-unable-to-build-game-on-macos-27/2746676); 5.9 does not.
- It has 24 GB of memory. Epic lists 16 GB as the minimum and 32 GB as recommended.
- Disk space is tight. Install without debug symbols or extra platforms, and add iOS later.
- Xcode's Metal Toolchain component is not installed yet and will probably be needed.

### What stays free, and what does not

Making the game and running it on your own Mac, iPad and iPhone is free. A free Apple account limits this to [3 devices, with builds expiring after 7 days](https://developer.apple.com/support/compare-memberships/). Putting it on the App Store or TestFlight, or notarizing a Mac download so it opens without a security warning, needs the [Apple Developer Program at 99 USD a year](https://developer.apple.com/programs/enroll/), even for a free game. Nothing needs paying until release.

## How the rock breaks

1. **Author.** Asteroids are built in Blender as high-detail shells with interior material volumes: class, density, planes, voids, ore bodies.
2. **Pre-fracture in a hierarchy.** Slabs, then boulders, then cobbles. Interior faces carry their own crystal and metal materials.
3. **Simulate strain, not geometry.** A graph links chunks. Heat, wedges and charges add strain to links. Links break along weak planes, so cracks follow what the sounding showed.
4. **Swap on break.** Decals and emissive cracks lead, then the joined mesh is replaced by chunks that inherit spin and momentum.
5. **Cap the physics.** Start with a budget of about 300 active rigid bodies. Small pieces become GPU particles, and settled debris merges back.
6. **Beam cutting.** A depth mask on the surface hides the shell and shows the molten seam. True mesh cutting happens only when a cut completes.

**In Unreal.** Chaos geometry collections hold the hierarchy, anchored and released by our own strain graph. Niagara handles dust and gravel.

**World layout.** Each mining site is its own space centred on the origin. Planets, rings and the sun live in a separate scaled far layer. Transit is the join. This avoids giant coordinates entirely.

## Codex image pipeline

Good for concept frames and as raw material for textures. Nothing ships as generated: see the [quality bar](05-quality-bar.md).

For each surface: start from a free scan or a generated colour picture, remove any painted light, make it tile, build height, normal, roughness and metal maps, then turn the sun around it in engine. Hero ships are modelled in Blender. On the Wren, turn the dark tube cluster behind the cabin into clearly readable cameras or thrusters, so nothing looks like a gun. Lettering is typeset by hand. Real planets and moons start from NASA and USGS maps.

`art/generate.py` reproduces every render here, with prompts saved in `art/prompts/`. Steam requires disclosure when AI-generated content is seen by players, so keep that record.

### Built so far

| Step | Script | Result |
|---|---|---|
| Colour sources from Codex | `art/generate.py` | `art/concepts/src-*`, `tex-*` |
| Tileable colour, height, normal, roughness, metal | `art/blender/maps.py` | `assets/tex/` |
| Split asteroid, about 3 million points | `art/blender/asteroid.py` | `assets/models/asteroid.blend` |
| The Wren, high-detail master | `art/blender/wren.py` | `assets/models/wren.blend` |
| Rock as two 60,000-triangle meshes with 4K maps | `art/blender/bake.py` | `assets/game/` |
| Ship and rock in one frame | `art/blender/look.py` | `art/renders/look.png` |
| Wren as ten parts, jointed arms, 320,000 triangles | `art/blender/wren_game.py` | `assets/game/` |
| Loose stones: 137 detailed, 9,763 light | `art/blender/stones.py` | `assets/game/` |
| Unreal scene, screenshot, frame times | `tools/look.sh` | `Game/`, `art/renders/unreal_look.png` |
| Source record for every game file | `tools/manifest.py` | `art/manifest.csv` |

### First measurements (packaged Development app, base M5, 1920x1080, one static view)

| Render scale | Typical frame | Rate |
|---|---|---|
| As shipped, no override | 10.9 ms | about 92 fps |
| 75%, upscaled | 12.5 to 12.9 ms | about 78 fps |
| 100% | 17.6 to 18.6 ms | about 55 fps |

The as-shipped app is faster than the 75% run, so it is rendering below 75%: the `r.ScreenPercentage=75` line in the project settings is not taking effect. Find the real value and set it on purpose. One run hitched up to 58 ms; it was the first after packaging and also took a screenshot. Four later runs did not hitch. Nothing moves in this scene yet, so expect these numbers to drop once rock breaks and debris flies.

### Playing the game (finished app, base M5, 1920x1080, 24 December 2026)

| Where | Typical frame | Graphics chip |
|---|---|---|
| At a rock, first jobs | 14 ms | 11 to 18 ms |
| Late yard, all screens | 18 ms | 17 to 19 ms |

More than half of each frame went on edge smoothing, because Unreal's highest setting keeps its history at four times the screen's pixels. `r.TSR.History.ScreenPercentage=100` took the same test from 15.1 to 12.0 ms with no visible change. Measure with `-OrePlay -OreNoShot -OreTime`, which also logs every frame over 40 ms.

**Not settled:** about one frame in a hundred takes 60 to 75 ms, waiting while frames are handed to the graphics chip. Other programs were using most of the processor during every measurement, so repeat it on a quiet Mac before changing anything.

Settings that mattered: Nanite, virtual shadow maps, hardware ray tracing and MegaLights stay off. Virtual shadow maps gave crisper handrail shadows but cost about 3 ms. Hero textures do not stream, because the streamer left them blurred. Materials on instanced stones need the instancing flag or Unreal draws its grey default.

Known faults: the handrail shadow on the cabin is a smudge, one upper arm is lost in shadow, and the Wren has no lettering.

## Roadmap by gates

Dates are left out on purpose: team size and budget are not set. Each gate has to pass before the next begins, and every gate includes the [quality bar](05-quality-bar.md) sign-off.

| Gate | Build | Pass when |
|---|---|---|
| 0. Look | One rock, the Wren, one sun, one crack, in engine | Beside real photos of Bennu, ISS hardware and broken iron meteorites it holds up, the owner signs it off, and it runs at 60 fps with upscaling on this M5 Mac. An empty project must also package and launch as a Mac app |
| 1. Verb | Sound, crack, catch on three rock classes, no economy. Same build running on an iPad | Testers ask for another rock after 30 minutes |
| 2. Slice | Cold open, Ceres dock, Wren to Heron, margin, two hazards | Testers finish 3 hours and explain margin in their own words |
| 3. Loop | Tiers 1 to 3, six rock classes, market, one patron path | 20 hours stay fresh; early access is a real option |
| 4. World | Full story, all regions, Albatross, first Work | The campaign can be finished |
| 5. Long tail | Roc, Deep Field, Named Rocks, Weekly Rock, generations | Testers past 100 hours still set their own goals |

### Cut list, in order

1. Multiplayer beyond the Weekly Rock boards. The game is designed solo.
2. Walkable habitats. Start with approach, docking and one interior vista.
3. Two of the five Works, then two of the four generation spines.
4. Roc-scale capture as free play; keep it as staged operations.

**Never cut:** the crack, hull sound, the margin dial, or the approach to Ceres.

## Biggest risks

| Risk | Answer |
|---|---|
| Cracking is pretty but shallow | Gate 1 has no economy, so the verb must stand alone |
| AAA look on an indie budget | Seven hulls, six rock families, few harbours, all at hero quality |
| Scope of the endgame | It reuses the same rocks and tools; nothing in gates 0 to 3 depends on it |
| Exovia, a non-combat asteroid mining sim, planned for 2027 | Different promise: skilled fracture, a story, a lived-in solar system. Play its free demo |
| Long grind | Every hull price is a count of sorties. If a gap drags, cut the price |
