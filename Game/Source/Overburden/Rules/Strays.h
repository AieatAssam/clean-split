// What never runs out: lost ships put together from parts, buyers whose orders grow, pilots who set a mark just past yours, and the yearly count. Included by Rules.h. Plain C++.
// The words here are parts. Spell() in Rules.cpp puts them together with the place, the numbers and what you have done for that buyer before. A Extra is saved by position in these tables: only ever append.
#pragma once
#include "Data.h"
#include <string>
namespace ob {
struct House { const char* name; Item wants; double base; const char* third; const char* sixth; Gain gain; };  // name: as it reads inside a sentence. base: tonnes of the first order. third, sixth: what comes of growing that often. gain: with the sixth
constexpr House Houses[] = {
 {"the crater city", Item::Ice, 8, "The crater city has laid a second water main, and it carries your ice.", "The crater city sends its empty tankers past the yard, and they sell you propellant.", {Perk::Fuel, 12}},
 {"the Vesta foundry", Item::IronOre, 10, "The Vesta foundry keeps one furnace for your ore.", "The Vesta foundry sent steel for another rack in the store.", {Perk::Store, 40}},
 {"the glassworks on Pallas", Item::Silicate, 10, "Your silicate is in the windows of a new school on Pallas.", "The glassworks on Pallas sent a new lining for your glass furnace.", {Perk::Machine, .10, M::GlassFurnace}},
 {"the polymer works", Item::CarbonOre, 8, "The polymer works has put on a night shift to keep up with your clay.", "The polymer works sent a new stirrer for your polymer reactor.", {Perk::Machine, .10, M::PolymerReactor}},
 {"the cable yard", Item::Sulfide, 2, "The new cable to the relay has copper from your ore in it.", "The cable yard rewired your sounding gear.", {Perk::Ear, .04}},
 {"the garden office", Item::Ammonia, 1.5, "Nine gardens in the crater city are fed from your ammonia.", "The garden office sends a crate of greens to the hab every week.", {Perk::Crew, .02}},
 {"the tool hall", Item::Chromite, 1.5, "The tool hall makes its drill steel with your chromite.", "The tool hall sent a cooling jacket for the cutter.", {Perk::Cool, .05}},
 {"the instrument house", Item::PgmOre, 1, "There is platinum from your hold in the new survey receivers.", "The instrument house has tuned your sounding gear to its own standard.", {Perk::Ear, .04}},
};
constexpr int NHouses = int(sizeof(Houses) / sizeof(Houses[0])), MaxHouses = 16;
constexpr const char* Hulls_[] = {"A survey boat", "A water tanker", "A tug", "An ice lighter", "A mail boat", "A crew ferry", "A prospector's boat", "A supply boat", "A beacon tender", "An ore barge"};
constexpr const char* Crewed_[] = {"A survey boat", "A tug", "A mail boat", "A crew ferry", "A prospector's boat", "An ice lighter"};
constexpr const char* Lies_[] = {"She was wedged in a cleft behind the piece you cut,", "She lay in the shadow of the rock,", "The piece you cut had pinned her to the rock,"};
constexpr const char* States_[] = {"Grit has gone through her from end to end.", "She is whole, and quite cold.", "Somebody has taken the engine out, and did it neatly.", "Her tanks are dry and the radio is switched off.", "She is moored with good line.", "The bow is missing.", "Frost covers everything inside.", "The seats are gone, and so is the chart.", "One side is burnt black.", "She was locked from the inside, and the boat she carried is gone.", "The airlock stands open."};
constexpr const char* Bare_[] = {"The engine, the lamps and the wiring are gone.", "Somebody has had the seats and the tanks.", "Only the frame of the airlock is left inside.", "Every cable has been pulled out of her.", "She has been stripped by people who knew what sells."};
constexpr const char* Ages_[] = {"The log stops %d years ago.", "She was reported lost %d years ago.", "Nobody has looked for her in %d years.", "The last repair is dated %d years ago."};
constexpr const char* Aboard_[] = {"Two people are aboard, alive and short of food.", "The pilot is aboard with a dead radio.", "Four people are aboard. They have been playing cards for a week.", "A family of three is aboard, with a cat.", "The engineer is aboard and has nearly finished mending her."};
struct Freight { Item item; double n; }; constexpr Freight Holds_[] = {{Item::Steel, 6}, {Item::Water, 7}, {Item::Circuit, 2}, {Item::Glass, 9}, {Item::Copper, 3}, {Item::Motor, 1}, {Item::Propellant, 4}, {Item::Frame, 2}, {Item::Nitrate, 2}, {Item::Coolant, 4}, {Item::Polymer, 3}, {Item::Relief, 4}, {Item::Alloy, 1.5}};
constexpr const char* Nets_[] = {"The net is patched in four places.", "One corner has torn and been tied off again.", "The line has gone stiff with cold.", "The pieces were packed by somebody with patience.", "Half of the clips are missing."};
constexpr const char* Wide_[] = {"no wider than a hand", "as wide as a door", "thin at the top and thick below", "broken in two places", "wide enough to stand in"};
constexpr const char* Thin_[] = {"no wider than a thread", "thin enough to miss", "broken in two places"};
constexpr const char* Runs_[] = {"It runs on into the next rock.", "The rock beside this one was once part of it, and the seam goes on there.", "Your soundings pick it up again in a rock nearby.", "It dips away on the dark side, towards a rock you have not cut."};
constexpr const char* Thanks_[] = {"has not forgotten what you sent back. It is short of", "asked for you by name. It needs", "keeps a line free for your ship, and would like"};
constexpr const char* Again_[] = {"has used the last lot of", "has a customer waiting, and no", "would take another lot of", "had to turn a customer away for want of", "says the last lot was good, and is out of"};
constexpr const char* Steady_[] = {"plans its month round your", "has stopped asking other yards for", "has sent the crates ahead, and needs", "is building a second shed for your", "would sooner wait for you than go without"};
struct Rival { const char* name; const char* where; Rock rock; const char* says[3]; }; constexpr Rival Rivals[] = {
 {"Pilar Quispe", "at the relay", Rock::Icy, {"She sent the list of pieces with it.", "She has a new cutter since last time.", "She says the last three were easy."}}, {"Old Tveit", "at the Trojan yard", Rock::Metal, {"He is seventy-one and wants that known.", "He thinks your last one was luck.", "He did it before breakfast."}},
 {"Sunniva Aas", "on the ring barges", Rock::Rubble, {"She did it with a borrowed cutter.", "The barge crews have put money on her.", "Half of it was at night, with one lamp."}}, {"Dhruva Sarkar", "at Vesta", Rock::Monolith, {"He sent a film of it, with the sound off.", "He counts aloud while he cuts.", "He let the tool cool after every piece."}}, {"Ama Owusu", "on the ice run", Rock::Hollow, {"She asks how you hold your cutter.", "It took her all week.", "She was bringing in ice at the time."}}};
struct Bonus { const char* name; const char* seen; Gain gain; }; constexpr Bonus Bonuses[] = {
 {"A week off for the crew", "The crew had its week off, and the machines run better for it.", {Perk::Crew, .03}}, {"New straps for the hold", "The hold has new straps, and takes more.", {Perk::Hold, 2}}, {"A dinner for the buyers", "The buyers came to dinner, and agreed to pay more this year.", {Perk::Orders, .04}}, {"New coolant lines", "The cutter has new coolant lines.", {Perk::Cool, .10}}, {"A year's fuel contract", "The fuel contract is signed for a year.", {Perk::Fuel, 24}}, {"New sounding heads", "The sounding heads are new, and read closer.", {Perk::Ear, .08}}};
constexpr int NBonuses = int(sizeof(Bonuses) / sizeof(Bonuses[0])); constexpr double YearHours = 8766, JobHours = 240;  // the bonus lasts until the next count. JobHours: after that somebody else has done the job
enum class Sort_ : uint8_t { None, Freight, Log, People, Hulk, Net, Seam, Order, Mark, Count_, End };  // up to Seam they are met in the rock: lost ships, a net somebody left, a seam that runs on. The others call at the airlock
struct Extra { Sort_ sort = Sort_::None; int state = 0; uint32_t seed = 0; int house = 0, zone = 0, rock = 0, item = 0, years = 0; double n = 0, more = 0, have = 0, due = 0; };  // state: 1 waiting for an answer, 2 or 3 agreed and under way. item, n: what is in it, or what is asked for. more: tonnes of the larger order, or splits of the other way. due: the hour the job lapses
struct Choice { std::string name, seen, gain; LifeTask task = LifeTask::None; int what = 0; double n = 0; };  // gain: what you get, for the button
struct Telling { std::string name, text; Choice ways[2]; };
}  // namespace ob
