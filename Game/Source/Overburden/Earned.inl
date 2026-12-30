// Campaign pilot. Dock decisions use the same paid transactions as the menus.
// Flights, splits, catches, story flags and the clock stay with the game.
static bool EarnedDock(int job) {
 auto& s = G->S;
 static double next = 0;
 if (All < next) return true;
 next = All + .4;
 if (FParse::Param(FCommandLine::Get(),TEXT("OreOwnYard")) &&
     (job == 8 || job == 12 || job == 13 || job == 14 || job == 16 || job == 17 || job == 20)) return OwnDock(job);
 const auto stock = [&](Item item) { return s.store[int(item)]; };
 auto buy = [&](Item item, double need) {
  while (stock(item) + 1e-6 < need)
   if (CanBuy(s, item, 1) || !Buy(s, item, 1)) return false;
  return true;
 };
 auto install = [&](M m) {
  for (auto& a : s.yard) if (a.type == m) return true;
  for (int x = 0; x < YardW; ++x) for (int y = 0; y < YardH; ++y) {
   if (CanPlace(s, m, x, y, 0) || (m == M::Smelter && !Joins(s, m, x, y, 0))) continue;
   if (Place(s, m, x, y, 0)) { G->SyncYard(); return true; }
  }
  return false;
 };
 auto unlock = [&](U u) {
  if (Has(s, u)) return true;
  const auto& plan = Unlocks[int(u)];
  return buy(plan.part, plan.parts) && Unlock(s, u);
 };
 auto run = [&](Rock rock) {
  int pick = -1;
  double score = -1;
  for (int i = 0; i < int(s.sites.size()); ++i) {
   const auto& a = s.sites[i];
   if (!a.saved || a.outpost || a.mark || a.named >= 0 || a.zone > s.phase || a.sold >= 0 || a.tonnes < 5 || a.rock == Rock::Spinner) continue;
   const double value = (a.rock == rock ? 1000 : 0) + FMath::Min(a.tonnes, 15.) + (a.saved ? 3 : 0) - Dist(a) / 10000;
   if (value > score) { score = value; pick = i; }
  }
  if (pick < 0) { Must(false, TEXT("no workable site")); End(); return; }
  Note(FString::Printf(TEXT("earned job %d trip %d cash %.0f debt %.0f cuts %d going to %s site %d"), job, s.book.trips, s.cash, s.lien, s.clean, *Str(Rocks[int(s.sites[pick].rock)].name), pick));
  Idle(); P->Target = pick; P->Launch(); Stuck = 0;
 };
 if (job == 7 || job == 11) return true;
 if (job == 3) { SellCommon(s, false); return true; }
 if (job == 6) {
  if (install(M::Smelter) && install(M::Solar)) return true;
  run(Rock::Rubble); return true;
 }
 if (job == 9 || job == 10 || job == 15 || job == 18 || job == 19) {
  P->Target = Story::Destination(); P->Launch(); return true;
 }
 if (job == 8 || job == 14 || job == 17 || job == 20 || job == 12) {
  const bool sail = job == 12;
  if (sail ? s.sails > 0 : s.phase > (job == 8 ? 0 : job == 14 ? 1 : job == 17 ? 2 : 3)) return true;
  if (!sail) {
   const auto& d = Shared[s.phase];
   if (!s.reserveShare && !CanPartner(s)) {
    if (SScreen::Tab != PCharter) Choose(TEXT("Charter"));
    else if (!SScreen::Where.Contains(TEXT("reserveShare"))) Choose(TEXT("cShare"));
    else Choose(TEXT("reserveShare"));
    return true;
   }
   if (CanPartner(s) || (buy(d.part.item, PartnerParts(s)) && CanPartner(s))) return false;
  } else {
   const auto bill = SailNeed(s.sails);
   for (int i = 0; i < 4; ++i) {
    const double left = bill[i].n - s.sailGiven[i];
    if (left <= 1e-6) continue;
    const auto item = bill[i].item;
    buy(item, left);
    if (GiveSail(s, i, stock(item))) { Stuck = 0; return true; }
   }
   if (SailReady(s)) return false;
  }
 }
 if (job == 16 && Has(s, U::Outposts) && stock(Item::Frame) >= 3 && stock(Item::Motor) >= 1 && s.cash >= RigCost) {
  const int site = RigRun(s);
  if (site < 0) { Must(false, TEXT("no rig site")); End(); return true; }
  P->Target = site; P->Launch(); return true;
 }
 const double before = s.cash;
 for (int i = 1; i < NRaw; ++i) {
  const auto item = Item(i);
  const double keep = job == 5 && item == Item::IronOre ? FirstIron :
   s.phase < NPhases && item == Shared[s.phase].ore.item ? Shared[s.phase].ore.n : 0;
  if (stock(item) > keep) Sell(s, item, stock(item) - keep);
 }
 if (stock(Item::Rock) > 15) Dump(s, Item::Rock, stock(Item::Rock) - 15);
 if (s.cash > before) { Note(FString::Printf(TEXT("earned sales %.0f cr, landed %.1f t"), s.cash - before, s.slip.tonnes)); return true; }
 if (job == 4 && unlock(U::TrimSaw)) return true;
 if (job == 5 && stock(Item::IronOre) >= FirstIron && unlock(U::Smelting)) {
  Must(stock(Item::IronOre) + 1e-8 >= FirstCharge,TEXT("first pour covered by mined ore"));
  return true;
 }
 if (job == 13 && unlock(U::Netting) && unlock(U::Decoys) && buy(Item::Frame, 1) && install(M::Decoy)) return true;
 Rock aim = Rock::Icy;
 if (job == 5) aim = Rock::Metal;
 if (job == 8 || job == 14 || job == 17 || job == 20) {
  const auto& d = Shared[s.phase];
  if (stock(d.ore.item) < d.ore.n) aim = d.source;
 }
 if (job == 16) {
  if (Rank(s, Rock::Monolith) < 1) aim = Rock::Monolith;
  else if (unlock(U::Outposts) && buy(Item::Frame, 3) && buy(Item::Motor, 1) && s.cash >= RigCost) return true;
 }
 run(aim);
 return true;
}
