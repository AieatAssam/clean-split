#include "Early.h"
#include "Ore.h"
#include "Screen.h"
#include "Materials/MaterialInterface.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
void UEarlyShips::Tick(float Dt) {
	if (!Asked) {
		if (!GetWorld()->GetAuthGameMode<AOreGameMode>()) return; Asked = true;
		static const bool off = FParse::Param(FCommandLine::Get(), TEXT("OreNoEarly")); if (off) return;
		IAssetRegistry& reg = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get(); TArray<FSoftObjectPath> want;
		auto take = [&](const TCHAR* folder, std::initializer_list<const TCHAR*> starts) { TArray<FAssetData> all; reg.GetAssetsByPath(FName(folder), all); for (const auto& a : all) { const FString n = a.AssetName.ToString(); for (const TCHAR* s : starts) if (n.StartsWith(s)) { want.Add(a.GetSoftObjectPath()); break; } } };
		take(TEXT("/Game/Meshes"), {TEXT("SM_Wren_"), TEXT("SM_Heron_"), TEXT("SM_Auk_"), TEXT("SM_Tern_"), TEXT("SM_Pelican_")});
		take(TEXT("/Game/Yard/Keeps"), {TEXT("SM_KpFt")});
		take(TEXT("/Game/Yard"), {TEXT("SM_Goods")});
		take(TEXT("/Game/Play"), {TEXT("Y_lamp"), TEXT("SM_Ball")});
		UE_LOG(LogTemp, Display, TEXT("OREPLAY early: %d asked for"), want.Num()); Since = FPlatformTime::Seconds();
		if (want.Num()) Held = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(want));
		return;
	}
	/* while the workshop is open the ships' pictures are asked for in full, so that the one stepped to is not blurred at first */
	if ((Ask -= Dt) <= 0 && Held && Held->HasLoadCompleted() && SScreen::Open && SScreen::Tab == PShop) { Ask = 2;
		TArray<UObject*> in; Held->GetLoadedAssets(in); for (UObject* o : in) if (auto* m = Cast<UStaticMesh>(o)) if (m->GetName().StartsWith(TEXT("SM_")) && !m->GetName().StartsWith(TEXT("SM_Kp"))) for (const auto& q : m->GetStaticMaterials()) if (q.MaterialInterface) { TArray<UTexture*> used; q.MaterialInterface->GetUsedTextures(used); for (UTexture* t : used) if (auto* t2 = Cast<UTexture2D>(t)) t2->SetForceMipLevelsToBeResident(6); } }
	if (Since > 0 && Held && Held->HasLoadCompleted()) { UE_LOG(LogTemp, Display, TEXT("OREPLAY early: all in after %.1f s"), FPlatformTime::Seconds() - Since); Since = 0; }
}
void UEarlyShips::Deinitialize() { if (Held) Held->ReleaseHandle(); Held.Reset(); Super::Deinitialize(); }
