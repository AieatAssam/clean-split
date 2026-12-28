#include "Glass.h"
#include "Ore.h"
#include "Film.h"
#include "Screen.h"
#include "Story.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "TextureResource.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "DynamicRHI.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "UObject/UnrealType.h"
#include "Components/StaticMeshComponent.h"
#include "Misc/PackageName.h"
#include "UObject/UObjectIterator.h"
#include "Engine/StaticMesh.h"
#include "Engine/Engine.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "Misc/CoreDelegates.h"
#include "RenderTimer.h"
#if !UE_BUILD_SHIPPING
/* every frame over 50 ms, with what was going on; -OreTime also names every blocking load */
static void Pauses(const AOrePawn* p, int face) {
	static double was = 0; static int worn = -1; static FString loads; static bool on = false;
	if (!on) { on = true; FCoreDelegates::OnSyncLoadPackage.AddLambda([](const FString& n) { if (loads.Len() < 600) loads += TEXT(" ") + FPackageName::GetShortName(n); }); }
	const double now = FPlatformTime::Seconds(), ms = (now - was) * 1000;
	if (was > 0 && ms > 50) UE_LOG(LogTemp, Display, TEXT("OREPAUSE %.0f ms: frame %llu, game %.0f render %.0f gpu %.0f, worn %d->%d, face %d, mode %d tab %d try %d veil %.1f film %d, loaded%s"), ms, static_cast<unsigned long long>(GFrameCounter), FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), worn, p->Worn, face, int(p->Mode), SScreen::Tab, SScreen::Try, SScreen::Veil, int(Film::On()), *loads);
	if (worn != p->Worn) UE_LOG(LogTemp, Display, TEXT("OREPAUSE frame %llu: ship %d->%d, loaded%s"), static_cast<unsigned long long>(GFrameCounter), worn, p->Worn, *loads);
	/* -OreSwapShots: the twelve frames from each change of ship, to look for a black, blurred or wrong one */
	static const bool shots = FParse::Param(FCommandLine::Get(), TEXT("OreSwapShots")); static int left = 0, swap = 0, n = 0; if (shots && worn >= 0 && worn != p->Worn) { left = 12; n = 0; swap++; }
	if (shots && left > 0) { left--; FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("OreShots/swap/%02d_%d_%02d.png"), swap, p->Worn, n++), true, false); }
	was = now; worn = p->Worn; loads.Reset();
}
#endif
static AOrePawn* Boat(UWorld* w) { auto* pc = w->GetFirstPlayerController(); return pc ? Cast<AOrePawn>(pc->GetPawn()) : nullptr; }
// where the pilot's hips are in each cab, in the cab's own centimetres (nose to -X): as cabin() in art/blender puts them
static const TCHAR* Boats[] = {TEXT("Wren"), TEXT("Heron"), TEXT("Auk"), TEXT("Tern"), TEXT("Pelican")};
static const FVector Hips[] = {{-655, 0, -22}, {-1095, 85, 150}, {-1856, 100, 427}, {-1470, 62, -10}, {-1210, 62, 362}};
static const FVector Neck(.72, 0, 62.83);  // from the hips: where the head turns, and where its own mesh has its middle (the log of art/blender/gunnel.py)
void UGlassLook::Crew(AOrePawn* p, float Dt) {
	static UStaticMesh *body = nullptr, *head = nullptr; static int have = -1;
	if (have < 0) { have = 0; auto get = [](const TCHAR* n) { const FString at = FString(TEXT("/Game/Gunnel/")) + n; return FPackageName::DoesPackageExist(at) ? LoadObject<UStaticMesh>(nullptr, *at) : nullptr; }; if ((body = get(TEXT("SM_PilotSeated"))) != nullptr) { body->AddToRoot(); if ((head = get(TEXT("SM_PilotSeatedHead"))) != nullptr) head->AddToRoot(); have = 1; } }
	/* a slow breath, and the head goes a little the way the boat is turning, or to the rock being worked */ Breath += Dt; const float yaw = p->GetActorRotation().Yaw, rate = Dt > 0 ? FMath::FindDeltaAngleDegrees(Yaw, yaw) / Dt : 0; Yaw = yaw;
	float want = FMath::Clamp(rate * .7f, -28.f, 28.f); if (p->Work && p->bCrack && p->G()->Rocks.IsValidIndex(p->HotRock) && p->G()->Rocks[p->HotRock].Mesh) { const FVector to = p->GetActorTransform().InverseTransformPosition(p->G()->Rocks[p->HotRock].Mesh->GetComponentTransform().TransformPosition(p->HotLocal)); want = FMath::Clamp(float(FMath::RadiansToDegrees(FMath::Atan2(to.Y, FMath::Max(to.X, 100.)))), -28.f, 28.f); }
	Turned = FMath::FInterpTo(Turned, want, Dt, 2.2f);
	if (have == 1 && (Scan -= Dt) <= 0) {  /* every cab that stands anywhere has somebody in it: the player's, the film's, the one on the yard wall */
		Scan = .25; Crews.RemoveAll([](const FSeated& c) { return !c.Cab.IsValid(); });
		for (TObjectIterator<UStaticMeshComponent> it; it; ++it) { auto* c = *it; if (c->GetWorld() != GetWorld() || !c->IsRegistered() || !c->GetStaticMesh() || !c->GetStaticMesh()->GetName().EndsWith(TEXT("_cabin"))) continue; if (Crews.ContainsByPredicate([&](const FSeated& q) { return q.Cab == c; })) continue;
			FSeated s; s.Cab = c; s.Hull = -1; auto seat = [&](UStaticMesh* m) { auto* q = NewObject<UStaticMeshComponent>(c->GetOwner()); q->SetStaticMesh(m); q->SetMobility(EComponentMobility::Movable); q->SetCollisionEnabled(ECollisionEnabled::NoCollision); q->bCastInsetShadow = false; q->SetupAttachment(c); q->RegisterComponent(); return q; }; s.Body = seat(body); if (head) s.Head = seat(head); Crews.Add(s); } }
	const float breathe = FMath::Sin(Breath * 1.55);
	for (auto& c : Crews) { auto* cab = c.Cab.Get(); if (!cab) continue; int hull = -1; const FString name = cab->GetStaticMesh() ? cab->GetStaticMesh()->GetName() : FString(); for (int i = 0; i < 5; i++) if (name.Contains(Boats[i])) hull = i;
		for (auto* q : {c.Body.Get(), c.Head.Get()}) if (q) { q->SetVisibility(hull >= 0 && cab->IsVisible()); q->SetHiddenInGame(cab->bHiddenInGame); }
		if (hull < 0) continue; const FVector at = Hips[hull]; const FQuat lean(FVector::RightVector, FMath::DegreesToRadians(.22f * breathe));
		if (auto* q = c.Body.Get()) q->SetRelativeLocationAndRotation(at, lean);
		if (auto* q = c.Head.Get()) { const FQuat turn = lean * FQuat(FVector::UpVector, FMath::DegreesToRadians(cab->GetOwner() == p && cab == p->Part.FindRef(TEXT("cabin")) ? Turned : 0)); q->SetRelativeLocationAndRotation(at + lean.RotateVector(Neck), turn); } }
	/* the glow of the displays on the player's own pilot, seat and dash */
	auto* cab = p->Part.FindRef(TEXT("cabin")).Get(); if (!cab || p->Worn < 0 || p->Worn > 4) return;
	if (!Dash) { Dash = NewObject<UPointLightComponent>(p); Dash->SetupAttachment(cab); Dash->SetIntensityUnits(ELightUnits::Candelas); Dash->SetIntensity(4.5f); Dash->SetAttenuationRadius(170); Dash->SetAffectTranslucentLighting(false); Dash->SetLightColor(FLinearColor(.72f, .84f, 1)); Dash->SetCastShadows(false); Dash->SetSourceRadius(12); Dash->RegisterComponent(); }
	Dash->SetRelativeLocation(Hips[p->Worn] + FVector(-58, 0, 34)); Dash->SetVisibility(cab->IsVisible());
}
// the six ways the lens is turned, in the order PANE_HLSL (tools/build_play.py) reads them back
static const FRotator Faces[] = {{0, 0, 0}, {0, 180, 0}, {0, 90, 0}, {0, -90, 0}, {90, 0, 0}, {-90, 0, 0}};
void UGlassLook::Mirror(AOrePawn* p, float Dt) {
	auto* g = p->G(); UWorld* w = GetWorld();
	if (!Lens) {
		Atlas[0] = LoadObject<UTextureRenderTarget2D>(nullptr, TEXT("/Game/Play/RT_GlassA")); Atlas[1] = LoadObject<UTextureRenderTarget2D>(nullptr, TEXT("/Game/Play/RT_GlassB")); if (!Atlas[0] || !Atlas[1]) return;
#if PLATFORM_IOS
		Side = 128;
#endif
		for (auto& a : Atlas) a->ResizeTarget(3 * Side, 2 * Side);
		One = NewObject<UTextureRenderTarget2D>(this); One->ClearColor = FLinearColor(0, 0, 0, 1); One->InitCustomFormat(Side, Side, PF_FloatRGBA, true);
		Lens = NewObject<USceneCaptureComponent2D>(p); Lens->FOVAngle = 90; Lens->TextureTarget = One; Lens->CaptureSource = ESceneCaptureSource::SCS_SceneColorHDR; Lens->bCaptureEveryFrame = false; Lens->bCaptureOnMovement = false;
		auto& f = Lens->ShowFlags; f.SetMotionBlur(false); f.SetAntiAliasing(false); f.SetTemporalAA(false); f.SetAmbientOcclusion(false); f.SetScreenSpaceReflections(false); f.SetBloom(false); f.SetEyeAdaptation(false);
		Lens->RegisterComponent();
		for (USceneComponent* k : Lens->GetAttachChildren()) if (auto* m = Cast<UStaticMeshComponent>(k)) m->SetVisibility(false);  /* run from the editor's build, a capture brings a blue toy camera to mark where it stands */
		/* one throwaway picture now, behind the title or the load: what a first capture has to set up is not then set up on the pad */
		{ const double t0 = FPlatformTime::Seconds(); Lens->SetWorldLocation(p->GetActorLocation() + FVector(0, 0, 100)); Lens->HiddenActors.Add(p); for (int i = 0; i < 6; i++) { Lens->SetWorldRotation(Faces[i]); Lens->CaptureScene(); } UE_LOG(LogTemp, Display, TEXT("GLASS warm-up %.1f ms"), (FPlatformTime::Seconds() - t0) * 1000); }
		for (int i = 0; i < 6; i++) { const FRotationMatrix m(Faces[i]); UE_LOG(LogTemp, Display, TEXT("GLASS face %d F %s R %s U %s"), i, *m.GetUnitAxis(EAxis::X).ToCompactString(), *m.GetUnitAxis(EAxis::Y).ToCompactString(), *m.GetUnitAxis(EAxis::Z).ToCompactString()); }
	}
	/* which cab is looked at, and what its picture should be of: the pad, this rock, or this shot of the film */
	UStaticMeshComponent* cab = p->Part.FindRef(TEXT("cabin")).Get(); const bool film = Film::On(); FString want; int hull = p->Worn;
	if (film) {
		cab = nullptr; const auto* pc = w->GetFirstPlayerController(); const FVector eye = pc && pc->PlayerCameraManager ? pc->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector; double best = 1e4;
		for (auto& c : Crews) { auto* q = c.Cab.Get(); if (!q || q->GetOwner() == p || !q->IsVisible() || q->bHiddenInGame) continue; const double d = FVector::Dist(q->Bounds.Origin, eye); if (d < best) { best = d; cab = q; } }
		static UMaterialParameterCollection* env = nullptr; if (!env) { env = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Play/MPC_Env")); if (env) env->AddToRoot(); }
		if (cab && env) { const FLinearColor s = UKismetMaterialLibrary::GetVectorParameterValue(w, env, TEXT("EnvSun")); want = FString::Printf(TEXT("film|%d|%.2f,%.2f,%.2f"), hull, s.R, s.G, s.B); }
	} else if (p->Mode == EMode::Docked) want = FString::Printf(TEXT("pad|%d|%d|%d|%d"), hull, int(g->S.phase), int(g->S.yard.size()), int(g->S.sails));
	else if (p->Mode == EMode::Flying) {
		for (int i = 0; i < int(g->S.sites.size()) && i < g->Rocks.Num(); i++) { auto* m = g->Rocks[i].Mesh; if (m && m->IsVisible() && FVector::Dist(p->GetActorLocation(), m->Bounds.Origin) - g->S.sites[i].radius * 100 < 4000) want = FString::Printf(TEXT("rock|%d|%d"), hull, i); }
	}
	const bool busy = !film && (p->Cutting || p->Heating || p->Work);  /* never while she is cutting */
	if (Face < 0) {
		// After one mining stop the other atlas often still holds this berth.
		// Never swap into a partial capture (its key is cleared at face zero).
		if (want.StartsWith(TEXT("pad|")) && Have[1 - Front] == want && Have[Front] != want && cab &&
			FVector::DistSquared(cab->Bounds.Origin, FVector(Mid[1-Front])) < 100.) {
			Front = 1 - Front;
			Still = 0;
		}
		/* at a rock only once she has slowed, and again when she has come well on from where the last one was taken */
		const bool rock = want.StartsWith(TEXT("rock")); const bool stale = want != Have[Front] || (rock && cab && FVector::Dist(cab->Bounds.Origin, FVector(Mid[Front].X, Mid[Front].Y, Mid[Front].Z)) > 1200);
		if (!want.IsEmpty() && stale && !busy && cab && (!rock || p->Vel.Size() < 150) && FMath::Abs(Mix - Front) < .001f) {
			Still = want == Want ? Still + Dt : 0; Want = want;
			if (Still > (film ? .05f : want.StartsWith(TEXT("rock")) ? .6f : 1.2f)) {
				const int back = 1 - Front; Face = 0; Have[back].Reset(); const FVector at = cab->Bounds.Origin; Mid[back] = FVector4(at.X, at.Y, at.Z, 1); Box[back] = FVector4(0, 0, 0, 0);
				if (want.StartsWith(TEXT("pad"))) { FHitResult h; FCollisionQueryParams q; q.AddIgnoredActor(p); const double deck = w->LineTraceSingleByChannel(h, at, at - FVector(0, 0, 3000), ECC_Visibility, q) ? h.ImpactPoint.Z : at.Z - 450; Box[back] = FVector4(4500, 4500, 3500, deck); }
				Lens->SetWorldLocation(at); Lens->HiddenActors.Reset(); Lens->HiddenComponents.Reset(); Lens->HiddenActors.Add(p);
				// Match the main camera's room and film masks in the cabin glass.
				if (auto* viewer = w->GetFirstPlayerController())
					for (const auto& hidden : viewer->HiddenPrimitiveComponents)
						if (hidden.IsValid()) Lens->HiddenComponents.Add(hidden);
				/* the boat herself is not in her own picture, nor the sky's Sun, glare and stars: the panes lay those over it, sharp */
				for (const TCHAR* n : {TEXT("StarsC"), TEXT("SunC"), TEXT("GlareC")}) if (const auto* q = FindFProperty<FObjectProperty>(AOreGameMode::StaticClass(), n)) if (auto* c = Cast<UPrimitiveComponent>(q->GetObjectPropertyValue_InContainer(g))) Lens->HiddenComponents.Add(c);
				for (TObjectIterator<UStaticMeshComponent> it; it; ++it) { if (it->GetWorld() != w || !it->GetStaticMesh()) continue; const FString n = it->GetStaticMesh()->GetName(); if ((film && (n.Contains(TEXT("_Wren_")) || n.Contains(TEXT("Pilot")))) || n.Contains(TEXT("Star"))) Lens->HiddenComponents.Add(*it); }
				WorstWall = WorstGpu = 0; Watch = 10; Walls.Reset();
				static const bool name = FParse::Param(FCommandLine::Get(), TEXT("OreGlass"));
				if (name) for (TObjectIterator<UStaticMeshComponent> it; it; ++it) if (it->GetWorld() == w && it->IsVisible() && it->GetStaticMesh() && it->GetOwner() != p && !Lens->HiddenComponents.Contains(*it) && FVector::Dist(it->Bounds.Origin, at) < 900) UE_LOG(LogTemp, Display, TEXT("GLASS near %s %s %.0f"), *it->GetStaticMesh()->GetName(), it->GetOwner() ? *it->GetOwner()->GetName() : TEXT("-"), FVector::Dist(it->Bounds.Origin, at));
			}
		} else Still = 0;
	}
	if (Face >= 0) {
		if (want != Want || busy || !cab) Face = -1;  /* she has gone: this one is dropped */
		else {
			const int back = 1 - Front; Lens->SetWorldRotation(Faces[Face]); Lens->CaptureScene();
			FTextureRenderTargetResource *from = One->GameThread_GetRenderTargetResource(), *to = Atlas[back]->GameThread_GetRenderTargetResource(); const int n = Side, x = (Face % 3) * Side, y = (Face / 3) * Side;
			ENQUEUE_RENDER_COMMAND(GlassFace)([from, to, n, x, y](FRHICommandListImmediate& list) {
				FRHITexture *a = from->GetRenderTargetTexture(), *b = to->GetRenderTargetTexture(); if (!a || !b) return;
				list.Transition({FRHITransitionInfo(a, ERHIAccess::Unknown, ERHIAccess::CopySrc), FRHITransitionInfo(b, ERHIAccess::Unknown, ERHIAccess::CopyDest)});
				FRHICopyTextureInfo info; info.Size = FIntVector(n, n, 1); info.DestPosition = FIntVector(x, y, 0); list.CopyTexture(a, b, info);
				list.Transition({FRHITransitionInfo(a, ERHIAccess::CopySrc, ERHIAccess::SRVMask), FRHITransitionInfo(b, ERHIAccess::CopyDest, ERHIAccess::SRVMask)}); });
			if (++Face == 6) { Have[back] = Want; Front = back; Face = -1; }
		}
	}
	/* over to the new one without a jump; a picture of another boat, or of the film, is put away */
	Mix = FMath::FInterpConstantTo(Mix, float(Front), Dt, film ? 2.5f : 1.f);
	const FString padKey = FString::Printf(TEXT("pad|%d|"), hull);
	const FString rockKey = FString::Printf(TEXT("rock|%d|"), hull);
	for (int i = 0; i < 2; i++) {
		const bool good = film ? (!want.IsEmpty() && Have[i] == want)
			: Have[i].StartsWith(padKey) || Have[i].StartsWith(rockKey);
		Weight[i] = FMath::FInterpConstantTo(Weight[i], good ? 1.f : 0.f, Dt, film ? 4.f : 1.5f);
	}
	auto give = [&](UStaticMeshComponent* c) { auto four = [c](int at, const FVector4& v) { c->SetCustomPrimitiveDataVector4(at, v); }; four(4, FVector4(Mid[0].X, Mid[0].Y, Mid[0].Z, Weight[0])); four(8, Box[0]); four(12, FVector4(Mid[1].X, Mid[1].Y, Mid[1].Z, Weight[1])); four(16, Box[1]); four(20, FVector4(Mix, 0, 0, 0)); };
	for (auto& c : Crews) if (auto* q = c.Cab.Get()) give(q);
	/* what a capture costs, as the worst frame while it is being taken against the frames before it */
	const double now = FPlatformTime::Seconds(); const float wall = Last > 0 ? float((now - Last) * 1000) : 0, gpu = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); Last = now;
	if (Watch > 0) { /* the first is the frame before the first face was taken: it is listed, not counted */ if (!Walls.IsEmpty()) WorstWall = FMath::Max(WorstWall, wall); Walls += FString::Printf(TEXT(" %.1f"), wall); WorstGpu = FMath::Max(WorstGpu, gpu); if (Face < 0 && --Watch == 0) { auto mid = [](TArray<float> v) { v.Sort(); return v.Num() ? v[v.Num() / 2] : 0.f; }; UE_LOG(LogTemp, Display, TEXT("GLASS capture %s: worst frame %.1f ms wall, %.1f ms GPU; before it %.1f and %.1f; frames%s"), *Want, WorstWall, WorstGpu, mid(Wall), mid(Gpu), *Walls); } }
	else { Wall.Add(wall); Gpu.Add(gpu); if (Wall.Num() > 30) { Wall.RemoveAt(0); Gpu.RemoveAt(0); } }
}
void UGlassLook::Tick(float Dt) {
	auto* p = Boat(GetWorld()); if (!p || !GetWorld()->GetAuthGameMode<AOreGameMode>()) return; auto* g = p->G();
	static const bool test = FParse::Param(FCommandLine::Get(), TEXT("OreGlass")); if (test) Look(Dt);
#if !UE_BUILD_SHIPPING
	Pauses(p, Face);
#endif
	Crew(p, Dt); Mirror(p, Dt); auto* cab = p->Part.FindRef(TEXT("cabin")).Get(); if (!cab) return;
	/* the nearest rock stands in the canopy: its middle and its radius ride on the cabin itself */ FVector at = FVector::ZeroVector; double r = 0, best = 2.5e4;
	for (int i = 0; i < int(g->S.sites.size()) && i < g->Rocks.Num(); i++) { auto* m = g->Rocks[i].Mesh; if (!m || !m->IsVisible()) continue; const double size = g->S.sites[i].radius * 100, d = FVector::Dist(p->GetActorLocation(), m->Bounds.Origin) - size; if (d < best) { best = d; at = m->Bounds.Origin; r = size; } }
	cab->SetCustomPrimitiveDataVector4(0, FVector4(at.X, at.Y, at.Z, r * .92));
}
// -OreGlass[=hull]: every boat from the game's own cameras (her pad, the workshop page, flying by a rock) and one close look. -OreGlassTurn: the first of them turns for 60 frames, then her pilot is watched. Saved/OreShots/glass
void UGlassLook::Look(float Dt) {
	auto* p = Boat(GetWorld()); auto* g = p->G(); static FString dir, only, tag; Clock += Dt;
	if (Step < 0) { if (Clock < 3) return; Step = 0; Clock = 0; dir = FPaths::ProjectSavedDir() / TEXT("OreShots/glass"); IFileManager::Get().MakeDirectory(*dir, true); FParse::Value(FCommandLine::Get(), TEXT("OreGlassHull="), only); FParse::Value(FCommandLine::Get(), TEXT("OreGlassTag="), tag); }
	g->Intro = -1; g->Title = false; if (Film::On()) Film::Stop();
	static const bool turn = FParse::Param(FCommandLine::Get(), TEXT("OreGlassTurn"));
	const int hull = Step / 5, scene = Step % 5; if (hull > 4) { UE_LOG(LogTemp, Display, TEXT("GLASS done")); FPlatformMisc::RequestExit(false); return; }
	if (!only.IsEmpty() && !only.Contains(FString::FromInt(hull))) { Step++; return; }
	static const TCHAR* Name[] = {TEXT("wren"), TEXT("heron"), TEXT("auk"), TEXT("tern"), TEXT("pelican")}; static const TCHAR* Scene_[] = {TEXT("pad"), TEXT("fleet"), TEXT("fly"), TEXT("close"), TEXT("rock")}; const bool near_ = scene == 3 || scene == 4;
	if (Frame == 0) { p->Mode = EMode::Docked; p->Wear(hull); g->S.ship = hull; SScreen::Open = scene == 1; SScreen::Tab = scene == 1 ? PShop : PHome; SScreen::Try = -1;
		if (scene == 2 || scene == 4) { const int R = p->Target; const FVector h = g->SitePos(R), d = FVector(.42, .74, .52).GetSafeNormal(); p->Mode = EMode::Flying; const FRotator face = (-d).Rotation(); p->SetActorLocationAndRotation(h + d * (g->S.sites[R].radius * 100 + (scene == 2 ? 3200 : 1400) + (hull > 0 ? 900 : 0)), face); p->Look = face; p->CamPos = FVector(1e12); }
		else p->SetActorLocationAndRotation(p->Berth(hull), p->GetActorRotation()); }
	if (scene == 2 || scene == 4) p->Vel = FVector::ZeroVector;
	const int f = Frame++; auto* cab = p->Part.FindRef(TEXT("cabin")).Get(); p->FreeCam = near_;
	const FString base = dir / FString::Printf(TEXT("%s%s_%s"), *tag, Name[hull], Scene_[scene]);
	const FTransform T = p->GetActorTransform(); const FBoxSphereBounds b = cab->GetStaticMesh()->GetBounds(); const FVector c = cab->GetComponentTransform().TransformPosition(b.Origin);
	if (near_) { const FVector eye = c + T.GetRotation().RotateVector(FRotator(14, hull == 0 ? 6 : 30, 0).Vector()) * b.SphereRadius * 2.3; p->Cam->SetWorldLocationAndRotation(eye, (c - eye).Rotation()); p->Cam->SetFieldOfView(42); }
	if (f < 120 && f > 2 && (Clock < 4.5f || (scene != 1 && Weight[Front] < .99f && Clock < 9))) Frame = f < 104 ? Frame : 104;  /* held until the picture has been taken and faded in */
	if (f == 0) Clock = 0;
	if (f == 105) { FScreenshotRequest::RequestScreenshot(base + TEXT(".png"), false, false); UE_LOG(LogTemp, Display, TEXT("GLASS shot %s_%s weight %.2f %.2f mix %.2f have [%s][%s]"), Name[hull], Scene_[scene], Weight[0], Weight[1], Mix, *Have[0], *Have[1]); if (scene != 1 && Atlas[Front]) UKismetRenderingLibrary::ExportRenderTarget(GetWorld(), Atlas[Front], dir, FPaths::GetCleanFilename(base) + TEXT("_atlas.hdr")); }
	static const bool prof = FParse::Param(FCommandLine::Get(), TEXT("OreGlassProfile"));  /* what the panes cost, close to and after the fade */
	if (prof && scene == 3 && f == 106) GEngine->Exec(GetWorld(), TEXT("r.ShowMaterialDrawEvents 1"));
	if (prof && scene == 3 && f == 108) GEngine->Exec(GetWorld(), TEXT("ProfileGPU"));
	const bool more = turn && scene == 3 && hull == 0;
	if (more && f >= 120) {  /* sixty frames of her turning under a lens that stays, then her pilot held still long enough for two breaths, every eighth frame */
		static FVector held; static FRotator first; if (f == 120) { held = c + T.GetRotation().RotateVector(FRotator(12, 24, 0).Vector()) * b.SphereRadius * 2.0; first = p->GetActorRotation(); }
		p->Cam->SetWorldLocationAndRotation(held, (c - held).Rotation()); const FRotator now = first + FRotator(0, FMath::Min(f - 120, 60) * .5, 0); p->SetActorRotation(now); p->Look = now;
		if (f % 20 == 0 && f <= 200) UE_LOG(LogTemp, Display, TEXT("GLASS head at frame %d: %.1f deg"), f - 120, Turned);
		if (f < 180) FScreenshotRequest::RequestScreenshot(base + FString::Printf(TEXT("_t%02d.png"), f - 120), false, false); else if (f % 8 == 0 && f < 290) FScreenshotRequest::RequestScreenshot(base + FString::Printf(TEXT("_b%02d.png"), (f - 180) / 8), false, false); }
	if (f > (more ? 292 : 112)) { Step++; Frame = 0; }
}
