#include "Early.h"
#include "Ore.h"
#include "Screen.h"
#include "Materials/MaterialInterface.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Story.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "DynamicRHI.h"
#if !UE_BUILD_SHIPPING || defined(ORE_TIMING)  /* a test harness: it is not in the app that is played */
/* -OreSwapTest: after a minute, every ship brought out twice with the Workshop open, and what each frame cost written where pk.sh reads it. With -OreSwapShots the twelve frames from each change are saved as well (timings from such a run are no good) */
static void SwapTest(UWorld* World, float Dt) {
	static const bool on = FParse::Param(FCommandLine::Get(), TEXT("OreSwapTest")); if (!on) return;
	auto* g = World->GetAuthGameMode<AOreGameMode>(); auto* pc = World->GetFirstPlayerController(); auto* p = pc ? Cast<AOrePawn>(pc->GetPawn()) : nullptr; if (!g || !p || !g->Stage) return;
	static const bool shots = FParse::Param(FCommandLine::Get(), TEXT("OreSwapShots")); static double born = 0, last = 0; static int step = -1, frame = 0, left = 0; static TArray<FString> out; static FString dir; static float worst = 0; static int slow = 0, bare = 0;
	const double now = FPlatformTime::Seconds(); if (born == 0) { born = last = now; FString tag; FParse::Value(FCommandLine::Get(), TEXT("OreTag="), tag); dir = FPaths::ProjectSavedDir() / TEXT("OreShots") / (TEXT("swap_") + tag); if (g->Fresh) { g->Intro = -1; Story::Start(g, p, false); Story::Skip(); Story::Set(99); } return; }
	const double ms = (now - last) * 1000; last = now; if (now - born < 60 || step == -2) return;
	static const int Order[] = {1, 2, 3, 4, 0, 1, 2, 3, 4, 0}; static double at = 0;
	if (step >= 0) { int parts = 0, gone = 0, warm = 0, held = 0; TArray<UStaticMeshComponent*> all; p->GetComponents(all); for (auto* c : all) if (c->GetStaticMesh() && c->IsRegistered() && c->IsVisible()) { parts++; if (!c->SceneProxy) gone++; if (c->IsPSOPrecaching()) warm++; if (!c->SceneProxy && !c->IsRenderStateDirty()) held++; } bare += held > 0; worst = FMath::Max(worst, float(ms)); slow += ms > 50;
		if (frame < 40 || ms > 25 || held) out.Add(FString::Printf(TEXT("SWAP %d ship %d frame %d: %.1f ms game %.1f render %.1f gpu %.1f, parts %d, not drawn %d, compiling %d, left out %d"), step, p->Worn, frame, ms, FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), parts, gone, warm, held));
		frame++; if (shots && left > 0) { left--; FScreenshotRequest::RequestScreenshot(dir / FString::Printf(TEXT("%02d_%d_%02d.png"), step, Order[step], 13 - left), true, false); } }
	SScreen::Open = true; SScreen::Tab = PShop;
	if ((step < 0 && now - born >= 60) || (step >= 0 && now - at > 5)) {
		if (step >= 0) out.Add(FString::Printf(TEXT("swaptest %d->ship %d: worst %.0f ms, frames over 50 ms %d, frames with a part left out %d, frames %d"), step, Order[step], worst, slow, bare, frame));
		if (++step >= int(UE_ARRAY_COUNT(Order))) { out.Add(TEXT("swaptest done, 0 failed")); FFileHelper::SaveStringToFile(FString::Join(out, TEXT("\n")) + TEXT("\n"), *(dir / TEXT("play.txt"))); FPlatformMisc::RequestExit(false); step = -2; return; }
		g->S.ship = Order[step]; at = now; frame = 0; left = 12; worst = 0; slow = bare = 0; }
}
#endif
/* one stand-in per mesh, never registered and never drawn, set up as the pawn's own parts are: asking for its pipelines is all it is for */
void UEarlyShips::Warm() {
	auto* pc = GetWorld()->GetFirstPlayerController(); auto* p = pc ? Cast<AOrePawn>(pc->GetPawn()) : nullptr; if (!p || !Held || !Held->HasLoadCompleted()) return;
	static const TCHAR* Hulls_[] = {TEXT("SM_Wren_"), TEXT("SM_Heron_"), TEXT("SM_Auk_"), TEXT("SM_Tern_"), TEXT("SM_Pelican_")};
	if (ToDo.IsEmpty() && Next == 0) { TArray<UObject*> in; Held->GetLoadedAssets(in); for (UObject* o : in) if (auto* m = Cast<UStaticMesh>(o)) ToDo.Add(m); }
	// Warm the film set in the same small batches. Its pipelines must
 // never delay a ship preview, even while the city is compiling.
 if (!FilmQueued && Voyage && Voyage->HasLoadCompleted()) {
  FilmQueued = true;
  FilmStart = ToDo.Num();
  TArray<UObject*> assets;
  Voyage->GetLoadedAssets(assets);
  for (UObject* asset : assets)
   if (auto* mesh = Cast<UStaticMesh>(asset)) ToDo.Add(mesh);
 }
 for (int n = 0; n < 6 && Next < ToDo.Num(); n++, Next++) { UStaticMesh* m = ToDo[Next]; int hull = -1; const FString name = m->GetName(); for (int i = 0; i < 5; i++) if (name.StartsWith(Hulls_[i])) hull = i;
		auto* c = NewObject<UStaticMeshComponent>(p); c->SetMobility(EComponentMobility::Movable); c->SetCollisionEnabled(ECollisionEnabled::NoCollision); c->bCastInsetShadow = false; c->SetStaticMesh(m); c->PrecachePSOs(); Stands.Add(c); Of.Add(hull); }
}
bool UEarlyShips::Ready(int Hull) {
	static const bool off = FParse::Param(FCommandLine::Get(), TEXT("OreNoEarly")); if (off) return true;
	const double now = FPlatformTime::Seconds(); if (Waiting != Hull) { Waiting = Hull; Waited = now; }
	bool ready = Held && Held->HasLoadCompleted() && Next > 0 && Next >= (FilmQueued ? FilmStart : ToDo.Num()); for (int i = 0; ready && i < Stands.Num() && (!FilmQueued || i < FilmStart); i++) if ((Of[i] == Hull || Of[i] < 0) && Stands[i]->IsPSOPrecaching()) ready = false;
	if (!ready && now - Waited < 2) return false; Waiting = -1; return true;
}
void UEarlyShips::Tick(float Dt) {
#if !UE_BUILD_SHIPPING || defined(ORE_TIMING)
	SwapTest(GetWorld(), Dt);
#endif
	if (!Asked) {
		if (!GetWorld()->GetAuthGameMode<AOreGameMode>()) return; Asked = true;
		static const bool off = FParse::Param(FCommandLine::Get(), TEXT("OreNoEarly")); if (off) return;
		IAssetRegistry& reg = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get(); TArray<FSoftObjectPath> want;
		auto take = [&](const TCHAR* folder, std::initializer_list<const TCHAR*> starts) { TArray<FAssetData> all; reg.GetAssetsByPath(FName(folder), all); for (const auto& a : all) { const FString n = a.AssetName.ToString(); for (const TCHAR* s : starts) if (n.StartsWith(s)) { want.Add(a.GetSoftObjectPath()); break; } } };
		take(TEXT("/Game/Meshes"), {TEXT("SM_Wren_"), TEXT("SM_Heron_"), TEXT("SM_Auk_"), TEXT("SM_Tern_"), TEXT("SM_Pelican_")});
		// The first beacon order unveils these together. Load the rocks, their
  // cut materials and cap before the player can commission the line.
  take(TEXT("/Game/Meshes"), {TEXT("rock_hollow"), TEXT("rock_spinner")});
  take(TEXT("/Game/Play"), {TEXT("MI_skin_"), TEXT("MI_fresh_"), TEXT("MI_loose_")});
  take(TEXT("/Game/Sound"), {TEXT("S_Place")});
  take(TEXT("/Game/Yard"), {TEXT("SM_Seal"), TEXT("SM_Rig")});
  take(TEXT("/Game/Yard/Keeps"), {TEXT("SM_KpFt")});
		take(TEXT("/Game/Yard"), {TEXT("SM_Wreck"), TEXT("SM_Goods"), TEXT("SM_Smelter"), TEXT("SM_Conveyor"), TEXT("SM_Silo"),
   TEXT("SM_GlassFurnace"), TEXT("SM_PolymerReactor"), TEXT("SM_Separator"), TEXT("SM_Fabricator"),
   TEXT("SM_Assembly"), TEXT("SM_SinterPress"), TEXT("SM_Watch"), TEXT("SM_Electrolyser")});
		take(TEXT("/Game/Play"), {TEXT("Y_lamp"), TEXT("SM_Ball")});
		UE_LOG(LogTemp, Display, TEXT("OREPLAY early: %d asked for"), want.Num()); Since = FPlatformTime::Seconds();
		if (want.Num()) Held = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(want));
		return;
	}
 // The trip to Ceres used to pull the film set off disk between two frames.
 // Keep this separate from Held: film meshes must never become workshop stands.
 // A resumed save can go straight from the last delivery to sunrise.
 const int job = Story::At();
 const bool approachingFilm = Story::On() || (job >= 8 && job <= 12) ||
  job >= 18 || (SScreen::Open && SScreen::Tab == PAwning);
 if (!Voyage && approachingFilm && Held && Held->HasLoadCompleted()) {
  IAssetRegistry& registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
  TArray<FSoftObjectPath> paths;
  for (const TCHAR* folder : {TEXT("/Game/Film"), TEXT("/Game/Play")}) {
   TArray<FAssetData> files;
   registry.GetAssetsByPath(FName(folder), files);
   for (const auto& file : files) {
    const auto name = file.AssetName.ToString();
    // The historical sets are only used by opening shots 0–2.
    if (name == TEXT("SM_Dunes") || name == TEXT("SM_Prints") || name == TEXT("SM_Moon") ||
        name == TEXT("SM_Flyer") || name == TEXT("SM_Lander") || name == TEXT("SM_Sputnik") ||
        name == TEXT("SM_Rail") || name == TEXT("SM_Prop")) continue;
    if ((name.StartsWith(TEXT("SM_")) && file.PackagePath == FName(TEXT("/Game/Film"))) ||
        name == TEXT("Y_moon") || name == TEXT("Y_bell") || name == TEXT("Y_plume") ||
        name == TEXT("Y_sundisc") || name == TEXT("M_flame") || name == TEXT("M_glow") ||
        name == TEXT("M_air") || name == TEXT("M_planet"))
     paths.Add(file.GetSoftObjectPath());
   }
  }
  if (paths.Num()) Voyage = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(paths));
 }
 // Keep the handle through the campaign. Releasing it after the prologue
 // makes the next trip reload the set on the fourth sounding of six.
 Warm();
	/* while the workshop is open the ships' pictures are asked for in full, so that the one stepped to is not blurred at first */
	if ((Ask -= Dt) <= 0 && Held && Held->HasLoadCompleted() && SScreen::Open && SScreen::Tab == PShop) { Ask = 2;
		TArray<UObject*> in; Held->GetLoadedAssets(in); for (UObject* o : in) if (auto* m = Cast<UStaticMesh>(o)) if (m->GetName().StartsWith(TEXT("SM_")) && !m->GetName().StartsWith(TEXT("SM_Kp"))) for (const auto& q : m->GetStaticMaterials()) if (q.MaterialInterface) { TArray<UTexture*> used; q.MaterialInterface->GetUsedTextures(used); for (UTexture* t : used) if (auto* t2 = Cast<UTexture2D>(t)) t2->SetForceMipLevelsToBeResident(6); } }
	if (Since > 0 && Held && Held->HasLoadCompleted()) { UE_LOG(LogTemp, Display, TEXT("OREPLAY early: all in after %.1f s"), FPlatformTime::Seconds() - Since); Since = 0; }
}
void UEarlyShips::Deinitialize() { Voyage.Reset(); if (Held) Held->ReleaseHandle(); Held.Reset(); Super::Deinitialize(); }
