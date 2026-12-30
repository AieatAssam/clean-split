// Game rules. No Unreal types, no hidden state: everything that must be saved lives in State.
#pragma once
#include "Data.h"
#include "Strays.h"
#include <string>
#include <vector>
namespace ob {
struct Machine { M type; int x, y, turn; int recipe = -1; double done = 0; double rate = 0; const char* why = ""; bool has = false; double health = 1, clock = 1; bool heatLink = false, waterLink = false, slagLink = false, dustPenalty = false; double busScale = 1; };  // has: inputs already taken for the current batch
struct Contract { Item item; double n, reward, due; int rock; };
struct Site { Rock rock; int zone; Grade grade; double x, y, z, radius, tonnes; Item vein = Item::Rock; double left = 0; int heard = 0; bool saved = false, outpost = false; int mark = 0; double sold = -1; int named = -1; };  // vein Rock: none. mark: its number in Gunnel's log. sold: the hour its survey was sold. named: row in Named
struct Wreck { int zone; double x, y, z; int a, b; bool done = false; };  // two old drawings, choose one
struct Outpost { int site; int shields = 0; double ore[NRaw] = {}; double stored = 0, health = 1; };
enum class Threat : uint8_t { None, Stream, Storm, Dust, Skimmers };
constexpr const char* ThreatNames[] = {"", "Debris stream", "Solar storm", "Dust front", "Skimmers"};
struct Report { std::string text; double hours; };
using Piece = std::array<double, NRaw>;
struct WorkSite { int stage = 0; std::array<double, 4> given{}; };
struct Attempt { int named = -1; bool again = false, over = false; double tonnes = 0, vein = 0, clean = 0, kept = 0, clock = -1; int run = 0; };  // the named rock being tried. again: its vein was taken on an earlier try, so it counts but pays nothing. clock: hours since the first cut, -1 before it
struct Slip { double vented = 0, tonnes = 0, worth = 0; int cuts = 0, clean = 0, row = 0; bool shown = false; bool towed = false, best = false, rowBest = false; int zone = NZones; std::array<int, NRocks> kinds{}; std::array<double, NRaw> ore{}; std::array<bool, NRaw> first{}; };  // one trip out, not saved. best: worth more than any before it. rowBest: the longest clean row so far was made on it. zone: the nearest region it cut in. first: ores never landed before
struct Book { int trips = 0, dry = 0, row = 0; double load = 0, usual = 0, from = 0; bool home = true; std::array<double, NRaw> haul{}; std::array<double, NRocks> learn{}; std::array<int, NRocks> clean{}, rank{}; };  // dry: trips since the last tow. row: longest clean row ever. load: worth of the best trip. usual, haul, learn: what a trip has brought lately, worth, tonnes and clean splits. from: the hour this trip began. rank: what you knew when it began
struct LifeJob { int row = -1; double have = 0, until = 0; };
constexpr int InquiryCount = 4;
static_assert(Recipes[3].at == M::Smelter && Recipes[3].in[0].item == Item::IronOre);
inline constexpr double FirstCharge = Recipes[3].in[0].n;
inline constexpr double FirstIron = Unlocks[int(U::Smelting)].parts + FirstCharge;

struct State {
 // Audit the current play session only. Never persisted.
 bool receivedAid = false;
 int sampleMark = 0;
 bool sampleDelivered = false;
 int backer = 0, freeRepairs = 0, relayReply = 0;
 double lienPauseLeft = 0, relayUntil = 0, metered = 0;
 std::array<int,3> standing{};
 std::array<int,4> bargains{};
 std::array<int, InquiryCount> inquiry{};
	Slip out, slip;  // the trip being flown, and the last one landed
	double hours = 0, cash = 6000, lien = LienStart, profitBase = 0, fuel = Wren.tank, hull = 1, toolHeat = 0, foam = 0;
	std::array<double, NItems> store{}, hold{}, demand{}, keep{}, made{}, mined{};
	std::array<bool, NUnlocks> has{};
	std::array<double, NRocks> know{};
	std::array<double, NRocks> luck{};
	std::vector<Machine> yard; std::vector<Contract> board;
	std::vector<Site> sites; std::vector<Wreck> wrecks; std::vector<Outpost> outposts; std::vector<Report> news;
	std::array<bool, NRecipes> drawings{}; std::array<bool, NItems> found{}; int queueJob = 0; bool queueOrder = false, reserveShare = false; int phase = 0; std::array<double, 4> given{}; int fieldsMade = 0;
	Threat threat = Threat::None; double threatAt = 45, wake = 0, dust = 0; int braceCell = -1; int threatSide = 0; double threatSize = 0; bool shut = false; int struck = 0, stopped = 0; double stolen = 0; int bright = 0, streak = 0;  // clean splits in a row, each worth 5% more ore

