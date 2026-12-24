// The Tern: she hears a rock from most of a kilometre away. A slug from the gun under the crew quarters knocks, and the mirror on the mast listens.
#include "Ore.h"
#include "Components/StaticMeshComponent.h"
#include "Input.h"
#include "Story.h"
using namespace ob;
int AOrePawn::FarRock() const {  // the rock in the middle of the view, if it is too far for a common knock and near enough for her
	if (Worn != 3 || Story::On()) return -1; const auto* g = G(); const FVector o = GetActorLocation(), f = GetActorForwardVector(); int best = -1; double close = .9962;  // within five degrees
	for (int i = 0; i < int(g->S.sites.size()) && i < g->Rocks.Num(); i++) { if (i == Near) continue; const FVector d = g->SitePos(i) - o; const double L = d.Size(), c = (d / L) | f; if (L / 100 - g->S.sites[i].radius > SoundReach(g->S) || g->S.sites[i].tonnes < 1 || c < close) continue; close = c; best = i; }
	if (best >= 0 && Near >= 0 && ((g->SitePos(Near) - o).GetSafeNormal() | f) > close) return -1; return best;
}
void AOrePawn::Listen(int i) {
	auto* g = G(); auto& S = g->S; auto& t = S.sites[i]; if (g->Clock - EarAt < 1.6) return; if (const char* no = CanCut(S, t)) { g->Say(Str(no)); return; } if (t.heard >= 8) { g->Say(TEXT("No more to learn here")); return; }
	EarAt = g->Clock; EarRock = i; g->Sound(TEXT("Clank"), .55f, .5f); Input::Rumble(Cast<APlayerController>(GetController()), .5f, .12f); const FVector m = GetActorTransform().TransformPosition(FVector(1010, 0, -200)); for (int k = 0; k < 14; k++) g->Pebble(m, GetActorForwardVector() * Rnd(900, 2600) + FMath::VRand() * 120, Rnd(.006, .02), 3);
}
void AOrePawn::TurnEar(float Dt) {
	if (Worn != 3) return; auto* g = G(); const int i = EarRock >= 0 && g->Clock - EarAt < 6 ? EarRock : FarRock() >= 0 ? FarRock() : Near; double yaw = 0, nod = 0;
	if (g->Rocks.IsValidIndex(i) && Mode == EMode::Flying) { const FRotator r = GetActorTransform().InverseTransformVectorNoScale(g->SitePos(i) - Ear->GetComponentLocation()).Rotation(); yaw = FMath::Clamp(r.Yaw, -35., 35.); nod = FMath::Clamp(r.Pitch, -20., 25.); }
	auto slow = [&](double a, double b) { return a + FMath::Clamp((b - a) * 2, -10., 10.) * Dt; }; EarYaw = slow(EarYaw, yaw); EarNod = slow(EarNod, nod);
	Ear->SetRelativeRotation(FRotator(-EarNod, EarYaw, 0));  // the meshes look down -X in their own space
	if (EarRock >= 0 && EarAt > 0 && g->Clock - EarAt > 1.1 && g->S.sites.size() > size_t(EarRock)) { auto& t = g->S.sites[EarRock]; const int was = EarRock; EarRock = -1; auto c = Begin(g->S, t); ob::Sound(g->S, c, &t); t.saved = true; UE_LOG(LogTemp, Display, TEXT("OREPLAY far echo from rock %d at %.0f m, heard %d"), was, FVector::Dist(g->SitePos(was), GetActorLocation()) / 100, int(t.heard)); g->Sound(TEXT("Echo"), .9f, t.rock == Rock::Hollow ? .7f : 1.f); g->Say(Str(Called(t)) + TEXT(": ") + Str(Echo(g->S, t))); (void)was; }  // the slug has landed, and the rock has answered
}
