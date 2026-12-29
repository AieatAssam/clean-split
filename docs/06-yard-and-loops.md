# The yard, rarity and the loops that pull you on

What is **playable now** and what is only designed is marked in each section. Numbers live in one place, `Game/Source/Overburden/Rules/Data.h`, which the game, the tests and the pacing simulator all read.

## The rule that holds it together

**Flying and cracking rock is the game. Factories feed it.** A yard left alone earns nothing: it runs dry within hours. Everything it makes comes back to the ship as a better tool, a supply for one hard crack, or the way into a richer region.

## Loops, from seconds to months

| Loop | Length | What happens | What makes you do one more |
|---|---|---|---|
| Crack | 1 to 2 min | Sound, heat, let go, catch | The echo says there is a vein, and it is not out yet |
| Sortie | 10 to 15 min | Pick a rock, fill the hold, judge the weight, come home | One more piece fits, and the margin is still green |
| Yard turn | 2 to 5 min | Land ore, set recipes, sell, build | A machine is waiting for one thing you know where to find |
| Unlock | about 45 min early, 2 to 4 h later | Money, a part you made and knowledge you earned, together | "Nearly there" always lists the four closest |
| Charter | 12 to 50 h | Deliver goods to open the next region | New rock, new rarity, new trouble |
| Works | months | Five projects of five stages each | Each stage pays, and changes how you mine, sell or travel |

We want people to look forward to the next session, not feel punished for ending this one. So the game saves at every docking, nothing decays while it is closed, and there are no streaks, daily logins, timers to buy out or purchases. The pull has to come from a plan half finished.

## Materials: how many, how rare, how hard

**Playable now.** Thirteen raw materials in five rarities, 10 refined goods, 6 parts, 6 supplies and drones.

| Rarity | Materials | Where | Why it is hard |
|---|---|---|---|
| Common | Ice, nickel-iron, carbon clay, silicate, waste rock | Anywhere | It is heavy |
| Uncommon | Sulfide ore, ammonia ice, chromite | The Shoals onward | It sits in veins you must find by sounding |
| Rare | Platinum ore, rare-earth phosphate | Mostly the Drift onward | A burst scatters half |
| Very rare | Presolar grains, lonsdaleite | The Shade and the Deep Field | A burst destroys all of it |
| Unique | Icosahedrite | About one rock in a hundred, Deep Field only | As above, by the gram |

Rarity and risk climb together. Measured over thousands of generated rocks, veins of rare or better sit in 1% of rocks in the Shoals, 9% in the Drift, 26% in the Shade and 49% in the Deep Field.

Each deposit is also poor, normal or rich (0.6, 1 or 1.7 times the yield). About one clean split in 25 is a **bright split** worth 1.8 times as much. Clean splits in a row add 5% ore each, up to 40%, until a burst ends the run. Poor pieces raise the floor for the next, so bad luck runs out.

## Discovery

Four regions open in turn as the charter works are finished: the Shoals round the yard, the Drift (beacon line), the Shade behind a dead moonlet with no direct Sun (repair dock), and the Deep Field (relay station). Three capped rocks from Gunnel's log sit in them: number six is hollow, number eleven holds platinum ore, number fourteen is ice all the way through. The jobs for eleven and fourteen count only when a piece is aboard and landed.

**Playable now.** Knowledge comes in steps, and each step costs time you could spend cutting.

1. A rock is an unknown dot on the chart.
2. Fly near or send a survey pulse, and you learn its class.
3. One sounding: faint echo, or nothing. Two: how rare the vein is. Four: what it is and how much.
4. Every sounding also narrows the strain window for good, so prospecting and cutting are the same skill.
5. The deep ear reads rarity from two kilometres.
6. Dead survey ships hold **old drawings**: two recipes aboard, room to save one. Twelve exist. They change what your factory needs, such as frames from waste rock or motors without circuits.

## The factory

**Playable now.** A 24 by 16 deck you build on by hand.

- Everything must **join the hopper** by conveyor or by touching something that does.
- Machines need **power** and shed **heat**. Radiators only cool what stands within two squares, so layout is a puzzle of space.
- Before placing a machine, check its power and heat at load. Brackets mark running neighbours that share an edge. Each benefit applies once per machine.
- A smelter, glass furnace or reactor can send waste heat to a retort or sinter press. The source needs 15% less cooling and the receiver runs 20% faster. Warm water from a retort cuts power draw at an electrolyser or polymer reactor by 12%.
- A sinter press loads the full batch. If a smelter or glass furnace next door supplies slag when the batch finishes, the press returns 15% of the rock to stores.
- Dust from a sinter press or auto-cutter slows an adjacent assembly bay or separator by 10%. Put a working dust fence within five tiles of the affected machine.
- On Yard 3, machines drawing at least 30 kW share a bus by type. Count running copies in placement order. The first two run at full speed, the third at 85%, the fourth at 72% and the rest at 60%. The second yard and outposts have separate buses.
- 24 kinds of machine: refineries for water, propellant, steel, copper, chrome steel, glass, polymer, nitrate, building block and platinum, then fabricators and assembly bays for frames, circuits, motors, magnets, cutters, control cores and drones.
- **Chains are 1 to 5 steps deep.** A control core needs platinum, circuits and magnets, which need four different kinds of rock.
- Machines say what is wrong in plain words above themselves: waiting for input, short of power, running hot.
- **Overdrive** runs a machine at up to 200% for about two and a half times the power and heat.

