# Progression and endgame

All hours and prices here are **design targets to tune by playtest**, not measurements. About the first 110 hours of unlocks, factories and regions are now playable and simulated: see [The yard, rarity and the loops](06-yard-and-loops.md). Where the two differ, that page is current.

## The hull ladder

Prices are set so that each hull costs a known number of typical sorties. Income is net of fuel, repairs and the lien.

| Tier | Hull | Length | Ore hold | Price | Typical net per sortie | Sorties to next | Sortie length | Reached at | New thing you can do |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Wren | 18 m | 12 t | inherited | 9,000 | 12 | 35 min | 0 h | Laser, gripper, thumper |
| 2 | Heron (playable) | 30 m | 36 t | 40,000 and 2 frames | not measured alone | not measured | not measured | about 21 h | Two arms on one rock: both in the marks frees a slab three times the size |
| 3 | Auk (playable) | 46 m | 84 t | 200,000 and goods | not measured alone | not measured | not measured | about 72 h (first one) | Clamps on, splits monoliths with hydraulic wedges |
| 3 | Tern (playable) | 38 m | 36 t | 200,000 and goods | not measured alone | not measured | not measured | about 72 h (first one) | Long range, deep sounding, sells surveys as well as ore |
| 3 | Pelican (playable) | 37 m | 72 t | 200,000 and goods | not measured alone | not measured | not measured | about 72 h (first one) | Bags vapour, makes its own propellant from ice |
| 4 | Albatross | 140 m | 1,200 t | 3,000,000 | 500,000 | 48 | 75 min | 45.5 h | Swarms, a factory that flies, other hulls dock with it |
| 5 | Roc | 600 m | 40,000 t | 24,000,000 | 3,000,000 | - | 90 min | 105.5 h | Swallows whole asteroids, moves small ones |

Yard 3 owes 160,000 cr. Each payment puts 20% toward that debt until it clears. If the crew has a share, they take 20% of what remains. A 10,000 cr sale leaves 6,400 cr while both deductions apply, or 8,000 cr once the debt clears. Fuel and repairs are separate expenses.

### Campaign balance in 0.32

- After the first sail, Debris nets opens both responses to skimmers. A decoy costs 12,000 cr and two frames to unlock, then 3,500 cr to place. It absorbs a single raid. A watch post costs 20,000 cr and a circuit to unlock, then 9,000 cr to place. It halves losses on repeated raids.
- The sample for Rosa must come from the right rock. A player or drone can collect it. Visiting a previously mined site with unrelated ore no longer satisfies the job.
- Outposts needs Assembly, Debris nets, monolith rank 1, three frames and 40,000 cr. Installing the first rig costs another three frames, one motor and 30,000 cr. The chart prefers a fully sounded site and breaks ties by remaining tonnage.
- The relay takes 14 t of chrome steel, eight magnets, three drones and 14 t of copper. The first mirror segment needs six control cores, four diamond cutters, 48 t of chrome steel and 140 t of glass. Existing deliveries count toward the new orders.
- The Market sells manufactured goods at 2.6 times list price. Players can buy parts for the charter while keeping their own yard small. Raw rare ores still require mining. A sale moves the price down to a floor of 20% of list. Selling in smaller lots at the same instant earns the same total.

See [the measured pacing runs](06-yard-and-loops.md) for completion times. The bots skip the story, so their times exclude Rosa’s payments and the time spent collecting her evidence.

These are **fastest-path mining hours**. They assume all profit is saved and leave out refits, failed sorties, docking and story, so real play will run longer.

At 10 hours a week, the Roc arrives around week 11. The story ends around week 6.

**Early hulls never retire.** The Wren fits where the Roc cannot, so hollow rocks, rescues and most Named Rocks still need small hands.

### The moment of buying

The pad stands empty while the shop shows a ship you do not own. When you pay, the page goes away for about six seconds: she comes in over the yard and sets down, her whole length in the picture, and her name appears with what she carries. A part gets a shorter shot, 3.6 seconds, with the lens beside the place where it is fitted. Any press ends the shot. The rules are done before it begins, so nothing depends on watching it. The code is in `Buy.cpp`, and the parts are in `Fit.cpp`.

