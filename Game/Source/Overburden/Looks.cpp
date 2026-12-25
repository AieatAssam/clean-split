// ob.Looks SECOND...: stops the game at these seconds and photographs the same frame under each light setting, with the frame time beside it. For choosing, not for playing
#if !UE_BUILD_SHIPPING
#include "Components/DirectionalLightComponent.h"
#include "Containers/Ticker.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
struct FLook { const TCHAR* Name; float Near, Glare; int Soft; };
static const FLook LookList[] = {{TEXT("a_now"), 0, 0, 0}, {TEXT("b_contact"), 40, 0, 0}, {TEXT("c_soft"), 0, 0, 1}, {TEXT("d_glare"), 0, .35f, 0}, {TEXT("e_all"), 40, .35f, 1}};
static void Wear(UWorld* w, const FLook& k) {
	if (auto* v = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Shadow.FilterMethod"))) v->Set(k.Soft, ECVF_SetByConsole);
	for (TActorIterator<ADirectionalLight> it(w); it; ++it) if (auto* l = it->GetLightComponent(); l && l->Intensity >= 3) { l->ContactShadowLength = k.Near; l->ContactShadowLengthInWS = true; l->MarkRenderStateDirty(); }
	for (TActorIterator<APostProcessVolume> it(w); it; ++it) { auto& s = it->Settings; s.bOverride_BloomIntensity = s.bOverride_BloomThreshold = true; s.BloomIntensity = k.Glare; s.BloomThreshold = 2; }
}
static FAutoConsoleCommandWithWorldAndArgs LooksCmd(TEXT("ob.Looks"), TEXT("Photograph the same frame under each light setting at the given seconds"), FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& a, UWorld* world) {
	TArray<double> at; for (const FString& s : a) at.Add(FCString::Atod(*s)); if (!world || at.IsEmpty()) return; const TWeakObjectPtr<UWorld> weak = world;
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([at, weak, stop = 0, look = -1, frame = 0, spent = 0.](float dt) mutable {
		UWorld* w = weak.Get(); if (!w || stop >= at.Num()) return false;
		if (look < 0) { if (w->GetTimeSeconds() < at[stop]) return true; UGameplayStatics::SetGamePaused(w, true); look = 0; frame = 0; spent = 0; Wear(w, LookList[0]); return true; }
		frame++; if (frame > 20 && frame <= 60) spent += dt; if (frame == 60) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("OreShots") / FString::Printf(TEXT("look%d_%s.png"), stop, LookList[look].Name), false, false);
		if (frame < 66) return true; UE_LOG(LogTemp, Display, TEXT("LOOKS stop %d %s %.1f ms a frame"), stop, LookList[look].Name, spent / 40 * 1000); frame = 0; spent = 0; look++;
		if (look >= int(UE_ARRAY_COUNT(LookList))) { look = -1; stop++; Wear(w, LookList[0]); UGameplayStatics::SetGamePaused(w, false); if (stop >= at.Num()) { UE_LOG(LogTemp, Display, TEXT("LOOKS done")); return false; } } else Wear(w, LookList[look]);
		return true; }));
}));
#endif
