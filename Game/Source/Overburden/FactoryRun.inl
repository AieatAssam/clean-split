// Only the dock clerk is automated here. The flight pilot must bring back
// every load, and all construction goes through the player's transactions.
static int FullOrders = 0;
static bool OwnDock(int job) {
 auto& s = G->S;
 const bool order = job == 8 || job == 14 || job == 17 || job == 20;
 if (order && s.phase != (job == 8 ? 0 : job == 14 ? 1 : job == 17 ? 2 : 3)) return true;
 if (job == 12 && s.sails) return true;
 const auto& plan = Workshop(job);
 s.queueOrder = true;
 s.queueJob = plan.plans.empty() ? 0 : job;
 auto built = [&](M t) {
  for (const auto& m : s.yard) if (m.type == t) return true;
  return false;
 };
 for (int i = 0; i < int(s.yard.size()); ++i)
  if (s.yard[i].health < .55 && Mend(s,i)) return true;
 for (U u : plan.plans) if (!Has(s,u) && Unlock(s,u)) {
  Note(TEXT("licensed ") + Str(Unlocks[int(u)].name)); Stuck = 0; return true;
 }
 if (job == 8 && !built(M::Fabricator)) {
  // The starter radiator only reaches the retort. Cool the first smelter too.
  for (const auto& m : s.yard) if (m.type == M::Smelter) {
   const int y = m.y < 7 ? m.y - 2 : m.y + 2;
   if (Place(s,M::Radiator,m.x,y,0)) { G->SyncYard(); return true; }
   break;
  }
 }
 bool ready = true;
 for (U u : plan.plans) ready &= Has(s,u);
 for (M t : plan.machines) if (!built(t)) {
  ready = false;
  const auto& d = Machines[int(t)];
  if (!Allowed(s,t) || s.cash < d.credits || s.store[int(Item::Frame)] < d.frames ||
      s.store[int(Item::Circuit)] < d.circuits || s.store[int(Item::Motor)] < d.motors) continue;
  for (int x = 4; x < YardW; ++x) {
   for (int y : {7-d.h,8}) {
    if (!Joins(s,t,x,y,0) || !Place(s,t,x,y,0)) continue;
    if (d.heat > 0) {
     for (int a = x; a < x+d.w; ++a) if (Place(s,M::Radiator,a,y == 8 ? y+d.h : y-2,0)) break;
     for (int a = 0; a < YardW; ++a) if (Place(s,M::Solar,a,15,0)) break;
    }
    Note(TEXT("installed ") + Str(d.name)); G->SyncYard(); Stuck = 0; return true;
   }
   if (Place(s,M::Conveyor,x,7,0)) { G->SyncYard(); return true; }
  }
 }
 if (ready && order) {
  for (int i = 0; i < 4; ++i) if (Give(s,i,1000)) Stuck = 0;
  if (PhaseReady(s)) { FullOrders |= 1 << s.phase; return false; }
 }
 if (ready && job == 12) {
  for (int i = 0; i < 4; ++i) if (GiveSail(s,i,1000)) Stuck = 0;
  if (SailReady(s)) return false;
 }
 static int lastTrip = -1, lastSite = -1;
 const int avoid = lastTrip == s.book.trips ? lastSite : -1;
 int pick = -1;
 if (job == 16 && ready && s.store[int(Item::Frame)] >= 3 && s.store[int(Item::Motor)] >= 1 && s.cash >= RigCost)
  pick = RigRun(s);
 const auto need = OrderShortfall(s);
 if (StoreCap(s) - Stored(s) < 13 || s.cash < 6500) {
  // Keep all vein minerals. Sell surplus common ore before it crowds out a delivery.
  for (int i = 1; i < int(Item::Sulfide); ++i)
   if (need[i] <= 0 && s.store[i] > 2) Sell(s,Item(i),s.store[i] - 2);
  if (need[0] <= 0 && s.store[0] > 4) Dump(s,Item::Rock,s.store[0] - 4);
 }
 double best = 0;
 if (pick < 0) for (int i = 0; i < int(s.sites.size()); ++i) {
  const auto& a = s.sites[i];
  if (a.zone > s.phase || a.mark || a.outpost || a.named >= 0 || a.sold >= 0 || a.tonnes < 2 || a.rock == Rock::Spinner) continue;
  double value = 0;
  for (U u : plan.plans) {
   const auto& d = Unlocks[int(u)];
   if (!Has(s,u) && d.rock == a.rock && Rank(s,a.rock) < d.rank) value += 1;
  }
  if (a.saved && a.left > .01 && a.vein != Item::Rock && need[int(a.vein)] > 1e-6) value += 30;
  if (a.rock == Rock::Rubble) value += need[0] + need[int(Item::CarbonOre)];
  if (a.rock == Rock::Icy) value += need[int(Item::Ice)];
  if (a.rock == Rock::Metal) value += need[int(Item::IronOre)];
  if (a.rock == Rock::Monolith) value += need[int(Item::Silicate)] + .35 * need[int(Item::IronOre)];
  value *= FMath::Min(1.,a.tonnes/14.) / (1 + Dist(a)/4000.);
  if (i == avoid) value *= .02;
  if (value > best) { best = value; pick = i; }
 }
 static double logAt = 0;
 if (pick >= 0 || All >= logAt) {
  FString line = FString::Printf(TEXT("yard job %d trip %d site %d cash %.0f clean %d/%d stock %.1f missing"),job,s.book.trips,pick,s.cash,s.clean,s.cracks,Stored(s));
  for (int i = 0; i < NItems; ++i) if (need[i] > 1e-6) line += FString::Printf(TEXT(" %s %.2f"),*Str(Items[i].name),need[i]);
  for (const auto& m : s.yard) if (m.has) line += FString::Printf(TEXT(" %s %.2f %s"),*Str(Machines[int(m.type)].name),m.done,*Str(m.why));
  Note(line); logAt = All + 15;
 }
 if (pick >= 0) { lastTrip = s.book.trips; lastSite = pick; Idle(); P->Target = pick; P->Launch(); Stuck = 0; }
 else for (const auto& m : s.yard) if (m.has && m.rate > 0) Stuck = 0;
 return true;
}
