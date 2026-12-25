#include "Keeps.h"
#include "Ore.h"
#include "Film.h"
#include "Components/InstancedStaticMeshComponent.h"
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
static bool Has_(const ob::State& S, int row, int way) { const int a = Answer(S, row); return a && (!way || a == way); }
ISM* UKeeps::Many(AActor* Owner, USceneComponent* To, const TCHAR* Mesh, const TCHAR* Mat, const TArray<FTransform>& T, bool Shadow) {
	auto* m = LoadObject<UStaticMesh>(nullptr, Mesh); if (!m) { UE_LOG(LogTemp, Error, TEXT("KEEPS no mesh %s"), Mesh); return nullptr; }
	auto* c = NewObject<ISM>(Owner); c->SetStaticMesh(m); if (Mat) { auto* q = LoadObject<UMaterialInterface>(nullptr, Mat); if (q) for (int i = 0; i < c->GetNumMaterials(); i++) c->SetMaterial(i, q); else UE_LOG(LogTemp, Error, TEXT("KEEPS no material %s"), Mat); }
	c->SetMobility(EComponentMobility::Movable); c->SetCollisionEnabled(ECollisionEnabled::NoCollision); c->SetCastShadow(Shadow); c->SetupAttachment(To); c->RegisterComponent(); Owner->AddInstanceComponent(c); c->SetHasPerInstancePrevTransforms(true); c->AddInstances(T, false, false); return c;
}
static void Drop(TArray<TObjectPtr<ISM>>& a) { for (auto& c : a) if (IsValid(c)) c->DestroyComponent(); a.Reset(); }
void UKeeps::SetYard(AOreGameMode* G) {
	struct FLot { const TCHAR* Mat = nullptr; TArray<FTransform> T; bool Shadow = true; }; TMap<FString, FLot> lots; const auto& S = G->S; Drop(Yard); Flaps = nullptr; Clocks.Reset(); ClockRow.Reset(); Figures[0] = Figures[1] = -1; int n = 0, shown = 0;
	auto put = [&](const TCHAR* mesh, const TCHAR* mat, const FTransform& t, bool shadow) { auto& l = lots.FindOrAdd(FString(mesh) + TEXT("|") + (mat ? mat : TEXT(""))); l.Mat = mat; l.Shadow = shadow; l.T.Add(t); n++; };
	for (const auto& t : Things) {
		if (!Has_(S, t.Row, t.Way)) continue; const FVector at = FVector(t.X, t.Y, t.Z) * 100;
		if (!FCString::Strcmp(t.Mesh, TEXT("line"))) { const FVector to = FVector(t.Pitch, t.Yaw, t.Roll) * 100, d = to - at; put(TEXT("/Engine/BasicShapes/Cylinder"), t.Mat, FTransform(FRotationMatrix::MakeFromZ(d).ToQuat(), (at + to) / 2, FVector(t.SX * 2, t.SX * 2, d.Size() / 100)), false); continue; }
		FVector s(t.SX, t.SY, t.SZ); if (t.SX < 0 && t.SY < 0) { auto* m = LoadObject<UStaticMesh>(nullptr, t.Mesh); s = FVector(m ? -t.SX * 100 / m->GetBounds().SphereRadius : 1); }
		const FTransform x(FRotator(t.Pitch, t.Yaw, t.Roll), at, s); const bool rack = FCString::Strstr(t.Mesh, TEXT("SM_KpRack")) || FCString::Strstr(t.Mesh, TEXT("SM_KpSuitRail")); if (rack && lots.Contains(FString(t.Mesh) + TEXT("|"))) continue;  /* one rack for all the stones, one rail for both suits */ put(t.Mesh, t.Mat, x, FMath::Abs(t.X) < 125 && FMath::Abs(t.Y) < 100);
		if (t.Row == RClock || t.Row == RCount) { Clocks.Add(at); ClockRow.Add(t.Row); }
	}
	TSet<int> laid; for (const auto& c : Cells) if (Has_(S, c.Row, c.Way)) { const int k = c.X * 1000 + c.Y; if (!laid.Contains(k)) { laid.Add(k); put(TEXT("/Game/Yard/SM_Deck"), nullptr, FTransform(FVector(c.X, c.Y, 0) * 100), false); } }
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
void UKeeps::Tick(float Dt) {
	Super::Tick(Dt); auto* G = GetWorld()->GetAuthGameMode<AOreGameMode>(); if (!G || !G->Stage) return; if (!ob::LifeOn && !Forced()) return;
	uint32 key = GetTypeHash(G->Stage.Get()); for (int i = 0; i < ob::NLife; i++) key = HashCombineFast(key, Answer(G->S, i)); key |= 1; const bool bare = FParse::Param(FCommandLine::Get(), TEXT("OreBare"));
	if (!bare && key != YardKey) { YardKey = key; SetYard(G); }
	const bool see = !Film::On(); if (see != Seen) { Seen = see; for (auto& c : Yard) if (c) c->SetVisibility(see); } if (Nudge > 0) { Nudge--; for (auto& c : Yard) if (c) c->SetWorldLocation(FVector(0, 0, Nudge & 1 ? .01 : 0)); }  // new instances are only drawn right once their component has moved, as World.cpp's Place does
	if (Flaps && see) Turn(G);
	auto* P = Cast<AOrePawn>(GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr); if (!P || P->Worn < 0 || P->Worn >= NBoat) return; auto* body = P->Part.FindChecked(TEXT("body")).Get();
	const uint32 sk = HashCombineFast(HashCombineFast(key, P->Worn), HashCombineFast(GetTypeHash(P), GetTypeHash(body->GetStaticMesh()))) | 1; if (sk != ShipKey) { ShipKey = sk; SetShip(G, P); } const bool vis = body->GetVisibleFlag() && !body->bHiddenInGame; for (auto& c : Ship) if (c && c->GetVisibleFlag() != vis) c->SetVisibility(vis);
}
