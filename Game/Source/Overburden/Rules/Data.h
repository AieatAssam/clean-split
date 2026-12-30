// All balance data for the game. Plain C++: Unreal, the tests and the pacing simulator include this same file.
#pragma once
#include <array>
#include <cstdint>
namespace ob {
enum class Item : uint8_t { Rock, Ice, IronOre, CarbonOre, Silicate, Sulfide, Ammonia, Chromite, PgmOre, RareEarth, Presolar, Lonsdaleite, Icosahedrite,
	Water, Propellant, Steel, Glass, Polymer, Copper, Nitrate, Alloy, Pgm, Block, Frame, Circuit, Motor, Magnet, CutHead, Core, Relief, Coolant, Kick, Patch, Foam, Round, Drone, Count };
constexpr Item Supplies[] = {Item::Relief, Item::Coolant, Item::Kick, Item::Patch, Item::Foam, Item::Round};
constexpr double CryoThreshold = .45, CryoHardness = .65;
constexpr int NItems = int(Item::Count), NRaw = int(Item::Water);
enum class Tier : uint8_t { Common, Uncommon, Rare, VeryRare, Unique };
constexpr const char* TierNames[] = {"Common", "Uncommon", "Rare", "Very rare", "Unique"};
struct ItemDef { const char* name; double price; double depth; bool buyable; Tier tier; const char* note; };  // price per tonne (parts and supplies: each). depth: amount sold that halves demand
constexpr double BuyMarkup = 2.6;
constexpr std::array<ItemDef, NItems> Items{{
 {"Waste rock", 0, 1e9, false, Tier::Common, "Weighs the same as ore and pays nothing, until you own a sinter press."},
 {"Ice", 500, 90, false, Tier::Common, "Refines into water. Boils off faster with a hot cutter."},
 {"Nickel-iron ore", 420, 120, false, Tier::Common, "Feeds the smelter."},
 {"Carbon clay", 600, 70, false, Tier::Common, "Feeds the polymer reactor."},
 {"Silicate", 260, 120, false, Tier::Common, "Feeds the glass furnace."},
 {"Sulfide ore", 900, 40, false, Tier::Uncommon, "Copper. Gold-coloured veins, most often in rubble piles and metal-rich rock. Never in ice."},
 {"Ammonia ice", 1100, 30, false, Tier::Uncommon, "Boils off faster than water ice. Keep the cutter cool."},
 {"Chromite", 1400, 30, false, Tier::Uncommon, "Smelt with steel to make alloy."},
 {"Platinum ore", 4200, 14, false, Tier::Rare, "Fifteen tonnes make one tonne of metal."},
 {"Rare-earth phosphate", 5200, 10, false, Tier::Rare, "Magnets need it. A burst scatters half."},
 {"Presolar grains", 48000, .8, false, Tier::VeryRare, "Dust older than the Sun. Only a clean split keeps it together."},
 {"Lonsdaleite", 70000, .6, false, Tier::VeryRare, "Six-sided diamond, made by impact. A burst shatters it."},
 {"Icosahedrite", 400000, .12, false, Tier::Unique, "A natural quasicrystal. One meteorite on Earth had some."},
 {"Water", 900, 80, true, Tier::Common, ""}, {"Propellant", 1500, 60, true, Tier::Common, "Burn it or sell it."}, {"Nickel steel", 1100, 80, true, Tier::Common, ""}, {"Glass", 640, 70, true, Tier::Common, ""}, {"Polymer", 2200, 40, true, Tier::Common, ""},
 {"Copper", 2200, 30, true, Tier::Uncommon, ""}, {"Nitrate", 2600, 26, true, Tier::Uncommon, "Fertiliser. Gardens on Ceres want it."}, {"Chrome steel", 4300, 26, true, Tier::Uncommon, ""}, {"Platinum", 90000, 1.2, true, Tier::Rare, ""}, {"Sintered block", 120, 400, true, Tier::Common, "Building stone from waste rock."},
 {"Frame", 4000, 24, true, Tier::Common, ""}, {"Circuit", 3300, 24, true, Tier::Common, ""}, {"Motor", 4600, 20, true, Tier::Common, ""}, {"Magnet", 8800, 12, true, Tier::Rare, ""}, {"Diamond cutter", 26000, 5, true, Tier::VeryRare, ""}, {"Control core", 38000, 5, true, Tier::Rare, ""},
 {"Relief charge", 1500, 12, true, Tier::Common, "Widens the strain window for one crack."}, {"Coolant slug", 1200, 12, true, Tier::Common, "Cools the cutter. At 45% strain, Cryo speeds the cut. Add relief for more vein ore."}, {"Kick stage", 2600, 10, true, Tier::Common, "One hard burn that costs no propellant."},
 {"Patch kit", 1600, 12, true, Tier::Common, "Restores 35% hull away from the dock."}, {"Anchor foam", 1300, 12, true, Tier::Common, "Slows loose rock for 60 s. Cuts vent thrust 85%. Pelican bags vapour 50% faster."}, {"Sounding round", 900, 14, true, Tier::Common, "Sounds twice. After two knocks, a level block or paired beam frees extra ore."},
 {"Drone", 11800, 6, true, Tier::Uncommon, "Flies catch, haul or repair work."},
}};
enum class Rock : uint8_t { Rubble, Monolith, Icy, Metal, Spinner, Hollow, Count };
constexpr int NRocks = int(Rock::Count);
// hardness: seconds of beam to full strain. window: centre and half-width of the clean release. spread: starting reading error.
// mix: common share by weight. veins: relative chance of each uncommon-or-rarer material.
struct RockDef { const char* name; double hardness, centre, half, spread, heat, vent, spin; std::array<double, 5> mix; std::array<double, 8> veins; const char* tip; };
constexpr std::array<RockDef, NRocks> Rocks{{
 {"Rubble pile", 7, .60, .10, .16, .8, 0, 0, {.46, .10, .10, .16, .18}, {1, 1, .5, .2, .3, .6, .1, 0}, "Barely held together. Short burns, then catch the pieces."},
 {"Monolith", 15, .84, .055, .16, 1.0, 0, 0, {.30, 0, .22, .02, .46}, {.3, 0, 2, .4, 1.2, .1, .3, .05}, "Stores strain and lets go late."},
 {"Ice-rich", 9, .66, .08, .14, .6, 1, 0, {.22, .62, 0, .12, .04}, {0, 4, 0, 0, .2, 1, 0, 0}, "Vents where you heat it and pushes you off."},
 {"Metal-rich", 16, .76, .07, .15, 1.45, 0, 0, {.20, 0, .72, .02, .06}, {2, 0, 1.5, 2.5, .2, 0, .4, .3}, "Needs long heat. Watch the tool temperature."},
 {"Fast spinner", 12, .72, .07, .16, 1.0, 0, 1, {.28, .08, .36, .10, .18}, {1, .4, 1, 1, 1, .4, .8, .2}, "Match its spin before you cut."},
 {"Hollow", 11, .70, .055, .22, 1.0, .3, 0, {.34, .20, .12, .22, .12}, {1.5, 1, .3, .6, .6, 1.4, .6, .6}, "The echoes do not add up. Sound it twice."},
}};
struct ZoneDef { const char* name; double near, far, risk, bonus; std::array<double, 5> tier; double vein; const char* what; };  // distances in metres; tier: weight of each rarity; vein: chance that a rock holds one
constexpr int NZones = 4;
constexpr std::array<ZoneDef, NZones> Zones{{
 {"The Shoals", 500, 3500, .5, 1, {0, 1, .06, 0, 0}, .35, "Quiet, well surveyed, mostly common rock."},
 {"The Drift", 4500, 9000, 1, 1.25, {0, 1, .45, .05, 0}, .50, "Spinners, first rare seams, more debris."},
 {"The Shade", 11000, 18000, 1.6, 1.6, {0, .8, 1, .35, .02}, .62, "Sunless rock in the shadow of a dead moonlet. Bring your own light."},
 {"The Deep Field", 22000, 34000, 2.4, 2.1, {0, .5, 1.1, 1, .25}, .75, "Uncharted. Nobody comes if you call."},
}};
enum class Grade : uint8_t { Poor, Normal, Rich }; constexpr const char* GradeNames[] = {"Poor", "Normal", "Rich"}; constexpr double GradeYield[] = {.6, 1, 1.7};
enum class M : uint8_t { Conveyor, Hopper, Silo, Solar, Radiator, Retort, Electrolyser, Smelter, GlassFurnace, SinterPress, PolymerReactor, Separator, Fabricator, Assembly, Hangar, MassDriver, AutoCutter, Reactor, Net, Wall, Fence, Vault, Watch, Decoy, Count };
constexpr double HeatDraw = .85, HeatSpeed = 1.20, WaterDraw = .88, SlagReturn = .15, DustSpeed = .90;
constexpr double BusScale(int copy) { return copy <= 2 ? 1. : copy == 3 ? .85 : copy == 4 ? .72 : .60; }
constexpr int NMachines = int(M::Count);
struct MachineDef { const char* name; int w, h; double credits; int frames, circuits, motors; double power, heat, store; const char* what; };  // power: + makes, - uses (kW). heat: + makes, - removes (kW)
constexpr std::array<MachineDef, NMachines> Machines{{
 {"Conveyor", 1, 1, 150, 0, 0, 0, 0, 0, 0, "Joins machines into one line."},
 {"Receiving hopper", 2, 2, 2000, 0, 0, 0, -2, 0, 60, "Takes ore from your ship."},
 {"Silo", 2, 2, 5000, 1, 0, 0, 0, 0, 160, "More storage for its line."},
 {"Solar array", 3, 1, 3000, 0, 0, 0, 60, 0, 0, "Power while it is clean."},
 {"Radiator", 1, 2, 1800, 0, 0, 0, 0, -45, 0, "Cools machines within two squares."},
 {"Ice retort", 2, 2, 6000, 0, 0, 0, -20, 15, 0, "Ice to water. Ammonia to nitrate. +20% speed along a hot furnace, smelter or reactor edge."},
 {"Electrolyser", 2, 2, 9000, 0, 0, 0, -45, 20, 0, "Water to propellant. A working retort alongside cuts power use 12%."},
 {"Smelter", 3, 2, 14000, 0, 0, 0, -55, 60, 0, "Steel, copper and chrome steel. Feeds heat to retorts and slag to presses."},
 {"Glass furnace", 2, 2, 6000, 0, 0, 0, -40, 40, 0, "Silicate to glass. Feeds heat to retorts and slag to presses."},
 {"Sinter press", 2, 2, 7000, 1, 0, 0, -30, 25, 0, "Waste rock to blocks. Heat adds 20% speed. Slag returns 15% of the rock per batch."},
 {"Polymer reactor", 2, 3, 10000, 1, 0, 0, -35, 25, 0, "Clay and water to polymer. Beside a working retort, uses 12% less power."},
 {"Separator", 3, 3, 32000, 2, 2, 1, -70, 35, 0, "Platinum ore to metal. Dust from a press or cutter costs 10% speed."},
 {"Fabricator", 3, 2, 8000, 0, 0, 0, -30, 15, 0, "Frames, circuits and supplies."},
 {"Assembly bay", 3, 3, 20000, 2, 2, 0, -40, 15, 0, "Motors and drones. Dust from a press or cutter costs 10% speed."},
 {"Drone hangar", 3, 3, 22000, 3, 2, 1, -10, 5, 0, "Houses four working drones."},
 {"Mass driver", 5, 1, 60000, 6, 4, 4, -80, 25, 0, "Reaches more buyers: prices recover twice as fast."},
 {"Auto-cutter", 2, 2, 26000, 3, 2, 2, -35, 20, 0, "Works the yard rock without you, slowly."},
 {"Reactor", 3, 3, 180000, 12, 10, 4, 600, 110, 0, "Power in the dark, and a great deal of heat."},
 {"Debris net", 1, 2, 4000, 1, 0, 0, 0, 0, 0, "Catches six in ten strikes within four squares."},
 {"Bumper wall", 3, 1, 2500, 0, 0, 0, 0, 0, 0, "Takes the hit for whatever stands behind it."},
 {"Dust fence", 1, 1, 6000, 0, 1, 0, -5, 0, 0, "Shields solar arrays, radiators, separators and assembly bays within five squares."},
 {"Storm vault", 2, 2, 18000, 3, 3, 0, -15, 0, 0, "Shields the yard's electronics in a solar storm."},
 {"Watch post", 1, 1, 9000, 1, 1, 0, -5, 0, 0, "Longer warnings. Halves what skimmers get away with."},
 {"Decoy crate", 1, 1, 3500, 1, 0, 0, 0, 0, 0, "Looks valuable. Takes one raid, then needs restocking."},
}};
struct Stack { Item item; double n; };
struct RecipeDef { M at; Item out; double n; double hours; std::array<Stack, 3> in; const char* alt = nullptr; const char* why = ""; };  // unused inputs have n = 0. alt: name of an old drawing, found in wrecks
constexpr Stack None{Item::Rock, 0};
constexpr int NRecipes = 36, FirstAlt = 24;
constexpr std::array<RecipeDef, NRecipes> Recipes{{
 {M::Retort, Item::Water, 1, 3, {{{Item::Ice, 1.176}, None, None}}},
 {M::Retort, Item::Nitrate, 1, 5, {{{Item::Ammonia, 1.45}, None, None}}},
 {M::Electrolyser, Item::Propellant, 1, 5, {{{Item::Water, 1.1}, None, None}}},
 {M::Smelter, Item::Steel, 1, 4, {{{Item::IronOre, 1.6}, None, None}}},
 {M::Smelter, Item::Copper, 1, 5, {{{Item::Sulfide, 1.5}, None, None}}},
 {M::Smelter, Item::Alloy, 1, 7, {{{Item::Chromite, 1.1}, {Item::Steel, 1}, None}}},
 {M::GlassFurnace, Item::Glass, 1, 4, {{{Item::Silicate, 1.5}, None, None}}},
 {M::SinterPress, Item::Block, 1, 2, {{{Item::Rock, 1.1}, None, None}}},
 {M::PolymerReactor, Item::Polymer, 1, 6, {{{Item::CarbonOre, 1.5}, {Item::Water, .5}, None}}},
 {M::Separator, Item::Pgm, .1, 5, {{{Item::PgmOre, 1.5}, None, None}}},
 {M::Fabricator, Item::Frame, 1, 6, {{{Item::Steel, 2}, {Item::Glass, .5}, None}}},
 {M::Fabricator, Item::Circuit, 1, 6, {{{Item::Glass, .5}, {Item::Polymer, .3}, {Item::Copper, .5}}}},
 {M::Fabricator, Item::Relief, 1, 3, {{{Item::Propellant, .3}, {Item::Steel, .4}, None}}},
 {M::Fabricator, Item::Coolant, 1, 3, {{{Item::Water, .6}, {Item::Steel, .2}, None}}},
 {M::Fabricator, Item::Kick, 1, 4, {{{Item::Propellant, .8}, {Item::Steel, .4}, None}}},
 {M::Fabricator, Item::Patch, 1, 3, {{{Item::Steel, .5}, {Item::Polymer, .15}, None}}},
 {M::Fabricator, Item::Foam, 1, 3, {{{Item::Polymer, .35}, None, None}}},
 {M::Fabricator, Item::Round, 1, 3, {{{Item::Steel, .5}, None, None}}},
 {M::Assembly, Item::Motor, 1, 8, {{{Item::Steel, 1}, {Item::Circuit, .5}, None}}},
 {M::Assembly, Item::Drone, 1, 20, {{{Item::Frame, 1}, {Item::Circuit, 1}, {Item::Motor, .5}}}},
 {M::Assembly, Item::Magnet, 1, 10, {{{Item::RareEarth, .8}, {Item::Steel, 1}, None}}},
 {M::Assembly, Item::CutHead, 1, 16, {{{Item::Lonsdaleite, .1}, {Item::Alloy, 1.2}, {Item::Motor, .5}}}},
 {M::Assembly, Item::Core, 1, 24, {{{Item::Pgm, .08}, {Item::Circuit, 3}, {Item::Magnet, .6}}}},
 {M::Assembly, Item::Core, 2, 30, {{{Item::Icosahedrite, .02}, {Item::Circuit, 6}, {Item::Magnet, 1.5}}}},
 {M::Retort, Item::Water, 1, 1.8, {{{Item::Ice, 1.35}, None, None}}, "Flash retort", "Much faster, wastes some ice."},
 {M::Smelter, Item::Steel, 1, 7, {{{Item::IronOre, 1.25}, None, None}}, "Slow pour", "Less ore, longer melt."},
 {M::Smelter, Item::Steel, 1, 3.4, {{{Item::IronOre, 1.4}, {Item::CarbonOre, .12}, None}}, "Carbon charge", "Faster and leaner, if you have clay to spare."},
 {M::Fabricator, Item::Frame, 1, 5, {{{Item::Steel, 1.2}, {Item::Block, 6}, None}}, "Block frame", "Builds with waste rock in place of glass."},
 {M::Fabricator, Item::Circuit, 1, 6, {{{Item::Glass, .7}, {Item::Polymer, .3}, {Item::Pgm, .006}}}, "Platinum trace", "No copper needed."},
 {M::PolymerReactor, Item::Polymer, 1, 5, {{{Item::CarbonOre, 1.2}, {Item::Ammonia, .2}, None}}, "Amine route", "Less clay, no water, some ammonia."},
 {M::Electrolyser, Item::Propellant, 1, 7, {{{Item::Water, 1.02}, None, None}}, "Cold cell", "Loses almost nothing."},
 {M::GlassFurnace, Item::Glass, 1, 4, {{{Item::Rock, 1.6}, {Item::Silicate, .5}, None}}, "Slag glass", "Mostly waste rock."},
 {M::Assembly, Item::Motor, 1, 6, {{{Item::Steel, .6}, {Item::Copper, .6}, {Item::Magnet, .1}}}, "Magnet motor", "No circuits, a little rare earth."},
 {M::Separator, Item::Pgm, .1, 8, {{{Item::PgmOre, 1.15}, None, None}}, "Acid leach", "A quarter less ore, slower."},
 {M::Assembly, Item::Drone, 1, 14, {{{Item::Alloy, .6}, {Item::Circuit, 1}, {Item::Magnet, .5}}}, "Light drone", "Chrome steel and magnets in place of a frame."},
 {M::SinterPress, Item::Block, 2, 3, {{{Item::Rock, 2.2}, {Item::Water, .05}, None}}, "Wet press", "A splash of water, a third faster."},
}};
struct PhaseDef { const char* name; std::array<Stack, 4> need; double reward; const char* what; };
// Rosa pays each milestone once. The factory benchmark starts before the first cargo.
constexpr double StarterPay[] = {0,0,2000,3000,9000,24000,57000,4000};
constexpr int NPhases = 4;
constexpr std::array<PhaseDef, NPhases> Phases{{  // each phase opens the next region, the way a settlement extends its survey
 {"Beacon line", {{{Item::Water, 6}, {Item::Steel, 4}, {Item::Frame, 2}, None}}, 125000, "Lights the way to the Drift."},
 {"Repair dock", {{{Item::Circuit, 3}, {Item::Motor, 2}, {Item::Block, 6}, {Item::Nitrate, 2}}}, 155000, "Opens the Shade."},
 {"Relay station", {{{Item::Alloy, 4}, {Item::Magnet, 2}, {Item::Drone, 1}, {Item::Copper, 4}}}, 300000, "Reaches the Deep Field."},
 {"Ceres Mirror, first segment", {{{Item::Core, 2}, {Item::CutHead, 1}, {Item::Alloy, 7}, {Item::Glass, 12}}}, 1200000, "Lights the first square in the crater city."},
}};
// A partner yard finishes the order for the balance of the charter fee.
struct SharedBuild { Stack ore, part; Rock source; double fee; };
constexpr std::array<SharedBuild, NPhases> Shared{{
 {{Item::Ice, 3}, {Item::Steel, 1}, Rock::Icy, 14000},
 {{Item::IronOre, 6}, {Item::Motor, 1}, Rock::Metal, 58000},
 {{Item::Silicate, 6}, {Item::Copper, 3}, Rock::Monolith, 85000},
 {{Item::Ice, 9}, {Item::Glass, 12}, Rock::Icy, 150000},
}};
// The Awning: this yard builds the forty-eight lead sails of Section 19. A lead sail steers; the plain sails that follow it are made at the Awning.
constexpr int NSails = 48; constexpr double SailPay = .8;  // share of list price; the price never falls, unlike the market
constexpr Stack Tidy(Item i, double n) { return {i, int(n * 10 + .5) / 10.}; } constexpr Stack Whole(Item i, double n) { return {i, double(int(n))}; }
constexpr std::array<Stack, 4> SailNeed(int k) {
	return {{Tidy(Item::Polymer, 4 + .25 * k), k < 12 ? Tidy(Item::Steel, 4 + .4 * k) : Tidy(Item::Alloy, 4 + .2 * (k - 12)), k < 20 ? Whole(Item::Circuit, 2 + k / 5) : Whole(Item::Core, 1 + (k - 20) / 9),
		k < 6 ? None : k < 16 ? Tidy(Item::Copper, 2 + .3 * (k - 6)) : k < 28 ? Whole(Item::Magnet, 1 + (k - 16) / 4) : k < 40 ? Tidy(Item::Pgm, .1 + .025 * (k - 28)) : k < 47 ? Whole(Item::CutHead, 2 + (k - 40) / 3) : Stack{Item::Icosahedrite, .02}}};
}
struct Dispatch { int sails; const char* text; };
constexpr Dispatch Dispatches[] = {
 {1, "Awning control: first sail received. We logged it under Yard 3. The last one from your berth was signed G. Niemi."},
 {2, "From a grain office in Punjab: wheat went in on the old date this year. Last year it was too hot by March."},
 {4, "From the port of Rotterdam: the outer gate closed for nine storms this winter. The year before it was fourteen."},
 {7, "From a clinic in Karachi: we turned the cold room back into a store room. Nobody came in with heat stroke this week."},
 {10, "From a school in Murcia: lessons are back in the afternoon."},
 {14, "From the Awning works: a storm took one of your lead sails last night. The others cut it loose, a clean split, and closed up. In 2171 nobody could do that. Send more."},
 {18, "From a fishing co-operative in Hokkaido: the squid came back north of the strait. Not many. We counted them twice."},
 {23, "From a well keeper in Niger: water at eleven metres. I have written eleven in this book only once before."},
 {28, "From the reef station at Ningaloo: new coral on the north wall, about as long as your thumb."},
 {34, "From a vineyard in Georgia: my mother picked in October. I picked in August for twenty years. This year, the last week of September."},
 {40, "From the ice survey at Thwaites: the front has not moved since the last flight. We flew it again to be sure."},
 {48, "From the Awning works: Section 19 is closed. There is a plate on the lead sail with your yard's number on it."}};
enum class U : uint8_t {
 // ship and tools
 TrimSaw, CatchNet, StrainGauge, FourPoint, HoldRacks, SpinMatch, HeatVanes, ColdBeam, LongLens, DropTank, DockComputer, PairedBeam, ReliefCut, TagGun, DeepRacks, HomeRun,
 // factory blueprints
 Electrolysis, Smelting, Fabrication, Storage, GlassWorks, Sintering, Polymers, SupplyRelief, SupplyField, Assembling, Separation, Fission,
 // automation
 StandingOrders, CatchDrones, HaulDrones, Foreman, RepairDrones, CutterRig, Launch, NightShift, Overdrive,
 // defence and outposts
 Netting, Bumpers, DustFence, WatchPost, Decoys, StormVault, Outposts, OutpostArmour, OutpostHauler, DeepEar, DiamondHead,
 // hulls and late game (designed, not built yet)
 Heron, Specialist, Albatross, Roc, StormCellar, ColdRunning, SecondYard, Depots, Works,
 // the three specialist hulls. Saved by position: only ever append
 Auk, Tern, Pelican, Count };
// One switch for each thing that is finished in the rules but not yet in the game. Turn it on when the model or the page is in. The tests and the pacing bots play them either way.
constexpr bool AukReady = true, TernReady = true, PelicanReady = true, AlbatrossReady = false, RocReady = false, WorksReady = true;
constexpr int NUnlocks = int(U::Count);
enum class Branch : uint8_t { Ship, Factory, Automation, Defence, Fleet };
struct UnlockDef { const char* name; Branch branch; bool playable; double credits; Item part; double parts; Rock rock; int rank; int need1, need2; const char* what; };  // rank 0: no knowledge needed
constexpr int No = -1; constexpr int u(U x) { return int(x); }
constexpr std::array<UnlockDef, NUnlocks> Unlocks{{
 {"Trim saw", Branch::Ship, true, 6000, Item::Rock, 0, Rock::Rubble, 0, No, No, "Cuts most of the waste off before it reaches your hold."},
 {"Capture net", Branch::Ship, true, 14000, Item::Rock, 0, Rock::Rubble, 2, u(U::TrimSaw), No, "Catches every piece within 40 metres of the bow, not one at a time."},
 {"Strain gauge", Branch::Ship, true, 9000, Item::Rock, 0, Rock::Rubble, 0, No, No, "Marks where you last released, so you can learn a rock."},
 {"Four-point sounding", Branch::Ship, true, 18000, Item::Circuit, 1, Rock::Monolith, 1, u(U::StrainGauge), No, "Each sounding counts double."},
 {"Hold racks", Branch::Ship, true, 20000, Item::Frame, 2, Rock::Rubble, 0, u(U::TrimSaw), No, "Six more tonnes. Six more tonnes to push home."},
 {"Spin match", Branch::Ship, true, 26000, Item::Circuit, 2, Rock::Monolith, 1, u(U::FourPoint), No, "The ship turns with the rock. Opens fast spinners."},
 {"Heat vanes", Branch::Ship, true, 22000, Item::Frame, 2, Rock::Rubble, 0, u(U::StrainGauge), No, "Tools cool twice as fast."},
 {"Cold beam", Branch::Ship, true, 34000, Item::Circuit, 2, Rock::Icy, 3, u(U::HeatVanes), No, "Cuts ice without making it vent."},
 {"Long lens", Branch::Ship, true, 38000, Item::Glass, 4, Rock::Metal, 2, u(U::HeatVanes), No, "Heats metal-rich rock a third faster."},
 {"Drop tank", Branch::Ship, true, 24000, Item::Frame, 2, Rock::Rubble, 0, u(U::HoldRacks), No, "Two more tonnes of propellant."},
 {"Docking computer", Branch::Ship, true, 16000, Item::Circuit, 1, Rock::Rubble, 0, u(U::StrainGauge), No, "Flies the last 300 metres."},
 {"Paired beam", Branch::Ship, true, 70000, Item::Motor, 3, Rock::Monolith, 4, u(U::LongLens), u(U::FourPoint), "A clean crack frees two pieces."},
 {"Relief cut", Branch::Ship, true, 52000, Item::Motor, 2, Rock::Metal, 3, u(U::FourPoint), No, "Once per rock, a burst becomes a poor split."},
 {"Tag clamp", Branch::Ship, true, 30000, Item::Circuit, 2, Rock::Rubble, 3, u(U::CatchNet), No, "Clips a radio tag on each piece. Drones find it from 1.5 km."},
 {"Deep racks", Branch::Ship, true, 85000, Item::Frame, 8, Rock::Rubble, 0, u(U::HoldRacks), u(U::DropTank), "Ten more tonnes."},
 {"Home run", Branch::Ship, true, 60000, Item::Circuit, 4, Rock::Rubble, 0, u(U::DockComputer), No, "Autopilot back to the yard from anywhere."},
 {"Electrolysis", Branch::Factory, true, 10000, Item::Water, 4, Rock::Icy, 1, No, No, "Make your own propellant."},
 {"Smelting", Branch::Factory, true, 9000, Item::IronOre, 4, Rock::Rubble, 0, No, No, "Smelt nickel-iron into steel. Clean cuts free 50% larger pieces on ordinary rocks."},
 {"Fabrication", Branch::Factory, true, 8000, Item::Steel, 2, Rock::Rubble, 0, u(U::Smelting), No, "Build frames and circuits in your yard."},
 {"Bulk storage", Branch::Factory, true, 8000, Item::Steel, 2, Rock::Rubble, 0, u(U::Smelting), No, "Silos, so you can wait for a better price."},
 {"Glassworks", Branch::Factory, true, 6000, Item::Silicate, 3, Rock::Rubble, 0, u(U::Smelting), No, "Glass from silicate."},
 {"Sintering", Branch::Factory, true, 15000, Item::Rock, 4, Rock::Rubble, 1, u(U::Fabrication), No, "Waste rock starts paying."},
 {"Polymer chemistry", Branch::Factory, true, 14000, Item::CarbonOre, 2, Rock::Rubble, 0, u(U::Electrolysis), u(U::GlassWorks), "Polymer from carbon clay and water."},
 {"Cutting supplies", Branch::Factory, true, 20000, Item::Steel, 4, Rock::Rubble, 0, u(U::Fabrication), u(U::Electrolysis), "Make relief charges, coolant slugs and sounding rounds."},
 {"Field supplies", Branch::Factory, true, 32000, Item::Polymer, 3, Rock::Rubble, 0, u(U::Polymers), u(U::SupplyRelief), "Make kick stages, patch kits and anchor foam."},
 {"Assembly", Branch::Factory, true, 25000, Item::Circuit, 2, Rock::Rubble, 0, u(U::Polymers), u(U::Fabrication), "Motors and drones."},
 {"Platinum separation", Branch::Factory, true, 60000, Item::PgmOre, 1, Rock::Metal, 2, u(U::Assembling), No, "Platinum from ore you have been selling cheap."},
 {"Fission power", Branch::Factory, true, 220000, Item::Pgm, .5, Rock::Rubble, 0, u(U::Separation), No, "600 kW, day or night."},
 {"Standing orders", Branch::Automation, true, 18000, Item::Circuit, 1, Rock::Rubble, 0, u(U::Fabrication), No, "The yard sells surplus above a stock level you set."},
 {"Catch drones", Branch::Automation, true, 48000, Item::Drone, 1, Rock::Rubble, 3, u(U::Assembling), u(U::CatchNet), "Drones fetch loose pieces while you cut. They lose a fifth."},
 {"Haul drones", Branch::Automation, true, 70000, Item::Drone, 2, Rock::Rubble, 0, u(U::CatchDrones), No, "Drones empty your hold while you stay at the rock."},
 {"Foreman", Branch::Automation, true, 40000, Item::Circuit, 4, Rock::Rubble, 0, u(U::StandingOrders), No, "Fabricators switch jobs to keep your chosen stock."},
 {"Repair drones", Branch::Automation, true, 55000, Item::Drone, 1, Rock::Rubble, 0, u(U::CatchDrones), No, "Hull damage mends slowly away from the dock."},
 {"Cutter rig", Branch::Automation, true, 90000, Item::Motor, 6, Rock::Monolith, 4, u(U::Assembling), No, "Auto-cutters work the yard rock. Never as well as you."},
 {"Mass launch", Branch::Automation, true, 130000, Item::Motor, 8, Rock::Metal, 3, u(U::StandingOrders), u(U::CutterRig), "The mass driver sells twice as deep into the market."},
 {"Night shift", Branch::Automation, true, 75000, Item::Circuit, 6, Rock::Rubble, 0, u(U::Foreman), No, "The yard keeps half speed when short of power, not none."},
 {"Overdrive", Branch::Automation, true, 60000, Item::Motor, 4, Rock::Rubble, 0, u(U::Assembling), No, "Run any machine up to twice as fast, for two and a half times the power."},
 {"Debris nets", Branch::Defence, true, 9000, Item::Steel, 3, Rock::Rubble, 0, No, No, "Catch strikes before they reach your machines."},
 {"Bumper walls", Branch::Defence, true, 7000, Item::Steel, 4, Rock::Rubble, 0, No, No, "Thin sacrificial plates. Cheap to lose."},
 {"Dust fences", Branch::Defence, true, 16000, Item::Copper, 2, Rock::Rubble, 0, u(U::Netting), No, "Charged wire that keeps panels clean."},
 {"Watch posts", Branch::Defence, true, 20000, Item::Circuit, 1, Rock::Rubble, 0, u(U::Netting), No, "See trouble sooner. Light it up when it comes."},
 {"Decoy crates", Branch::Defence, true, 12000, Item::Frame, 2, Rock::Rubble, 0, u(U::Netting), No, "Let the skimmers steal something worthless."},
 {"Storm vault", Branch::Defence, true, 46000, Item::Circuit, 6, Rock::Rubble, 0, u(U::WatchPost), No, "Ride out a solar storm without shutting down."},
 {"Outposts", Branch::Defence, true, 40000, Item::Frame, 1, Rock::Monolith, 1, u(U::Smelting), u(U::Netting), "Leave a rig working on a rock you have sounded."},
 {"Outpost armour", Branch::Defence, true, 80000, Item::Alloy, 6, Rock::Metal, 2, u(U::Outposts), No, "Outposts take twice as many shields."},
 {"Outpost haulers", Branch::Automation, true, 120000, Item::Drone, 2, Rock::Rubble, 0, u(U::Outposts), u(U::HaulDrones), "Outposts ship ore home by themselves."},
 {"Deep ear", Branch::Ship, true, 90000, Item::Magnet, 3, Rock::Hollow, 3, u(U::FourPoint), No, "Scans show the rarity of a vein from two kilometres."},
 {"Diamond head", Branch::Ship, true, 160000, Item::CutHead, 1, Rock::Monolith, 6, u(U::PairedBeam), No, "Strain window half as wide again in every rock."},
 {"Heron", Branch::Fleet, true, 40000, Item::Frame, 2, Rock::Rubble, 0, u(U::Fabrication), No, "A second ship, 30 metres long. Let go with both arms in the marks and she frees a slab three times the size."},
 {"Long slip", Branch::Fleet, AukReady || TernReady || PelicanReady, 50000, Item::Motor, 6, Rock::Rubble, 0, u(U::Heron), No, "A berth for a bigger ship: an Auk, a Tern or a Pelican."},
 {"Albatross", Branch::Fleet, AlbatrossReady, 3000000, Item::Motor, 40, Rock::Rubble, 0, u(U::Specialist), No, "A factory that flies."},
 {"Roc", Branch::Fleet, RocReady, 12000000, Item::Drone, 30, Rock::Rubble, 0, u(U::Albatross), No, "Swallows whole asteroids."},
 {"Storm cellar", Branch::Ship, true, 36000, Item::Block, 30, Rock::Rubble, 0, u(U::Sintering), No, "Stay out through a solar storm. The flare makes ore glow, and every rock shows how rare its vein is."},
 {"Cold running", Branch::Ship, true, 64000, Item::Coolant, 4, Rock::Icy, 5, u(U::ColdBeam), No, "No warm trail for skimmers to follow home, and the tool sheds heat while it cuts."},
 {"Second yard", Branch::Factory, true, 250000, Item::Frame, 24, Rock::Rubble, 0, u(U::Launch), No, "Runs one recipe at four times normal speed on its own power bus. Uses your stores."},
 {"Depots", Branch::Fleet, true, 250000, Item::Block, 60, Rock::Rubble, 0, u(U::SecondYard), No, "Outposts take ore from your hold and fill your tank from the yard's propellant, so you can stay out."},
 {"The Works", Branch::Fleet, WorksReady, 300000, Item::Frame, 30, Rock::Rubble, 0, u(U::Depots), No, "Five projects, five stages each. Every one asks for goods in its own way."},
 {"Auk", Branch::Fleet, AukReady, 200000, Item::Alloy, 4, Rock::Monolith, 5, u(U::Specialist), No, "Clamps on to a monolith and drives five wedges in turn. Keep them level and she takes out a block of seven pieces, with far more of the vein."},
 {"Tern", Branch::Fleet, TernReady, 200000, Item::Circuit, 8, Rock::Hollow, 4, u(U::Specialist), No, "Fast on the long legs. One knock tells her twice as much, and she can sell what she hears."},
 {"Pelican", Branch::Fleet, PelicanReady, 200000, Item::Polymer, 14, Rock::Icy, 6, u(U::Specialist), No, "Bags what icy rock boils off and burns it as propellant. The closer to the split, the faster it comes."},
}};
// by State::ship. leg: time a long flight takes against the Wren. Albatross and Roc have figures so that no index is out of range; they have no rule of their own yet.
enum class Hull_ : uint8_t { Wren, Heron, Auk, Tern, Pelican, Albatross, Roc };
struct HullDef { const char* name; double dry, hold, tank, accel, fee; double leg = 1; };
constexpr HullDef Wren{"Wren", 9, 12, 6, 4.2, 350}, Heron{"Heron", 24, 36, 18, 3.3, 350}, Auk{"Auk", 24, 84, 44, 2.6, 350}, Tern{"Tern", 16, 36, 26, 4.4, 350, .6}, Pelican{"Pelican", 24, 72, 34, 2.8, 350}, Albatross{"Albatross", 160, 240, 120, 1.8, 350, 1.2}, Roc{"Roc", 900, 1200, 640, .9, 350, 1.5};
constexpr int NShips = 7; constexpr HullDef Ships[NShips] = {Wren, Heron, Auk, Tern, Pelican, Albatross, Roc};
constexpr U HullUnlock[NShips] = {U::Count, U::Heron, U::Auk, U::Tern, U::Pelican, U::Albatross, U::Roc};
constexpr double SlabSize = 3, RestLoss = .05;  // SlabSize: a slab against a piece. RestLoss: strain the second arm gives back each second it rests
constexpr int MaxOutposts = 6; constexpr double RigCost = 30000, RigMend = 9000, ShieldCost = 9000;
constexpr double LienStart = 160000, LienShare = .20, CrewShare = .20, CrewSpeed = .20, RescueShare = .15, DroneYield = .8, ExhaustV = 1800, DeltaVHome = 150, HoursPerSecond = 1. / 60;
// ---------------------------------------------------------------- specialist hulls
constexpr int NWedges = 5; constexpr double BlockSize = 7, BlockVein = 1.8, WedgeRate = 3.6, WedgeShift = .3, LevelSet = .09, WedgeBurst = .24;  // BlockSize: a block against a piece. BlockVein: how much more of a vein a whole block keeps than a piece, which crushes some. WedgeShift: seconds the hammer takes to move over. LevelSet: how even the five must be for a whole block. WedgeBurst: how uneven they may get before the rock goes
constexpr double StreakStep = .05, StreakMost = .40;  // the extra ore in a piece for each clean split in a row before it
constexpr double BagRate = 1.2, BagCap = 16, VapourYield = .8, StillRate = .5;  // tonnes a second at full strain; tonnes the bag holds; vapour to propellant; tonnes an hour into the tank
constexpr double SurveyBase = 1500, SurveyShare = .7, SurveyMost = 3000, SurveyFall = .08, SurveyBack = .016, SurveyTurn = 24;  // a sold survey: flat fee, share of the vein's list value, the most anyone pays for one vein, what each sale takes off the price, what comes back an hour, hours until the buyer has dug it out
// ---------------------------------------------------------------- second yard, depots
constexpr double LineRate = 4, LineRetool = 12, RigCap = 30, DepotCap = 90;
// ---------------------------------------------------------------- who gets the water of number fourteen
struct WaterDef { const char* name; const char* what; int board; double contract, sail, fuel, market; };  // board: contracts open at once. contract: pay against normal. sail: share of list price for a lead sail. fuel: dock price a tonne. market: how fast prices recover
constexpr WaterDef Waters[4] = {
 {"Not decided", "", 3, 1, SailPay, 600, 1},
 {"The city", "Five contracts on the board at a time, and each pays half as much again.", 5, 1.5, SailPay, 600, 1},
 {"The Awning", "Lead sails pay half as much again.", 3, 1, SailPay * 1.5, 600, 1},
 {"Water and Power", "Prices recover three tenths faster, and dock propellant costs a third less.", 3, 1, SailPay, 400, 1.3}};
// ---------------------------------------------------------------- the Works
constexpr int NWorks = 5, NStages = 5; constexpr double WorkPay = .5;  // share of list price paid when a stage is raised
enum class Supply : uint8_t { Lots, Braid, Window, Order, Clean };  // how a project takes delivery
constexpr double LotShare = .25, BraidLead = .20, BargeEvery = 40, BargeOpen = 16; constexpr int CleanRun = 5;
struct WorkStage { const char* name; std::array<Stack, 4> need; };
struct WorkDef { const char* name; Supply supply; const char* rule; const char* gives; std::array<WorkStage, NStages> stages; };
constexpr WorkDef Works_[NWorks] = {
 {"Ceres Mirror", Supply::Lots, "Poured in one go. Hand over at least a quarter of the order at a time.", "Each stage: solar arrays make a quarter more, and furnaces, presses and retorts run a tenth faster.", {{
  {"Footings", {{{Item::Block, 40}, {Item::Steel, 28}, None, None}}},
  {"Ring frame", {{{Item::Steel, 70}, {Item::Frame, 19}, None, None}}},
  {"First petals", {{{Item::Glass, 130}, {Item::Frame, 16}, {Item::Motor, 10}, None}}},
  {"Second petals", {{{Item::Glass, 200}, {Item::Alloy, 21}, {Item::Motor, 15}, None}}},
  {"Trim and focus", {{{Item::Glass, 285}, {Item::Alloy, 35}, {Item::Core, 5}, None}}}}}},
 {"Vesta Tether", Supply::Braid, "Braided as it arrives. No strand may run more than a fifth ahead of the slowest.", "Each stage: the market takes a quarter more of anything before its price falls.", {{
  {"Anchor", {{{Item::Steel, 28}, {Item::Polymer, 14}, {Item::Block, 28}, None}}},
  {"Pilot line", {{{Item::Polymer, 35}, {Item::Steel, 35}, {Item::Copper, 12}, None}}},
  {"First strand", {{{Item::Polymer, 50}, {Item::Alloy, 16}, {Item::Copper, 16}, None}}},
  {"Second strand", {{{Item::Polymer, 65}, {Item::Alloy, 25}, {Item::Magnet, 8}, None}}},
  {"Climbers", {{{Item::Polymer, 70}, {Item::Alloy, 30}, {Item::Magnet, 16}, {Item::Motor, 26}}}}}}},
 {"Ring Barges", Supply::Window, "A barge loads for 16 hours, then sails. The next is 24 hours behind it.", "Each stage: barges keep 12 t more ice in your yard, and dock propellant costs 80 cr a tonne less.", {{
  {"Loading arm", {{{Item::Frame, 8}, {Item::Motor, 5}, {Item::Propellant, 10}, None}}},
  {"First barge", {{{Item::Frame, 17}, {Item::Propellant, 30}, {Item::Water, 50}, None}}},
  {"Pilot sets", {{{Item::Circuit, 24}, {Item::Drone, 3}, {Item::Propellant, 30}, None}}},
  {"Second barge", {{{Item::Frame, 27}, {Item::Propellant, 55}, {Item::Drone, 4}, None}}},
  {"Ring station", {{{Item::Frame, 26}, {Item::Propellant, 90}, {Item::Drone, 8}, {Item::Nitrate, 21}}}}}}},
 {"Trojan Yard", Supply::Order, "Fitted in order. Each line of the list waits for the one above it.", "Each stage: every hull carries 6% more ore and propellant.", {{
  {"Slipway", {{{Item::Block, 30}, {Item::Frame, 11}, {Item::Motor, 5}, None}}},
  {"Gantry", {{{Item::Frame, 19}, {Item::Motor, 17}, {Item::Circuit, 13}, None}}},
  {"Plate shop", {{{Item::Alloy, 24}, {Item::Motor, 16}, {Item::Magnet, 6}, None}}},
  {"Tool room", {{{Item::Alloy, 21}, {Item::Magnet, 10}, {Item::Core, 4}, None}}},
  {"First keel", {{{Item::Alloy, 45}, {Item::Magnet, 16}, {Item::Core, 5}, {Item::Drone, 8}}}}}}},
 {"Deep Antenna", Supply::Clean, "Tuned by hand. The crew takes goods only from a yard on a run of five clean splits or more.", "Each stage: new rocks hold more and richer veins, and come already sounded in part.", {{
  {"Mast", {{{Item::Frame, 10}, {Item::Copper, 11}, None, None}}},
  {"Feed horn", {{{Item::Copper, 24}, {Item::Circuit, 19}, {Item::RareEarth, 4}, None}}},
  {"Cold receiver", {{{Item::Magnet, 10}, {Item::Coolant, 10}, {Item::Pgm, 0.6}, None}}},
  {"Main dish", {{{Item::Glass, 75}, {Item::Magnet, 13}, {Item::Pgm, 1.1}, None}}},
  {"First light", {{{Item::Core, 8}, {Item::Pgm, 1.8}, {Item::Presolar, 0.5}, None}}}}}}};
// ---------------------------------------------------------------- named rocks. The table is in Named.h; NAMED_FIELDS.md explains every field
enum class Twist : uint8_t { Plain, Deaf, Narrow, Creeping, Leaking, Drifting, Hot, OneChance, Clock, SmallHands, Liar, Brittle, Closing, Slowing };
constexpr const char* TwistNames[] = {"", "Knocks tell you nothing about the split", "Half the usual room between the marks", "Strain keeps creeping up with the heat off", "Strain drains away with the heat off", "The split point moves while you heat", "The tool heats up two and a half times as fast", "Little room between the marks, and the first burst ends it", "Six minutes from the first cut", "Only the Wren fits, and there is little room between the marks", "The first three knocks point to the wrong place", "Letting go too soon bursts it", "Every clean split leaves less room for the next", "Every clean split makes the next one slower to heat"};
enum class Measure : uint8_t { Share, Vein, Run, Pace };
constexpr const char* MeasureNames[] = {"% of the rock split clean", "% of the vein kept", "clean splits in a row", "clean tonnes a minute"};
struct NamedDef { const char* id; const char* name; const char* text; int zone; Rock rock; double radius, tonnes; Item vein; double left; Twist twist; Measure measure; double target; };
constexpr int MaxNamed = 64; constexpr double NamedPay = 10000, ClockHours = 6, PaceHours = 1, TightRoom = .6;  // PaceHours: a rate is counted over at least this long. TightRoom: the window on OneChance and SmallHands rocks  // NamedPay: once, for beating the target, times one more than the region. An hour of yard time is a minute at the stick
}  // namespace ob
#include "Named.h"
namespace ob { constexpr int NNamed = int(sizeof(Named) / sizeof(Named[0])); static_assert(NNamed <= MaxNamed); }
#include "Deeds.h"
#include "Life.h"
