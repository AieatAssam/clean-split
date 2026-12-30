#include "../Game/Source/Overburden/Rules/Investigation.h"

static void InvestigationTests() {
 using namespace casework;
 State s;
 for (int z=1; z<=3; ++z) {
  s.phase=z;
  MakeField(s,z);
  CHECK(Commission(z,10+3*z));
  CHECK(!Commission(z,11+3*z));
 }
 for (int job : {10,15,19}) {
  Site t{};
  t.mark = job == 10 ? 6 : Target(job);
  t.heard = 4;
  CHECK(BeforeCut(t,job-1));
  CHECK(!BeforeCut(t,job));
 }
 const int k = Marked(s,14), e = Marked(s,11);
 CHECK(k>=0 && e>=0);
 if (k<0 || e<0) return;
 Piece ice{}, ore{};
 ice[int(Item::Ice)]=.5;
 ore[0]=.5;
 Collect(s,19,e,ice,false);
 Collect(s,19,k,ore,false);
 CHECK(!Returning(s,19));
 State full=s;
 full.hold[0]=HoldCap(full);
 CHECK(!Collect(full,19,k,ice,false) && !Returning(full,19));
 Collect(s,19,k,ice,true);
 CHECK(Returning(s,19) && !Returning(s,15));
 State saved;
 CHECK(LoadState(saved,Save(s)) && Returning(saved,19) && !saved.sampleDelivered);
 Rescue(saved);
 CHECK(!Returning(saved,19));
 State warm=s;
 warm.book.home=false;
 warm.hold[int(Item::Ice)]=.000001;
 Tick(warm,.01);
 CHECK(!Returning(warm,19) && Load(warm)>0);
 State depot=s;
 depot.has[int(U::Depots)]=true;
 depot.outposts.push_back({k});
 CHECK(Tender(depot,0)>0 && !Returning(depot,19));
 Dock(s,true);
 CHECK(LoadState(saved,Save(s)) && saved.sampleDelivered);
 Rescue(saved);
 CHECK(Returning(saved,19));
 Collect(depot,15,e,ore,false);
 Dock(depot);
 CHECK(Returning(depot,15) && depot.sampleDelivered);

 State yard;
 yard.yard={{M::Smelter,4,0,0},{M::Solar,8,4,0},{M::Smelter,0,0,0}};
 yard.book.home=true;
 CHECK(!Brace(yard,0));
 yard.threat=Threat::Stream;
 yard.threatSide=1;
 yard.threatSize=1;
 CHECK(!Brace(yard,2));
 CHECK(Brace(yard,0) && !Brace(yard,1));
 CHECK(LoadState(saved,Save(yard)) && saved.braceCell==4);
 bool protectedOnce=false;
 for (int i=0; i<100 && !protectedOnce; ++i) {
  State plain=yard;
  plain.braceCell=-1;
  State plated=yard;
  Strike(plain);
  Strike(plated);
  CHECK(plated.braceCell==-1);
  protectedOnce=plated.yard[0].health>plain.yard[0].health;
  CHECK(plated.yard[0].health-plain.yard[0].health<=.300001);
  Rand(yard);
 }
 CHECK(protectedOnce);
}