A test proves that every part and unlock can be reached from raw rock alone. It caught four dead ends that would have stranded a player, including a glass furnace that needed glass to build.

### Automation, in the order it arrives

Standing orders sell surplus. Catch drones fetch pieces. The foreman switches recipes to hold your stock levels. Haul drones empty the ship. Cutter rigs, outposts and outpost haulers mine without you. Drones lose a fifth of what they carry, and rigs are clumsy with the rarest veins. **Your hands stay the best tool.**

### Later: a second yard, depots and survey sales

**Playable now.** The second yard is one line fed from your stores: choose what it makes, and a change costs it twelve hours. Depots let you leave ore at an outpost and fill the tank, so a long trip pays. With a Tern you can sound rocks from far off and sell what you learned instead of cutting.

## The Awning: seeing what your work does

**Playable now.** Once the beacon line is finished, the Awning tab takes parts for lead sails, one at a time. Early sails need polymer, steel and circuits. Late ones need control cores and a trace of the rarest crystal. The last is worth about ten times the first.

Everything below is standing in the world, driven by what you have delivered. None of it is a menu picture.

| You deliver | You see |
|---|---|
| Beacon line | 14 lit buoys, one at a time, along the road to the Drift |
| Repair dock | A cradle beside the yard, then a freighter moored in it |
| Relay station | A 50 m mast with three dishes, turning |
| Ceres Mirror | 37 mirror panels going up one by one, flashing in the sun |
| Anything at all | Lights coming on, district by district, in the crater city on the night side; up to 18 ships on the lanes |
| More of anything | Stores piling up on the two side decks, four more stacks as traffic grows |
| Parts for a sail | The sail spreading at its berth |
| A finished sail | A short film of it leaving, and one more bright point in formation sunward |

The Awning page shows Section 19 filling in, the warming rate falling from 0.90 to 0.20 °C a decade, and letters from people who live under it. The page never says you saved them. The letters report small things: a school that has lessons in the afternoon again.

## Sharing the pay

**Playable now.** On the Market page you choose *Your split*. Keep it all, or split it clean: the yard crew gets a fifth of your pay, after the lien. In return the yard runs a fifth faster, damaged machines mend by about 10% a day, and a tow is free. A small yard barely notices the speed, so early on it is insurance. A large one earns it back. You can change your mind at any time.

## Defending what you built

**Playable now.** There are no guns. Trouble is forecast 5 hours ahead in game time (5 real minutes), or 10 with a watch post, and each kind has at least two answers. A busy yard throws more debris and draws more of it, and dumping waste nearby makes it worse.

| Trouble | What it does | Answers |
|---|---|---|
| Debris stream | Strikes from one side, in lanes | Bumper walls on that side, nets, move the fragile machines inward, mend |
| Dust front | Panels and radiators fouled for hours | Dust fences, spare power, a reactor |
| Solar storm | Burns out electronics | Storm vault, or shut the yard down and wait |
| Skimmers | Steal part of your most valuable stock | Decoy crate, watch post lights, sell before they come |

In the tests a wall on the right side stops every strike of a stream that otherwise lands more than two hits a time. A yard left untended for 3,000 hours can still be repaired. Nothing is ever destroyed outright.

**Outposts** go on rock you have sounded four times. They hold 30 tonnes, take up to 3 shields (6 with armour) and can be damaged, never lost. A damaged rig can be mended for up to 9,000 cr, and the haulers mend slowly as they call. A rig on a finished rock can be taken home: the frames and the motor come back, the 30,000 cr does not.

## Supplies

**Playable now.** Power-ups are objects you make, carry and use up: relief charge (wider window), coolant slug, kick stage (free burn), patch kit, anchor foam (stills loose rock) and sounding round.

## The late game

**Playable now.**

- **Named rocks.** 48 rocks that people tell stories about. Each breaks one rule and has a mark to beat. They are found on the chart, and a try can always be repeated.
- **The claim.** When the last job is done, Rosa puts a form on the table. The water in number fourteen can go to the city, the Awning, or Water and Power. It is signed once and changes prices and letters from then on.
- **The Works.** Ceres Mirror, Vesta Tether, Ring Barges, Trojan Yard and Deep Antenna. A stage finished is news in the yard and a lasting change to the rules.

