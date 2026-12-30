# Clean Split

A non-combat asteroid mining game set in our solar system. Free to play on macOS, then iPad and iPhone. Engine: Unreal 5.9. First playable: an opening film made in the engine, a first shift near Earth with Gunnel teaching, the sixteen-month voyage, then twenty-one jobs at Ceres for Rosa, which open the Drift, the Shade and the Deep Field and follow the numbers in Gunnel's log. They end with a claim form and one name to put on it. After that come five ships, 24 named rocks, a second yard, survey sales and the Works, five building projects of five stages each. Played with keys and mouse, a controller or touch.

- [Game design](docs/01-game-design.md): loops, rocks, hazards, story, decisions, crew
- [Progression and endgame](docs/02-progression-endgame.md): hull ladder, economy, months-long endgame
- [Look, technology, roadmap](docs/03-art-tech-roadmap.md): engine choice, destruction, gates, risks
- [The yard, rarity and loops](docs/06-yard-and-loops.md): factories, materials, discovery, defence, pacing results
- [Interface](docs/07-interface.md): how other space games do it, and the rules ours follows
- [Quality bar](docs/05-quality-bar.md): how we keep AI slop out, with `tools/slop_check.py`
- [Research](docs/04-research.md): what the genre teaches, with sources
- `bible/`: the illustrated design bible. Preview with `python3 -m http.server 8123 -d bible`
- `art/blender/`: scripts that build the models and maps; `art/renders/` holds real 3D renders of them
- `art/`: Codex concept renders, their prompts and `generate.py`

Images in `art/concepts/` are AI concepts. Images in `art/renders/` are Blender renders of our models. Neither is engine output, except `art/renders/unreal_look.png`, which is a screenshot of the packaged app.

The app is built into `Build/Mac/Clean Split.app`. `tools/play.sh hands` plays the game with a stand-in player that reads the prompts and presses real keys, sticks or glass (`HAND=keys|pad|touch`). iPhone and iPad layouts are tested on the Mac only, until the iOS platform files are added to the engine.

### Testing field supplies

Run `HAND=pad FROM=100 TO=104 OREX=-OreSupplyCheck tools/play.sh hands` after compiling. Repeat with `HAND=keys` and with `HAND=touch RES=1560x720`. This isolated flight stages six supplies, ice, hull damage and a strained seam. It checks consumption through the input bindings and captures both primer badges.

### Testing the campaign from a fresh save

After `tools/compile.sh`, run the keyboard pilot through the signed claim with

```sh
FROM=0 TO=200 LIMIT=5400 RES=960x540 OREX="-benchmark -fps=16 -OreInquiry -OreEarned -OreLimbs" tools/play.sh hands
```

Look for `earned campaign complete` and `done, 0 failed`. The pilot flies, cuts and collects cargo with the input system. It uses the paid rules functions for dock purchases, sales, yard placement and sail deliveries. It selects shared builds on the Charter page and signs for the city. The fixed time step makes this a progression check. Use a real-time run for frame timings.

For the full factory orders and real-time frame measurements, run

```sh
FROM=0 TO=200 LIMIT=1800 NOSHOT=1 RES=1280x720 EXEC="t.MaxFPS 60" OREX="-OreEarned -OreInquiry -OreFactory" tools/play.sh hands
python3 tools/campaign_stalls.py "$TMPDIR/overburden/hands-keys-1280x720-0.log"
```

The editor pilot starts a new save, takes normal job payments and plays the story flights. Between jobs it uses the pacing simulator to mine, return cargo, pay costs and run the yard on the same save. It cannot buy finished goods or submit a shared build. The pilot delivers each full bill and collects its fee in the Charter menu. Each `factory job` log entry gives the number of simulated material runs and cumulative estimated hours. Those trips run in batches, so the editor clock covers only the rendered playthrough. The frame report includes startup, film, fade and gameplay pauses over 50 ms. It lists the game-thread cost of each landing separately, including the rules, rock updates, cleanup and save. For a shorter replay of the room reveal and freight return, use `FROM=110 TO=112 OREX="-OreInquiry"` in the command above. This starts from a staged checkpoint. Leave screenshots off for timing runs.

Run `tools/earned_mac.sh "/Applications/Clean Split.app"` for the full packaged campaign. It prints the isolated report path before launch. The pilot flies every material trip and pays for shared builds. It checks the first furnace charge before the job payout and fails on emergency fuel, ore top-ups or rescues. The run uses offscreen rendering with sound disabled. Look for `hitch` in the report to locate frames over 50 ms after startup.

