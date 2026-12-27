#include "Claim.h"
#include "Ore.h"
#include "Film.h"
#include "Screen.h"
#include "Story.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "UObject/UObjectGlobals.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Misc/Paths.h"
#include "UObject/UObjectIterator.h"
#include "UnrealClient.h"
using namespace ob;
// ---------------------------------------------------------------- Rosa's bench by the rail, with Ceres behind it, and the piece from fourteen on it
/* Everything on the bench was path traced once (art/blender/claim.py), under the same Sun, with this place in the yard photographed all round it, from where the lens stands. So the bench may not turn and the lens may not walk: it drifts along one short rail, 4 cm to each side, and looks where it likes */
static const FVector ClaimAt(-6250, -3700, 0), ClaimEye(-195, 0, 46); static constexpr double ClaimYaw = 290, ClaimHigh = 89, ClaimRail = 4;
static double ClaimFloor(UWorld* w) { FHitResult h; return w->LineTraceSingleByChannel(h, ClaimAt + FVector(0, 0, 250), ClaimAt - FVector(0, 0, 900), ECC_Visibility) ? h.ImpactPoint.Z : 0; }
void Film::Table(bool on, float Laid, float Wide, bool phone) {
	static TArray<TWeakObjectPtr<USceneComponent>> Set_; static TWeakObjectPtr<AOreGameMode> g; static TWeakObjectPtr<AOrePawn> p; static FTransform T;
	if (!on) { if (Set_.Num()) { for (auto& c : Set_) if (c.IsValid()) c->DestroyComponent(); Set_.Reset(); if (p.IsValid()) { p->FreeCam = false; p->CamPos = FVector(1e12); } } return; }
	if (!g.IsValid()) { for (TActorIterator<AOreGameMode> it(GWorld); it; ++it) g = *it; } if (!g.IsValid()) return; if (!p.IsValid()) if (auto* pc = g->GetWorld()->GetFirstPlayerController()) p = Cast<AOrePawn>(pc->GetPawn()); if (!p.IsValid()) return;
	const bool fresh = Set_.IsEmpty(); if (fresh) { T = FTransform(FRotator(0, ClaimYaw, 0), FVector(ClaimAt.X, ClaimAt.Y, ClaimFloor(g->GetWorld()) + ClaimHigh)); for (const TCHAR* n : {TEXT("/Game/Claim/SM_Bench"), TEXT("/Game/Claim/SM_Ice")}) if (auto* m = LoadObject<UStaticMesh>(nullptr, n)) { auto* c = g->Put(m, T, false); c->SetCastShadow(Set_.IsEmpty()); Set_.Add(c); } if (Set_.IsEmpty()) return; }
	FVector2D view(1920, 1080); if (GEngine && GEngine->GameViewport) GEngine->GameViewport->GetViewportSize(view); const double shape = view.Y > 0 ? view.X / view.Y : 16. / 9, t = g->Clock;
	/* what it is made of can be a few frames late, and the ice stood there black: so the glass stays black until it is in, two and a half seconds at most, then lifts as after any other jump */
	static double since = 0, lit = 0; static int seen = 0; static bool open = false; const double now = FPlatformTime::Seconds(); if (fresh) { since = lit = now; seen = 0; open = false; }
	if (!open) { bool ready = ++seen > 12 && now - since > .2; for (auto& c : Set_) if (auto* m = Cast<UStaticMeshComponent>(c.Get())) if (auto* k = m->GetMaterial(0)) ready &= k->IsComplete() && !k->IsCompiling(); if (!ready && now - since < 2.5) lit = now; const double v = 1 - (now - lit) / .25; SScreen::Veil = float(FMath::Clamp(v, 0., 1.)); open = v <= 0; }
	/* while Rosa speaks her words lie along the foot of a wide screen, so the piece stands a little higher then, and the lens is wider, or whoever walks by behind it would lose his head */
	static double Lift = 1; if (fresh) Lift = 1; else Lift = FMath::FInterpTo(Lift, Story::Talking() ? 1. : 0., g->GetWorld()->GetDeltaSeconds(), 3.);
	/* where the ice stands in the picture, from -1 to 1. The paper comes in from the right and takes a little over two fifths of a wide screen, more than half of a 4:3 one. On a phone it lies on the left half, and once a name is on it over the left two thirds: the ice stays whole and level to the right of it */
	const double in = Laid, wide = phone ? Wide * Laid : 0, fov = phone ? 44. : FMath::Lerp(38., FMath::GetMappedRangeValueClamped(FVector2D(1.33, 1.78), FVector2D(51, 38), shape), in), wide_ = phone ? fov : FMath::Max(fov, FMath::Lerp(38., 46., Lift)), tanY = FMath::Tan(FMath::DegreesToRadians(wide_ * .5)) * 9 / 16, tanX = tanY * shape;  /* the angle is that of a 16:9 picture: other shapes keep its height and see more or less to the sides */
	const double free = FMath::GetMappedRangeValueClamped(FVector2D(1.33, 1.78), FVector2D(.44, .57), shape), x = phone ? FMath::Lerp(.50 * in, .69, wide) : (free - 1) * in;
	const double y = phone ? FMath::Lerp(FMath::Lerp(-.14, .12, wide), .30, Lift) :  /* higher while she speaks, so that her words have the foot */ FMath::Lerp(-.16, .05, Lift);
	const FVector eye = ClaimEye + FVector(0, ClaimRail * FMath::Sin(t * .11), 0), to = FVector(0, 0, 15) - eye; const double yaw = FMath::RadiansToDegrees(FMath::Atan2(to.Y, to.X) - FMath::Atan(x * tanX)), pitch = FMath::RadiansToDegrees(FMath::Atan2(to.Z, to.Size2D()) - FMath::Atan(y * tanY));
	p->FreeCam = true; p->Cam->SetWorldLocationAndRotation(T.TransformPosition(eye), FRotator(pitch, ClaimYaw + yaw, 0)); p->Cam->SetFieldOfView(wide_);
}
// ---------------------------------------------------------------- tests
static AOrePawn* ClaimPawn(UWorld* w) { auto* pc = w->GetFirstPlayerController(); return pc ? Cast<AOrePawn>(pc->GetPawn()) : nullptr; }
void UClaimLook::Tick(float Dt) {
	if (!Asked) if (auto* m = GetWorld()->GetAuthGameMode<AOreGameMode>(); m && m->S.phase >= 3 && !m->S.water) { Asked = true; for (const TCHAR* n : {TEXT("/Game/Claim/SM_Bench"), TEXT("/Game/Claim/SM_Ice")}) LoadPackageAsync(n, FLoadPackageAsyncDelegate::CreateWeakLambda(m, [m, n](const FName&, UPackage*, EAsyncLoadingResult::Type) { m->Mesh(n); })); }  // brought in and kept while the claim is still to come
	static const bool on = FParse::Param(FCommandLine::Get(), TEXT("OreClaim")), scout = FParse::Param(FCommandLine::Get(), TEXT("OreClaimScout")); if (!on && !scout) return;
	auto* p = ClaimPawn(GetWorld()); if (!p || !GetWorld()->GetAuthGameMode<AOreGameMode>()) return; auto* g = p->G(); Clock += Dt; if (Clock < 7 && Step < 0) return;  /* the opening starts behind the veil of the load */
	if (Step < 0) { Step = 0; Clock = 0; g->Intro = -1; g->Title = false; if (Film::On()) Film::Stop(); auto& S = g->S; Story::Skip(); Story::Set(99); S.phase = 3; S.water = 0; for (int z = int(S.fieldsMade); z <= S.phase; z++) MakeField(S, z); g->SyncRocks(); S.sails = 11; S.cash = 412600; for (int i = 0; i < 12; i++) S.has[i] = Unlocks[i].playable; for (auto k : {U::Smelting, U::Fabrication, U::Heron, U::Auk}) S.has[int(k)] = true; p->Mode = EMode::Docked; SScreen::Tab = PHome; IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir() / TEXT("OreShots/claim")), true); }
	if (scout) Scout(p, Dt); else Look(p, Dt);
}
// rows of x y yaw back height fov from a file: a stand-in bench is put there and photographed. What is near is written down
void UClaimLook::Scout(AOrePawn* p, float Dt) {
	struct FRow { double X, Y, Yaw, Back, Up, Fov; }; static TArray<FRow> rows; static UStaticMeshComponent *bench = nullptr, *block = nullptr; auto* g = p->G(); static double floor_ = 0;
	if (!bench) { FString f, t; FParse::Value(FCommandLine::Get(), TEXT("OreRows="), f); FFileHelper::LoadFileToString(t, *f); TArray<FString> L; t.ParseIntoArrayLines(L); for (auto& l : L) { TArray<FString> q; l.ParseIntoArrayWS(q); if (q.Num() >= 6) rows.Add({FCString::Atod(*q[0]), FCString::Atod(*q[1]), FCString::Atod(*q[2]), FCString::Atod(*q[3]), FCString::Atod(*q[4]), FCString::Atod(*q[5])}); } auto* m = g->Mesh(TEXT("/Engine/BasicShapes/Cube")); bench = g->Put(m, FTransform(FQuat::Identity, FVector::ZeroVector, FVector(.75, 1.7, .9)), false); block = g->Put(m, FTransform(FQuat::Identity, FVector::ZeroVector, FVector(.36, .4, .32)), false); for (auto* c : {bench, block}) c->SetMobility(EComponentMobility::Movable); UE_LOG(LogTemp, Display, TEXT("CLAIM %d rows"), rows.Num()); }
	SScreen::Full = false; if (Step >= rows.Num()) { UE_LOG(LogTemp, Display, TEXT("CLAIM done")); FPlatformMisc::RequestExit(false); return; } const auto& r = rows[Step]; const FVector d = FRotator(0, r.Yaw, 0).Vector();
	if (Frame == 0) { FHitResult h; const FVector at(r.X, r.Y, 0); floor_ = g->GetWorld()->LineTraceSingleByChannel(h, at + FVector(0, 0, 250), at - FVector(0, 0, 900), ECC_Visibility) ? h.ImpactPoint.Z : 0; bench->SetWorldLocationAndRotation(FVector(r.X, r.Y, floor_ + 45), FRotator(0, r.Yaw, 0)); block->SetWorldLocationAndRotation(FVector(r.X, r.Y, floor_ + 106), FRotator(0, r.Yaw + 20, 0)); UE_LOG(LogTemp, Display, TEXT("CLAIM row %d floor %.1f %s"), Step, floor_, h.GetComponent() ? *h.GetComponent()->GetName() : TEXT("none"));
		if (Step == 0 || rows[Step - 1].X != r.X || rows[Step - 1].Y != r.Y) for (TObjectIterator<UPrimitiveComponent> it; it; ++it) { if (it->GetWorld() != g->GetWorld() || !it->IsVisible() || !it->IsRegistered()) continue; if (auto* i = Cast<UInstancedStaticMeshComponent>(*it)) { for (int k = 0; k < i->GetInstanceCount(); k++) { FTransform t; i->GetInstanceTransform(k, t, true); if (FVector::Dist(t.GetLocation(), FVector(r.X, r.Y, floor_)) < 500) UE_LOG(LogTemp, Display, TEXT("CLAIM near %s at %s"), i->GetStaticMesh() ? *i->GetStaticMesh()->GetName() : TEXT("-"), *t.GetLocation().ToCompactString()); } } else if (it->Bounds.GetBox().ComputeSquaredDistanceToPoint(FVector(r.X, r.Y, floor_ + 90)) < 250. * 250) if (auto* c = Cast<UStaticMeshComponent>(*it); c && c->GetStaticMesh()) UE_LOG(LogTemp, Display, TEXT("CLAIM near %s at %s"), *c->GetStaticMesh()->GetName(), *c->GetComponentLocation().ToCompactString()); } }
	const FVector see(r.X, r.Y, floor_ + 106), eye = see - d * r.Back + FVector(0, 0, r.Up); p->FreeCam = true; p->Cam->SetWorldLocationAndRotation(eye, (see + FVector(0, 0, 14) - eye).Rotation()); p->Cam->SetFieldOfView(r.Fov); Frame++;
	if (Frame == 50) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("OreShots/claim/scout_%02d.png"), Step), false, false); if (Frame > 53) { Frame = 0; Step++; }
}
// the scene itself: at once, with the paper, then signed. -OreClaimEnv: the yard as the ice sees it, six pictures, for art/blender/claim.py. -OreClaimRun: every frame for four seconds
void UClaimLook::Look(AOrePawn* p, float Dt) {
	auto* g = p->G(); const FString dir = FPaths::ProjectSavedDir() / TEXT("OreShots/claim"); const int f = Frame++; auto snap = [&](const FString& n, bool ui) { FScreenshotRequest::RequestScreenshot(dir / (n + TEXT(".png")), ui, false); }; static const bool env = FParse::Param(FCommandLine::Get(), TEXT("OreClaimEnv")), run = FParse::Param(FCommandLine::Get(), TEXT("OreClaimRun")); static double was = 0; const double now = FPlatformTime::Seconds();
	if (env) {
		static USceneCaptureComponent2D* lens = nullptr; static UTextureRenderTarget2D* to = nullptr; if (f < 150) return;
		if (!lens) { to = NewObject<UTextureRenderTarget2D>(p); to->AddToRoot(); to->InitCustomFormat(1024, 1024, PF_FloatRGBA, true); lens = NewObject<USceneCaptureComponent2D>(p); lens->AddToRoot(); lens->FOVAngle = 90; lens->TextureTarget = to; lens->CaptureSource = ESceneCaptureSource::SCS_SceneColorHDR; lens->bCaptureEveryFrame = lens->bCaptureOnMovement = false; auto& q = lens->ShowFlags; q.SetMotionBlur(false); q.SetAntiAliasing(false); q.SetTemporalAA(false); q.SetBloom(false); q.SetEyeAdaptation(false); lens->RegisterComponent(); lens->HiddenActors.Add(p); for (USceneComponent* k : lens->GetAttachChildren()) if (auto* m = Cast<UStaticMeshComponent>(k)) m->SetVisibility(false);
			for (const TCHAR* n : {TEXT("StarsC"), TEXT("SunC"), TEXT("GlareC")}) if (const auto* q2 = FindFProperty<FObjectProperty>(AOreGameMode::StaticClass(), n)) if (auto* c = Cast<UPrimitiveComponent>(q2->GetObjectPropertyValue_InContainer(g))) lens->HiddenComponents.Add(c); }
		static const FRotator Way[] = {{0, 0, 0}, {0, 180, 0}, {0, 90, 0}, {0, -90, 0}, {90, 0, 0}, {-90, 0, 0}}; const int k = (f - 150) / 4, s = (f - 150) % 4; if (k > 5) { UE_LOG(LogTemp, Display, TEXT("CLAIM done")); FPlatformMisc::RequestExit(false); return; }
		if (s == 0) { lens->SetWorldLocationAndRotation(FVector(ClaimAt.X, ClaimAt.Y, ClaimFloor(GetWorld()) + ClaimHigh + 15), Way[k] + FRotator(0, FMath::Abs(Way[k].Pitch) > 1 ? 0 : 0, 0)); lens->CaptureScene(); } if (s == 2) { UKismetRenderingLibrary::ExportRenderTarget(GetWorld(), to, dir, FString::Printf(TEXT("env%d.hdr"), k)); const FRotationMatrix m(Way[k]); UE_LOG(LogTemp, Display, TEXT("CLAIM env %d F %s R %s U %s"), k, *m.GetUnitAxis(EAxis::X).ToCompactString(), *m.GetUnitAxis(EAxis::Y).ToCompactString(), *m.GetUnitAxis(EAxis::Z).ToCompactString()); } return;
	}
	{ static bool once = false; if (!once && f > 2 && SScreen::Veil <= 0) { once = true; UE_LOG(LogTemp, Display, TEXT("CLAIM first seen at frame %d, %.2f s"), f, Clock); snap(TEXT("0_first"), true); } } if (f == 0) { Clock = 0; Story::OpenClaim(true); } auto median = [&](const TCHAR* n) { Ms.Sort(); if (Ms.Num()) UE_LOG(LogTemp, Display, TEXT("CLAIM %s: median %.2f ms, p95 %.2f, %d frames"), n, Ms[Ms.Num() / 2], Ms[Ms.Num() * 95 / 100], Ms.Num()); Ms.Reset(); };
	if (Step == 0) { if (Clock > 2.6) { snap(TEXT("a_open"), true); Step = 1; Clock = 0; } } /* she is still talking and the paper is not there */
	else if (Step == 1) { Story::Hurry(); if (Clock > 3 && Story::Asked()) { snap(TEXT("b_paper"), true); Step = 2; Clock = 0; } }
	else if (Step == 2) { if (run && Clock > 1) { static int n = 0; if (n < 96) snap(FString::Printf(TEXT("run_%03d"), n++), false); else { Step = 3; Clock = 0; } } else if (Clock > 1) Ms.Add((now - was) * 1000); if (!run && Clock > 6) { median(TEXT("with the paper")); Step = 3; Clock = 0; } }
	else if (Step == 3) { Story::SignClaim(2); Step = 4; Clock = 0; }
	else if (Step == 4) { if (Clock > 2.2) { snap(TEXT("c_signed"), true); Step = 5; Clock = 0; } }
	else if (Clock > .5) { UE_LOG(LogTemp, Display, TEXT("CLAIM done")); FPlatformMisc::RequestExit(false); }
	was = now;
}