	bool split = false; double shared = 0;  // split: the yard crew gets a fifth of your pay and works for it
	int sails = 0; std::array<double, 4> sailGiven{}; double supplied = 0;  // supplied: list value of everything ever sold, handed over or built in
	std::array<int, 4> drones{};  // catch, haul, repair, idle
	int ship = 0, slabs = 0;  // which hull is on the pad: 0 the Wren, 1 the Heron
	std::array<bool, NShips> hulls{true}; double vapour = 0;  // hulls: owned, kept in step with has[]. vapour: tonnes in the Pelican's bag
	double surveyDemand = 1, surveyPaid = 0; int surveys = 0;
	int line = -1; double lineDone = 0, lineWait = 0; bool lineHas = false;  // the second yard: recipe, progress, hours of retooling left, inputs taken
	int water = 0; double waterAt = -1;  // waterAt: the hour the claim was signed
	std::array<WorkSite, NWorks> works{};
	std::array<double, MaxNamed> best{}; std::array<bool, MaxNamed> heardOf{}; Attempt attempt;
	std::array<bool, NDeeds> deeds{}; std::array<double, NDeeds> deedAt; std::array<int, NBenches> way{}; Book book;
	std::array<uint8_t, MaxLife> life{}; LifeJob ask, crew; double calmAt = 0; std::array<double, int(Perk::Count)> perks{}; std::array<double, NMachines> runs{};  // Life.h. life: 0 not met, 1 waiting for an answer, 2 or 3 agreed and under way, 4 or 5 done. ask: what somebody is waiting for. crew: what is being built. calmAt: the hour anything new last happened. perks: worked out from life, not saved. runs: the same, for each kind of machine
	Extra found_, caller, tip; uint32_t strays = 0; int strayed = 0, called = 0, marks = 0, counted = 0, bonus = 0; bool strayLast = false; double landed = 0, before = 0; std::array<int, MaxHouses> house{}; std::array<uint32_t, MaxHouses> asked{}; std::array<bool, MaxHouses> favour{};  // Strays.h. found_: a lost ship waiting for an answer. caller: a buyer, a pilot or the count at the airlock. tip: a rock from a log, not yet on the chart. strays: the number they are made from. strayed, called, marks: how many so far, and marks beaten. counted: years counted. bonus: the perk bought at the last count. landed: tonnes up to the last count. before: tonnes in the year before it. house: how often each buyer's order has grown. asked: when it last asked. favour: a ship of theirs was sent back since
	  // deedAt: the hour it was done, -1 when nobody wrote it down. way: 0 nothing mounted, 1 or 2
	uint32_t rng = 2187; int cracks = 0, clean = 0, bursts = 0, rescues = 0, filled = 0; double power = 0, use = 0;
	State();
};
constexpr int YardW = 24, YardH = 16;
double Rand(State&);  // 0..1
int Rank(const State&, Rock);
inline bool Has(const State& s, U x) { return s.has[int(x)]; }
// ship
inline const HullDef& Hull(const State& s) { return Ships[s.ship]; } bool Owns(const State&, int ship); bool Swap(State&, int ship);  // Swap: at the dock only, with an empty hold. Refuel after it
double HoldCap(const State&); double TankCap(const State&); double Load(const State&); double Mass(const State&); double Accel(const State&);
double BurnFuel(const State&, double dv); double Margin(const State&, double dvHome = DeltaVHome);  // share of the tank left after getting home
void Burn(State&, double dv); double PaidRefuel(State&); double Refuel(State&); double Dump(State&, Item, double n); void Rescue(State&); double Repair(State&); double Dock(State&, bool haul = false); double FuelPrice(const State&);  // Dock: moves the hold into the yard, returns tonnes moved. haul: the drones took it and the trip goes on
bool Use(State&, Item);
// cracking
enum class Prime : uint8_t { None, Cryo, Resonant };
enum class CutBonus : uint8_t { None, Spall, ExtraPiece };
struct Crack { Rock rock; Prime prime = Prime::None; CutBonus bonus = CutBonus::None; double lo = 0, hi = 0, est = 0, err = 0, strain = 0, last = -1; int soundings = 0; bool relief = false, saved = false; bool twin = false, rest = false, slab = false; double strain2 = 0, pace = 1;
	bool wedged = false; std::array<double, NWedges> wedge{}, bite{}; int at = 0; double shift = 0, bag = 0; Twist twist = Twist::Plain; double drift = 0, lie = 0, slow = 1, surge = 0; };  // twin: two arms on one rock. The second runs `pace` times as fast. rest: it is being held back. slab: both let go together, set by Let. wedged: the Auk is clamped on, strain is the mean of her wedges, at is the one under the hammer. bag: vapour caught in this crack, lost if it bursts
enum class Release { Nothing, Slip, Clean, Burst };  // Nothing: let up before the marked window, which costs nothing. Slip: let up inside the marks but too soon, and half the strain is lost
void Window(const Crack&, double& lo, double& hi);  // where the soundings say it could part, the marks drawn on the dial
Crack Begin(State&, Rock, int heard = 0); Crack Begin(State&, const Site&);
Crack BeginCut(State&, const Site&, int job);  // heard: soundings already made on this rock; they keep helping
bool ApplySupply(State&, Item, Crack*, Site*);
int NextSupply(const State&, int current);
double CutTonnes(double piece, double size, double remaining, CutBonus);
void Sound(State&, Crack&, Site* = nullptr, int points = 1); std::string Echo(const State&, const Site&); bool Heat(State&, Crack&, double seconds, double focus = 1); Release Let(State&, Crack&); void Cool(State&, double seconds, bool cutting);
// the Auk. Heat and Let work as before: Heat drives the wedge under the hammer, and strain jumps to 1 if the set gets too uneven
void NextWedge(Crack&, int step = 1); int LowWedge(const Crack&); double Uneven(const Crack&); double PieceSize(const Crack&);  // PieceSize: 1, SlabSize or BlockSize, after Let
double Bag(State&, Crack&, Site&, double seconds); double Vent(const State&, Rock);  // the Pelican. Bag: each frame the rock is being heated. Vent: how hard the rock pushes the ship off
const char* CanSurvey(const State&, int site); double SurveyPay(const State&, const Site&); double SellSurvey(State&, int site); double SoundReach(const State&);  // the Tern. SoundReach: metres
Piece Assay(State&, Site&, double tonnes, Release, bool* bright = nullptr, CutBonus bonus = CutBonus::None);  // what a piece holds
double Take(State&, const Piece& piece, bool drone = false);  // loads a piece, returns the share that fitted
// yard
struct Spot { double x, y, z; }; constexpr Spot ShadeAt{-11000, 9400, 300};  // middle of the Shade, metres from the yard; the body that shades it hangs sunward of here
Spot Place(State& s, int zone);  // somewhere in that region
struct YardPreview {
    bool joins = false;
    double powerDelta = 0, heatDelta = 0; // net generation and cooling load at operating speed
    bool heatLink = false, waterLink = false, slagLink = false, dustPenalty = false;
    double busScale = 1;
    std::vector<int> partners;
};
YardPreview PreviewPlace(const State&, M, int x, int y, int turn);
bool Joins(const State&, M, int x, int y, int turn);  // would it be fed from the belt here, if it needs to be
const char* CanPlace(const State&, M, int x, int y, int turn); bool Place(State&, M, int x, int y, int turn); void Remove(State&, int index); bool Allowed(const State&, M); void Size(const Machine&, int& w, int& h);
bool SetRecipe(State&, int index, int recipe); bool RecipeAllowed(const State&, int recipe); double StoreCap(const State&); double Stored(const State&);
void Tick(State&, double hours);
// money
int RigRun(const State&); int MetalRun(const State&); double SaleNet(const State&, Item, double); double CommonNet(const State&, bool reserveIron); double SellCommon(State&, bool reserveIron);
double StreakBonus(const State&); double Price(const State&, Item); double Sell(State&, Item, double n); bool Buy(State&, Item, double n); const char* CanBuy(const State&, Item, double N);
const char* CanUnlock(const State&, U); bool Unlock(State&, U);
double TakeHome(const State&, double gross); void Earn(State&, double); bool Fill(State&, int contract); void Post(State&);
bool Assign(State&, int job, int delta);
// field, charter, outposts, trouble
void MakeField(State&, int zone); double Dist(const Site&); void Refresh(State&);  // Refresh: adds new rocks where old ones are spent
bool Give(State&, int slot, double n); bool PhaseReady(const State&);
double SharedReserve(const State&, Item);
bool ReturnWithOre(const State&, int job, double distanceMetres); bool Advance(State&);
bool HasInputs(const State&, const RecipeDef&);
struct WorkshopPlan {
 std::vector<U> plans;
 std::vector<M> machines;
};
const WorkshopPlan& Workshop(int job);
std::array<double,NItems> OrderShortfall(const State&);
double PartnerParts(const State&);
bool CanPartner(const State&);
bool Partner(State&);
bool Salvage(State&, int wreck, bool first); const char* CanSettle(const State&, int site); bool Settle(State&, int site); bool Shield(State&, int outpost); double Collect(State&, int outpost); bool Recall(State&, int outpost), MendRig(State&, int outpost);  // Recall: takes a rig off its rock and gives back the parts, not the money

bool GiveSail(State&, int slot, double n); bool SailReady(const State&); double SailReward(int k); double SailReward(const State&); bool LaunchSail(State&);  // SailReward(s): what the next sail pays now, with the water choice
struct Impact { double beacons = 0, dock = 0, relay = 0, mirror = 0, city = 0, sail = 0, section = 0, awning = 0, warming = 0; int traffic = 0; }; Impact Impact_(const State&);  // what the player's deliveries have changed, all 0 to 1 except warming (degrees a decade) and traffic (ships)
double Warning(const State&); bool Mend(State&, int machine); bool SetClock(State&, int machine, double); void Strike(State&);
std::array<int,2> ExposedMachines(const State&);
bool Brace(State&, int index);
struct Goal { std::string text; double progress; }; std::vector<Goal> Goals(const State&);  // the nearest things worth doing next
std::string Lead(const State&, bool sail = false);  // the next thing to do for the charter, or for the lead sail, worked back through every machine
// second yard, depots, water, the Works
bool SetLine(State&, int recipe); double Tender(State&, int outpost);  // Tender: at an outpost with Depots, puts the hold ashore and fills the tank. Returns tonnes put ashore
void Settle_(State&, int water); inline const WaterDef& Water(const State& s) { return Waters[s.water]; }
double WorkRoom(const State&, int work, int slot); const char* WorkWhy(const State&, int work, int slot); double BargeWait(const State&);  // WorkRoom: how much it would take now. WorkWhy: why not more, or null. BargeWait: hours to the next loading, 0 while one loads
bool GiveWork(State&, int work, int slot, double n); bool WorkReady(const State&, int work); double WorkReward(int work, int stage); bool RaiseWork(State&, int work); std::string LeadWork(const State&, int work);
// deeds and benches (Deeds.h)
void WriteUp(State&); bool Counted(const State&, int deed, double& have, double& want); int Beaten(const State&);  // WriteUp: writes down every deed that has been made. Called wherever something can have been finished, never by the clock
const char* CanMount(const State&, int bench, int way); bool Mount(State&, int bench, int way); inline bool Open_(const State& s, int bench) { return s.deeds[int(Benches[bench].opens)]; } inline bool Fitted(const State& s, int bench, int way) { return s.way[bench] == way; }  // Mount: way 1 or 2, at the dock. The first is free
// finds, callers and builds (Life.h)
inline double Has_(const State& s, Perk p) { return s.perks[int(p)]; } double Pace(const State&, M); std::string Says(const State&, const Gain&, bool Had = false, bool Total = true);  /* Pace: how fast that kind of machine runs for all that has been done for it. Says: what a gain is worth, with the new total. Had: it already counts */ int Waiting(const State&, LifeSort); std::vector<int> Offers(const State&);  // Waiting: the row that wants an answer, or -1. Offers: what the crew could build next, three at most
const char* CanPick(const State&, int row, int way); bool Pick(State&, int row, int way); double Deliver(State&); bool Asked(const State&, double& have, double& want);  // way: 1 or 2. Pick a build: at the dock, paid at once. Deliver: hands over what the caller asked for from store. Asked: how far along
struct Job { std::string name, way; LifeTask task = LifeTask::None; int what = 0; double have = 0, want = 0, due = 0; }; bool Working(const State&, Job&);  // the one thing somebody is waiting for. due: the hour it lapses, 0 never
Telling Spell(const State&, const Extra&); const char* CanAnswer(const State&, bool door, int way); bool Answer(State&, bool door, int way);  // lost ships (door false: s.found_) and callers without a row (door true: s.caller). Waiting when state is 1
void Dayturn(State&); int Turned(const State&, LifeSort);  // Dayturn: at each docking, what is finished and who comes next. Turned: how many of a sort are done
// named rocks
int Rumour(State&); const char* CanTry(const State&, int named); int Try(State&, int named); const char* CanCut(const State&, const Site&); double Score(const State&); bool Idle(State&, Crack&, double seconds);  // Rumour: hear of the next one. Try: puts the rock out whole, returns its site. Idle: each frame a crack is open and the heat is off, true when it goes by itself
int Marked(const State&, int number); std::string Called(const Site&); std::string Save(const State&); bool LoadState(State&, const std::string&);
}  // namespace ob
