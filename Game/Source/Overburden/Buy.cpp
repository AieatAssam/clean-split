// The moment something is bought. A ship comes in over the yard and sets down, whole length in the picture; a part is put on with the lens beside it. The rules are done before this begins, so it can be left at any time.
#include "Buy.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Film.h"
#include "Fit.h"
#include "Look.h"
#include "Ore.h"
#include "Screen.h"
#include "Story.h"
#include "World.h"
#include "Rules/Hulls.h"
using namespace ob;
static double T = -1; static int What = -1; static bool Part_ = false, Down = false, Held = false; static TWeakObjectPtr<UStaticMeshComponent> Case, Host; static FVector HostWas, Eye, See, Way, From; static float Fov = 42, Off = 0;  // Off: how far from its seat a part with a model of its own begins, 0 when it has none
static constexpr double ShipFor = 6.2, Touch = 4.5, PartFor = 3.6, Seat = 1.9;
bool Bought::On() { return T >= 0; } double Bought::At() { return T; }
static const TCHAR* HostOf(U u) {  // where on the boat a part sits. An arm's head comes off and goes back on; the rest goes in through the hull
	switch (u) { case U::TrimSaw: case U::ColdBeam: case U::LongLens: case U::PairedBeam: case U::ReliefCut: case U::DiamondHead: case U::HeatVanes: return TEXT("arm_cutter_head"); case U::CatchNet: case U::TagGun: return TEXT("arm_grip_head"); case U::HoldRacks: case U::DeepRacks: case U::DropTank: return TEXT("body"); default: return TEXT("cabin"); }
}
bool Bought::Shown(int u) { return Unlocks[u].branch == Branch::Ship; }
static FBox Hull_Box(const AOrePawn* P) { FBox b(ForceInit); const FTransform inv = P->GetActorTransform(); for (const auto& q : P->Part) if (q.Value && q.Value->GetStaticMesh()) b += q.Value->GetStaticMesh()->GetBoundingBox().TransformBy(q.Value->GetComponentTransform().GetRelativeTransform(inv)); return b; }
static void Frame(const AOrePawn* P, const FBox& b, const FTransform& at, FVector way, double fill, float fov) {  // stand back until the whole of her fits, on this screen's own shape
	int w = 16, h = 9; if (auto* pc = Cast<APlayerController>(P->GetController())) pc->GetViewportSize(w, h); const double tx = FMath::Tan(FMath::DegreesToRadians(fov * .5)), ty = tx * h / FMath::Max(1, w); const FVector c = at.TransformPosition(b.GetCenter()), f = -way, side = FVector::CrossProduct(FVector::UpVector, f).GetSafeNormal(), up = FVector::CrossProduct(f, side); double need = 500;
	for (int i = 0; i < 8; i++) { const FVector q = at.TransformPosition(FVector(i & 1 ? b.Max.X : b.Min.X, i & 2 ? b.Max.Y : b.Min.Y, i & 4 ? b.Max.Z : b.Min.Z)) - c; need = FMath::Max3(need, FMath::Abs(q | side) / (tx * fill) - (q | f), FMath::Abs(q | up) / (ty * fill) - (q | f)); }
	See = c; Eye = c + way * need; Fov = fov;
}
static FTransform Berthed(const AOrePawn* P) { return FTransform(FRotator(0, 125, 0), AOrePawn::Berth(FMath::Max(P->Worn, 0))); }
static FVector Best(const AOrePawn* P, const FVector& at, FVector way, double r, double far, int& clear_) {  // the side to look from: nothing of the boat in between, the sun on the part, and the lens above the pad
	TArray<UStaticMeshComponent*> hull; for (const auto& q : P->Part) if (q.Value && q.Value->GetStaticMesh() && q.Value->IsVisible()) hull.Add(q.Value); for (const auto& q : P->Claw) if (q && q->GetStaticMesh() && q->IsVisible()) hull.Add(q);
	for (auto* c : hull) c->SetCollisionEnabled(ECollisionEnabled::QueryOnly); FVector flat(way.X, way.Y, 0); flat = flat.GetSafeNormal(UE_SMALL_NUMBER, P->GetActorRightVector()); FVector best = way; if (at.Z + way.Z * far < AOreGameMode::Pad().Z + 30) best.Z = (AOreGameMode::Pad().Z + 60 - at.Z) / far; best.Normalize(); double top = -1e9; clear_ = 0; const double low = AOreGameMode::Pad().Z + 70; const FVector Sun = FVector(.52, .24, .82).GetSafeNormal();  /* where it stands over the yard, as in Ore.h */
	for (int k = 0; k < 47; k++) {
		const double turn = k > 32 ? (k - 39) * 24. : k < 3 ? 0 : ((k - 1) / 2 / 2 + 1) * 24. * (k & 1 ? 1 : -1), up = k > 32 ? -.3 : k < 3 ? .1 + .25 * k : (k - 3) / 2 % 2 ? .5 : .2; const FVector v = k == 0 ? way : (flat.RotateAngleAxis(turn, FVector::UpVector) + FVector(0, 0, up)).GetSafeNormal(), eye = at + v * far; const double face = v | way; if (eye.Z < low - (k ? 0 : 40) || face < .35) continue;  /* never from behind the plate it sits on */
		const FVector side = FVector::CrossProduct(FVector::UpVector, v).GetSafeNormal(), lift = FVector::CrossProduct(v, side); int seen = 0; const FVector in_ = at + (v * far * 1.12).RotateAngleAxis(6, FVector::UpVector), out_ = at + (v * far * .98).RotateAngleAxis(-6, FVector::UpVector);  /* the shot swings: it must be clear where it begins and where it ends */ for (int i = 0; i < 6; i++) { const FVector from = i & 1 ? out_ : in_; const FVector to = at + v * r * .7 + (i == 1 ? side : i == 2 ? -side : i == 3 ? lift : i == 5 ? -lift : FVector::ZeroVector) * r * .5; bool hit = false; for (auto* c : hull) { FHitResult h; if (c->LineTraceComponent(h, from, to, FCollisionQueryParams(NAME_None, true)) || c->LineTraceComponent(h, to, from, FCollisionQueryParams(NAME_None, true))) {  /* both ways: a plate stops a line only from its front, so a lens inside the hull saw through it */ hit = true; break; } } seen += !hit; }
		const double s = seen * .4 + .7 * (v | Sun) + face; if (s > top) { top = s; best = v; clear_ = seen; }
	}
	for (auto* c : hull) c->SetCollisionEnabled(ECollisionEnabled::NoCollision); return best;
}
static FString Holds;  // what she carries with all that is fitted, as the shop page says it
void Bought::Ship(AOreGameMode* G, AOrePawn* P, int ship) { if (Film::On() || !G || !P) return; { State t = G->S; t.ship = ship; Holds = FString::Printf(TEXT("%.0f t of cargo, %.0f t of propellant"), HoldCap(t), TankCap(t)); } Skip(); T = 0; What = ship; Part_ = false; Down = Held = false; G->Sound(TEXT("Good"), .7f); }
void Bought::Part(AOreGameMode* G, AOrePawn* P, int u) { if (Film::On() || !G || !P || P->Mode != EMode::Docked || !Shown(u)) return; Skip(); T = 0; What = u; Part_ = true; Down = Held = false; float r = 0; Off = 0; if (Fit::Where(P, u, See, Way, r)) { Off = FMath::Clamp(r * 2.4f, 90.f, 500.f); const double far = FMath::Clamp(r * 3.6f, 240.f, 1700.f); int clear_ = 0; Way = Best(P, See, Way, r, far, clear_); Eye = See + Way * far; if (clear_ < 3) { Way = FVector(.34, .94, .30).GetSafeNormal(); Frame(P, Hull_Box(P), P->GetActorTransform(), Way, .8, 44); UE_LOG(LogTemp, Display, TEXT("OREPLAY 0 s  %s has no clear side, so the whole boat is shown"), *Str(Unlocks[u].name)); }  /* a seat hidden from every side: better the whole boat in the light than the inside of her hull */ Fit::Away(P, u, Off); } }
void Bought::Skip() { if (T >= 0) T = 1e3; }  // the next tick puts everything where it belongs
FString Bought::Title(FString& under, float& a) {
	const double all = Part_ ? PartFor : ShipFor; a = T < 0 || What < 0 ? 0.f : float(FMath::Clamp(FMath::Min((T - (Part_ ? .3 : 1.)) * 2.5, (all - T) * 3), 0., 1.)); if (T < 0 || What < 0) return FString(); if (Part_) { under = Unlocks[What].credits > 0 ? Num(Unlocks[What].credits) + TEXT(" cr") : FString(); return Str(Unlocks[What].name); }
	under = Holds; return FString(TEXT("The ")) + Str(Ships[What].name);
}
// ---------------------------------------------------------------- a page that looks at something with a lens of its own: a ship nobody has paid for yet, holding off beyond the pad, and the site of what the charter is building
enum class ELook { None, Ship, Site }; static ELook Mine = ELook::None; static double Since = 0, Slow = 0; static int Shown_ = -1; static TWeakObjectPtr<USpotLightComponent> Beam[2]; static TWeakObjectPtr<UStaticMeshComponent> Bulb[2];
static FVector Lane() { return FVector(FMath::Cos(1.22), FMath::Sin(1.22), 0); }  // from the pad towards the lens, for the ship held off and for the landing
static void Lights(AOreGameMode* G, AOrePawn* P, bool on, double bright = 1) {  // her lamps are lit and turned on the pad she is waiting for. The pilot's own two are switched off while docked
	for (int i = 0; i < 2; i++) {
		if (on && !Beam[i].IsValid()) { auto* c = NewObject<USpotLightComponent>(P); c->SetupAttachment(P->GetRootComponent()); c->SetIntensityUnits(ELightUnits::Candelas); c->SetIntensity(42000); c->SetAttenuationRadius(14000); c->SetInnerConeAngle(6); c->SetOuterConeAngle(15); c->SetLightColor(FLinearColor(1, .96f, .9f)); c->SetCastShadows(i == 0); c->RegisterComponent(); Beam[i] = c; Bulb[i] = G->Put(G->Mesh(TEXT("/Game/Play/SM_Ball")), FTransform::Identity, false); Bulb[i]->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Play/Y_lamp"))); Bulb[i]->SetCastShadow(false); }
		if (Beam[i].IsValid()) { Beam[i]->SetVisibility(on); if (Bulb[i].IsValid()) Bulb[i]->SetVisibility(on); } if (!on || !Beam[i].IsValid()) continue;
		const FVector at = P->GetActorTransform().TransformPosition((i ? P->Lamp2 : P->Lamp)->GetRelativeLocation() + FVector(6, 0, 0)); const FVector to = (AOreGameMode::Pad() + FVector(i ? 260 : -260, 0, 0) - at).GetSafeNormal(); { const double m = FVector::Dist(at + to * 950, AOreGameMode::Pad()) / 100; Beam[i]->SetIntensity(float(FMath::Clamp(5.4 * m * m, 300., 42000.) * bright)); }  /* a pool of light of the same strength on the pad however far off she holds: at one strength for all, the pad went white under the near ones */ Beam[i]->SetWorldLocationAndRotation(at + to * 950, to.Rotation());  /* it begins ahead of her, or it would burn a white patch on her own nose */ if (Bulb[i].IsValid()) Bulb[i]->SetWorldTransform(FTransform(FQuat::Identity, at, FVector(17. / FMath::Max(1., double(Bulb[i]->GetStaticMesh()->GetBounds().BoxExtent.X)))));
	}
}
static bool Wide(const AOrePawn* P) { int w = 16, h = 9; if (auto* pc = Cast<APlayerController>(P->GetController())) pc->GetViewportSize(w, h); return w > h * 1.9; }  // a phone: the pages take more of it
static double Free_(const AOrePawn* P, double& room) {  // how far right of the lens the subject must be put to stand in the middle of what the pages leave free, in half pictures. room: how much wider the picture has to be for it to fit there, a 16:9 desk being 1
	int w = 16, h = 9; if (auto* pc = Cast<APlayerController>(P->GetController())) pc->GetViewportSize(w, h); const double a = double(w) / FMath::Max(1, h), off = a > 1.9 ? .30 : FMath::Min(.356, .356 * 1.778 / a) - (a < 1.5 ? .016 : 0); room = a > 1.9 ? 1.64 : (1 - .356) / (1 - off) * (a < 1.5 ? 1.72 : 1); return off;
}
static void Aim_(AOrePawn* P, const FVector& eye, const FVector& at, float fov, bool cut, float Dt) {  // the subject in the middle of what the pages leave free
	double room = 1; const double off = Free_(P, room); const FVector f = (at - eye).GetSafeNormal(), side = FVector::CrossProduct(FVector::UpVector, f).GetSafeNormal(); const FQuat q = (at + side * FVector::Dist(eye, at) * FMath::Tan(FMath::DegreesToRadians(fov * .5)) * off - eye).ToOrientationQuat(); Slow = cut ? 1 : FMath::Min(1., Slow + Dt * 1.1); const float a = cut ? 1.f : float(1 - FMath::Exp(-Dt * 5 * Slow));
	P->FreeCam = true; P->Cam->SetWorldLocationAndRotation(FMath::Lerp(P->Cam->GetComponentLocation(), eye, a), FQuat::Slerp(P->Cam->GetComponentQuat(), q, a)); P->Cam->SetFieldOfView(FMath::Lerp(P->Cam->FieldOfView, fov, a));
}
static void Look_(AOreGameMode* G, AOrePawn* P, float Dt) {
	const bool in = P->Mode == EMode::Docked && !Film::On() && !G->Title && SScreen::Open; FVector eye, see; float fov = 46; const bool site = in && SScreen::Tab == PCharter && World::Plot(eye, see, fov), ship = in && SScreen::Tab == PShop && SScreen::Try > 0 && !Owns(G->S, SScreen::Try) && P->Worn == SScreen::Try; const ELook want = site ? ELook::Site : ship ? ELook::Ship : ELook::None;
	if (want != Mine) {  /* give back what was borrowed: her place on the pad, and the lens */
		if (Mine == ELook::Ship) { Lights(G, P, false); if (P->Mode == EMode::Docked) P->SetActorTransform(Berthed(P)); } if (want == ELook::None) { P->FreeCam = false; P->CamPos = P->Cam->GetComponentLocation(); P->CamLook = P->CamPos + P->Cam->GetForwardVector() * 3000; if (Mine == ELook::Site) P->CamPos = FVector(1e12); } Mine = want; Slow = 0; Shown_ = -1; Since = 0; }
	if (site) { double room = 1; Free_(P, room); const double k = fov < 20 ? 0 : FMath::Sin(G->Clock * .05) * 3, back = fov < 20 ? 1 : 1.42 * room; if (fov < 20) fov *= float(1.25 * room); Aim_(P, see + (eye - see).RotateAngleAxis(k, FVector::UpVector) * back, see, fov, Since == 0, Dt); Since += Dt; }
	if (ship) {  /* nose to the pad, her feet above it, clear of its far rim whatever her length. The lens stands still, so a step in the list changes the ship and nothing else */
		if (Shown_ != P->Worn) { Shown_ = P->Worn; Since = 0; if (Story::Say().Text.StartsWith(TEXT("That is the "))) Story::Hurry(); }  /* what Rosa was saying about the last boat is not about this one */ const FVector pad = AOreGameMode::Pad(), w = Lane(); const FBox b = Hull_Box(P); const double half = .5 * FMath::Max(b.GetSize().X, b.GetSize().Y), s = G->Clock, come = FMath::Pow(1 - FMath::Clamp(Since / 1.3, 0., 1.), 3.); const FVector hold = pad - w * (1750 + half * .95 + FMath::Max(0., half - 1900) * 1.6) + FVector(0, 0, 600 - b.Min.Z);
		P->SetActorLocationAndRotation(hold + FVector(26 * FMath::PerlinNoise1D(s * .13), 26 * FMath::PerlinNoise1D(s * .11 + 40), 30 * FMath::PerlinNoise1D(s * .17 + 90)) + (FVector(0, 0, 380) - w * 1500) * come, FRotator(-1.5 - 2 * come + .7 * FMath::PerlinNoise1D(s * .15 + 7), 101 + FMath::PerlinNoise1D(s * .1 + 21), 1.2 * FMath::PerlinNoise1D(s * .12 + 63))); Lights(G, P, true); Since += Dt;
		double room = 1; Free_(P, room); const bool ph = Wide(P); Aim_(P, pad + w * (ph ? 5200 : 4700) + FVector(0, 0, 760), pad - w * 3400 + FVector(0, 0, 900), float(FMath::RadiansToDegrees(2 * FMath::Atan(FMath::Tan(FMath::DegreesToRadians(21.)) * room * (ph ? .92 : 1.)))), false, Dt);
	}
}
static void Clear(AOrePawn* P) { if (Part_ && Off > 0 && What >= 0) Fit::Away(P, What, 0); Off = 0; if (Case.IsValid()) Case->DestroyComponent(); Case.Reset(); if (Host.IsValid()) Host->SetRelativeLocation(HostWas); Host.Reset(); T = -1; What = -1; P->FreeCam = false; P->CamPos = P->Cam->GetComponentLocation(); P->CamLook = P->CamPos + P->Cam->GetForwardVector() * FVector::Dist(Eye, See); }
void Bought::Tick(AOreGameMode* G, AOrePawn* P, float Dt) {
	if (T < 0) { Look_(G, P, Dt); return; } static FVector eye0; static FQuat look0; static float fov0 = 42; if (Mine == ELook::Ship) { Held = !Part_; if (Part_) Lights(G, P, false); } Mine = ELook::None;  /* she was holding off beyond the pad: paying brings her down from there */
 const double all = Part_ ? PartFor : ShipFor; const FTransform home = Berthed(P); if (T >= all || Film::On() || P->Mode != EMode::Docked) { if (!Part_) { Lights(G, P, false); if (P->Mode == EMode::Docked) P->SetActorTransform(home); } Clear(P); return; }
	if (!Part_ && P->Worn != What) return;  // her meshes are put on by the ship itself, a frame later
	const bool first = T == 0; P->FreeCam = true;
	if (!Part_) {
		if (first) { const FVector was = P->GetActorLocation(); eye0 = P->Cam->GetComponentLocation(); look0 = P->Cam->GetComponentQuat(); fov0 = P->Cam->FieldOfView; P->SetActorTransform(home); const FBox b = Hull_Box(P); const double a = 1.22; Way = FVector(FMath::Cos(a), FMath::Sin(a), .30).GetSafeNormal(); Frame(P, b, home, Way, .80, 42); From = home.GetLocation() - FVector(Way.X, Way.Y, 0).GetSafeNormal() * 7200 + FVector(0, 0, 3400); if (Held) From = was; }
		T += FMath::Min(Dt, .05f); const double u = FMath::Clamp(T / Touch, 0., 1.), go = Held ? u * u * (2 - u) : u /* from standing still, she has to gather way first */, e = 1 - FMath::Pow(1 - go, 2.6), z = 1 - FMath::Pow(1 - go, 1.9); const FVector end = home.GetLocation(); FVector p = FMath::Lerp(From, end, e); p.Z = FMath::Lerp(From.Z, end.Z, z); const double tip = (1 - u) * FMath::Min(1., u * 4 + .3);
		if (T > Touch) p.Z -= 9 * FMath::Exp(-(T - Touch) * 3.2) * FMath::Sin((T - Touch) * 7);  // the legs take it up
		P->SetActorLocationAndRotation(p, FRotator(-5 * tip, 125 - 24 * (1 - e), 4 * tip * FMath::Sin(T * .9)));
		if (P->Thrust) P->Thrust->SetVolumeMultiplier(T < Touch ? float(.10 + .22 * u) : .0001f);
		if (u > .55 && u < 1) for (int i = 0; i < 2; i++) { const FVector r = FMath::VRand(); G->Dust(FVector(p.X + r.X * 700, p.Y + r.Y * 700, AOreGameMode::Pad().Z + 20), FVector(r.X * 420, r.Y * 420, Rnd(20, 90)), Rnd(60, 150), Rnd(1.2, 2.4), float(.10 * (u - .55) / .45), .8f); }
		if (!Down && T >= Touch) { Down = true; G->Sound(TEXT("Clank"), 1, .5f); G->Sound(TEXT("Place"), .8f, .6f); Input::Rumble(Cast<APlayerController>(P->GetController()), .7f, .3f); }
		const double k = FMath::SmoothStep(0., ShipFor, T), nod = (1 - e) * .62; const FVector eye = See + (Eye - See).RotateAngleAxis(-7 + 10 * k, FVector::UpVector) * (1.05 - .05 * k), look = FMath::Lerp(See, P->GetActorTransform().TransformPosition(home.InverseTransformPosition(See)), nod); FVector j(0); if (Down) { const double q = FMath::Exp(-(T - Touch) * 4); j = FVector(0, 0, 5 * q * FMath::Sin((T - Touch) * 40)); }
		const float into = Held ? float(FMath::SmoothStep(0., 1.6, T)) : 1.f; P->Cam->SetWorldLocationAndRotation(FMath::Lerp(eye0, eye + j, into), FQuat::Slerp(look0, (look - eye).ToOrientationQuat(), into)); P->Cam->SetFieldOfView(FMath::Lerp(fov0, Fov, into)); if (Held) Lights(G, P, T < Touch, 1 - FMath::SmoothStep(1.2, 2.4, T)); return;
	}
	if (first && Off <= 0) {
		const TCHAR* n = HostOf(U(What)); auto* c = P->Part.FindRef(FName(n)).Get(); const bool arm = c && c->GetStaticMesh() && !FCString::Strncmp(n, TEXT("arm"), 3); if (!arm) c = P->Part.FindRef(TEXT("body")).Get(); const FQuat q = P->GetActorQuat(); const FBox hb = Hull_Box(P); const FVector o = P->GetActorLocation();
		if (arm) { Host = c; HostWas = c->GetRelativeLocation(); See = c->GetComponentLocation() + q.RotateVector(FVector(40, 0, 0)); Way = q.RotateVector(FVector(.42, -.82, .30)).GetSafeNormal(); if (n[4] == 'g') Way = q.RotateVector(FVector(.42, .82, .30)).GetSafeNormal(); Eye = See + Way * 620; }
		else { const bool hold = !FCString::Strcmp(n, TEXT("body")); const FVector lo(hold ? hb.GetCenter().X + hb.GetExtent().X * (U(What) == U::DropTank ? -.45 : .1) : hb.Max.X * .62, 0, hold ? hb.Min.Z * .35 : hb.Max.Z * .30); const FVector out = q.RotateVector(FVector(0, -1, 0)); FVector at = o + q.RotateVector(lo); FHitResult h; const FVector a = at + out * 1800; if (P->Part.FindRef(TEXT("body"))->LineTraceComponent(h, a, at, FCollisionQueryParams(NAME_None, true))) at = h.ImpactPoint; else at += out * hb.GetExtent().Y * .5; See = at; Way = (out + q.RotateVector(FVector(.55, 0, 0)) + FVector(0, 0, .28)).GetSafeNormal(); Eye = See + Way * 900;
			auto* m = G->Mesh(hold && U(What) != U::DropTank ? TEXT("/Game/Yard/SM_GoodsRack") : hold ? TEXT("/Game/Yard/SM_GoodsDrum") : TEXT("/Game/Yard/SM_GoodsCase")); if (m) { Case = G->Put(m, FTransform(FRotator(0, q.Rotator().Yaw, 0), at + out * 420), false); } HostWas = at; From = out; }
	}
	T += FMath::Min(Dt, .05f); const double u = FMath::Clamp(T / Seat, 0., 1.), e = u * u * (3 - 2 * u);
	if (Off > 0) Fit::Away(P, What, float(Off * (1 - e))); if (Host.IsValid()) Host->SetRelativeLocation(HostWas + FVector(-150 * (1 - e), 0, -26 * (1 - e)));  // the meshes look down -X in their own space
	if (Case.IsValid()) { const double r = Case->GetStaticMesh()->GetBounds().SphereRadius; Case->SetWorldLocation(HostWas + From * FMath::Lerp(420., -r * 1.2, e)); if (u >= 1) Case->SetVisibility(false); }
	if (!Down && u >= 1) { Down = true; G->Sound(TEXT("Clank"), .9f, .8f); G->Sound(TEXT("Good"), .5f); Input::Rumble(Cast<APlayerController>(P->GetController()), .4f, .15f); }
	const double k = FMath::SmoothStep(0., PartFor, T); const FVector eye = See + (Eye - See).RotateAngleAxis(6 - 12 * k, FVector::UpVector) * (1.12 - .14 * k); P->Cam->SetWorldLocationAndRotation(eye, (See - eye).Rotation()); P->Cam->SetFieldOfView(44);
}