## Four ladders that climb together

1. **Hulls and tools** (credits): what you can do.
2. **Knowledge** (doing): each rock class has 10 ranks. Ranks shrink the error band on your readings and reveal new planes. They cannot be bought.
3. **People** (choices): six possible crew, each with a story, a workshop on the ship and a technique only they teach.
4. **Places** (deliveries): habitats grow in stages you can see on approach: more lights, new docks, gardens, a school, music.

One of the four should always be within one sortie of a step.

## Three disciplines

| Discipline | Early | Middle | Late (pick one) |
|---|---|---|---|
| Cut | Pulse beam, relief cuts | Paired beams, shear along crystal bands | **Surgeon**: one perfect core. **Quarryman**: whole faces at once |
| Haul | Better net, trim saw | Mass driver throws ore home | **Freight**: bulk lines. **Courier**: small, rare, fast |
| Endure | Storm cellar, patch kit | Self-made propellant, cold running | **Hermit**: months out. **Harbourmaster**: network of depots |

Re-speccing costs a dock visit and a fee, never a restart.

**In the rules now: six benches.** Each holds two fittings and has room to mount one. A deed opens it, the first fitting is free, and changing over costs a rising fee at the dock. The workshop pages for them are still to come.

| Bench | Opened by | One | Or the other |
|---|---|---|---|
| Cutter tip | 40 clean splits | Fine tip: more room between the marks, slower | Broad tip: faster, less room |
| Hold floor | 25 clean in a row | Sorting grid: half the waste | Saddle tanks: more ore and propellant |
| Cooling pump | 50 trips without a tow | On the cutter: cools faster | On the engine: cheaper burns |
| Cutting bench | 1,000 clean splits | Follow the vein: more of it whole | Take the face: more common ore |
| The order book | 100 orders | Bulk line: common goods sell deeper | Small parcels: rare goods sell for more |
| The night crew | Six named rocks | At the rigs: outposts dig faster | In the yard: machines run faster |

## Deeds

36 things you can do once, in `Rules/Deeds.h`. They pay nothing. Each is meant to leave a stone, a lamp, a case or a boat in the yard for good, and six of them open a bench. They mark skill and history: a shift without a burst, a hundred clean in a row, the mark beaten on a rock that allows no burst.

## Three goals at a time

`Rules/Goals.cpp` works out a near, a middle and a far goal from the state, each of a different kind, and what one more load would finish. In the pacing bots all three were there at every docking.

## Finds, callers and builds

164 choices of two in `Rules/Life.h`. Taking one shuts the other for good, and what comes of it stands in the yard or on the ship. Things with no model are kept inside, and only have words.

- **Finds (63)** come out of the rock on a clean split. After 75 minutes without anything new the next clean split has one. The first is certain: if it has not turned up by the first docking after minute 24, it is found while the hold is emptied, and the first caller is at the airlock at the same docking. Keep it, or pass it on for a little money.
- **Callers (49)** want ore, clean splits or work in one region. Some come only because of an earlier answer.
- **Builds (52)** cost credits and raw ore, so a yard with no machines can do them all. The crew does one at a time.

About one answer in six has a lasting effect. It is large enough to notice, tied to the thing itself, and said in figures with the new total: "Hold takes 1.5 t more, now 13.5 t." or "Ice retort 10% faster, now up to 8.8 t of water a day." All of these sentences come from `Says` in `Rules/Rules.cpp`. Every other answer says that it has no bonus and where to look for it. With every row done, the first answers together come to 6 t of hold, 240 t of store, tools 25% cooler, knocks 32% closer, orders 21% dearer and machines 23% faster.

### What never runs out

The table above is used up after about 250 hours. `Rules/Strays.h` goes on from there. It mixes in early, about one in three from the Shade on, so the change is not felt as an ending. Each one is put together from parts and from what this player has done, and each is a choice of two.

