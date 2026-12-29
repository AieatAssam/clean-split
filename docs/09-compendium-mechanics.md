# Tallmove Compendium analysis: mechanics and paired synergies

Recorded 29 December 2026 against the *Clean Split* repository (`Overburden`, Unreal 5.9). This catalog captures every recommendation from a read-only audit of all **674 entries** in the [Game Mechanic Compendium](https://compendium.tallmove.com/) (CC-BY 4.0, James West Jr.): 427 mechanics, 23 synergies, 17 crafting entries, 37 scaling entries, 67 systems, and 103 abilities.

Eight paired entries (`#1`, `#3`, `#5`, `#7`, `#8`, `#10`, `#11`, `#15`) are selected for implementation. Their detailed rules, save schema, UI layout, pacing checks, and four-phase rollout live in [10-selected-mechanics-plan.md](10-selected-mechanics-plan.md). The remaining 14 entries stay recorded here as backlog candidates.

---

## 1. Snapshot of *Clean Split*

### Core pillars and loop
- **Read, crack, catch, trim.** Sound a rock with the thumper to narrow the strain-window error band and identify vein rarity and tonnage; heat or wedge into the hidden window (clean streaks add 5% ore per split up to 40%, while bursts ruin rare veins); catch zero-G fragments with momentum intact; trim zero-value waste before loading.
- **Propellant margin.** Loaded cargo raises return burn cost under the rocket equation in `Game/Source/Overburden/Rules/Rules.cpp`. Above 25% is calm, 10% to 25% leaves no reserve, and below 10% forces ore dumping, slingshots, or a tow capped at 15% of cash (free if the yard crew holds a 20% share).
- **Four meanings of "clean split".** The rock (released whole), the pay (20% crew split), the line (cut loose before one failure drags the next person in), and the water (one name on Rock No. 14's claim, which cannot be split).
- **No combat, no FOMO.** Trouble comes from rock physics, heat, radiation, broken parts, prices, claim racers, skimmers, and distance. No weapons, loot boxes, daily login streaks, or paid skips.

### Plot and tone
Working-class hard sci-fi set at Ceres in 2187, settled by contract miners from Kiruna, Antofagasta, and Jharkhand ([05-quality-bar.md](05-quality-bar.md), [08-story.md](08-story.md)).
- In 2061 Earth hung a thin sunshade (**the Awning**) blocking 2% of sunlight. In 2171 a solar storm knocked out steering on one sail that nobody could cut free, destroying most of the shade in 40 days. Yard 3 builds 48 steering **lead sails** for Section 19.
- On the opening shift near Earth, mentor **Gunnel Niemi** (61) is pinned across the hips when a drilled hollow rock vents and spins, winching the Wren's mooring line. Pulling back cuts her, pushing in hits hull blocks, and heating bursts the rock; the player lets go or she cuts it herself. You inherit the **Wren**, a **160,000 cr lien** owed to Ceres Water & Power (20% of sales, non-compounding), and her log of 14 marked rocks.
- Over **21 jobs for Rosa Quispe**, you light the beacon line to the Drift, build the repair dock to open the Shade, raise the relay to the Deep Field, and investigate capped rocks No. 6 (hollow, pumped), No. 11 (platinum and frost), and No. 14 (30 years of hidden ice). An optional 4-step correspondence inquiry (`Rules/Inquiry.h`) checks 40 tonnes of diverted water with **Ivo**, **Birgitta**, and **Mahto**.
- The claim form (`Rules/Ending.h`) takes one name: **the City**, **the Awning**, or **Water and Power**, each with real civic losses and follow-up letters, followed by five megaproject **Works** (`Rules/Works.h`).

### Already built in `Game/Source/Overburden/Rules/`
- Five playable hulls: **Wren** (starter), **Heron** (dual-arm slabs), **Auk** (five hydraulic wedges kept level), **Tern** (long-range sounding and survey sales), **Pelican** (vapour bagging into propellant).
- Six rock classes (Rubble pile, Monolith, Ice-rich, Metal-rich, Fast spinner, Hollow) and **48 Named Rocks** with 13 twists (`Rules/Named.h`).
- 24x16 grid factory with 24 machine types, hopper connectivity, power and 2-tile radiator cooling, overdrive, directional threats (`Stream`, `Storm`, `Dust`, `Skimmers`), `SecondYard`, and `Outposts`/`Depots`.
- 12 alternate wreck recipes ("old drawings"), **36 Deeds** opening **6 two-way Benches** (`Rules/Deeds.h`), **164 binary Finds/Callers/Builds** (`Rules/Life.h`), infinite procedural **Strays** (`Rules/Strays.h`), and 5 **Works** with distinct delivery rules (`Lots`, `Braid`, `Window`, `Order`, `Clean`).

### Gaps with the most headroom
1. **Flat consumable supplies.** `Relief charge`, `Coolant slug`, `Kick stage`, `Patch kit`, `Anchor foam`, and `Sounding round` act as single-button fixes rather than combining with rock states and hull verbs.
2. **Designed systems not yet built.** The ~12 h Backer faction choice (Water & Power / Cooperative / Independent), 6 crew members with unique workshops, Generations (30-year apprentice handoff with four story spines), Deep Field 20-rank expeditions, Weekly Rock, **Albatross** and **Roc** hulls, Trojan Yard hull variants, and mid-sortie mechanical faults diagnosed by ear and gauge.
3. **Unmodeled flavor hooks.** `Ammonia ice` in `Data.h` warns that it boils off in a warm hold, yet hold temperature does not boil it off today. Wrecks grant alternate drawings immediately on salvage instead of going through yard teardown. Yard placement checks hopper contact and 2-tile cooling without cross-machine recovery loops or per-deck bus limits.

---

## 2. Summary of all 22 ranked entries

Entries may combine several Compendium records as a single paired synergy. Individual mechanics intentionally reappear where they power distinct pairings.

| Rank | Status | Entry (mechanics & paired synergies) | Target system | Impact | Complexity |
|---|---|---|---|---|---|
| 1 | **Selected → Phase A** | Primer and Detonator + Status Exploitation + Elemental Reaction | Consumables, Read → Crack, hulls | High | Medium |
| 2 | Backlog | Damage Control + Breakdowns and Maintenance | Mid-sortie mechanical faults, EVA | High | Medium |
| 3 | **Selected → Phase C** | Grappling Hook + Pin + Pull + Zipline | Catch phase, spinners, outpost repair | High | Med–High |
| 4 | Backlog | Food Spoilage + Stage Separation | Volatile hold boil-off, drop-tank staging | High | Low–Med |
| 5 | **Selected → Phase A** | Mark + Lure + Smoke Screen | Field Skimmers, Debris haze, Claim racers | High | Low |
| 6 | Backlog | Stagger Gauge + Linked Fate + Scan | Multi-plane Monoliths and Hollows | High | Medium |
| 7 | **Selected → Phase B** | Cross-Producer Boosts + Soft Caps + Inventory Adjacency | 24x16 yard, Second Yard, Outposts | High | Medium |
| 8 | **Selected → Phase B** | Reverse Engineering + Recipe Discovery | 12 wreck old drawings, trial recipes | High | Medium |
| 9 | Backlog | Blueprint Copying + Command Radius + Supply Lines | Outposts, Relay, Albatross | High | Medium |
| 10 | **Selected → Phase C** | Platform Bonuses + Horizontal Expansion + Sidegrade + Skill Variants | Workshop hardpoints, hull affinities, Trojan variants | High | Medium |
| 11 | **Selected → Phase D** | Hired Fleet + Goods Haulage | Spare hulls, outpost hauling, Tern sweeps | High | Medium |
| 12 | Backlog | Ride Ratings + Load Testing + Overflow Cascades | Yard dust/vibration, Overdrive, hoppers | Med–High | Med–High |
| 13 | Backlog | Paired Evolution + Property Transfer + Imbuing | Cross-drawing upgrades, hull refits | Med–High | Medium |
| 14 | Backlog | Salvage + Graveyard Payoff + Usage Dice | Tool wear, slag reclamation hopper | Medium | Low–Med |
| 15 | **Selected → Phase D** | Devil's Bargains + Route Locks | ~12 h Backer choice, lien, Inquiry | High | Medium |
| 16 | Backlog | Board Confidence + Simulated Economy + Contract Bidding + Rival Companies | Backers, market slumps, Claim racers | High | Med–High |
| 17 | Backlog | Investigation and Trial + Past Vision + Solution Sheets + Bluff Answers | Yard Correspondence, Rock No. 14, bluffs | High | Medium |
| 18 | Backlog | Flashbacks + Governing Policies + Crew Mutiny + Squad Dynamics | 6 Crew, Your split, yard ordinances | High | Low–Med |
| 19 | Backlog | Care-Shaped Growth + Stat-Raising Schedules + Move Slots + Development Curves | Generations, apprentice, Crew workshops | High | Medium |
| 20 | Backlog | Legacy Campaign + Mutable Rules + Player-Authored Goals + Shared Narration | Gen 2+ bylaws, persistent yard, logbook | High | Med–High |
| 21 | Backlog | Unbanked Collectibles + Mission Modifiers + Dynamic Weather + Scenario Trees + Bones Levels + Exposure Buildup + Fatigue and Sleep | Deep Field 20-rank expeditions, crew dose | High | Med–High |
| 22 | Backlog | Solution Histograms + Performance Classes + Asynchronous Messages + Playstyle Ratings | 48 Named Rocks, Weekly Rock | Med–High | Low–Med |

---

## 3. Detailed catalog

### Tier 1 — Core cutting, flight, and hazard loop

#### 1. Primer and Detonator + Status Exploitation + Elemental Reaction — **[SELECTED: Phase A]**
- **Compendium:** [Primer and Detonator](https://compendium.tallmove.com/synergies/primer-detonator), [Status Exploitation](https://compendium.tallmove.com/synergies/status-exploitation), [Elemental Reaction](https://compendium.tallmove.com/synergies/elemental-reaction)
- **Core concept:** One tool or supply leaves a physical condition on a target that a second action converts into a reaction neither produces on its own.
- **Clean Split application:** Turn `Coolant slug`, `Anchor foam`, `Sounding round`, and `Relief charge` into rock-seam primers detonated by cutting or hull mechanics:
  - *Thermal shock spall:* A `Coolant slug` on a heated `Metal-rich` or `Monolith` seam sets **Cryo-Embrittled**, cutting remaining hardness and eliminating scatter; triggering a `Relief charge` or a **Heron** dual-arm slab cut keeps more of the vein intact and resets tool heat.
  - *Vapour-sealed bagging:* `Anchor foam` on an `Ice-rich`, `Hollow`, or `Rubble pile` rock sets **Vapour-Sealed**, damping venting thrust and slump; splitting cleanly with the **Pelican** raises vapour capture and protects the bag on a slip.
  - *Resonant cleavage:* A `Sounding round` sets **Resonant** on a sounded rock; an **Auk** five-wedge block or `Paired beam` splits across two planes for a bonus piece without extra heat.
- **Impact / Complexity:** High / Medium

#### 2. Damage Control + Breakdowns and Maintenance — *[Backlog]*
- **Compendium:** [Damage Control](https://compendium.tallmove.com/systems/damage-control), [Breakdowns and Maintenance](https://compendium.tallmove.com/systems/breakdowns-and-maintenance)
- **Core concept:** Equipment accumulates wear between services; mid-run stress knocks out specific subsystems that worsen until diagnosed and patched by hand.
- **Clean Split application:** Directly builds the planned **Mechanical fault** hazard ("a noise that was not there yesterday"). Deferring overhaul builds wear on gimbals, vapour regulators, RCS thrusters, and radiator valves. Heat soak or debris knocks one component into a degraded state cued by audio flutter and gauge drift; players spend sortie time on an EVA bypass, use a `Patch kit`, or limp home before it spreads.
- **Impact / Complexity:** High / Medium

#### 3. Grappling Hook + Pin + Pull + Zipline — **[SELECTED: Phase C]**
- **Compendium:** [Grappling Hook](https://compendium.tallmove.com/abilities/grappling-hook), [Pin](https://compendium.tallmove.com/abilities/pin), [Pull](https://compendium.tallmove.com/abilities/pull), [Zipline](https://compendium.tallmove.com/abilities/zipline)
- **Core concept:** Physical lines anchor to moving bodies, hold targets still at the cost of occupying an arm, reel loose pieces in, or string reusable zero-thrust traverse cables.
- **Clean Split application:** Reuses the line physics and tension grammar from Gunnel's opening shift:
  - Piton tethering (`Grappling Hook`) matches spin on a `Fast spinner` without burning propellant, guarded by a live tension gauge and clean-release ("let go") control before snap-back hits the hull.
  - `Pin` holds a loose `Rubble pile` boulder or drifting slab steady on one arm (**Heron** or winch-fitted hull) while the second works; `Pull` reels tagged fragments to the claw.
  - `Zipline` links ship to a damaged outpost rig or hollow mouth so an on-site EVA repair runs without RCS fuel and cuts `RigMend` costs.
- **Impact / Complexity:** High / Med–High

#### 4. Food Spoilage + Stage Separation — *[Backlog]*
- **Compendium:** [Food Spoilage](https://compendium.tallmove.com/mechanics/food-spoilage), [Stage Separation](https://compendium.tallmove.com/mechanics/stage-separation)
- **Core concept:** Stored volatiles decay unless kept cold; craft drop spent fuel stages in sequence to shed mass mid-transit.
- **Clean Split application:** Wires up the existing `Data.h` note on `Ammonia ice` ("boils off in a warm hold"). Cutting in sunlight or with a hot hull sublimates volatile cargo until docked or chilled. Long-range **Tern** and **Pelican** runs bolt expendable `Kick stages` and drop tanks in staging order, shedding empty mass before the return burn.
- **Impact / Complexity:** High / Low–Med

#### 5. Mark + Lure + Smoke Screen — **[SELECTED: Phase A]**
- **Compendium:** [Mark](https://compendium.tallmove.com/abilities/mark), [Lure](https://compendium.tallmove.com/abilities/lure), [Smoke Screen](https://compendium.tallmove.com/abilities/smoke-screen)
- **Core concept:** Transponder tags hold lock through obscuration, decoys pull attention away from real targets, and particulate screens break sensor tracking without force.
- **Clean Split application:** Extends **Skimmer**, **Claim racer**, and **Debris haze** counterplay into active flight:
  - `Mark` builds on `Tag clamp` so tagged fragments keep projected drift vectors and drone lock inside dense debris haze or unlit Shade pockets.
  - `Lure` deploys a field spoof buoy broadcasting a rich ore echo to draw dark-running skimmers or claim racers away from your cut.
  - `Smoke Screen` vents 1.5 t of waste rock (`Item::Rock`) as straight-line reflective grit (solid grains in vacuum, per [05-quality-bar.md](05-quality-bar.md)) that breaks lidar lock alongside `Cold running`, trading today's stealth for a small `wake` rise.
- **Impact / Complexity:** High / Low

#### 6. Stagger Gauge + Linked Fate + Scan — *[Backlog]*
- **Compendium:** [Stagger Gauge](https://compendium.tallmove.com/systems/stagger-gauge), [Linked Fate](https://compendium.tallmove.com/abilities/linked-fate), [Scan](https://compendium.tallmove.com/abilities/scan)
- **Core concept:** Scanning reveals linked weak points whose stress shares a common break threshold.
- **Clean Split application:** Sounding (`Scan`) maps coupled crystal planes inside `Monolith` and `Hollow` rocks. On the **Auk**, driving one wedge transfers sympathetic load to coupled nodes on a shared break meter, enabling clean chain splits or risking an unplanned collapse inside hollows.
- **Impact / Complexity:** High / Medium

---

### Tier 2 — Yard factory, crafting, and fleet expansion

#### 7. Cross-Producer Boosts + Soft Caps + Inventory Adjacency — **[SELECTED: Phase B]**
- **Compendium:** [Cross-Producer Boosts](https://compendium.tallmove.com/synergies/cross-producer-boosts), [Soft Caps](https://compendium.tallmove.com/scaling/soft-caps), [Inventory Adjacency](https://compendium.tallmove.com/synergies/inventory-adjacency)
- **Core concept:** Neighboring distinct machines boost one another via physical handoffs, while stacking too many copies of the same machine on one bus yields diminishing returns.
- **Clean Split application:** Upgrades the 24x16 yard deck beyond simple hopper reach and 2-tile radiator cooling:
  - Edge-adjacent thermal recovery (`Smelter`, `GlassFurnace`, or `Reactor` feeding `Ice retort` or `Sinter press`) cuts cooling load and speeds the consumer; slag and warm-water links trim input and power costs; clean-room machines (`Assembly`, `Separator`) lose speed beside dusty crushers unless shielded by a `Dust fence`.
  - Three or more identical high-draw machines (`power <= -30 kW`) on Yard 3 hit a bus-impedance soft cap (`1.0 / 1.0 / 0.85 / 0.72 / 0.60`), giving a concrete engineering reason to diversify layouts and expand to `SecondYard` and `Outposts`.
- **Impact / Complexity:** High / Medium

#### 8. Reverse Engineering + Recipe Discovery — **[SELECTED: Phase B]**
- **Compendium:** [Reverse Engineering](https://compendium.tallmove.com/crafting/reverse-engineering), [Recipe Discovery](https://compendium.tallmove.com/crafting/recipe-discovery)
- **Core concept:** Found assemblies must be broken down at a bench to reveal blueprints, and testing unlisted input combinations permanently logs new recipes.
- **Clean Split application:** Replaces instant wreck-popup choices for the 12 alternate "old drawings":
  - Wreck salvage brings a derelict assembly back to Yard 3, where a teardown pass (accelerated by spending a `Sounding round` for non-destructive scan) reveals both candidate recipes before you dismantle for one drawing and recover scrap from the discarded half.
  - A trial run slot on `Smelter`, `GlassFurnace`, `PolymerReactor`, `SinterPress`, and `Fabricator` lets players test alternate feedstock pairs (`Silicate` + `Waste rock`, `Carbon clay` + `Ammonia`, etc.) to permanently log off-book recipes in `s.drawings[]`.
- **Impact / Complexity:** High / Medium

#### 9. Blueprint Copying + Command Radius + Supply Lines — *[Backlog]*
- **Compendium:** [Blueprint Copying](https://compendium.tallmove.com/crafting/blueprint-copying), [Command Radius](https://compendium.tallmove.com/mechanics/command-radius), [Supply Lines](https://compendium.tallmove.com/mechanics/supply-lines)
- **Core concept:** Master plans stamp limited-use tooling copies for remote sites that run at full speed only inside an active relay and supply link.
- **Clean Split application:** Yard 3 archives master `Old drawings` and mills finite-run tooling dies (e.g., 10 batches) hauled to `Outposts` or the planned **Albatross**. Outpost rigs and haulers run at full rate only inside `Relay` or **Albatross** command radius with an intact route; solar storms knocking a relay offline drop remote rigs to safe idle until cleared.
- **Impact / Complexity:** High / Medium

#### 10. Platform Bonuses + Horizontal Expansion + Sidegrade + Skill Variants — **[SELECTED: Phase C]**
- **Compendium:** [Platform Bonuses](https://compendium.tallmove.com/synergies/platform-bonuses), [Horizontal Expansion](https://compendium.tallmove.com/scaling/horizontal-expansion), [Sidegrade](https://compendium.tallmove.com/scaling/sidegrade), [Skill Variants](https://compendium.tallmove.com/scaling/skill-variants)
- **Core concept:** Chassis grant affinity bonuses to specific equipment classes while progression unlocks equal-tier functional variants bounded by hardpoints and weight.
- **Clean Split application:** Directly enforces Pillar 4 ("every upgrade changes what you can do"):
  - Three dock-swappable hardpoints (**Cutter head**, **Sounder cartridge**, **Catch/Utility rig**) with real dry-mass tonnes that feed `Mass(s)` and `BurnFuel(s)` directly.
  - Each hull carries a chassis platform bonus (**Wren** zero mass penalty on light heads and fits `SmallHands`; **Heron** halves pin heat; **Auk** steadies wedges with the Harmonic head; **Tern** boosts survey sales with Deep-Wave array; **Pelican** raises vapour bagging with Low-Plume Cryo-Head). Gives future **Trojan Yard** variants an expressive design surface without vertical DPS creep.
- **Impact / Complexity:** High / Medium

#### 11. Hired Fleet + Goods Haulage — **[SELECTED: Phase D]**
- **Compendium:** [Hired Fleet](https://compendium.tallmove.com/systems/hired-fleet), [Goods Haulage](https://compendium.tallmove.com/systems/goods-haulage)
- **Core concept:** Owned idle craft are staffed with hired operators on recurring haulage or light work routes minus wages and upkeep.
- **Clean Split application:** Keeps retired **Wren**, **Heron**, and **Tern** hulls working after higher tiers unlock. Any owned ship not on the active pad can be staffed for outpost haulage, bulk common mining (at 65% yield, never rare veins cleanly, draining real site tonnage), or **Tern** partial survey sweeps (max 2 knocks, handing rarity back to you). If cash and propellant cannot cover wages and fuel, the boat stands down at berth with no penalty or lost hull.
- **Impact / Complexity:** High / Medium

#### 12. Ride Ratings + Load Testing + Overflow Cascades — *[Backlog]*
- **Compendium:** [Ride Ratings](https://compendium.tallmove.com/mechanics/ride-ratings), [Load Testing](https://compendium.tallmove.com/mechanics/load-testing), [Overflow Cascades](https://compendium.tallmove.com/mechanics/overflow-cascades)
- **Core concept:** Built layouts produce continuous environmental ratings; running past rated load without testing causes cascading physical jams.
- **Clean Split application:** The 24x16 yard computes dust load, thermal margin, and deck vibration. Precision `Control core` lines and Birgitta's assay work need low-dust, low-vibration tiles. Pushing `Overdrive` without load testing or letting a hopper fill spills slag onto adjacent tiles, raising `wake` until drones clear it.
- **Impact / Complexity:** Med–High / Med–High

#### 13. Paired Evolution + Property Transfer + Imbuing — *[Backlog]*
- **Compendium:** [Paired Evolution](https://compendium.tallmove.com/synergies/paired-evolution), [Property Transfer](https://compendium.tallmove.com/crafting/property-transfer), [Imbuing](https://compendium.tallmove.com/crafting/imbuing)
- **Core concept:** Pairing two specific modules creates a combined capability; deterministic surface treatments fit a strict budget and can transfer across retired frames.
- **Clean Split application:** Pairing the **Pelican** vapour bag with the `Cold cell` drawing unlocks in-situ steam thrust. Deterministic mass-budgeted coatings (aerogel baffle, carbide edge) avoid RNG stat rolls, and seasoned gimbals transfer from a retiring hull into a Trojan variant or across Generations.
- **Impact / Complexity:** Med–High / Medium

#### 14. Salvage + Graveyard Payoff + Usage Dice — *[Backlog]*
- **Compendium:** [Salvage](https://compendium.tallmove.com/crafting/salvage), [Graveyard Payoff](https://compendium.tallmove.com/synergies/graveyard-payoff), [Usage Dice](https://compendium.tallmove.com/mechanics/usage-dice)
- **Core concept:** Consumables step down a wear die when pushed hard; discarded material feeds a secondary reclamation pool.
- **Clean Split application:** Wedge tips, cutter lenses, and `Decoy crates` step down a wear die only on slips and bursts (clean splits never wear them down). Worn tips, burst fines, and trimmed slag collect in a reclamation hopper fueling `Sinter press` ballast, `Storm cellar` shielding, or cheap `Anchor foam` filler.
- **Impact / Complexity:** Medium / Low–Med

---

### Tier 3 — Factions, inquiry, market, and narrative friction

#### 15. Devil's Bargains + Route Locks — **[SELECTED: Phase D]**
- **Compendium:** [Devil's Bargains](https://compendium.tallmove.com/mechanics/devils-bargains), [Route Locks](https://compendium.tallmove.com/mechanics/route-locks)
- **Core concept:** Early lifeline offers bundle an immediate gain with a lasting liability; cumulative bargains and stances commit the campaign to one faction path and close the others.
- **Clean Split application:** Implements the planned ~12 h **Backer choice** (Ceres Water & Power / Ceres Cooperative / Independent) as earned financial compromise under the 160,000 cr lien rather than a cold three-button popup. Four early bargains (lien deferral for yard metering, Cooperative rig credit tied to distress duty, Kent's off-chart tip waiving public rescue cover, dock insurance rider) plus `Inquiry.h` stances shift faction standing; finishing Beacon Line triggers a route lock that keeps only viable backers on the table and binds real economic, rescue, and contract trade-offs.
- **Impact / Complexity:** High / Medium

#### 16. Board Confidence + Simulated Economy + Contract Bidding + Rival Companies — *[Backlog]*
- **Compendium:** [Board Confidence](https://compendium.tallmove.com/systems/board-confidence), [Simulated Economy](https://compendium.tallmove.com/systems/simulated-economy), [Contract Bidding](https://compendium.tallmove.com/mechanics/contract-bidding), [Rival Companies](https://compendium.tallmove.com/systems/rival-companies)
- **Core concept:** AI competitors contest claims and bid on delivery pledges while seasonal patrons adjust credit and permits via a confidence gauge.
- **Clean Split application:** Turns `Claim racers` into named Ceres yards competing on freshly sounded seams and seasonal **Awning** / **City** bids where you declare purity and deadlines for higher pay. Flooding a slumped market or missing pledged lots drops backer confidence and tightens credit or permits until you pivot to **Tern** survey sales or refined parts.
- **Impact / Complexity:** High / Med–High

#### 17. Investigation and Trial + Past Vision + Solution Sheets + Bluff Answers — *[Backlog]*
- **Compendium:** [Investigation and Trial](https://compendium.tallmove.com/systems/investigation-and-trial), [Past Vision](https://compendium.tallmove.com/abilities/past-vision), [Solution Sheets](https://compendium.tallmove.com/mechanics/solution-sheets), [Bluff Answers](https://compendium.tallmove.com/mechanics/bluff-answers)
- **Core concept:** Players reconstruct past events into a dossier, solve structured claims forms against rival testimony, and plant false reports to misdirect rivals.
- **Clean Split application:** Extends `Inquiry.h` and the open question of whether Water & Power answers for hiding No. 14. Scanning caps and tug black boxes replays audio/burn traces (`Past Vision`: pump noise, braking times, dye lots), filled onto a structured registry sheet (`Solution Sheets`). In the field, filing a false survey note (`Bluff Answers`) steers claim racers and skimmers onto barren rock.
- **Impact / Complexity:** High / Medium

#### 18. Flashbacks + Governing Policies + Crew Mutiny + Squad Dynamics — *[Backlog]*
- **Compendium:** [Flashbacks](https://compendium.tallmove.com/mechanics/flashbacks), [Governing Policies](https://compendium.tallmove.com/mechanics/governing-policies), [Crew Mutiny](https://compendium.tallmove.com/systems/crew-mutiny), [Squad Dynamics](https://compendium.tallmove.com/systems/squad-dynamics)
- **Core concept:** Standing policy slots govern day-to-day trade-offs and crew morale; during crises, players spend goodwill to declare retroactive preparation.
- **Clean Split application:** A 3-slot **Yard Charter Board** sets operational rules (double-tether mandate, zero-vent tailings, piece-rate overtime) affecting fatigue, safety, lien speed, and morale across the six crew. Cutting `Your split` while pushing overtime triggers non-violent work slowdowns or dock walkouts. During sudden blowouts or audits, spending Crew Goodwill invokes a brief pre-shift flashback (e.g., Anita pre-scoring a relief line or Mahto filing a waiver) that solves the immediate snag while recording a favor owed.
- **Impact / Complexity:** High / Low–Med

---

### Tier 4 — Generations, Deep Field, and endless mastery

#### 19. Care-Shaped Growth + Stat-Raising Schedules + Move Slots + Development Curves — *[Backlog]*
- **Compendium:** [Care-Shaped Growth](https://compendium.tallmove.com/mechanics/care-shaped-growth), [Stat-Raising Schedules](https://compendium.tallmove.com/mechanics/stat-raising-schedules), [Move Slots](https://compendium.tallmove.com/mechanics/move-slots), [Development Curves](https://compendium.tallmove.com/mechanics/development-curves)
- **Core concept:** Scheduled training shapes an apprentice while a hidden record of habits steers their adult role; veterans age through peak and retirement curves, and finite active slots force retiring old techniques.
- **Clean Split application:** Powers the planned **Generations** handoff and six crew workshops. Assigning an apprentice between Luis's sounding bench, Birgitta's still, and Anita's blast rack trains skills, while unannounced habits (red-margin greed, crew share cuts, answered maydays) pick which of the four generational story spines begins at year 30. Veterans retire across the span, and bounded technique slots archive old habits into ship manuals for the next pilot.
- **Impact / Complexity:** High / Medium

#### 20. Legacy Campaign + Mutable Rules + Player-Authored Goals + Shared Narration — *[Backlog]*
- **Compendium:** [Legacy Campaign](https://compendium.tallmove.com/mechanics/legacy-campaign), [Mutable Rules](https://compendium.tallmove.com/mechanics/mutable-rules), [Player-Authored Goals](https://compendium.tallmove.com/mechanics/player-authored-goals), [Shared Narration](https://compendium.tallmove.com/mechanics/shared-narration)
- **Core concept:** Earlier campaigns permanently scar the map and rewrite operating rules; players state personal goals on the record while another voice shares commentary in the log.
- **Clean Split application:** Carries physical yard scars, stripped regions, and completed **Works** into Gen 2+ while rewriting Ceres bylaws (e.g., signing No. 14 to Water & Power adds metered Stray permits; signing to the City lowers water bills and reshapes ice-hauler work). Pilots inscribe 2–3 Charter Vows in the logbook, and the apprentice appends candid counter-notes judging how they were kept.
- **Impact / Complexity:** High / Med–High

#### 21. Unbanked Collectibles + Mission Modifiers + Dynamic Weather + Scenario Trees + Bones Levels + Exposure Buildup + Fatigue and Sleep — *[Backlog]*
- **Compendium:** [Unbanked Collectibles](https://compendium.tallmove.com/mechanics/unbanked-collectibles), [Mission Modifiers](https://compendium.tallmove.com/systems/mission-modifiers), [Dynamic Weather](https://compendium.tallmove.com/systems/dynamic-weather), [Scenario Trees](https://compendium.tallmove.com/mechanics/scenario-trees), [Bones Levels](https://compendium.tallmove.com/mechanics/bones-levels), [Exposure Buildup](https://compendium.tallmove.com/systems/exposure-buildup), [Fatigue and Sleep](https://compendium.tallmove.com/systems/fatigue-and-sleep)
- **Core concept:** Multi-stage runs apply forecasted rules and shifting hazards to provisional loot that only counts once extracted; failed runs leave persistent salvage sites and branch into recovery scenarios, while radiation and fatigue enforce rest.
- **Clean Split application:** Backbone for the planned **Deep Field 20-rank expeditions** (3 to 6 h runs past Saturn). Ranks layer forecasted rules (faint sun, dead comms, brittle hulls) and solar/dust fronts. Cargo counts only once returned to a depot or yard; failed runs leave a persistent derelict recovery site (`Bones Levels`) and branch into rescue scenarios (`Scenario Trees`). Radiation dosimetry and EVA fatigue turn crew dose limits from [01-game-design.md](01-game-design.md) into concrete pacing decisions.
- **Impact / Complexity:** High / Med–High

#### 22. Solution Histograms + Performance Classes + Asynchronous Messages + Playstyle Ratings — *[Backlog]*
- **Compendium:** [Solution Histograms](https://compendium.tallmove.com/mechanics/solution-histograms), [Performance Classes](https://compendium.tallmove.com/scaling/performance-classes), [Asynchronous Messages](https://compendium.tallmove.com/mechanics/asynchronous-messages), [Playstyle Ratings](https://compendium.tallmove.com/mechanics/playstyle-ratings)
- **Core concept:** Completed puzzles plot player efficiency on multi-axis histograms under rated equipment classes, with short player notes surfacing asynchronously for later visitors.
- **Clean Split application:** Upgrades the **48 Named Rocks** and the planned **Weekly Rock** without adding timers or streaks. Runs plot clean split %, return margin, tonnes/min, and zero-supply runs alongside a classification (Surgeon, Quarryman, Cold-Runner). Homologated contracts cap hull mass or plume rating, and brief buoy/chalk notes on wrecks or weekly rocks ("knock 3 lies, shift 0.13 high") give offline-friendly community feel.
- **Impact / Complexity:** Med–High / Low–Med

---

## 4. Source notes
- Dataset downloaded on 29 December 2026 from `https://compendium.tallmove.com/data/` (`mechanics.json`, `synergies.json`, `crafting.json`, `scaling.json`, `systems.json`, `abilities.json`, `edges.csv`, `effect-pairs.csv`).
- All 101 Compendium IDs cited across the 22 entries were verified verbatim against those six JSON catalogs before publication.
