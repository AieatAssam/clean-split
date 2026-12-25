// What a yard remembers, and the choices it opens. Included by Data.h. Plain C++. Deeds and benches are saved by position: only ever append.
#pragma once
namespace ob {
// A deed is a thing you did, once. It pays nothing. It leaves something standing in the yard, and some of them open a bench (below).
enum class Deed : uint8_t { FirstClean, TenRow, Flawless, Forty, Debt, Hundred, QuarterRow, AllKinds, TenOrders, NoTow, Slab, FirstName, Held, Drawer, OneOfEach, Thousand, HundredRow, SixNames, TwelveNames, AllNames, KnowOne, KnowAll, HundredOrders, FiveShips, TwelveSails, HalfSection, Section, OneWork, AllWorks, Slabs, TenThousand, Surveys, FiveThousand, ShadeShift, DeepShift, OneChance, Count };
constexpr int NDeeds = int(Deed::Count);
enum class Leaves : uint8_t { Stone, Lamp, Crate, Boat };  // Stone: by the walk to the pad. Lamp: on the walk to the pad. Crate: on the goods side. Boat: tied up off the deck
constexpr const char* LeavesNames[] = {"A stone by the walk to the pad", "A lamp on the walk to the pad", "A case on the goods deck", "A boat tied up off the deck"};
struct DeedDef { const char* name; const char* text; Leaves leaves; double want; };  // text: what was done, said plainly. want: for a count that can be shown on the way, 0 when there is none
constexpr DeedDef Deeds[NDeeds] = {
 {"First clean split", "The first piece came away whole.", Leaves::Stone, 0},
 {"Ten in a row", "Ten clean splits, and no burst between them.", Leaves::Lamp, 10},
 {"A shift without a burst", "Six cuts or more on one trip, every one clean, and home without a tow.", Leaves::Lamp, 0},
 {"Forty clean splits", "Forty clean splits, bursts not counted.", Leaves::Stone, 40},
 {"Gunnel's debt", "Paid off. The yard is yours.", Leaves::Lamp, 0},
 {"A hundred clean splits", "Rosa stopped counting at ninety and started again.", Leaves::Stone, 100},
 {"Twenty-five in a row", "Twenty-five clean splits, and no burst between them.", Leaves::Lamp, 25},
 {"One of every kind", "All six kinds of rock, each split clean at least once.", Leaves::Stone, 6},
 {"Ten orders", "Ten orders from the board, delivered.", Leaves::Crate, 10},
 {"Fifty trips, no tow", "Out and home fifty times under your own power.", Leaves::Lamp, 50},
 {"First slab", "Two arms or five wedges, and one large piece.", Leaves::Stone, 0},
 {"A named rock", "One of the old marks is beaten.", Leaves::Stone, 1},
 {"Twenty-five stones stopped", "Walls and nets took twenty-five hits meant for the machines.", Leaves::Lamp, 25},
 {"The whole drawer", "All twelve old drawings are in the yard.", Leaves::Crate, 12},
 {"One of each", "Every ore worth sounding for has been landed here.", Leaves::Stone, 8},
 {"A thousand clean splits", "A thousand. The gauge has a groove where your thumb goes.", Leaves::Stone, 1000},
 {"A hundred in a row", "A hundred clean splits, and no burst between them.", Leaves::Lamp, 100},
 {"Six named rocks", "Six of the old marks are beaten.", Leaves::Stone, 6},
 {"Twelve named rocks", "Twelve of the old marks are beaten.", Leaves::Stone, 12},
 {"Every named rock", "There is no mark left on the chart that is not yours.", Leaves::Boat, NNamed},
 {"One kind by heart", "Rank ten in one kind of rock.", Leaves::Stone, 10},
 {"Half of every kind", "Rank five in all six kinds of rock.", Leaves::Stone, 5},
 {"A hundred orders", "A hundred orders delivered. One of the buyers keeps a berth here now.", Leaves::Boat, 100},
 {"Five on the pad", "The Wren, the Heron, the Auk, the Tern and the Pelican.", Leaves::Lamp, 5},
 {"Twelve lead sails", "A quarter of Section 19.", Leaves::Crate, 12},
 {"Half the section", "Twenty-four lead sails.", Leaves::Crate, 24},
 {"Section 19", "Forty-eight lead sails. The section is closed.", Leaves::Boat, 48},
 {"One of the Works", "One project finished, all five stages.", Leaves::Crate, 5},
 {"All five Works", "Twenty-five stages, and none left to raise.", Leaves::Boat, 25},
 {"Two hundred slabs", "Two hundred slabs and blocks taken off whole.", Leaves::Stone, 200},
 {"Ten thousand tonnes", "Ten thousand tonnes of rock have come through this yard.", Leaves::Crate, 10000},
 {"A hundred surveys", "A hundred maps sold. Somebody else did the digging.", Leaves::Crate, 100},
 {"Five thousand clean splits", "Five thousand clean splits.", Leaves::Stone, 5000},
 {"A clean shift in the Shade", "Six cuts or more by lamplight, every one clean.", Leaves::Lamp, 0},
 {"A clean shift in the Deep Field", "Six cuts or more past the last buoy, every one clean.", Leaves::Lamp, 0},
 {"The first burst ends it", "The mark is beaten on a rock that allows no burst at all.", Leaves::Stone, 0}};
// A bench holds two fittings and has room to mount one. The first is mounted free. Changing over costs a fee and is done at the dock.
constexpr bool WaysReady = false;  // false hides the benches from the goals until the workshop can show them. The tests and the pacing bots play them either way
struct WayDef { const char* name; const char* what; };
struct BenchDef { const char* name; Deed opens; double fee; const char* ask; WayDef way[2]; };
constexpr int NBenches = 6;
constexpr BenchDef Benches[NBenches] = {
 {"Cutter tip", Deed::Forty, 3000, "Two tips came with the cutter. It takes one.", {{"Fine tip", "A sixth more room between the marks. Heats a twentieth slower."}, {"Broad tip", "Heats a quarter faster. A twentieth less room between the marks."}}},
 {"Hold floor", Deed::QuarterRow, 9000, "There is room under the hold for one of these.", {{"Sorting grid", "Shakes out half the waste before it takes up room."}, {"Saddle tanks", "A sixteenth more ore and propellant, and the weight of it."}}},
 {"Cooling pump", Deed::NoTow, 15000, "One pump, and two things that run hot.", {{"On the cutter", "Tools cool half as fast again."}, {"On the engine", "Every burn takes a sixteenth less propellant."}}},
 {"Cutting bench", Deed::Thousand, 40000, "Set the bench up for one way of working.", {{"Follow the vein", "A clean split brings an eleventh more of a vein out whole."}, {"Take the face", "A clean split holds a twelfth more common ore."}}},
 {"The order book", Deed::HundredOrders, 60000, "One buyer gets the first call each morning.", {{"Bulk line", "Common goods sell a fifth deeper before the price falls."}, {"Small parcels", "Anything rare sells for a twelfth more."}}},
 {"The night crew", Deed::SixNames, 60000, "Two hands want the night shift. There is one bunk.", {{"Out at the rigs", "Outposts dig a third faster and hold a third more."}, {"In the yard", "Every machine runs a fourteenth faster."}}}};
}  // namespace ob