Run `FACTORY=1 tools/earned_mac.sh "/Applications/Clean Split.app"` to make all four orders in the yard. The pilot sells the parts from investigation replies, buys licences, places machines and queues the job materials. It holds Run Ahead during transit and varies release timing after the cue from the beacon job onward. Check the final production totals, full orders, releases and frame times in the report. Dock decisions use paid game transactions directly, so this run does not check menu navigation.

To measure the packaged Mac game without the editor, use the test pilot's wall-clock report. This example runs from the log card to the first mining site and exits while rock processing can still be active. Confirm the process exits successfully as well as checking the report. For the freight mission, change the range to 110 through 112.

```sh
tag="profile-$$-$(date +%s)"
"Build/Mac/Clean Split.app/Contents/MacOS/Overburden-Mac-Shipping" /Game/Maps/Play \
  -game -RenderOffscreen -ResX=1280 -ResY=720 -ForceRes -OrePlay -OreHand=keys \
  -OreFrom=21 -OreTo=100 -OreInquiry -OreNoShot -OreSave="$tag" -OreTag="$tag" \
  -OreSeed=4242 -nosound -unattended -nosplash &&
python3 tools/campaign_stalls.py "$HOME/Library/Containers/net.aieat.cleansplit/Data/Library/Application Support/Epic/Overburden/Saved/OreShots/play_keys$tag/play.txt"
```

For a standalone economy test, compile `tests/pacing.cpp` with `Game/Source/Overburden/Rules/Rules.cpp` under C++20 and run the executable with `factory 4242`. This route starts without Rosa's tutorial or job payments. The factory pilot pays for fuel, sells stored goods when short, and fails if a tow is needed. Run `python3 tests/factory_seeds.py /path/to/pacing > Build/factory-seeds.csv` to check seeds 1 through 100. The report gives trips per milestone and total simulated hours.

Prefix the seed command with `BACKER=1` for Water and Power, `BACKER=2` for the Cooperative or `BACKER=3` for Independent. The pilot signs after the beacon line and takes no early offers. Leave the variable unset for an unsigned run.

For a UI check, run `FROM=108 TO=200 HAND=keys RES=960x540 OREX=-OreBackerCheck tools/play.sh hands`. This separate test accepts Kent’s tip, supplies the beacon materials and checks that choosing a charter requires confirmation. The earned campaign ignores this fixture.

Run `blender -b --factory-startup --python-exit-code 1 -P tests/tether_motion.py -- out=/tmp/rig-test` to check that both ankles stay within reach through two pulls on Gunnel’s line.

## Building from this repository

You need a Mac, Unreal Engine 5.9 and Xcode. Compile with `tools/compile.sh`, then open `Game/Overburden.uproject`.

Some files are left out, so a fresh copy is not the whole game:

- **The 1903 flyer in the opening film.** Its pilot is shaped from Epic's mannequin, which cannot be shared here.
- **`assets/game/` and `assets/models/`.** These are exported models and maps, written again by the scripts in `art/blender/` and `tools/`. You need them only to run `tools/play.sh build`.

## Licence

Apache 2.0, see [LICENSE](LICENSE). [NOTICE](NOTICE) lists the exceptions.

### Mac releases

[Build a preview, sign a Mac App Store installer and prepare the listing](store/README.md).

### Flight and workshop regression checks

Run these from the repository root after `tools/compile.sh`.

```sh
clang++ -std=c++20 -O2 tests/field_yard.cpp Game/Source/Overburden/Rules/Rules.cpp -o /tmp/field-yard
/tmp/field-yard
clang++ -std=c++20 -O2 tests/mining.cpp Game/Source/Overburden/Rules/Rules.cpp -o /tmp/clean-mining
/tmp/clean-mining
clang++ -std=c++20 -O2 tests/steering.cpp Game/Source/Overburden/Rules/Rules.cpp -o /tmp/clean-steering
/tmp/clean-steering
FROM=104 TO=104 OREX="-OreShopCheck -benchmark -fps=24" RES=1440x900 tools/play.sh hands
FROM=8 TO=11 IN=10 EVERY=1 OREX="-OreGrip=hold -benchmark -fps=24" tools/play.sh hands
```

The field and yard test checks heat sharing across a common edge, idle and damaged machines, foam expiry and the Pelican bag limit. The mining test measures release timing at 24, 60 and 120 fps and checks ice loss through docking. The steering test compares an empty and full hold on each playable hull. The workshop pilot opens the first available Fleet list, switches between equipment and hulls, then supplies the purchase materials for a Heron. It checks ship swaps and wheel input beyond both ends of the market list. The last replay captures Gunnel cutting the line. The pilot script mutes audio, so check the recording separately with sound enabled.
