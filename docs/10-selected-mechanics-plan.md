# Phased design plan: selected Compendium mechanics

Implementation plan for the eight selected paired mechanics from [09-compendium-mechanics.md](09-compendium-mechanics.md): **#1, #3, #5, #7, #8, #10, #11, and #15**.

No code changes are part of this document. It defines the rules contract, data layout, save lines, UI/3D touchpoints, synergies, edge cases, and verification steps so each phase can be built and verified independently once the current workspace branch is clean.

---

## 1. Architecture contract and pacing invariants

Every phase follows the existing *Clean Split* engineering conventions:

- **Rules first, pure C++20.** All game math, state, and balance constants live under `Game/Source/Overburden/Rules/` (`Data.h`, `Rules.h`, `Rules.cpp`, plus new focused headers such as `Backers.h` matching `Inquiry.h`). No Unreal types inside `Rules/`.
- **Single source of truth for state.** Everything that must persist lives inside `ob::State`. Ephemeral per-tick display fields (`bonusRate`, `note`, active tether line) are recomputed or reset cleanly on dock/load.
- **Backwards-compatible named-line saves.** Append to enums only; emit new `Save()` lines only when non-default/active so existing saves load unchanged and round-trip cleanly in `LoadState()`.
- **Feature gates in `Data.h`.** Follow `AukReady`, `TernReady`, `PelicanReady`, `WorksReady`, and `WaysReady`:
  ```cpp
  constexpr bool PrimesReady = false;        // Phase A, #1
  constexpr bool FieldCounterReady = false;  // Phase A, #5
  constexpr bool YardSymbiosisReady = false; // Phase B, #7
  constexpr bool TeardownReady = false;      // Phase B, #8
  constexpr bool VariantsReady = false;      // Phase C, #10
  constexpr bool RiggingReady = false;       // Phase C, #3
  constexpr bool BackersReady = false;       // Phase D, #15
  constexpr bool HiredFleetReady = false;    // Phase D, #11
  ```
  Flip each gate on only after its rules tests, 300-hour pacing runs, and Slate/3D presentation pass.
- **Non-negotiable design constraints.** Strictly non-combat, no RNG gear grinding, no FOMO timers or daily streaks, grounded industrial prose passing `python3 tools/slop_check.py`, and full keyboard/mouse, controller, iPad, and phone layout parity per [07-interface.md](07-interface.md).

### Pacing invariants (checked in `tests/pacing.cpp`)
1. A yard left running alone earns `0 cr/h` (no passive runaway).
2. Careful manual cutting beats automated and careless play by at least **15%** (today care pays 19% more than carelessness).
3. Every unlock and part remains reachable from raw rock alone.
4. No wait longer than **3 hours** of simulated time before hour 300 across the 11 tuning yards and 44 wide yards.

---

## 2. Phase roadmap and dependency order

| Phase | Systems | Why this order | Primary files |
|---|---|---|---|
| **A** | `#1` Primed fracture chemistry + `#5` Active field countermeasures | Lowest save/schema impact; turns existing 6 supplies and Skimmers into active sortie verbs right away | `Rules/Data.h`, `Rules/Rules.h`, `Rules/Rules.cpp`, `Ore.h`, `Ore.cpp`, `Screen.cpp` |
| **B** | `#7` Yard symbiosis & bus soft caps + `#8` Teardown bench & recipe discovery | Deepens the 24x16 yard and wreck drawings before fleet automation multiplies ore inflow | `Rules/Data.h`, `Rules/Rules.h`, `Rules/Rules.cpp`, `Screen.cpp`, `tests/pacing.cpp` |
| **C** | `#10` Horizontal tool variants & chassis affinities + `#3` Zero-G catch & tether rigging | Connects mass-budgeted hardpoints directly to `BurnFuel`, Phase A primers/countermeasures, and `Steering.h` tether physics | `Rules/Data.h`, `Rules/Rules.h`, `Rules/Rules.cpp`, `Rules/Steering.h`, `Fit.cpp`, `Drive.cpp`, `Ore.cpp`, `Screen.cpp` |
| **D** | `#15` Backer bargains & route locks + `#11` Staffed spare hulls & haulage | Pays off the ~12 h Backer plot arc using `Inquiry.h`, then puts spare Phase C hulls to work balancing Phase B's soft-capped yards | `Rules/Backers.h` (new), `Rules/Inquiry.h`, `Rules/Data.h`, `Rules/Rules.h`, `Rules/Rules.cpp`, `World.cpp`, `Keeps.cpp`, `Screen.cpp` |

```mermaid
flowchart LR
  A["Phase A: Field Craft (#1 Primes, #5 Countermeasures)"] --> C["Phase C: Kits & Rigging (#10 Variants, #3 Tether)"]
  B["Phase B: Yard Depth (#7 Symbiosis/Caps, #8 Teardown)"] --> D["Phase D: Politics & Fleet (#15 Backers, #11 Hired Fleet)"]
  C --> D
```

---

## 3. Phase A — Active field craft and non-combat counterplay

### System #1: Primed fracture chemistry
*(Compendium: Primer and Detonator + Status Exploitation + Elemental Reaction)*

#### Gameplay design and numbers
Existing supplies remain usable as self-directed emergency items (e.g., `Coolant slug` still dumps tool heat if no rock is targeted). When targeted at an active seam during a cut, a supply writes a single `Prime` condition onto `ob::Crack`:

| Primer supply | Condition set | Trigger window | Effect on rock / cut | Detonation pairing (Bonus reaction) |
|---|---|---|---|---|
| `Coolant slug` | `Cryo` | `c.strain >= 0.45` (hot seam) | Cuts remaining hardness 35%; zeroes micro-scatter on clean split | **Thermal shock spall** with `Relief charge` or **Heron** dual-arm slab: `+20%` vein retention (`<= 1.0` remaining) and empties `s.toolHeat` |
| `Anchor foam` | `Sealed` | Any `Ice-rich`, `Hollow`, or `Rubble` rock | Cuts `Vent()` thrust by 85%; stops rubble slump while cracking | **Vapour-sealed crack** with **Pelican** clean split: `BagRate` `+50%` and a `Slip` no longer tears the bag |
| `Sounding round` | `Resonant` | Sounded rock (`heard >= 2`) | Reveals sympathetic sub-plane on dial (`est` tightened by 20%) | **Double cleavage** with **Auk** 5-wedge level block or `U::PairedBeam`: `+1` bonus piece off the rock with zero extra tool heat |