- **In the rock:** a lost ship with a load, a log, people or only her hull, a net somebody left, a seam that runs on. Keep what is in it, or send it back to the owner. A log or a seam puts a real rich rock on the chart.
- **Eight buyers**, one ore each. An order can be met at the same size or a larger one. Each larger one, and each thing sent back, makes the next order bigger, up to what the ship can carry in a few trips. After the third and the sixth something comes of it, the sixth with a small lasting effect.
- **Five pilots** set a mark for clean splits in a row. It is worked out from the player's own share of clean cuts and is a little higher after every one beaten. The other way is a number of clean splits in one kind of rock.
- **The count**, once a year (146 hours of play). What was landed this year against the year before, and money for one of two things that last until the next count.

An order or a bet lapses after four hours of play without a penalty, so nobody is stuck with one they cannot do. Ships and callers take turns where they can.

## Something new, on a schedule

| Hours | New verb or place | New question |
|---|---|---|
| 0 to 7 | Read, crack, catch. The Shoals. First refinery, steel, glass | How greedy am I? |
| 7 to 20 | Fabrication, defences, first charter, the Drift | Who backs me? |
| 20 to 45 | Specialist hull, hollow rocks, crew. Psyche and Saturn's rings | What kind of miner am I? |
| 45 to 60 | Platinum, relief cuts, the Shade, number fourteen. Jupiter Trojans | Who gets the water? |
| 60 to 105 | Depots, supply lines, first Works | What do I build? |
| 105 and on | Roc, Deep Field, generations | What do I leave? |

## Endgame: five engines that keep running

1. **The Works.** Five megaprojects, each about 25 hours of supply problems, not a donation bar. Each stage needs different ore, purity and timing, and each one permanently changes the map.
   - *Ceres Mirror*: a mirror that brings daylight to the crater city.
   - *Vesta Tether*: a tether that halves the cost of lifting ore.
   - *Ring Barges*: automated ice barges from Saturn.
   - *Trojan Yard*: a shipyard that builds hull variants you design.
   - *Deep Antenna*: an antenna that opens the Deep Field.
2. **The Deep Field.** Expeditions of 3 to 6 hours past Saturn, saved at any time. No resupply beyond what you make. Each run is generated, with 20 depth ranks that add conditions such as dead comms, brittle hulls or sunlight too faint for solar panels. Go as deep as you dare; everything found counts only when brought home.
3. **Named Rocks.** Sixty hand-made asteroids, each built around one hard problem, with a record to beat and a history. Miners named them, so expect the Fridge and Kent's Mistake. 48 are in.
4. **The Weekly Rock.** Everyone in the world gets the same asteroid. Boards for cleanest split, best margin and strangest solution, with replays to watch. Every past week stays playable for ever.
5. **Generations.** Hand the Wren to an apprentice, as Gunnel meant to hand it to you. Thirty years pass. What you built stands, the ore you stripped is gone, prices and factions have moved, and you choose one inheritance and up to three conditions. Each new generation runs 25 to 40 hours with a different story spine from a set of four.

### Content budget

| Source | Target hours | Kind |
|---|---|---|
| Campaign and hull ladder | 105 | Mostly authored |
| Works, 5 at about 25 h | 125 | Systems with authored stages |
| Named Rocks, 60 at about 40 min | 40 | Authored |
| Three further generations at 25 to 40 h | 75 to 120 | Remixed |
| **Finite total** | **345 to 390** | |
| Deep Field and Weekly Rock | open | Generated |

Some of these hours overlap: Works supply runs also earn towards the Roc. At 10 hours a week, even two-thirds of the finite total is about 23 weeks.

## Why it should not go stale, and how we will know

- **Rocks are puzzles made by simulation.** Class, spin, planes, voids, temperature and what is nearby combine.
- **Scarcity moves.** Heavy mining thins a region and lowers its price, so the best place to be keeps changing.
- **Automation takes the chores.** Once a technique is mastered, drones can do it at 80% yield. Your hands always beat the machine.
- **Quiet is a feature.** Low-stress contracts exist at every tier for evenings when you only want to cut rock and listen.
- **Test for it.** In playtests, log hours between firsts, repeat-sortie rate and the reason players stop. If more than 5 hours pass without a first before hour 60, the pacing has failed.
