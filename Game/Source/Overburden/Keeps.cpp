#include "Keeps.h"
#include "Ore.h"
#include "Film.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Crc.h"
#include "Misc/Paths.h"
struct FThing { short Row; char Way; const TCHAR* Mesh; const TCHAR* Mat; float X, Y, Z, Pitch, Yaw, Roll, SX, SY, SZ; };
struct FFit { char Boat; short Row; char Way; const TCHAR* Part; float X, Y, Z, QX, QY, QZ, QW, S; };
#include "Keeps.inl"
using ISM = UInstancedStaticMeshComponent;
constexpr int NBoat = 5; constexpr const TCHAR* BoatName[NBoat] = {TEXT("Wren"), TEXT("Heron"), TEXT("Auk"), TEXT("Tern"), TEXT("Pelican")};
constexpr int RBellMid = 102, RRibs = 120, RCanopy = 146, RShip = 156, RClock = 76, RCount = 144;
// -OreLife=1 or 2: show the first or the second answer of every row, for pictures. Nothing in the save is touched
static int Forced() { static const int n = [] { int v = 0; FParse::Value(FCommandLine::Get(), TEXT("OreLife="), v); return FMath::Clamp(v, 0, 2); }(); return n; }
static int Answer(const ob::State& S, int row) { if (row < 0 || row >= ob::NLife) return 0; if (Forced()) return Forced(); const int v = S.life[row]; return v == 4 || v == 5 ? v - 3 : 0; }  // 0: nothing to show
static int Cut() { static const int n = [] { int v = 0; FParse::Value(FCommandLine::Get(), TEXT("OreLifeCut="), v); return v; }(); return n; }  // for timing: 1 no shadows, 2 nothing in the yard, 4 nothing on the ship
static bool Has_(const ob::State& S, int row, int way) { const int a = Answer(S, row); return a && (!way || a == way); }
ISM* UKeeps::Many(AActor* Owner, USceneComponent* To, const TCHAR* Mesh, const TCHAR* Mat, const TArray<FTransform>& T, bool Shadow) {
	auto* m = LoadObject<UStaticMesh>(nullptr, Mesh); if (!m) { UE_LOG(LogTemp, Error, TEXT("KEEPS no mesh %s"), Mesh); return nullptr; }
	auto* c = NewObject<ISM>(Owner); c->SetStaticMesh(m); if (Mat) { auto* q = LoadObject<UMaterialInterface>(nullptr, Mat); if (q) for (int i = 0; i < c->GetNumMaterials(); i++) c->SetMaterial(i, q); else UE_LOG(LogTemp, Error, TEXT("KEEPS no material %s"), Mat); }
	double r = 0; for (const auto& t : T) r = FMath::Max(r, m->GetBounds().SphereRadius * t.GetScale3D().GetAbsMax()); if (r < 220) c->SetCullDistances(int(r * 380), int(r * 420)); if (r < 40) Shadow = false;  /* under four pixels it is not drawn, and the smallest things throw no shadow */ c->SetMobility(EComponentMobility::Movable); c->SetCollisionEnabled(ECollisionEnabled::NoCollision); c->SetCastShadow(Shadow && !(Cut() & 1)); if (Forced()) UE_LOG(LogTemp, Display, TEXT("KEEPS kind %s: %d of %d triangles, %d slots, %d levels"), *m->GetName(), T.Num(), m->GetNumTriangles(0), c->GetNumMaterials(), m->GetNumLODs()); c->SetupAttachment(To); c->RegisterComponent(); Owner->AddInstanceComponent(c); c->AddInstances(T, false, false); if (c->CastShadow) Lit.Add(c); return c;
}
static void Drop(TArray<TObjectPtr<ISM>>& a) { for (auto& c : a) if (IsValid(c)) c->DestroyComponent(); a.Reset(); }
void UKeeps::SetYard(AOreGameMode* G) {
	struct FLot { const TCHAR* Mat = nullptr; TArray<FTransform> T; bool Shadow = true; }; TMap<FString, FLot> lots; const auto& S = G->S; Drop(Yard); Flaps = nullptr; Clocks.Reset(); ClockRow.Reset(); Figures[0] = Figures[1] = -1; int n = 0, shown = 0;
	auto put = [&](const TCHAR* mesh, const TCHAR* mat, const FTransform& t, bool shadow) { auto& l = lots.FindOrAdd(FString(mesh) + (shadow ? TEXT("|S") : TEXT("|N")) + (mat ? mat : TEXT(""))); l.Mat = mat; l.Shadow = shadow; l.T.Add(t); n++; };
	for (const auto& t : Things) {
		if (!Has_(S, t.Row, t.Way)) continue; FVector at = FVector(t.X, t.Y, t.Z) * 100;
		if (!FCString::Strcmp(t.Mesh, TEXT("line"))) { const FVector to = FVector(t.Pitch, t.Yaw, t.Roll) * 100, d = to - at; put(TEXT("/Engine/BasicShapes/Cylinder"), t.Mat, FTransform(FRotationMatrix::MakeFromZ(d).ToQuat(), (at + to) / 2, FVector(t.SX * 2, t.SX * 2, d.Size() / 100)), false); continue; }
		FVector s(t.SX, t.SY, t.SZ); if (t.SX < 0 && t.SY < 0) { auto* m = LoadObject<UStaticMesh>(nullptr, t.Mesh); s = FVector(m ? -t.SX * 100 / m->GetBounds().SphereRadius : 1); }
		if (t.SX < 0 && t.SY < 0 && t.Z > 0 && t.Z < 2) if (auto* m = LoadObject<UStaticMesh>(nullptr, t.Mesh)) { const auto b = m->GetBounds(); at.Z = (b.BoxExtent.Z - b.Origin.Z) * s.Z - 12; }  /* a rock on the deck lies on it */ const FTransform x(FRotator(t.Pitch, t.Yaw, t.Roll), at, s); const bool rack = FCString::Strstr(t.Mesh, TEXT("SM_KpRack")) || FCString::Strstr(t.Mesh, TEXT("SM_KpSuitRail")); if (rack && lots.Contains(FString(t.Mesh) + TEXT("|S"))) continue;  /* one rack for all the stones, one rail for both suits */ put(t.Mesh, t.Mat, x, FMath::Abs(t.X) < 125 && t.Y > -60 && t.Y < 100)  /* what is moored out there throws none */;
		if (t.Row == RClock || t.Row == RCount) { Clocks.Add(at); ClockRow.Add(t.Row); }
	}
	TSet<int> laid; for (const auto& c : Cells) if (Has_(S, c.Row, c.Way)) { const int k = c.X * 1000 + c.Y; if (!laid.Contains(k)) { laid.Add(k); put(TEXT("/Game/Yard/SM_Deck"), nullptr, FTransform(FVector(c.X, c.Y, 0) * 100), false); } }
	{  // a cell with deck on three sides of it is filled in too, so that no pit is left between two neighbours
		TSet<int> there = laid; for (const auto& b : Base) there.Add(b.X * 1000 + b.Y); for (bool more = true; more;) { more = false; for (const auto& c : Cells) for (int k = 0; k < 4; k++) {
			const int x = c.X + (k == 0 ? 6 : k == 1 ? -6 : 0), y = c.Y + (k == 2 ? 6 : k == 3 ? -6 : 0), id = x * 1000 + y; if (there.Contains(id) || (FMath::Abs(x) < 72 && FMath::Abs(y) < 48)) continue; const double px = FMath::Clamp(-94., x - 3., x + 3.), py = FMath::Clamp(0., y - 3., y + 3.); if (FMath::Square(px + 94) + py * py < 222) continue;
			if (int(there.Contains(id + 6000)) + int(there.Contains(id - 6000)) + int(there.Contains(id + 6)) + int(there.Contains(id - 6)) >= 3) { there.Add(id); laid.Add(id); more = true; put(TEXT("/Game/Yard/SM_Deck"), nullptr, FTransform(FVector(x, y, 0) * 100), false); } } }
	}
	for (auto& l : lots) { FString mesh = l.Key.Left(l.Key.Find(TEXT("|"))); if (auto* c = Many(G->Stage, G->Stage->GetRootComponent(), *mesh, l.Value.Mat, l.Value.T, l.Value.Shadow)) Yard.Add(c); }
	if (Clocks.Num()) {
		TArray<FTransform> t; for (const FVector& at : Clocks) for (double x : {-.568, -.200, 0., .200, .568}) t.Add(FTransform(FQuat::Identity, at + FVector(x, x == 0 ? .100 : .060, 2.25) * 100, FVector(x == 0 ? .34 : 1, 1, 1)));  // the face looks along +Y, and the first figure is at -X
		Flaps = Many(G->Stage, G->Stage->GetRootComponent(), TEXT("/Game/Yard/Keeps/SM_KpFlap"), nullptr, t, false); if (Flaps) { Flaps->SetNumCustomDataFloats(1); Yard.Add(Flaps); }
	}
	for (int i = 0; i < ob::NLife; i++) { const int a = Answer(S, i); if (!a) continue; const auto& w = ob::Life[i].ways[a - 1]; if (w.where == ob::LifeSpot::Inside || w.where == ob::LifeSpot::None || !w.model || !*w.model) continue; shown++; if (w.where == ob::LifeSpot::Ship) continue; bool has = false; for (const auto& t : Things) has |= t.Row == i && (!t.Way || t.Way == a); if (!has) UE_LOG(LogTemp, Warning, TEXT("KEEPS nothing stands for row %d answer %d, %s"), i, a, UTF8_TO_TCHAR(ob::Life[i].name)); }
	Nudge = 3; Seen = true; UE_LOG(LogTemp, Display, TEXT("KEEPS yard: %d answers, %d things, %d kinds, %d new cells"), shown, n, lots.Num(), laid.Num());
}
void UKeeps::Turn(AOreGameMode* G) {  // the figures on the two clocks
	const auto& S = G->S; if (Bursts != S.bursts) {  // the rules count bursts and do not say when, so the hour is kept beside the save's name in the user's settings
		static const TCHAR* Sec = TEXT("Keeps"); const FString k = FPaths::GetBaseFilename(G->SavePath()); int was = -1; double at = 0; GConfig->GetInt(Sec, *(k + TEXT(".Bursts")), was, GGameUserSettingsIni); GConfig->GetDouble(Sec, *(k + TEXT(".At")), at, GGameUserSettingsIni);
		if (was != S.bursts || at > S.hours) { at = S.bursts ? S.hours : 0; if (!Forced()) { GConfig->SetInt(Sec, *(k + TEXT(".Bursts")), S.bursts, GGameUserSettingsIni); GConfig->SetDouble(Sec, *(k + TEXT(".At")), at, GGameUserSettingsIni); } } Bursts = S.bursts; BurstAt = at; }
	const int way[2] = {Answer(S, RClock), Answer(S, RCount)}; const double day = way[0] == 1 ? 9.074 : 24, h = FMath::Fmod(S.hours + (way[0] == 1 ? 3.2 : 7.6), day); const int now[2] = {int(h) * 100 + int(FMath::Frac(h) * 60), FMath::Clamp(int((way[1] == 1 ? S.hours - BurstAt : ob::BargeWait(S)) / 24), 0, 9999)};
	for (int k = 0; k < Clocks.Num(); k++) { const int j = ClockRow[k] == RCount; if (Figures[j] == now[j]) continue; int v = now[j]; const int d[5] = {v / 1000 % 10, v / 100 % 10, j ? 11 : 10, v / 10 % 10, v % 10}; for (int i = 0; i < 5; i++) Flaps->SetCustomDataValue(k * 5 + i, 0, d[i], true); }  // 10 is the colon, 11 is blank
	Figures[0] = now[0]; Figures[1] = now[1];
}
void UKeeps::SetShip(AOreGameMode* G, AOrePawn* P) {
	Drop(Ship); const auto& S = G->S; auto* body = P->Part.FindChecked(TEXT("body")).Get(); TMap<FString, TArray<FTransform>> lots;
	for (const auto& f : Fits) { if (f.Boat != P->Worn || !Has_(S, f.Row, f.Way)) continue; FVector at(f.X, f.Y, f.Z); double s = f.S; if (f.Row == 159 && f.Way == 1 && Has_(S, RBellMid, 1)) { at.X += .52 * s; s *= 1.127; }  /* the long skirt goes on to the end of the other one */ lots.FindOrAdd(f.Part).Add(FTransform(FQuat(f.QX, f.QY, f.QZ, f.QW), at * 100, FVector(s))); }
	for (auto& l : lots) if (auto* c = Many(P, body, *(TEXT("/Game/Yard/Keeps/SM_Kp") + l.Key), nullptr, l.Value, true)) { c->bCastInsetShadow = true; c->MarkRenderStateDirty(); Ship.Add(c); }
	for (auto& c : Coated) if (IsValid(c)) c->EmptyOverrideMaterials(); Coated.Reset(); Coats.Reset();  // the hull's own finish comes back
	const int ribs = Answer(S, RRibs), glass = Answer(S, RCanopy); const bool fresh = Has_(S, RShip, 2);
	for (const TCHAR* n : {TEXT("body"), TEXT("cabin")}) {
		auto* c = P->Part.FindChecked(n).Get(); UStaticMesh* mesh = c->GetStaticMesh(); if (!mesh) continue; const FString own = FString::Printf(TEXT("M_%s_%s"), *FString(BoatName[P->Worn]).ToLower(), n); bool did = false;
		for (int i = 0; i < mesh->GetStaticMaterials().Num(); i++) {
			const FString slot = mesh->GetStaticMaterials()[i].MaterialSlotName.ToString();
			if (slot.StartsWith(own) && (ribs || fresh)) { auto* m = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Yard/Keeps/M_KpHull_%s_%s"), BoatName[P->Worn], n)); if (!m) continue; auto* d = UMaterialInstanceDynamic::Create(m, this); d->SetScalarParameterValue(TEXT("Ribs"), ribs == 1); d->SetScalarParameterValue(TEXT("Legs"), ribs == 2); d->SetScalarParameterValue(TEXT("Fresh"), fresh); c->SetMaterial(i, d); Coats.Add(d); did = true; }
			if (glass && slot.Contains(TEXT("window"))) if (auto* m = LoadObject<UMaterialInterface>(nullptr, glass == 1 ? TEXT("/Game/Yard/Keeps/M_KpClear") : TEXT("/Game/Yard/Keeps/M_KpGold"))) { c->SetMaterial(i, m); did = true; }
		}
		if (did) Coated.Add(c);
	}
	int parts = 0; for (auto& l : lots) parts += l.Value.Num(); UE_LOG(LogTemp, Display, TEXT("KEEPS ship: %s, %d parts of %d kinds, %d painted meshes"), BoatName[P->Worn], parts, lots.Num(), Coated.Num());
}
// -OreLifeTime: what it all costs, on whatever else the Mac is doing. Everything shown and nothing shown take turns of 18 frames; with -OreLifeParts too, six more states: no shadows, then everything but one group: ship parts, decking, new models, things in the sky, meshes the yard had already. The middle frame time of each is written down when the camera moves on
void UKeeps::Meter(const FVector& Eye) {
	constexpr int NM = 8; static const int Turns = FParse::Param(FCommandLine::Get(), TEXT("OreLifeParts")) ? NM : 2; static const TCHAR* Name[NM] = {TEXT("all"), TEXT("none"), TEXT("shadows"), TEXT("ship"), TEXT("decking"), TEXT("new"), TEXT("sky"), TEXT("reused")}; static TArray<double> ms[NM]; static FVector was(1e9); static int fr = 0; static double last = 0; const double now = FPlatformTime::Seconds(), dt = (now - last) * 1000; last = now; const int m = fr / 18 % Turns;
	if (FVector::Dist(Eye, was) > 50) { bool full = true; for (int i = 0; i < Turns; i++) full &= ms[i].Num() > 8; if (full) { double q[NM]; FString o; for (int i = 0; i < Turns; i++) { ms[i].Sort(); q[i] = ms[i][ms[i].Num() / 2]; if (i) o += FString::Printf(TEXT("%s %.2f, "), Name[i], q[0] - q[i]); } UE_LOG(LogTemp, Display, TEXT("KEEPS time at %.0f %.0f %.0f: %.2f ms; costs of all, then of each part: %s%d frames"), was.X / 100, was.Y / 100, was.Z / 100, q[0], *o, ms[0].Num()); } for (auto& a : ms) a.Reset(); was = Eye; fr = 0; }
	else if (fr % 18 > 7) ms[m].Add(dt);
	fr++; const int n = fr / 18 % Turns; if (n == m && fr != 1) return;
	for (auto* a : {&Yard, &Ship}) for (auto& c : *a) if (c) { const FString k = c->GetStaticMesh()->GetName(); const bool lit = Lit.Contains(c); const int g = a == &Ship ? 3 : k == TEXT("SM_Deck") ? 4 : k.StartsWith(TEXT("SM_Kp")) ? 5 : lit ? 7 : 6; c->SetVisibility(n != 1 && n != g); if (lit) c->SetCastShadow(n != 2); }
}
void UKeeps::Tick(float Dt) {
	Super::Tick(Dt); auto* G = GetWorld()->GetAuthGameMode<AOreGameMode>(); if (!G || !G->Stage) return; if (!ob::LifeOn && !Forced()) return; if (Forced()) { static const int hull = [] { int v = -1; FParse::Value(FCommandLine::Get(), TEXT("OreLifeShip="), v); return v; }(); if (hull >= 0 && hull < NBoat && G->S.ship != hull) { G->S.hulls[hull] = true; G->S.ship = hull; } }  /* for pictures: that boat on the pad */
	uint32 key = GetTypeHash(G->Stage.Get()); for (int i = 0; i < ob::NLife; i++) key = HashCombineFast(key, Answer(G->S, i)); key |= 1; const bool bare = FParse::Param(FCommandLine::Get(), TEXT("OreBare"));
	if (!bare && !(Cut() & 2) && key != YardKey) { YardKey = key; SetYard(G); }
	const bool see = !Film::On(); if (see != Seen) { Seen = see; for (auto& c : Yard) if (c) c->SetVisibility(see); } if (Nudge > 0) { Nudge--; for (auto& c : Yard) if (c) c->SetWorldLocation(FVector(0, 0, Nudge & 1 ? .01 : 0)); }  // new instances are only drawn right once their component has moved, as World.cpp's Place does
	if (Flaps && see) Turn(G);
	auto* P = Cast<AOrePawn>(GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr); if (!P || P->Worn < 0 || P->Worn >= NBoat) return; auto* body = P->Part.FindChecked(TEXT("body")).Get();
	const uint32 sk = HashCombineFast(HashCombineFast(key, P->Worn), HashCombineFast(GetTypeHash(P), GetTypeHash(body->GetStaticMesh()))) | 1; if (sk != ShipKey && !(Cut() & 4)) { ShipKey = sk; SetShip(G, P); } const bool vis = body->GetVisibleFlag() && !body->bHiddenInGame; static const bool timing = FParse::Param(FCommandLine::Get(), TEXT("OreLifeTime")); if (timing) Meter(P->Cam->GetComponentLocation()); else for (auto& c : Ship) if (c && c->GetVisibleFlag() != vis) c->SetVisibility(vis);
}