Rules guardrails:
- Only one `Prime` holds on a seam at a time; applying a different supply replaces it unless `Cryo` + `Relief charge` triggers the two-step thermal shock reaction.
- Basic Read → Crack → Catch stays untouched and viable with zero supplies.
- Named rocks with `Twist::Deaf` still ignore sounding-based `err` tightening on `Resonant`, keeping Named Rock rules honest.

#### C++ data model and rules changes
- **`Rules/Data.h`:** Add `PrimesReady`; add `constexpr double CryoStrainMin = .45, CryoHardCut = .65, CryoVeinBonus = 1.2, SealedVentCut = .15, SealedBagBonus = 1.5;`.
- **`Rules/Rules.h`:**
  - `enum class Prime : uint8_t { None, Cryo, Sealed, Resonant };`
  - Add `Prime prime = Prime::None; bool thermalShock = false;` to `ob::Crack`.
  - Add `int primedClean = 0;` to `ob::State` (lifetime stat / future deed hook).
  - Declare `bool PrimeRock(State&, Crack&, Item supply);`.
- **`Rules/Rules.cpp`:**
  - Implement `PrimeRock()` consuming 1 supply via `s.store[int(i)]` (gated by `PrimesReady`). Allow `Coolant` + `Relief` two-step check when `c.prime == Prime::Cryo`.
  - Hook `Heat()` (apply `CryoHardCut` when `prime == Prime::Cryo`), `Vent()` (multiply by `SealedVentCut` when `prime == Prime::Sealed`), `Bag()` (multiply by `SealedBagBonus`), `Let()` (reset `toolHeat` on thermal shock, preserve `bag` on `Slip` with `Sealed`, emit bonus piece flag on `Resonant` + `slab`/`PairedBeam`), and `Assay()` (apply `CryoVeinBonus` capped by `site.left`). Clear `prime` on `Clean` or `Burst`.

#### Save format additions
- Optional line `prime <primedClean>` emitted only when `s.primedClean > 0`. Active `Prime` on `Crack` is ephemeral per cut.

#### Unreal 3D, audio, and Slate UI changes
- **`Ore.h` / `Ore.cpp`:** Surface frost glint (`Cryo`), matte seam collar (`Sealed`), or crisp concentric echo ring (`Resonant`) on `FRock`; distinct low knock + snap cue on detonation.
- **`Screen.cpp`:** Small shape-plus-text badge on the lower rim of the cutting dial (`[C] Cryo`, `[S] Sealed`, `[R] Resonant`) using existing `Ink` 90% backing and distinct icons so color is never the sole cue ([07-interface.md](07-interface.md)). Supplies radial (`D-pad left` / touch quick-slot) labels when a button will prime the targeted seam vs. self-apply.

#### Cross-system synergies
- Feeds **#10** (`Low-Plume Cryo-Head` stacks cleanly with `Anchor foam` on icy runs without needing `ColdBeam` early).
- Feeds **#3** (`Anchor foam` stabilizes a boulder before you `Pin` or tether it).

#### Verification and pacing tests
- `tests/rules_test.cpp`: verify each primer consumes 1 item, rejects invalid targets without consuming stock, triggers detonation bonuses strictly on the right hull/supply combination, clears on burst, and leaves `Deaf` named rocks deaf.
- `tests/pacing.cpp`: confirm no early unlock deadlock and no economy runaway if supplies are crafted and used regularly.
- `tools/play.sh hands`: capture cutting dial with active `Cryo` badge on Mac and phone layouts.

#### Edge cases and pitfalls
- Do not let `PrimeRock` fire accidentally when the player intends emergency `Coolant` heat dump: require an explicit rock-aim context or dedicated "Prime" action when `toolHeat < 0.9` and `focus >= 1`.
- Ensure `CryoVeinBonus` never pulls more than `site.left` from a finite vein or awards vein ore on `s.attempt.again` named-rock replays.

---

### System #5: Active field countermeasures
*(Compendium: Mark + Lure + Smoke Screen)*

#### Gameplay design and numbers
Moves **Skimmer** and **Debris haze** counterplay out of the yard and into live sorties with three non-combat field tools:

1. **Mark (extended `U::TagGun`):** Tagged `FPiece` fragments stay HUD-tracked with straight-line drift ticks and remain fetchable by catch drones inside `Debris haze` or dark `Shade` shadows (no automatic aiming or combat locks).
2. **Lure (spoofed ore-echo buoy):** Add deployable supply `Item::Lure` (or allow carrying a field-variant `M::Decoy` charge; recommended: new append-only supply `Item::Lure` right after `Item::Drone` or inside a separate `Supplies` block—note: check `NRaw` / `NItems` indexing carefully! To avoid shifting `Item::Count` assumptions across saved `i` arrays, keep `Item::Lure` appended strictly at the end of `enum class Item` after `Drone`, or reuse `M::Decoy` crate charge).
   - Broadcasts a rich vein ping for `180 s` (`3.0` yard hours) in the current zone.
   - Diverts active field skimmer raids (`Threat::Skimmers`) to the decoy location; 100% effective if player leaves the rock's 400 m ring before the raid expires.
3. **Smoke Screen (waste-fines vent):** Venting at least `1.5 t` of `Item::Rock` (waste rock) from the hold creates a reflective particulate cloud for `90 s` (`1.5` yard hours) in vacuum.
   - Breaks active skimmer tracking lock immediately and halves `Threat::Skimmers` loss if caught; combined with `U::ColdRunning`, skimmers pass empty-handed with zero ore lost.
   - Cost: adds `+0.04` to `s.wake` per tonne vented (real trade-off: hide today, draw slightly larger debris tomorrow).

