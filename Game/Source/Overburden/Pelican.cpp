// The Pelican: she cuts ice with a bag held open behind the cut. What boils off blows back into it, and she burns it on the way home.
#include "Ore.h"
#include "Components/StaticMeshComponent.h"
using namespace ob;
struct FHoop { const TCHAR* Name; double Fold; };  // Fold: degrees the front swings up from open to folded
static const FHoop Hoops[] = {{TEXT("hoop_u1"), 42}, {TEXT("hoop_u2"), 27.75}, {TEXT("hoop_u3"), 13.5}, {TEXT("hoop_l1"), -40.5}, {TEXT("hoop_l2"), -27}, {TEXT("hoop_l3"), -13.5}, {TEXT("bag_open"), 0}, {TEXT("bag_folded"), 0}};
void AOrePawn::MakeSack() { for (const auto& h : Hoops) { auto* m = CreateDefaultSubobject<UStaticMeshComponent>(FName(*FString::Printf(TEXT("pelican_%s"), h.Name))); m->SetupAttachment(Part[TEXT("body")].Get()); m->SetRelativeLocation(FVector(-1050, 0, -210)); m->SetCollisionEnabled(ECollisionEnabled::NoCollision); m->bCastInsetShadow = false; m->SetVisibility(false); Sack.Add(m); } }
void AOrePawn::TurnSack(float Dt) {
	const bool on = Worn == 4; if (!on) { if (Sack.Num() && Sack[0]->IsVisible()) for (auto& m : Sack) m->SetVisibility(false); return; } auto* g = G(); const auto& S = g->S;
	SackTear = FMath::Max(0., SackTear - Dt); const bool work = Mode == EMode::Flying && bCrack && SackTear <= 0; const double was = Shut; Shut = FMath::Clamp(Shut + Dt * (SackTear > 0 ? 3.2 : work ? -.8 : .5), 0., 1.); if (was > 0 && Shut <= 0) g->Sound(TEXT("Clank"), .4f, .7f);
	const double e = FMath::SmoothStep(0., 1., Shut), full = FMath::Clamp((S.vapour + (bCrack ? Crack.bag : 0)) / BagCap, 0., 1.); SackBig = FMath::FInterpTo(SackBig, 1 + .10 * full + (Heating ? .006 * FMath::Sin(g->Clock * 5.1) * FMath::Sin(g->Clock * 1.7) : 0), Dt, 2.);
	for (int i = 0; i < Sack.Num(); i++) { if (!Sack[i]->GetStaticMesh()) Sack[i]->SetStaticMesh(g->Mesh(*FString::Printf(TEXT("/Game/Meshes/SM_Pelican_%s"), Hoops[i].Name))); Sack[i]->SetVisibility(i < 6 || (i == 6 ? e < .5 : e >= .5)); if (i < 6) Sack[i]->SetRelativeRotation(FRotator(-Hoops[i].Fold * e, 0, 0)); }
	Sack[6]->SetRelativeScale3D(FVector(SackBig * (1 - .55 * e), 1, 1 + .28 * e)); Sack[7]->SetRelativeScale3D(FVector(1 + 1.4 * (1 - e), 1, 1 - .18 * (1 - e)));  // the cloth follows the hoops on both sides of the change
}
