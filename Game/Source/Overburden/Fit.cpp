#include "Fit.h"
#include "Ore.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/PackageName.h"
#include "Rules/Data.h"
using namespace ob;
struct FFitted { short Boat, Row; const TCHAR* Host; const TCHAR* Mesh; float X, Y, Z, QX, QY, QZ, QW, S, WX, WY, WZ; };
#include "Fit.inl"
struct FOn { const FFitted* F; TWeakObjectPtr<UStaticMeshComponent> C, Host; };
static TArray<FOn> On; static TWeakObjectPtr<const AOrePawn> Whose; static uint32 Key = 0;
static FString Path(const FFitted& f) { return FString(TEXT("/Game/Yard/Keeps/SM_Kp")) + f.Mesh; }
static UStaticMeshComponent* HostOf(const AOrePawn* P, const FFitted& f) {
	if (!FCString::Strncmp(f.Host, TEXT("auk_"), 4)) { const int i = FCString::Atoi(f.Host + 4); return P->Claw.IsValidIndex(i) ? P->Claw[i].Get() : nullptr; }
	return P->Part.FindRef(FName(f.Host)).Get(); }
static bool Owned(const State& S, const FFitted& f) {  // the save, or what the command line asks for in pictures and timings
	static const FString want = [] { FString s; FParse::Value(FCommandLine::Get(), TEXT("OreFit="), s, false); return s; }(); if (want.IsEmpty()) return S.has[f.Row]; if (want == TEXT("all")) return true; if (want == TEXT("none")) return false;
	static const TArray<FString> names = [] { TArray<FString> a; want.ParseIntoArray(a, TEXT(",")); return a; }(); for (const auto& n : names) if (FString(f.Mesh).StartsWith(TEXT("Ft") + n)) return true; return false; }
static FTransform Seat(const FFitted& f) { return FTransform(FQuat(f.QX, f.QY, f.QZ, f.QW), FVector(f.X, f.Y, f.Z), FVector(f.S)); }
void Fit::Show(AOrePawn* P, const State& S, int hull) {
	if (!P) return; for (auto& o : On) if (auto *c = o.C.Get(), *h = o.Host.Get(); c && h && c->GetVisibleFlag() != h->GetVisibleFlag()) c->SetVisibility(h->GetVisibleFlag());
	uint32 k = HashCombineFast(GetTypeHash(P), hull + 1) | 1; for (int i = 0; i < int(U::Count); i++) if (Unlocks[i].branch == Branch::Ship) k = HashCombineFast(k, i * 2 + S.has[i]); if (k == Key && Whose == P) return; Key = k; Whose = P;
	TMap<const FFitted*, UStaticMeshComponent*> had; for (auto& o : On) if (o.C.IsValid()) { if (o.F->Boat == hull && o.C->GetOwner() == P && Owned(S, *o.F)) had.Add(o.F, o.C.Get()); else o.C->DestroyComponent(); } On.Reset();
	for (const auto& f : OnBoats) {
		if (f.Boat != hull || !Owned(S, f)) continue; auto* h = HostOf(P, f); if (!h) continue; if (auto* c = had.FindRef(&f)) { On.Add({&f, c, h}); continue; }
		const FString path = Path(f); if (!FPackageName::DoesPackageExist(path)) continue; auto* m = LoadObject<UStaticMesh>(nullptr, *path); if (!m) continue; const double r = m->GetBounds().SphereRadius * f.S;
		auto* c = NewObject<UStaticMeshComponent>(P); c->SetStaticMesh(m); c->SetMobility(EComponentMobility::Movable); c->SetCollisionEnabled(ECollisionEnabled::NoCollision); c->bCastInsetShadow = false; static const TCHAR* Big[] = {TEXT("FtTank"), TEXT("FtNet"), TEXT("FtRack"), TEXT("FtDeep"), TEXT("FtCellar"), TEXT("FtSaw"), TEXT("FtVanes")}; bool casts = false; for (auto* n : Big) casts |= !FCString::Strcmp(f.Mesh, n); c->SetCastShadow(casts);  /* each one is drawn again in every shadow cascade, so only those whose shadow shows: the big ones, and the fins on each other */ if (r < 220) c->SetCullDistance(r * 400);
		c->SetupAttachment(h); c->SetRelativeTransform(Seat(f)); c->SetVisibility(h->GetVisibleFlag()); c->RegisterComponent(); P->AddInstanceComponent(c); On.Add({&f, c, h}); }
}
bool Fit::Where(const AOrePawn* P, int u, FVector& at, FVector& way, float& size) {
	if (!P) return false; FBox b(ForceInit); way = FVector::ZeroVector;
	for (const auto& f : OnBoats) if (f.Boat == P->Worn && f.Row == u) { if (b.IsValid && U(u) == U::DiamondHead) break;  /* the Auk has one on each leg: look at the first, which the Sun reaches */ auto* h = HostOf(P, f); if (!h) continue; const FTransform t = Seat(f) * h->GetComponentTransform(); const FString path = Path(f); auto* m = FPackageName::DoesPackageExist(path) ? LoadObject<UStaticMesh>(nullptr, *path) : nullptr; if (!m) continue; b += m->GetBoundingBox().TransformBy(t); way += h->GetComponentTransform().TransformVectorNoScale(FVector(f.WX, f.WY, f.WZ)); }
	if (!b.IsValid) return false; at = b.GetCenter(); size = b.GetExtent().Size(); way = way.GetSafeNormal(UE_SMALL_NUMBER, P->GetActorRightVector()); return true;
}
void Fit::Away(AOrePawn* P, int u, float cm) { for (auto& o : On) if (o.F->Row == u && o.C.IsValid()) { o.C->SetVisibility(cm >= 0); const FFitted& f = *o.F; o.C->SetRelativeLocation(FVector(f.X, f.Y, f.Z) + FVector(f.WX, f.WY, f.WZ) * FMath::Max(0.f, cm)); } }