#### C++ data model and rules changes
- **`Rules/Data.h`:** Add `FieldCounterReady`; append `Lure` recipe (at `M::Fabricator`, `1` `Circuit` + `0.3` `Polymer` + `0.5` `Steel`, unlocked by `U::Decoys` or `U::WatchPost`).
- **`Rules/Rules.h`:**
  - Add `double screen = 0, lureAt = -1; int lureZone = -1;` to `ob::State`.
  - Declare `bool DeployLure(State&, int zone);` and `bool VentScreen(State&, double wasteTonnes);`.
- **`Rules/Rules.cpp`:**
  - Tick `s.screen = std::max(0., s.screen - dt)` and expire `s.lureAt` in `Trouble()`.
  - Update `Strike()` for `Threat::Skimmers`: check `s.lureAt > s.hours && s.lureZone == currentZone` (skimmers chase the buoy, zero theft) and `s.screen > 0` (breaks lock; 0 loss if `Has(s, U::ColdRunning)`, else halve `f`).
  - Keep existing yard `M::Decoy` and `M::Watch` fully functional for docked/offline yard raids.

#### Save format additions
- Optional line `field <screen> <lureAt> <lureZone>` omitted when `screen <= 0 && lureAt < 0`.
- Remember: appending a new `Item` changes `NItems`—only emit `i` rows dynamically and verify `LoadState()` accepts older saves missing the new trailing item index with default `0` / `demand = 1`.

#### Unreal 3D, audio, and Slate UI changes
- **`Ore.cpp`:** Spawn straight-line `FGrain` reflective grit on `VentScreen()` — solid grains on ballistic paths, never swirling smoke (`docs/05-quality-bar.md`). Spawn a blinking beacon buoy on `DeployLure()`. Render predicted drift arrows for `Mark`-tagged pieces in Shade/haze.
- **`Screen.cpp`:** Add Lure and Vent Waste actions to the supplies radial / touch cluster; show `Screen` countdown icon next to hull/margin in the lower-left cluster when active.

#### Cross-system synergies
- Pairs directly with **#10** (`Chaff & Lure Pod` utility rig grants +2 free field screens/lures per sortie).
- Pairs directly with **#15** (`Independent` backer discounts `Lure` crafting and removes skimmer penalties on unmanifested cargo).

#### Verification and pacing tests
- `tests/rules_test.cpp`: verify `LoadState()` compatibility on a pre-`Lure` save string; verify `VentScreen` rejects `< 1.5 t` waste, increases `s.wake`, and cancels skimmer theft when paired with `ColdRunning`; verify `DeployLure` expires on clock and matches zone.
- `python3 tools/slop_check.py`: verify all new item descriptions and news lines pass.

#### Edge cases and pitfalls
- Waste-rock scarcity: players with `U::TrimSaw` and Sorting Grid (`Benches[1]`) carry very little `Item::Rock`. Keep `Lure` viable even when waste is trimmed down to zero, and make Vent Screen an opportunistic bonus when hauling untrimmed rock.
- Never allow infinite `wake` reset or exploit loops by dumping tiny amounts of rock.

---

## 4. Phase B — Yard thermodynamics and industrial archaeology

### System #7: Industrial symbiosis and bus soft caps
*(Compendium: Cross-Producer Boosts + Soft Caps + Inventory Adjacency)*

#### Gameplay design and numbers
Builds directly on `Touch(a, b, gap)` already in `Rules.cpp` to turn the 24x16 deck into a readable thermal and feedstock puzzle:

**Adjacency symbiosis links (edge-touching, `gap == 0`, non-stacking per link type):**

| Producer A | Adjacent Machine B | Effect on A | Effect on B | Real-world basis |
|---|---|---|---|---|
| `Smelter` / `GlassFurnace` / `Reactor` (`heat >= 40`) | `Ice retort` / `Sinter press` | `-15%` cooling load | `+20%` speed | Waste-heat recovery loop |
| `Smelter` / `GlassFurnace` | `Sinter press` | — | `15%` waste input saved per batch | Hot slag direct feed |
| `Ice retort` | `Electrolyser` / `PolymerReactor` | — | `-12%` power draw | Warm water pipe feed |
| `SinterPress` / `AutoCutter` | `Assembly` / `Separator` (no `DustFence` within 5) | — | `-10%` speed (`"Dust interference"`) | Grit fouling precision optics |

**Per-deck bus-impedance soft cap:**
- Applies only to high-draw machines (`power <= -30 kW`) on Yard 3, counted per machine type `t` among currently active (`on[i]`) machines (ordered by placement index so existing machines never randomly jitter):
  - Copy 1–2: `1.00` efficiency
  - Copy 3: `0.85` efficiency (`"Bus load: -15%"`)
  - Copy 4: `0.72` efficiency (`"Bus load: -28%"`)
  - Copy 5+: `0.60` efficiency (`"Bus load: -40%"`)
- `SecondYard` (`LineRate = 4`) and `Outposts` sit on independent power buses and bypass Yard 3's soft cap, giving a concrete engineering payoff for building them.

#### C++ data model and rules changes
- **`Rules/Data.h`:** Add `YardSymbiosisReady`; add small `constexpr` link constants (`HeatRecoverCut = .85`, `HeatRecoverBoost = 1.20`, `SlagInputSave = .85`, `WaterPowerCut = .88`, `DustPenalty = .90`, `SoftCap[] = {1., 1., .85, .72, .60}`).
- **`Rules/Rules.h`:** Add ephemeral fields to `ob::Machine` (not saved, recomputed every `Tick`): `double bonusRate = 1, busScale = 1, heatCut = 1, powerCut = 1; const char* linkNote = "";`.
- **`Rules/Rules.cpp`:** In `Tick()`, run one clean pass over `s.yard` before power/cooling allocation to compute link modifiers and per-type copy index `k`. Apply `heatCut` to cooling demand, `powerCut` to `use`, `bonusRate * busScale` to `m.rate`, and `SlagInputSave` inside `StartBatch()`/`done` when eligible. Expose a small helper `PreviewLinks(const State&, M, int x, int y, int turn)` for the build ghost UI.