## What the simulator says

`tests/pacing.cpp` plays the real rules with four simple bots for 300 hours. Bots are not people. This finds dead ends and runaway income. It cannot find fun. Figures are medians over several yards.

| Bot | Credits an hour | Lien cleared | Last region | First big hull | Works all built |
|---|---|---|---|---|---|
| Careful, builds factories | 91,390 | 21 h | 69 h | 71 h | 184 h |
| Careful, never builds | 39,651 | 24 h | 93 h | never | never |
| Careless, builds factories | 79,799 | 25 h | 100 h | 100 h | 224 h |
| Leaves the yard running | 0 | never | never | never | never |

The first mirror segment took 108.4 hours for the factory bot, 196.2 for the hand miner and 140.9 for the careless builder. The hand miner now delivers purchased parts in batches and commits them to the charter before reserving anything for upgrades. These runs exercise the economy independently of Rosa’s jobs and rewards.

Minutes between new things, nine in ten within and the longest in any yard. New means an unlock, a material, a region, a drawing, a stage of the Works, a named rock first tried or beaten, a find, a caller, a caller settled, or a build finished. Ranks, deeds and repeat sails do not count. These are the highest of four runs of 44 yards for each bot, and none of those yards was used to tune anything.

| Bot | 1 to 10 h | 10 to 60 h | 60 to 120 h | 120 to 200 h | 200 to 300 h |
|---|---|---|---|---|---|
| Careful, builds factories | 51, 83 | 67, 85 | 70, 103 | 73, 107 | 82, 130 |
| Careful, never builds | 75, 83 | 76, 95 | 75, 107 | 80, 116 | 82, 118 |
| Careless, builds factories | 63, 88 | 78, 102 | 85, 118 | 94, 110 | 78, 108 |

- **These figures have finds, callers and builds switched on**, as the game has them.
- **The test fails** if any yard of any of the three waits more than 3 hours at any time up to hour 300, if one wait in ten of a careful bot is over 90 minutes, if any yard has fewer than two new things between minutes 24 and 42, or if Smelting or the first ship comes clearly later than in the same yards without finds and callers. It checks 11 tuning yards and 44 others. `pace wide SEED YARDS` runs it on any others.
- **It no longer runs out.** The table of finds is used up between hours 240 and 272. Lost ships, growing orders, marks and the yearly count carry on. Past hour 300 what comes is mostly those, and a player will come to know the parts they are made from.
- **Rigs are used and measured.** About three are at work, and their ore is worth 7% of what is earned. Until now rigs broke within about 20 hours of play and nothing could mend them.
- **The table is for a player who leaves the benches empty.** With all six filled the bot earned about 9% more when last measured.
- **Care pays 19% more than carelessness.** Clean splits in a row add 5% ore each, up to 40%, and a burst resets the run. The bonus shows beside the cargo figure and under the words "Clean split", and each landing ends with a pay slip: tonnes, splits, worth.

## What we took from other games

Read from community wikis in December 2026. "So we" is our own judgment.

| Game | How it works | So we |
|---|---|---|
| [Factorio](https://wiki.factorio.com/Science_pack) | Research eats several products at once, so every goal starts a production problem | Unlocks need money, a part and knowledge together |
| [Factorio pollution](https://wiki.factorio.com/Pollution) | Industry spreads and provokes attacks | A busy yard draws debris. No enemies, same bargain |
| [Satisfactory milestones](https://satisfactory.wiki.gg/wiki/Milestones) | Deliver parts to open tiers | The charter |
| [Satisfactory hard drives](https://satisfactory.wiki.gg/wiki/Hard_Drive) | Crash sites give a choice of alternate recipes | Old drawings in wrecks, choose one of two |
| [Satisfactory nodes](https://satisfactory.wiki.gg/wiki/Resource_node) and [clock speed](https://satisfactory.wiki.gg/wiki/Clock_speed) | Deposits differ in purity; faster costs disproportionate power | Grades and overdrive |
| [EVE moon mining](https://wiki.eveuniversity.org/Moon_mining) | Rarer ore sits in riskier space; surveying is a skill of its own | Four regions, and soundings that pay twice |
| [EVE planetary industry](https://wiki.eveuniversity.org/Planetary_Industry) | Each processing step multiplies value | Refining is worth more at every step, never free money |
| [Deep Rock Galactic hazard levels](https://deeprockgalactic.wiki.gg/wiki/Hazard_Level) | Players pick more danger for more pay | You choose how deep to fly |
| Oxygen Not Included meteor showers | Forecast, seasonal bombardment you build around | Forecast streams from a known side |