#### Save format additions
- **None.** Every modifier derives deterministically from existing `s.yard` positions and machine types. Old saves gain symbiosis immediately when `YardSymbiosisReady` is enabled.

#### Unreal 3D, audio, and Slate UI changes
- **`Screen.cpp`:** On the build placement ghost, draw thin connector ticks to touching machines with concise text (`"+20% heat link"`, `"-12% power"`, `"Dust: add fence"`, or gold `"Bus -15%"` for a 3rd+ heavy unit) before paying. Use shape + label, not color alone. On focused machines, show `linkNote` directly beneath `why`.

#### Cross-system synergies
- Directly amplifies **#8** (`Teardown` bench belongs beside precision bays, away from dusty crushers).
- Directly motivates **#11** (`Hired Fleet` supplies `SecondYard` and `Outposts` once Yard 3 hits soft caps on smelters/retorts).

#### Verification and pacing tests
- `tests/rules_test.cpp`: verify adjacency bonus applies once per link type (no double-stacking two smelters on one retort), `DustFence` cancels dust interference, and 3rd/4th/5th smelters follow exact `0.85 / 0.72 / 0.60` scaling while `SecondYard` stays unaffected.
- `tests/pacing.cpp`: update `FactoryBot` placement heuristic to respect adjacency and soft caps; verify 300 h completion remains within the existing 3-hour max wait threshold across 44 yards.

#### Edge cases and pitfalls
- Early tutorial layout (`State()` constructor starts with `Hopper`, `Conveyor`, `Conveyor`, `Retort`, `Radiator`, `Solar`): confirm the starter yard has zero penalties and remains unchanged.
- Ensure `SlagInputSave` cannot turn net input negative or create infinite matter loops when combined with alternate recipes (`Block frame`, `Slag glass`).

---

### System #8: Teardown bench and off-book recipe discovery
*(Compendium: Reverse Engineering + Recipe Discovery)*

#### Gameplay design and numbers
Turns the 12 alternate "old drawings" from instant space popups into workshop engineering:

1. **Wreck teardown (`Reverse Engineering`):**
   - Flying to a `Wreck` and salvaging recovers a physical **Derelict Assembly** into Yard 3 (`state = 1`) rather than opening a recipe instantly.
   - At Yard 3, players mount one assembly at a time on a teardown slot (hosted on the existing **Workshop / Yard** panel once `U::Fabrication` is unlocked, avoiding a mandatory extra machine that could block early layouts).
   - Scanning takes `6.0` yard hours (or finishes immediately by spending `1` `Sounding round` for a non-destructive scan, tying field consumables to the yard), transitioning to `state = 2` where both candidate recipes (`a` and `b`) show exact inputs, speed, and trade-offs.
   - Picking one (`DismantleWreck`) permanently unlocks `s.drawings[r]`, sets `state = 3`, and grants salvage scrap (`2` `Steel` + `1` `Circuit` when `r` is new, or `8,000 cr` if both drawings are already owned, matching today's fallback).
2. **Off-book feedstock trials (`Recipe Discovery`):**
   - Adds a "Trial run" action on `Smelter`, `GlassFurnace`, `PolymerReactor`, `SinterPress`, and `Fabricator`.
   - Players pick two candidate raw/refined inputs in store to test against the existing alternate recipe table (`FirstAlt..NRecipes`, where 12 recipes already define alternate feedstock pairs such as `IronOre + CarbonOre` → `Steel`, `Rock + Silicate` → `Glass`, `CarbonOre + Ammonia` → `Polymer`, `Rock + Water` → `Block`, `Steel + Block` → `Frame`, `Glass + Polymer + Pgm` → `Circuit`).
   - Matching a valid unknown recipe consumes one batch, runs 1.5x slower as a prototype, and permanently records `s.drawings[r] = true` on completion.
   - A failed pairing consumes only 10% of trial inputs (recoverable scrap loss) and logs a plain engineering note (e.g., `"No melt bond: silicate needs carbon or waste flux"`).

#### C++ data model and rules changes
- **`Rules/Data.h`:** Add `TeardownReady`; add `constexpr double TeardownHours = 6.0;`.
- **`Rules/Rules.h`:**
  - Extend `ob::Wreck`: add `uint8_t state = 0; double scan = 0;` (`0 = in field`, `1 = recovered`, `2 = scanned`, `3 = dismantled`). Note: `done` stays synchronized (`done == (state == 3)`).
  - Add `int trialRecipe = -1;` to `ob::State` or per-machine `bool trial = false` (ephemeral; only needed while running).
  - Declare `bool RecoverWreck(State&, int wreck);`, `bool StartScanWreck(State&, int wreck, bool useRound);`, `bool DismantleWreck(State&, int wreck, bool first);`, `int TrialMatch(M type, Item inA, Item inB);`, `bool StartTrial(State&, int machineIdx, Item inA, Item inB);`.
- **`Rules/Rules.cpp`:**
  - Update `Salvage()` to delegate to `RecoverWreck()` when `TeardownReady` is on (keeping legacy instant path when off).
  - Advance active teardown `scan` inside `Tick()` (independent of soft caps).
  - Keep `LoadState()` backwards compatible: existing `w` rows with `done == 1` initialize `state = 3`; `done == 0` initialize `state = 0`.

#### Save format additions
- Optional lines emitted only for in-progress wrecks (`state == 1 || state == 2`): `wreckstate <index> <state> <scan>`.

#### Unreal 3D, audio, and Slate UI changes
- **`Screen.cpp`:** New **Teardown** section in the Workshop panel showing mounted assembly silhouette, scan progress bar (with "Scan with sounding round" button), and side-by-side input/output comparison once `state == 2`. Machine inspector adds a compact **Trial** button on eligible machines.
- **`World.cpp` / `Keeps.cpp`:** Show a resting derelict assembly crate on the deck cradle while `state` is 1 or 2.

#### Cross-system synergies
- Consumes `Sounding rounds` from **#1**, giving them steady mid-game yard value.
- Discovered alternate recipes unlock new feedstock pairings that reinforce **#7** (`Slag glass` + `SinterPress` symbiosis).

#### Verification and pacing tests
- `tests/rules_test.cpp`: test full `0 -> 1 -> 2 -> 3` wreck flow, instant `Sounding round` scan acceleration, scrap payout, duplicate-drawing `8,000 cr` fallback, `TrialMatch` hits/misses, and legacy `w ... 1` save loading.
- Reachability test: confirm all required progression items stay reachable even if zero wrecks are dismantled.

#### Edge cases and pitfalls
- Never block a player who has no wrecks recovered or who prefers pure trial discovery.
- Ensure a player cannot dismantle the same wreck twice or accidentally lose a unique drawing during save/reload while `scan` is in progress.

---

## 5. Phase C — Horizontal loadouts and zero-G rigging

### System #10: Horizontal tool variants and chassis affinities
*(Compendium: Platform Bonuses + Horizontal Expansion + Sidegrade + Skill Variants)*

#### Gameplay design and numbers
Every hull gets **3 swappable hardpoint slots** fitted at dock (no respec fee). Each head adds real dry mass in tonnes directly into `Mass(s)` and `BurnFuel(s)`, tying workshop builds straight to the **Propellant Margin** greed dial.

| Slot | Option | Dry mass | What it changes | Unlock gate |
|---|---|---|---|---|
| **Cutter** | Standard head | `0 t` | Baseline behavior | Start |
| **Cutter** | Harmonic head | `+1.2 t` | `+18%` window on `Monolith`/`Hollow`, `-20%` heat on `Metal` | `Deed::Forty` or Monolith rank 3 |
| **Cutter** | High-flux lance | `+1.8 t` | `+30%` heat speed on `Metal`, `-12%` window, `+25%` tool heat | Metal rank 3 + `U::LongLens` |
| **Cutter** | Low-plume cryo-head | `+1.4 t` | `-60%` ice venting, `-50%` skimmer wake, `-15%` speed on `Monolith` | Ice rank 3 + `U::HeatVanes` |
| **Sounder** | Standard thumper | `0 t` | Baseline sounding | Start |
| **Sounder** | Deep-wave array | `+0.8 t` | `2x` sounding reach, `+15%` error reduction on `Hollow`, slower ping | Hollow rank 2 + `U::FourPoint` |
| **Sounder** | Fast-pulse thumper | `+0.4 t` | Half ping cooldown (strong on `Clock` named rocks), caps at 2 knocks | `Deed::FirstName` |
| **Utility** | Standard claw | `0 t` | Baseline catch/grab | Start |
| **Utility** | Wide mesh boom | `+1.5 t` | `+50%` catch radius, heavier dry mass | `U::CatchNet` |
| **Utility** | Winch & piton reel | `+1.0 t` | Unlocks **#3** tether/pin/zipline on any hull | `U::Outposts` or `Deed::NoTow` |
| **Utility** | Chaff & lure pod | `+0.9 t` | Grants `+2` free field screens/lures per launch (restocked at dock) | `U::Decoys` |

**Chassis platform bonuses (physical frame affinities):**
- **Wren:** Zero mass penalty on heads `<= 1.0 t`; keeps exclusive access to `Twist::SmallHands` named rocks.
- **Heron:** Dual arms halve `Pin` heat buildup; may run Harmonic head on arm 1 and Lance on arm 2 (or default twin pair).
- **Auk:** `Harmonic head` adds `+25%` wedge-level tolerance (`LevelSet` / `WedgeBurst` cushion).
- **Tern:** `Deep-wave array` adds `+15%` to `SurveyPay()`.
- **Pelican:** `Low-plume cryo-head` raises `BagRate` by `+25%`.
- **Trojan Yard variants (future):** Extra hardpoint combinations without raising raw cargo/DPS ceiling.

#### C++ data model and rules changes
- **`Rules/Data.h`:** Add `VariantsReady`; define `enum class CutHead : uint8_t`, `enum class SoundHead : uint8_t`, `enum class UtilRig : uint8_t`, and `struct HeadDef { const char* name; double mass; const char* what; };` tables.
- **`Rules/Rules.h`:**
  - Add `std::array<std::array<uint8_t, 3>, NShips> kit{};` to `ob::State` (defaults to `0` = Standard).
  - Add `double KitMass(const State&);`, `bool HeadUnlocked(const State&, int slot, int id);`, `const char* CanFitHead(const State&, int slot, int id);`, `bool FitHead(State&, int slot, int id);`.
- **`Rules/Rules.cpp`:**
  - Update `Mass(s)` to include `KitMass(s)` (respecting **Wren** light-head waiver).
  - Hook `Begin()`, `Heat()`, `Vent()`, `Sound()`, `SoundReach()`, `Bag()`, and `SurveyPay()`.
  - Keep `Swap()` and `Margin()` accurate automatically because both read `Mass(s)`.

#### Save format additions
- Optional lines `kit <ship> <h0> <h1_> <h2_>` emitted only when any slot on `ship` is non-zero.

#### Unreal 3D, audio, and Slate UI changes
- **`Fit.cpp`:** Reuse the 3.6 s fitting camera shot when mounting a new head; bolt variant geometry onto the ship's hardpoint socket.
- **`Screen.cpp`:** Workshop gains a **Loadout** strip showing the 3 slots, live **Dry mass / Margin delta** preview for a typical return burn, and the active chassis platform bonus in one plain line.

#### Cross-system synergies
- Directly enables **#3** on non-Heron hulls via `Winch & piton reel`.
- Supplies **#5** charges on long runs via `Chaff & lure pod`.
- Pairs with **#1** (`Low-plume cryo-head` + `Anchor foam` makes icy rocks nearly motionless).

#### Verification and pacing tests
- `tests/steering.cpp`: assert empty/full acceleration and return `Margin()` respond correctly to head dry mass on every hull, including the **Wren** light-head waiver.
- `tests/rules_test.cpp`: verify every head unlock gate, chassis bonus, `Fast-pulse thumper` 2-knock cap, and save round-trip.

#### Edge cases and pitfalls
- Clamp `Margin()` math so swapping to heavy heads while nearly out of fuel cannot push `BurnFuel()` negative or strand a docked ship (dock `Refuel()` still tops up as needed).
- Do not double-stack `Low-plume cryo-head` + `U::ColdBeam` below `0` venting thrust.

---

### System #3: Zero-G catch and tether rigging
*(Compendium: Grappling Hook + Pin + Pull + Zipline)*

#### Gameplay design and numbers
Brings Gunnel's opening-shift tether lesson into everyday flight, making **Catch** and `Fast spinner` handling physical and propellant-light:

1. **Piton tether (`Grappling Hook`):** Available on **Heron** or any hull fitted with `Winch & piton reel` (**#10**). Range: `65 m`.
   - Anchor to a `Fast spinner` or drifting boulder. Matching spin through the tether uses **0 RCS propellant** while tension builds (`0.0` to `1.0`) from relative angular velocity and rock venting.
   - Safe zone `< 0.70`; caution `0.70–0.90` (cable tone rises, matching `docs/07-interface.md`); snap-back `>= 1.00` (damages hull `0.08` and recoils ship).
   - Pressing **Let go** cleanly releases the tether instantly at any tension (the taught verb from Act 0).
2. **Arm pin & winch pull (`Pin` + `Pull`):**
   - `Pin` holds one loose `Rubble pile` boulder or drifting slab stationary with one arm/tether (preventing slump or escape while cutting). On **Heron**, pinning occupies arm 2 so only single-arm cuts run while pinned, and the Heron chassis halves `Pin` heat buildup.
   - `Pull` reels tagged or netted fragments along the line directly toward the claw (`~8 m/s` relative closure), eliminating long dead chases.
3. **EVA guide-line (`Zipline`):**
   - Within `80 m` of a damaged `Outpost` rig or `Hollow` rock mouth, fire a reusable guide-line to traverse without RCS fuel.
   - Repairing a damaged rig on-site with `Steel` via zipline reduces `RigMend` cost by **40%** compared to remote repair.

#### C++ data model and rules changes
- **`Rules/Data.h`:** Add `RiggingReady`; add constants (`TetherRange = 65.`, `ZiplineRange = 80.`, `TetherSnapHull = .08`, `TetherReelSpeed = 8.`, `OnsiteMendFactor = .60`).
- **`Rules/Rules.h`:**
  - Add `struct TetherState { bool active = false, pinned = false, zipline = false; int site = -1; double length = 0, tension = 0, slack = 0; };` (ephemeral in-flight state, not saved).
  - Add `int tetheredMatches = 0;` to `ob::State`.
  - Add pure math helpers in `Rules/Steering.h` (or a small `Rules/Tether.h` header so we do not collide with ongoing edits in `Rules/Steering.h`): `StepTether(...)`, `ReleaseTether(...)`, `OnsiteMend(...)`.
- **`Rules/Rules.cpp`:** Add `OnsiteMend(State&, int outpost)` charging `60%` of standard cost (or `Steel` equivalent) and restoring `o.health = 1.`.

#### Save format additions
- Optional line `tether <tetheredMatches>` for stats/deed tracking. Active cable state is always cleared on dock/load (never save a taut mid-air line).

#### Unreal 3D, audio, and Slate UI changes
- **`Ore.cpp` / `Drive.cpp`:** Reuse the cable visual, anchor spark, and line-strain audio from Gunnel's scene in `Story.cpp`. Show live tension arc adjacent to the reticle (green `< 0.70`, gold `0.70–0.90`, red `> 0.90`, plus triangle icon).
- **Controls:** Bind tether attach / reel / release cleanly for keyboard, controller (hold/toggle option from `docs/07-interface.md`), and phone touch cluster.

#### Cross-system synergies
- Uses `Anchor foam` (**#1**) to kill vent spikes before tethering an `Ice-rich` spinner.
- Depends on `Winch & piton reel` (**#10**) for non-**Heron** hulls.

#### Verification and pacing tests
- `tests/steering.cpp` (or new `tests/tether_rules.cpp` while `tests/steering.cpp` is being edited): verify zero propellant burn while tethered spin-matching, tension growth under high angular rate, clean release at `0.95` with zero hull loss, snap-back hull hit at `1.0`, and `OnsiteMend` 40% discount.
- Visual check with `tools/play.sh hands`: verify tether cable never detaches awkwardly or blocks the strain dial.

#### Edge cases and pitfalls
- On **Gunnel's opening shift** (`Intro >= 0`), keep the scripted Act 0 tether behavior strictly isolated from sandbox `TetherState`.
- If a tethered rock bursts or runs out of tonnage, auto-release cleanly with zero snap damage.

---

## 6. Phase D — Backer politics and autonomous fleet logistics

### System #15: Backer bargains and charter route locks
*(Compendium: Devil's Bargains + Route Locks)*

#### Gameplay design and numbers
Implements the designed ~12 h **Backer decision** from [01-game-design.md](01-game-design.md) and [08-story.md](08-story.md) as a chain of concrete early compromises rather than a cold three-button popup.

**Four early Devil's Bargains (offered hours 3 to 12, each optional; accepting grants the lifeline and permanent liability, shifting standing `[-2..+2]`):**

| Bargain | Immediate benefit | Permanent liability | Standing shift |
|---|---|---|---|
| **W&P lien deferral** | Pause the 20% lien cut for the next `40,000 cr` of sales | Output meter on Yard 3; unmanifested sales blocked | `+1 W&P`, `-1 Indep` |
| **Cooperative rig credit** | Receive `3 Frames` + `1 Motor` on zero-interest credit | Declining a distress relay reduces contract pay 10% for 24 h | `+1 Coop`, `-1 W&P` |
| **Kent's off-chart tip** | Marks one guaranteed rich `Drift` rare vein on chart early | Off public rescue register until Beacon Line finishes (20% tow unless crew-split) | `+1 Indep`, `-1 Coop` |
| **Dock insurance rider** | Next 3 dock hull repairs free | 5% fee on refined goods sales while rider holds (or until cleared) | `+1` to chosen issuer (W&P or Coop) |

**Route Lock (~12 h, unlocked when `s.phase >= 1` / Beacon Line completes):**
- Your bargain history plus `Inquiry.h` replies (`#0`, `#1`) gate which charters are offered. Any faction pushed to standing `<= -2` declines to offer a charter. **Independent** stays available if you refused coercive bargains or walked away from both institutions.
- Signing locks `s.backer` permanently for the generation (never alters the separate irreversible **Rock No. 14** water claim in `Ending.h`, though Rosa and Mahto reference it):
  - **1 — Ceres Water & Power:** `+15%` contract pay on fixed board orders, `-25%` dock repair cost, access to company claim bonuses; closes Cooperative free tow network.
  - **2 — Ceres Cooperative:** Free rescue tows even without `s.split`, `-25%` drone crafting/build costs, faster yard mending; `-10%` spot price on raw ore sales (excludes refined/contracts).
  - **3 — Independent:** `0%` backer cut, `+15%` rare ore spot price, `-25%` `Lure` crafting cost; closes subsidized rescue/insurance safety nets above the minimum base guarantee (the Wren is still never destroyed or repossessed).

#### C++ data model and rules changes
- **New header `Game/Source/Overburden/Rules/Backers.h`:** Mirror `Rules/Inquiry.h` structure (`constexpr Bargain`, `constexpr BackerCharter`, `OfferBargain()`, `AcceptBargain()`, `AvailableBackers()`, `LockBacker()`, `ContextLine()`).
- **`Rules/Data.h`:** Add `BackersReady`.
- **`Rules/Rules.h`:** Add `int backer = 0; double lienPauseLeft = 0; int freeRepairs = 0; std::array<int, 4> bargains{}; std::array<int, 3> standing{};` to `ob::State`.
- **`Rules/Rules.cpp`:** Hook `Earn()` / `TakeHome()` (lien pause + insurance rider), `Rescue()` (free Cooperative tow vs. Independent/off-register fee), `Repair()` (`freeRepairs` and W&P `-25%`), `Sell()` (Coop raw `-10%`, Indep rare `+15%`), `Post()` (W&P `+15%` contracts). Wire context lines into `Inquiry.h` without breaking existing 16-route inquiry tests.

#### Save format additions
- Optional lines omitted when inactive:
  - `backer <backer> <s0> <s1> <s2> <lienPauseLeft> <freeRepairs>`
  - `bargain <idx> <choice>` (for each non-zero entry in `bargains`).

#### Unreal 3D, audio, and Slate UI changes
- **`Screen.cpp`:** Surface bargains inside the existing Yard Correspondence / airlock message slot above Gunnel's log (same reading rhythm as `Inquiry.h`), keeping each offer to two crisp lines: what you get, what it costs. Once Beacon Line completes, show available charters in the Charter tab with plain locked-out reasons for refused factions.
- **Voice/text:** Keep all lines grounded in work and money (no slogans or lectures), passing `tools/slop_check.py`.

#### Cross-system synergies
- Integrates directly with **#5** (Independent boosts `Lure` / rare sales) and **#11** (Cooperative lowers hired skipper wages 15%; W&P adds haulage reliability; Independent supports stealth smuggling past skimmer alerts).
- Prepares cleanly for future backlog item `#19` / `#20` (Generations bylaws).

#### Verification and pacing tests
- `tests/rules_test.cpp`: test all 4 bargains (take/decline), refusal threshold `standing <= -2`, permanent lock once signed, save/reload round-trip for every combination, and confirm existing `InquiryTests()` still pass untouched.
- `tests/pacing.cpp`: verify none of the 3 backer locks causes a softlock, runaway lien exploit, or > 3 h wait.

#### Edge cases and pitfalls
- Lien deferral must pause *only* the 20% deduction without shrinking `s.lien` (otherwise it becomes free debt forgiveness).
- Never let a player become permanently unable to launch after signing `Independent`; keep the Wren's minimum dock fuel floor (`4 t`) intact.

---

### System #11: Staffed spare hulls and automated routes
*(Compendium: Hired Fleet + Goods Haulage)*

#### Gameplay design and numbers
Gives spare hulls (**Wren**, **Heron**, **Tern**, etc.) meaningful late-midgame work after `U::Outposts` or `U::LongSlip`, while keeping manual flying strictly more rewarding:

| Assignment role | Eligible hulls | Behavior | Cost per yard hour | Yield / cap guardrail |
|---|---|---|---|---|
| **Outpost haulage** | Any spare hull | Shuttles ore from `Outposts` to Yard 3 and tops up `Depots` with `Propellant` | `Wage` + real `BurnFuel` | Moves ore up to `HoldCap` of assigned hull; zero free ore |
| **Bulk common run** | Any spare hull | Mines common ore (`Ice`, `IronOre`, `Silicate`, `CarbonOre`) from a chosen non-named, non-mark site | `Wage` + real `BurnFuel` | **65%** yield (below `DroneYield 0.8` and manual `1.0`); never extracts `VeryRare`/`Unique` veins; drains real site `tonnes` |
| **Tern survey sweep** | Spare **Tern** only | Visits uncharted rocks in open zones and sounds them slowly | `Wage` + real `BurnFuel` | `1` knock per `4` yard hours, **capped at 2 knocks** (reveals rarity tier only; you still fly out for 4-point sounding & clean splits) |

Wage baselines: small hull (`Wren`) `40 cr/h`, medium (`Heron`/`Tern`/`Pelican`/`Auk`) `75 cr/h`, reduced `15%` under **Ceres Cooperative** (**#15**).
Non-runaway guardrail: if `s.cash` + `Propellant` cannot cover the next hour's wage and burn, the boat pauses cleanly at berth with `why = "Waiting for fuel or wages"` — no debt spiral, no lost ship.

#### C++ data model and rules changes
- **`Rules/Data.h`:** Add `HiredFleetReady`; add `constexpr double FleetYield = .65, WageSmall = 40., WageMid = 75., SurveySweepHours = 4.;`.
- **`Rules/Rules.h`:**
  - `enum class FleetRole : uint8_t { Idle, Haul, BulkMine, SurveySweep };`
  - `struct CharterBoat { int ship = -1; FleetRole role = FleetRole::Idle; int targetSite = -1; double fuel = 0, progress = 0, health = 1; const char* why = ""; };`
  - Add `std::vector<CharterBoat> fleet;` to `ob::State`.
  - Declare `const char* CanStaff(const State&, int ship, FleetRole, int site);`, `bool Staff(State&, int ship, FleetRole, int site);`, `bool Unstaff(State&, int ship);`.
- **`Rules/Rules.cpp`:**
  - Block `Swap(s, ship)` while `ship` is actively deployed in `s.fleet` (with plain one-press recall).
  - Tick `s.fleet` inside `Late(s, dt)`: deduct wage + fuel (using `BurnFuel`-scaled delta-v), honor `StoreCap`, deplete real `site.tonnes`, stop cleanly on depletion or full hold/store, and cap `SurveySweep` at `t.heard = std::min(t.heard + 1, 2)`.
  - Ensure **Wren** and **Heron** assigned to `BulkMine` cannot enter `mark` or `named` rocks.

#### Save format additions
- Optional line per deployed boat: `fleet <ship> <role> <targetSite> <fuel> <progress> <health>`. Omitted when `s.fleet` is empty.

#### Unreal 3D, audio, and Slate UI changes
- **`World.cpp` / `Keeps.cpp`:** Show spare deployed hulls lifting off / moored at side berths rather than vanishing silently.
- **`Screen.cpp`:** Add a compact **Fleet** assignment card on the Workshop Hulls tab listing each owned spare hull, role picker, assigned rock/outpost, net `cr/h` and fuel burn, `why` status, and Recall button.

#### Cross-system synergies
- Directly relieves **#7** (`SecondYard` / `Outposts`) haulage bottlenecks once Yard 3 hits soft caps.
- Connects directly to **#15** (Backer faction tunes wages, reliability, and skimmer exposure).
- Keeps **#10** sidegrade hulls valuable because specialized hulls carry their fitted kits on fleet assignments (e.g., **Tern** + `Deep-wave array` reaches further on sweeps).

#### Verification and pacing tests
- `tests/rules_test.cpp`: verify `Swap()` blocks deployed hulls, `BulkMine` respects 65% yield cap and drains real tonnage, `SurveySweep` stops at `heard == 2`, insufficient cash/fuel cleanly idles with zero negative cash, and save/reload restores active fleet.
- `tests/pacing.cpp`: verify untended yard with a staffed fleet still hits `0 cr/h` once assigned rocks run dry, and verify manual careful play stays ≥15% ahead of automated play.

#### Edge cases and pitfalls
- Guard `targetSite` indices when `Refresh()` replaces depleted non-outpost sites: if a `BulkMine` target runs dry (`tonnes < 4`), hold the boat idle and report `"Site depleted"` rather than crashing or silently reassigning onto a marked story rock.
- Never allow a staffed `BulkMine` boat to mine story-critical capped rocks (`No. 6`, `No. 11`, `No. 14`).

---

## 7. Cross-system synergy matrix

| Pairing | Combined player payoff |
|---|---|
| **`#1` + `#10`** | `Low-Plume Cryo-Head` paired with `Anchor foam` suppresses almost all icy venting; `Harmonic Head` widens the window for `Resonant` multi-plane splits |
| **`#3` + `#1`** | `Anchor foam` stills rubble/ice vents before locking a `Pin` or piton tether, lowering snap-back risk on `Fast spinners` |
| **`#5` + `#10`** | `Chaff & Lure Pod` carries free field screens/lures on long `Shade` and `Deep Field` sorties without filling fabricator queues |
| **`#7` + `#8`** | Teardown/discovered alternate recipes (`Slag glass`, `Wet press`, `Amine polymer`) plug straight into adjacent waste-heat and slag recovery links |
| **`#15` + `#5`** | `Independent` charter lowers `Lure` costs and rewards running cold past skimmers for unmanifested rare-ore sales |
| **`#15` + `#11`** | `Cooperative` cuts skipper wages 15% and covers rescues; `Water & Power` steadies company haulage routes |
| **`#11` + `#7`** | Automated outpost haulage feeds `SecondYard` and remote depots once Yard 3 hits high-draw soft caps |
| **`#10` + `#3`** | `Winch & piton reel` brings zero-G tether, pin, and zipline access to hulls other than **Heron** at a real dry-mass cost |

---

## 8. Master verification and rollout checklist

Run after completing each phase (with the phase's `constexpr bool *Ready` flag enabled):

1. **Pure rules unit suite**
   ```sh
   clang++ -std=c++20 -O2 tests/rules_test.cpp Game/Source/Overburden/Rules/Rules.cpp -o /tmp/rules-test && /tmp/rules-test
   ```
   Confirm `0` failures, full save/reload round-trips, and legacy save compatibility.

2. **Flight, mass, and tether physics checks**
   ```sh
   clang++ -std=c++20 -O2 tests/steering.cpp Game/Source/Overburden/Rules/Rules.cpp -o /tmp/clean-steering && /tmp/clean-steering
   ```
   Verify dry-mass changes in Phase C and tether tension/release math.

3. **300-hour pacing and reachability simulation**
   ```sh
   clang++ -std=c++20 -O2 tests/pacing.cpp Game/Source/Overburden/Rules/Rules.cpp -o /tmp/pace && /tmp/pace wide 4242 44
   ```
   Confirm all four pacing invariants hold across all 44 wide yards (no wait > 3 h, untended yard = 0 cr/h, manual care ≥ 15% better).

4. **Anti-slop prose and asset check**
   ```sh
   python3 tools/slop_check.py
   ```
   Confirm `pass` across modified docs and `Game/Source/Overburden` strings.

5. **End-to-end automated campaign playthrough (after Unreal compile)**
   ```sh
   FROM=0 TO=200 LIMIT=5400 RES=960x540 OREX="-benchmark -fps=16 -OreInquiry -OreEarned -OreLimbs" tools/play.sh hands
   ```
   Confirm `earned campaign complete` and `done, 0 failed`, then visually verify Mac, iPad, and phone captures against [07-interface.md](07-interface.md).
