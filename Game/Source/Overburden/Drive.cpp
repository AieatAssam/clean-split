// "-OrePlay -OreHand=keys|pad|touch": a stand-in player that only reads the prompt and the screen, and only presses real keys, sticks and glass. If it can finish, the prompts are enough.
#include "Test.h"
#if WITH_EDITOR
#include "../../../tests/FactoryBot.h"
#endif
#include "Ore.h"
#include "Film.h"
#include "Buy.h"
#include "Screen.h"
#include "Story.h"
#include "Rules/Inquiry.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Containers/Ticker.h"
#include "UnrealClient.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SViewport.h"
#include "Widgets/SWindow.h"
using namespace ob;
static TWeakObjectPtr<AOreGameMode> G; static TWeakObjectPtr<AOrePawn> P; static APlayerController* Pc; static EHand Hnd; static FString Dir; static int N = 0, Bad = 0, Beat = -9, JobWas = -9; static double All = 0, T = 0, Tapped = 0, Worst = 0, Stuck = 0, Late = 0; static TArray<float> Ms; static TMap<FName, bool> Keys; static bool Finger[3]; static FVector2D Tip[3]; static bool Wrong = false, Live = false; static int Last = 999; static FString Quit; static int Page = 0; static double PageT = 0;
static double FlewAt = -9;
static int Shooting = 0;  // the page tour stays on its page until the picture of it is taken
static void Snap(const FString& n) { static const bool off = FParse::Param(FCommandLine::Get(), TEXT("OreNoShot")); if (off) return; static TArray<FString> wait; static int held = 0; wait.Add(Dir / FString::Printf(TEXT("%02d_%s.png"), N++, *n)); if (wait.Num() > 1) return; held = 0; Shooting = 99;
	/* a jump to another place is covered in black for a moment, and the cover comes up a frame after the jump: wait until it has lifted */
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float) { if (++held < 3 || SScreen::Veil > 0) return true; FScreenshotRequest::RequestScreenshot(wait[0], true, false); wait.RemoveAt(0); if (!wait.Num()) Shooting = 2; return wait.Num() > 0; })); }
static FString PlayLog;  // the same lines in a file, since a release build keeps no log
static void Note(const FString& s) { UE_LOG(LogTemp, Display, TEXT("OREPLAY %.0f s  %s"), All, *s); if (!PlayLog.IsEmpty()) FFileHelper::SaveStringToFile(FString::Printf(TEXT("OREPLAY %.0f s  %s\n"), All, *s), *PlayLog, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append); }
static void Must(bool ok, const TCHAR* s) { Bad += !ok; Note(FString(ok ? TEXT("ok   ") : TEXT("FAIL ")) + s); }
static void Key(FKey k, bool on) { bool& w = Keys.FindOrAdd(k.GetFName()); if (w == on) return; w = on; Pc->InputKey(FInputKeyEventArgs::CreateSimulated(k, on ? IE_Pressed : IE_Released, on ? 1.f : 0.f)); }
static void Axis(FKey k, float v) { Pc->InputKey(FInputKeyEventArgs::CreateSimulated(k, IE_Axis, v, 1)); }
static void Touch(int i, bool on, FVector2D at) { if (!on && !Finger[i]) return; const auto t = !on ? ETouchType::Ended : Finger[i] ? ETouchType::Moved : ETouchType::Began; Finger[i] = on; Tip[i] = at; Pc->InputTouch(FTouchId(FInputDeviceId::CreateFromInternalId(0), ETouchIndex::Type(i)), t, at, 1.f, FPlatformTime::Cycles64()); }
static bool Glass(EAct a, bool on) { for (const auto& k : Input::Glass()) if (k.Act == a) { Touch(1, on, FVector2D(k.At.X, k.At.Y)); return true; } if (!on) Touch(1, false, Tip[1]); return false; }
static void Do(EAct a, bool on) {
	if (Hnd == EHand::Touch) { if (!Glass(a, on) && on && All - Late > 5) { Late = All; Note(FString::Printf(TEXT("no button on the glass for action %d"), int(a))); } return; } static const TMap<EAct, TPair<FKey, FKey>> M = {{EAct::Cut, {EKeys::LeftMouseButton, EKeys::Gamepad_RightTrigger}}, {EAct::Sound, {EKeys::R, EKeys::Gamepad_FaceButton_Left}}, {EAct::Catch, {EKeys::C, EKeys::Gamepad_LeftTrigger}}, {EAct::Rest, {EKeys::RightMouseButton, EKeys::Gamepad_LeftTrigger}}, {EAct::Go, {EKeys::T, EKeys::Gamepad_DPad_Up}}, {EAct::Home, {EKeys::H, EKeys::Gamepad_DPad_Down}}, {EAct::Use, {EKeys::F, EKeys::Gamepad_FaceButton_Bottom}}, {EAct::Stop, {EKeys::X, EKeys::Gamepad_LeftThumbstick}}, {EAct::Chart, {EKeys::Tab, EKeys::Gamepad_Special_Left}}, {EAct::Pause, {EKeys::Escape, EKeys::Gamepad_Special_Right}}, {EAct::Rig, {EKeys::O, EKeys::Gamepad_DPad_Right}}, {EAct::Yes, {EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom}}}; if (auto* k = M.Find(a)) Key(Hnd == EHand::Pad ? k->Value : k->Key, on);
}
static void Tap(EAct a) { if (All - Tapped < 1.1) return; Tapped = All; Do(a, true); }
static void Move(float f) { if (Hnd == EHand::Keys) { Key(EKeys::W, f > .1); Key(EKeys::S, f < -.1); } else if (Hnd == EHand::Pad) Axis(EKeys::Gamepad_LeftY, f); else { int w, h; Pc->GetViewportSize(w, h); const FVector2D c(w * .16, h * .62); if (FMath::Abs(f) < .1) { Touch(0, false, Tip[0]); return; } if (!Finger[0]) Touch(0, true, c); else Touch(0, true, c - FVector2D(0, f * h * .13)); } }
static double Turn(FVector to, float Dt) {
	const FRotator w = (to - P->GetActorLocation()).Rotation(), d = (w - P->Look).GetNormalized(); const double off = FMath::Abs(d.Yaw) + FMath::Abs(d.Pitch), y = FMath::Clamp(d.Yaw * 2.2, -45., 45.) * Dt, q = FMath::Clamp(d.Pitch * 2.2, -35., 35.) * Dt;
	if (Hnd == EHand::Keys) { if (off > .3) { Axis(EKeys::MouseX, y / 1.6 / .07); Axis(EKeys::MouseY, q / 1.6 / .07); } } else if (Hnd == EHand::Pad) { Axis(EKeys::Gamepad_RightX, off < .4 ? 0 : FMath::Clamp(d.Yaw / 14 + FMath::Sign(d.Yaw) * .22, -1., 1.)); Axis(EKeys::Gamepad_RightY, off < .4 ? 0 : FMath::Clamp(d.Pitch / 14 + FMath::Sign(d.Pitch) * .22, -1., 1.)); }
	else { int W, H; Pc->GetViewportSize(W, H); const double u = H / double(SScreen::High) / .17; if (off < .6) { Touch(2, false, Tip[2]); return off; } if (!Finger[2]) { Touch(2, true, FVector2D(W * .56, H * .42)); return off; } FVector2D n = Tip[2] + FVector2D(y, -q) * u; if (n.X < W * .45 || n.X > W * .72 || n.Y < H * .12 || n.Y > H * .8) Touch(2, false, Tip[2]); else Touch(2, true, n); } return off;
}
static void Idle() { Move(0); for (auto& k : Keys) if (k.Value) { k.Value = false; Pc->InputKey(FInputKeyEventArgs::CreateSimulated(FKey(k.Key), IE_Released, 0.f)); } if (Hnd == EHand::Pad) { Axis(EKeys::Gamepad_RightX, 0); Axis(EKeys::Gamepad_RightY, 0); } if (Hnd == EHand::Touch) for (int i = 0; i < 3; i++) Touch(i, false, Tip[i]); }
static int Peek = 0; static double MouseAt = -9, HoldTill = -9; static FVector2D MousePt;
static bool Mouse(FVector2f at, int what) {  // 0 move, 1 press, 2 let go: a real mouse event through the window, at layout point `at`
	auto* v = GEngine ? GEngine->GameViewport.Get() : nullptr; auto w = v ? v->GetGameViewportWidget() : nullptr; auto win = v ? v->GetWindow() : nullptr; if (!w || !win) return false; const FGeometry g = w->GetCachedGeometry(); const FVector2D size = g.GetLocalSize(); if (size.Y < 1) return false; if (what < 2) { int vw = 0, vh = 0; Pc->GetViewportSize(vw, vh); Input::Pin = at * float(vh) / SScreen::High; MousePt = FVector2D(g.LocalToAbsolute(FVector2D(at) * size.Y / SScreen::High)); } auto& app = FSlateApplication::Get(); TSet<FKey> down; if (what == 1) down.Add(EKeys::LeftMouseButton); const FPointerEvent e(0, MousePt, what ? MousePt : MousePt - FVector2D(6, 3), down, what ? EKeys::LeftMouseButton : EKeys::Invalid, 0, FModifierKeysState()); if (what == 0) app.ProcessMouseMoveEvent(e); else if (what == 1) app.ProcessMouseButtonDownEvent(win->GetNativeWindow(), e); else app.ProcessMouseButtonUpEvent(e); return true;
}
static bool Choose(const TCHAR* id) {  // press something on a menu, with whatever is in hand; true once it has been pressed
	static FString Was; static double At = 0; static int Steps = 0; if (Bought::On()) { Was.Reset(); return false; } if (Was != id) { Was = id; At = All; Steps = 0; } const auto* h = SScreen::Where.Find(id); if (!h) { if (All - At > 6) { Must(false, *FString::Printf(TEXT("could not find '%s' on the screen"), id)); Was.Reset(); return true; } return false; } int W, H; Pc->GetViewportSize(W, H); const double u = H / double(SScreen::High);
	static float pull = 0; const auto* hid = Hnd == EHand::Pad ? nullptr : SScreen::Hid.Find(id); if (Hnd == EHand::Touch && (pull > 0 || (hid && All - Tapped > .35))) {  // roll the list with a finger until it shows
		static FVector3f c; if (pull <= 0) { c = *hid; pull = 1; Touch(1, true, FVector2D(c.X, c.Y) * u); return false; } pull += 6; Touch(1, true, FVector2D(c.X, c.Y - c.Z * pull) * u); if (pull > 48) { pull = 0; static FString what; static int drags = 0; if (what != id) { what = id; drags = 0; } if (++drags < 14) Stuck = 0;  /* a long list takes several pulls */ Touch(1, false, Tip[1]); Tapped = All; } return false; }
	for (FKey k : {EKeys::Gamepad_FaceButton_Bottom, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_DPad_Right}) if (Keys.FindRef(k.GetFName())) return false;  /* the last press has to be let go first */ if (Hnd == EHand::Pad) { static FString seen; static int still = 0; if (seen != SScreen::Lit) { seen = SScreen::Lit; still = 0; } if (++still < 4) return false; }  /* and the highlight has to have settled */
	{ static FVector2f last(-1, -1); const bool still = FVector2f::Distance(last, *h) < 1; last = *h; if (!still && !Finger[1]) return false; }  // a list that is still moving is not pressed
	if (All - Tapped < .35) return false; Tapped = All; if (hid) { Mouse(FVector2f(hid->X, hid->Y), 0); Key(hid->Z < 0 ? EKeys::MouseScrollUp : EKeys::MouseScrollDown, true); return false; }
	if (Hnd == EHand::Keys) { static const bool poke = FParse::Param(FCommandLine::Get(), TEXT("OrePoke")); static int ph = 0; if (poke) { SScreen::Poke = *h; Was.Reset(); return true; } if (ph == 0) { ph = Mouse(*h, 0); return false; } ph = 0; Mouse(*h, 1); MouseAt = All; Was.Reset(); Peek = 6; if (Peek && FParse::Param(FCommandLine::Get(), TEXT("OreSteps"))) Note(FString::Printf(TEXT("press %s at %.0f %.0f"), id, h->X, h->Y)); return true; } if (Hnd == EHand::Touch) { if (Finger[1]) { Touch(1, false, Tip[1]); Was.Reset(); return true; } Touch(1, true, FVector2D(h->X, h->Y) * u); return false; }
	if (FParse::Param(FCommandLine::Get(), TEXT("OreSteps"))) Note(FString::Printf(TEXT("wants %s, on %s"), id, *SScreen::Lit)); const auto* f = SScreen::Where.Find(SScreen::Lit); if (SScreen::Lit == id) { Key(EKeys::Gamepad_FaceButton_Bottom, true); Was.Reset(); return true; } FVector2f d = f ? *h - *f : FVector2f(0, 1); static int flip = 0; const bool side = (FMath::Abs(d.X) > FMath::Abs(d.Y)) != (Steps > 14 && (flip++ & 1)); Key(side ? (d.X > 0 ? EKeys::Gamepad_DPad_Right : EKeys::Gamepad_DPad_Left) : (d.Y > 0 ? EKeys::Gamepad_DPad_Down : EKeys::Gamepad_DPad_Up), true); if (++Steps > 60) { Must(false, *FString::Printf(TEXT("could not walk to '%s'"), id)); Was.Reset(); return true; } return false;
}
static void End();
void StartDrive(AOreGameMode* g, AOrePawn* p) { if (!FParse::Param(FCommandLine::Get(), TEXT("OrePlay"))) return; G = g; P = p; FString h; FParse::Value(FCommandLine::Get(), TEXT("OreHand="), h); Wrong = FParse::Param(FCommandLine::Get(), TEXT("OreWrong")); Hnd = h == TEXT("pad") ? EHand::Pad : h == TEXT("touch") ? EHand::Touch : EHand::Keys; Quit.Reset(); Dir = FPaths::ProjectSavedDir() / TEXT("OreShots") / (TEXT("play_") + h + (FParse::Value(FCommandLine::Get(), TEXT("OreTag="), Quit) ? Quit : FString())); IFileManager::Get().MakeDirectory(*Dir, true); PlayLog = Dir / TEXT("play.txt"); IFileManager::Get().Delete(*PlayLog); Quit.Reset(); FParse::Value(FCommandLine::Get(), TEXT("OrePages="), Quit); Live = true; Pc = Cast<APlayerController>(p->GetController()); if (FParse::Param(FCommandLine::Get(), TEXT("OreToggle"))) Input::Set().Grip = false; if (FParse::Param(FCommandLine::Get(), TEXT("OreEarned"))) {
  const TCHAR* args = FCommandLine::Get();
  int start = 0;
  FParse::Value(args, TEXT("OreFrom="), start);
  FString value;
  bool fresh = g->Fresh && start == 0 && Quit.IsEmpty();
  for (const auto* opt : {TEXT("OreShip="), TEXT("OreZone="), TEXT("OreIn=")})
   fresh &= !FParse::Value(args, opt, value);
  for (const auto* opt : {TEXT("OreLate"), TEXT("OreBuy"), TEXT("OreReplay")})
   fresh &= !FParse::Param(args, opt);
  if (FParse::Param(args,TEXT("OreUnassisted")))
   for (const auto* opt : {TEXT("OreFactory"), TEXT("OreSupplyCheck"), TEXT("OreYardCheck"), TEXT("OreShopCheck"), TEXT("OreBackerCheck")})
    fresh &= !FParse::Param(args,opt);
  Must(fresh, TEXT("earned campaign starts fresh without staged inventory"));
  if (!fresh) { End(); return; }
 }
 if (g->Fresh) { g->Intro = -1; Story::Start(g, p, FParse::Param(FCommandLine::Get(), TEXT("OreReplay"))); int from = -1; if (FParse::Value(FCommandLine::Get(), TEXT("OreFrom="), from)) { if (from < 100) Story::Jump(from); else { Story::Skip(); Story::Set(from - 100); auto& S = g->S; if (from >= 103) { S.store[1] = 3; S.store[2] = 2; S.store[4] = 2; } if (from >= 105) S.has[int(U::TrimSaw)] = true; if (from >= 106) S.has[int(U::Smelting)] = true; if (from >= 109) { S.phase = from >= 118 ? 3 : from >= 115 ? 2 : 1; for (int z = int(S.fieldsMade); z <= S.phase; z++) MakeField(S, z); g->SyncRocks(); S.cash = 4e5; for (U k : {U::StrainGauge, U::Netting, U::HoldRacks, U::DropTank}) S.has[int(k)] = true; if (from == 119) S.sites[Marked(S, 14)].heard = 4; if (from == 110) S.sites[Marked(S, 6)].heard = 4; } } } } if (int ship = 0; FParse::Value(FCommandLine::Get(), TEXT("OreShip="), ship) && ship > 0) { g->S.has[int(ship == 1 ? U::Heron : ship == 2 ? U::Auk : ship == 3 ? U::Tern : U::Pelican)] = true; if (ship > 2) g->S.hulls[ship] = true; if (ship == 4) { auto& t = g->S.sites[p->Target]; t.rock = Rock::Icy; t.x += 3; g->SyncRocks(); } if (ship == 2) { g->S.hulls[2] = true; auto& t = g->S.sites[p->Target]; t.rock = Rock::Monolith; t.radius = FMath::Max(t.radius, 13.); g->SyncRocks(); } g->S.ship = ship; g->S.fuel = TankCap(g->S); } int to = 999; FParse::Value(FCommandLine::Get(), TEXT("OreTo="), to); Last = to; if (!g->Fresh) Note(FString::Printf(TEXT("picked up a saved game at job %d, %.0f cr, %d rocks, phase %d, %d outposts"), Story::At(), g->S.cash, int(g->S.sites.size()), g->S.phase, int(g->S.outposts.size()))); }
// The pilot clock stops for films and clamps long ticks. Measure wall time
// independently, including in packaged builds where UE_LOG is compiled out.
static void WallFrames(bool report) {
	static const TCHAR* labels[] = {TEXT("startup"), TEXT("film"), TEXT("fade"), TEXT("dock"), TEXT("flight")};
	static TArray<float> samples[UE_ARRAY_COUNT(labels)];
 // Do not write the report to disk on the frame following a hitch.
 static TArray<FString> hitches;
 static double origin = 0;
 static int64 grains = 0, flightFrames = 0, empty = 0;
	static double last = 0;
	static int count = 0;
	if (!report) {
		const double now = FPlatformTime::Seconds();
		if (!origin) origin = now;
		const int scene = count++ < 60 ? 0 : SScreen::Veil > 0 ? 2 : Film::On() ? 1 : P->Mode == EMode::Docked ? 3 : 4;
		if (last > 0) {
   const float ms = float((now - last) * 1000);
   samples[scene].Add(ms);
   if (scene == 4) {
    ++flightFrames;
    grains += G->GrainUploads;
    empty += G->GrainUploads == 0;
   }
   if (scene && ms > 50) hitches.Add(FString::Printf(
    TEXT("hitch %s job %d beat %d frame %d %.1f ms (game %.1f render %.1f GPU %.1f) wall %.3f site %d cutting %d cuts %d grains %d"),
    labels[scene],Story::At(),Story::Beat(),count,ms,
    FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
    FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),now-origin,P->Near,int(P->bCrack),G->Broken,G->GrainUploads));
  }
		last = now;
		return;
	}
 if (flightFrames) Note(FString::Printf(TEXT("flight grains %.1f slots/frame, %.1f%% idle"), double(grains)/flightFrames, 100.*empty/flightFrames));
 for (const auto& hitch : hitches) Note(hitch);
 hitches.Reset();
 for (int i = 0; i < int(UE_ARRAY_COUNT(labels)); ++i) {
		auto& frames = samples[i];
		if (frames.IsEmpty()) continue;
		frames.Sort();
		int slow = 0;
		for (float ms : frames) slow += ms > 50;
		Note(FString::Printf(TEXT("wall %s %d frames, p99 %.1f ms, worst %.1f ms, %d over 50 ms"),
			labels[i], frames.Num(), frames[frames.Num() * 99 / 100], frames.Last(), slow));
		frames.Reset();
	}
	last = 0;
	count = 0;
}
static void End() { Live = false; Idle(); WallFrames(true); Ms.Sort(); const int n = Ms.Num(); if (n > 20) Note(FString::Printf(TEXT("frames %d  median %.1f ms  p99 %.1f ms  worst %.0f ms"), n, Ms[n / 2], Ms[int(n * .99)], Worst * 1000)); Note(FString::Printf(TEXT("done, %d failed, %d pictures"), Bad, N)); UKismetSystemLibrary::QuitGame(G.Get(), nullptr, EQuitPreference::Quit, false); }
static void LateState(int k) {  // the end of the game, for the pictures and the tests
	auto& S = G->S; if (k == 0) { for (U u : {U::Heron, U::Specialist, U::Launch, U::Depots, U::SecondYard, U::Works, U::Fabrication, U::Smelting}) S.has[int(u)] = true; S.cash = 412600; S.phase = 3; for (int z = int(S.fieldsMade); z <= 3; z++) MakeField(S, z); G->SyncRocks(); S.store[int(Item::Alloy)] = 9; S.know[int(Rock::Monolith)] = 214; for (int i = 0; i < 9; i++) S.heardOf[i * 2] = true; S.heardOf[0] = S.heardOf[1] = true; S.best[0] = 71; S.best[2] = Named[2].target + 4; S.best[4] = Named[4].target * .6; SetLine(S, 3); S.lineDone = .4; S.works[0].stage = 2; S.works[1].stage = 1; S.works[2].stage = 1; S.works[1].given[0] = Works_[1].stages[1].need[0].n * .4; for (int j = 0; j < 4; j++) { S.works[0].given[j] = Works_[0].stages[2].need[j].n * (.25 * (4 - j)); S.works[3].given[j] = Works_[3].stages[0].need[j].n; } }
	if (k == 1) { S.has[int(HullUnlock[2])] = true; S.hulls[2] = true; S.ship = 2; S.fuel = TankCap(S); } if (k == 3) { S.has[int(HullUnlock[3])] = true; S.hulls[3] = true; for (int i = 0; i < 9 && i < int(S.sites.size()); i++) S.sites[i].heard = i % 3 ? 4 : 2; } if (k == 4) { S.has[int(HullUnlock[3])] = false; S.hulls[3] = false; }
}
static bool Parts() {  // every part that can be fitted, one picture in the air and one in its place: -OreFitTour, and -OreFitHull=2 for another boat
	auto& S = G->S; static int u = -1, step = 0, hull = 0; static double at = 0; if (u < 0) { FParse::Value(FCommandLine::Get(), TEXT("OreFitHull="), hull); Story::Set(99); S.phase = 3; S.cash = 5e5; if (hull) { S.has[int(HullUnlock[hull])] = true; S.hulls[size_t(hull)] = true; S.ship = hull; } for (int i = 0; i < int(U::Count); i++) if (Bought::Shown(i)) S.has[i] = false; u = 0; at = All; SScreen::Tab = PShop; }
	while (u < int(U::Count) && !Bought::Shown(u)) u++; if (u >= int(U::Count)) { End(); return true; }
	if (step == 0) { if (All - at > (u ? .5 : 6)) { S.has[u] = true; Bought::Part(G.Get(), P.Get(), u); Must(Bought::On(), *FString::Printf(TEXT("%s is shown"), UTF8_TO_TCHAR(Unlocks[u].name))); step = 1; } }
	else if (step == 1) { if (Bought::At() > .7 || !Bought::On()) { Snap(FString::Printf(TEXT("part%02d_a"), u)); step = 2; } }
	else if (step == 2) { if (Bought::At() > 2.8 || !Bought::On()) { Snap(FString::Printf(TEXT("part%02d_b"), u)); step = 3; } }
	else if (!Bought::On()) { S.has[u] = false; u++; step = 0; at = All; }
	return false;
}
static bool Pages(float) {  // every screen, one picture each
	static const bool parts = FParse::Param(FCommandLine::Get(), TEXT("OreFitTour")); if (parts) return Parts();
	struct Q { int Tab; const TCHAR* Press; const TCHAR* N; }; static const Q L[] = {{PHome, nullptr, TEXT("home")}, {PMarket, nullptr, TEXT("sell")}, {PMarket, TEXT("mBuy"), TEXT("buy")}, {PMarket, TEXT("mYour split"), TEXT("split")}, {PShop, nullptr, TEXT("shop_ship")}, {PShop, TEXT("u Tag clamp"), TEXT("shop_tag")}, {PShop, TEXT("wFactory"), TEXT("shop_factory")}, {PShop, TEXT("wFleet"), TEXT("shop_fleet")}, {PCharter, nullptr, TEXT("charter")}, {PCharter, TEXT("cContracts"), TEXT("contracts")}, {PChart, nullptr, TEXT("chart")}, {PAwning, nullptr, TEXT("sail")}, {PAwning, TEXT("aSection 19"), TEXT("section")}, {PAwning, TEXT("aLetters"), TEXT("letters")}, {PYard, nullptr, TEXT("deck")}, {PYard, TEXT("cat Refine"), TEXT("deck_refine")}, {PYard, TEXT("build Smelter"), TEXT("deck_place")}, {PShop, TEXT("wFleet|u Auk"), TEXT("fleet_buy")}, {PShop, TEXT("wFleet|u Wren"), TEXT("fleet_swap")}, {PShop, TEXT("wFactory|u Second yard|Choose what it makes"), TEXT("second_yard")}, {PMarket, TEXT("mSurveys"), TEXT("surveys")}, {PChart, TEXT("Named rocks|n lunch_table"), TEXT("named")}, {PChart, nullptr, TEXT("chart_late")}, {PWorks, TEXT("p Ceres Mirror"), TEXT("works_lots")}, {PWorks, TEXT("p Vesta Tether"), TEXT("works_braid")}, {PWorks, TEXT("p Ring Barges"), TEXT("works_window")}, {PWorks, TEXT("p Trojan Yard|Raise the stage"), TEXT("works_raised")}, {-3, nullptr, TEXT("claim_opening")}, {-4, nullptr, TEXT("claim_bare")}, {-4, TEXT("name 1"), TEXT("claim_city")}, {-4, TEXT("name 3"), TEXT("claim_water")}, {-4, TEXT("name 2"), TEXT("claim_name")}, {-5, nullptr, TEXT("claim_signed")}, {PWorks, TEXT("p Vesta Tether"), TEXT("works_speech")}, {PAwning, TEXT("aLetters"), TEXT("letters_after")}, {PYard, TEXT("cat Refine|build Smelter|Place"), TEXT("deck_hot")}, {PYard, TEXT("Add radiator"), TEXT("deck_cure")}, {PYard, TEXT("Place"), TEXT("deck_cured")}, {PHome, nullptr, TEXT("home_after")}, {PHome, nullptr, TEXT("door_find")}, {PHome, nullptr, TEXT("door_stray")}, {PChart, nullptr, TEXT("rig_worn")}, {PShop, TEXT("wFleet|u Tern"), TEXT("fleet_tern")}, {PShop, TEXT("wFleet|u Pelican"), TEXT("fleet_pelican")}, {PCharter, TEXT("cTo build"), TEXT("site_mirror")}, {PCharter, nullptr, TEXT("site_relay")}, {PCharter, nullptr, TEXT("site_dock")}, {PCharter, nullptr, TEXT("site_road")}, {-1, nullptr, TEXT("pause")}, {-1, TEXT("Options"), TEXT("options")}, {-2, TEXT("Back"), TEXT("title")}}; auto& S = G->S; if (Shooting > 0) { if (Shooting < 9) Shooting--; return false; } if (Page >= int(UE_ARRAY_COUNT(L))) return true; const auto& q = L[Page]; const double was = PageT; PageT += .0; (void)was;
	if (PageT == 0) { PageT = All; if (Page == 0) { Story::Set(99); S.phase = 1; S.sails = 11; S.cash = 48200; S.supplied = 2.5e5; for (int i = 0; i < 12; i++) S.has[i] = Unlocks[i].playable; S.has[int(U::Smelting)] = S.has[int(U::Fabrication)] = true; for (int i = 0; i < NItems; i++) S.store[i] = i < int(Item::Frame) ? ((i * 37) % 23 + .4) * .17 : (i * 37) % 23;  /* 50 t of ore and goods: no more than the first store takes */ S.cash = 48200; for (auto& t : S.sites) if (&t - S.sites.data() < 9) { t.saved = true; t.heard = 4; } } static const int From = [&] { for (int i = 0; i < int(UE_ARRAY_COUNT(L)); i++) if (!FCString::Strcmp(L[i].N, TEXT("fleet_buy"))) return i; return 0; }(); if (Page >= From) LateState(Page - From); if (q.Tab == -3) Story::OpenClaim(true); if (q.Tab == -4 && Story::Talking()) Story::CloseClaim(); if (q.Tab == -4 && !Story::Claim()) Story::OpenClaim(); if (q.Tab == -5) Story::SignClaim(2); if (!FCString::Strcmp(q.N, TEXT("letters_after"))) S.waterAt = S.hours - 15.1 * 60; if (!FCString::Strcmp(q.N, TEXT("deck_hot"))) for (int i = 0; i < NItems; i++) S.store[i] = i < int(Item::Frame) ? FMath::Min(S.store[i], StoreCap(S) / 26) : FMath::Max(S.store[i], 6.); if (!FCString::Strcmp(q.N, TEXT("door_find")) && ob::Waiting(S, LifeSort::Find) < 0) for (const LifeSort k : {LifeSort::Find, LifeSort::Ask}) for (int i = 0; i < NLife; i++) if (Life[i].sort == k && !S.life[size_t(i)]) { S.life[size_t(i)] = 1; break; }
	if (!FCString::Strcmp(q.N, TEXT("door_stray"))) { for (auto& v : S.life) if (v == 1) v = 0; S.found_ = Extra(); S.found_.sort = Sort_::Freight; S.found_.state = 1; S.found_.seed = 7; S.found_.item = int(Item::Steel); S.found_.n = 6; S.found_.years = 9; S.caller = Extra(); S.caller.sort = Sort_::Order; S.caller.state = 1; S.caller.seed = 4; S.caller.item = int(Item::Ice); S.caller.n = 12; S.caller.more = 30; }
	if (!FCString::Strcmp(q.N, TEXT("rig_worn")) && S.sites.size()) { if (S.outposts.empty()) { Outpost o{}; o.site = 0; S.outposts.push_back(o); S.sites[0].outpost = true; } S.outposts[0].health = .55; P->Target = S.outposts[0].site; }
	{ static const TCHAR* At[] = {TEXT("site_road"), TEXT("site_dock"), TEXT("site_relay"), TEXT("site_mirror")}; for (int i = 0; i < 4; i++) if (!FCString::Strcmp(q.N, At[i])) { S.phase = i; for (int j = 0; j < 4; j++) S.given[size_t(j)] = Phases[i].need[j].n * (j < 2 ? .7 : .4); } }  /* the charter's four sites, half delivered. Backwards, since a step up shows the finishing look */
	if (q.Tab > -3 && Story::Claim()) Story::CloseClaim();
		SScreen::Tab = q.Tab >= 0 ? q.Tab : PHome; SScreen::Book = SScreen::LinePage = false; G->Paused = q.Tab == -1; G->Title = q.Tab == -2; if (Hnd == EHand::Pad) Key(EKeys::Gamepad_LeftShoulder, false); }
	const double t = All - PageT; static int pressed = -1, part = 0; if (pressed != Page) { pressed = Page; part = 0; } TArray<FString> go; if (q.Press) FString(q.Press).ParseIntoArray(go, TEXT("|")); if (part < go.Num() && t > .5 + part * .4) SScreen::Press = go[part++]; if (t > (q.Tab == -3 ? 6 : 2.6 + FMath::Max(0, go.Num() - 1) * .4)) { if (SScreen::Cut) Must(false, *(FString(q.N) + TEXT(" the answers do not all fit in sight"))); SScreen::Cut = false; if (Stored(S) > StoreCap(S) + 1 && !FCString::Strncmp(q.N, TEXT("works"), 5)) Note(FString(q.N) + TEXT(" more in store than fits, set up by the test")); if (!FCString::Strcmp(q.N, TEXT("deck_hot"))) { bool in = false; for (const auto& m : S.yard) in |= m.type == M::Smelter; Must(in, TEXT("the smelter stands on the deck")); } if (q.Tab == -2) Must(SScreen::Where.Contains(TEXT("Continue")), TEXT("the title page is in the picture")); if (SScreen::Small.Len()) Note(FString(q.N) + TEXT(" FAIL too small to touch:") + SScreen::Small); Snap(q.N); PageT = 0; Page++; Tapped = All; } return false;
}
static bool Places(float Dt) {  // -OreZone=n: beside a rock in that region, looking at it, away from it, at the Sun and at Ceres
	static int z = -2, shot = 0; static double t = 0; static FVector at, rock; if (z == -2) { z = -1; if (FParse::Value(FCommandLine::Get(), TEXT("OreZone="), z)) { auto& S = G->S; Story::Skip(); Story::Set(99); S.phase = z; for (int k = int(S.fieldsMade); k <= z; k++) MakeField(S, k); G->SyncRocks(); int i = 0; for (int k = 0; k < int(S.sites.size()); k++) if (S.sites[k].zone == z) { i = k; if (S.sites[k].radius > 13) break; } rock = G->SitePos(i); const FVector n = FVector(.70, -.45, .50).GetSafeNormal(); at = rock + n * (S.sites[i].radius * 100 + 3400); SScreen::Open = false; P->Mode = EMode::Flying; P->Target = i; S.phase = z; } }
	if (z < 0) return false; const FVector way[] = {rock - at, FVector(-.3, -.5, .05), FVector(.52, .24, .82), FVector(.15, -.96, -.24), FVector(.8, .5, 0), at - rock}; static const TCHAR* nm[] = {TEXT("rock"), TEXT("out"), TEXT("sun"), TEXT("ceres"), TEXT("back"), TEXT("behind")}; if (shot >= 6) { Snap(TEXT("end")); End(); return true; } P->SetActorLocation(at); P->Vel = FVector::ZeroVector; P->Look = way[shot].Rotation(); P->SetActorRotation(P->Look); t += Dt; if (t > (shot ? 3 : 7)) { Snap(FString::Printf(TEXT("z%d_%s"), z, nm[shot])); shot++; t = 0; } return true;
}
static bool HoldOn(const TCHAR* id) {  // press and keep pressing for two seconds
	static double from = -9; if (from > 0) { if (All - from < 2) return false; from = -9; if (Hnd == EHand::Touch) Touch(1, false, Tip[1]); return true; }
	if (Hnd == EHand::Touch) { const auto* h = SScreen::Where.Find(id); if (!h || All - Tapped < .5) return false; int W, H; Pc->GetViewportSize(W, H); Touch(1, true, FVector2D(h->X, h->Y) * (H / double(SScreen::High))); from = All; Tapped = All + 2; return false; }
	if (Choose(id)) { from = All; if (Hnd == EHand::Pad) HoldTill = All + 2; else MouseAt = All + 1.9; } return false;
}
static bool LatePlay(float Dt) {  // -OreFrom=191: ships and a named rock. 192: home from a flight to the claim, then the second yard and the Works. Everything pressed by hand
	static int from = -1, k = 0; static double at = 0; if (from == -1) { from = 0; FParse::Value(FCommandLine::Get(), TEXT("OreFrom="), from); if (from == 191 || from == 192) { LateState(0); auto& S = G->S; S.works[3] = {}; S.best.fill(0); if (from == 191) { for (int i = 0; i < 6 && i < int(S.sites.size()); i++) S.sites[i].heard = 4; S.cash = 1210000; S.know.fill(400); S.store[int(Item::Circuit)] = S.store[int(Item::Polymer)] = 20; } if (from == 192) { S.has[int(U::Works)] = false; for (int i = 0; i < NItems; i++) S.store[i] = 400; S.line = -1; S.works[0] = {}; } S.has[int(U::Works)] = true; } } if (from != 191 && from != 192) return false;
	auto& S = G->S; at += Dt; auto next = [&](const TCHAR* pic = nullptr) { if (pic) Snap(pic); k++; at = 0; Stuck = 0; Note(FString::Printf(TEXT("late step %d"), k)); }; auto go = [&](const TCHAR* id, const TCHAR* pic = nullptr) { if (at > .9 && Choose(id)) next(pic); }; auto must = [&](bool ok, const TCHAR* s, const TCHAR* pic = nullptr) { if (ok || at > 6) { Must(ok, s); next(pic); } }; auto stop = [&] { End(); return true; };
	static int Early = 0, run = 0; if (from == 191) { if (P->Mode == EMode::Docked && SScreen::Open && SScreen::Tab == PShop && SScreen::Try > 0 && !Owns(S, SScreen::Try) && !Bought::On() && FVector::Dist(P->GetActorLocation(), AOrePawn::Berth(SScreen::Try)) < 1000) Early = FMath::Max(Early, ++run); else run = 0; }
	if (from == 191) { if (P->Mode != EMode::Docked) { if (S.best[1] > 0 && k == 15) { static double won = 0; if (won == 0) { won = All; Must(S.attempt.named == 1, TEXT("the cut counts for the named rock")); Note(FString::Printf(TEXT("score %.1f best %.1f"), Score(S), S.best[1])); } if (All - won > 1.2 && All - won < 90) { Snap(TEXT("record")); won = All - 100; } if (All - won > 103) return stop(); } static double seen = 0; if (P->Near >= 0 && S.sites[P->Near].named == 1 && seen == 0) seen = All; if (seen > 0 && All - seen > 7) { seen = 1e9; Snap(TEXT("at_named")); } if (Stuck > 170) { Must(false, TEXT("no record in time")); return stop(); } return false; }
		switch (k) { case 0: if (at > 2) next(); break; case 1: go(TEXT("Workshop")); break; case 2: go(TEXT("wFleet")); break; case 3: go(TEXT("u Heron")); break; case 4: go(TEXT("Swap")); break; case 5: must(S.ship == 1 && P->Worn == 1 && S.fuel > TankCap(S) - .01, TEXT("the Heron came out, tank full"), TEXT("heron")); break; case 6: go(TEXT("u Auk")); break; case 7: if (at > 1.5) next(TEXT("auk_tried")); break; case 8: go(TEXT("Fit")); break; case 9: { static int p = 0; if (Bought::On()) { const double q[] = {1.2, 2.6, 3.8, 5.2}; if (p < 4 && Bought::At() > q[p]) { p++; Snap(FString::Printf(TEXT("auk_lands%d"), p)); } at = 0; } else if (at > 1.6) { Must(p == 4, TEXT("the shot of the Auk ran its length")); must(S.ship == 2 && P->Worn == 2 && !P->IsHidden(), TEXT("the Auk is bought and on the pad"), TEXT("auk")); } break; } case 10: { static int b = 0, v = 0; static double had = 0; static bool skipped = false; if (b == 4 && v < 7) {  // a survey is sold while the Tern is on the pad
				static const TCHAR* V[] = {TEXT("Market"), TEXT("mSurveys"), TEXT("Sell the survey"), nullptr, TEXT("Workshop"), TEXT("wFleet"), nullptr}; if (v == 3) { if (at > 1) { Must(S.cash > had + 100, TEXT("a survey is sold")); Snap(TEXT("survey_sold")); v++; at = 0; } } else if (v == 6) { v++; at = 0; } else if (at > .9) { if (v == 2) had = S.cash; if (Choose(V[v])) { v++; at = 0; } } break; } const int sh = 3 + b / 4; const TCHAR* nm = sh == 3 ? TEXT("tern") : TEXT("pelican"); if (b >= 8) { go(TEXT("u Wren")); break; }  // the Tern, then the Pelican: looked at first, then bought
				if (b % 4 == 0) { if (at > .9 && Choose(sh == 3 ? TEXT("u Tern") : TEXT("u Pelican"))) { b++; at = 0; } } else if (b % 4 == 1) { if (at > 1.5) { Must(!P->IsHidden() && P->Worn == sh && !Owns(S, sh) && FVector::Dist(P->GetActorLocation(), AOrePawn::Berth(sh)) > 1500, TEXT("she holds off beyond the pad until she is bought")); Must(Early < 2, TEXT("no ship stands on the pad before she is paid for, not for two frames")); Snap(FString(nm) + TEXT("_tried")); b++; at = 0; } } else if (b % 4 == 2) { if (at > .9 && Choose(TEXT("Fit"))) { b++; at = 0; } } else if (Bought::On()) { if (Bought::At() > 2 && sh == 4) { Must(!SScreen::Where.Contains(TEXT("Fit")), TEXT("no page over the shot")); Snap(TEXT("pelican_lands")); if (Hnd == EHand::Touch) Touch(1, !Finger[1], FVector2D(400, 300)); else { Key(Hnd == EHand::Pad ? EKeys::Gamepad_FaceButton_Bottom : EKeys::Escape, true); } Tapped = All; skipped = true; } at = 0; } else if (Hnd == EHand::Touch && Finger[1]) { if (at > .5) Touch(1, false, Tip[1]); } else if (at > 2.5) { if (sh == 4) Must(SScreen::Open && SScreen::Tab == PShop, TEXT("a second tap on the shot presses nothing under it")); if (sh == 4) Must(skipped, TEXT("one press skips the shot")); Must(!P->IsHidden() && !P->FreeCam && S.ship == sh && P->Worn == sh && Owns(S, sh), TEXT("is bought and on the pad")); Snap(nm); b++; at = 0; } break; } case 11: go(TEXT("Swap")); break; case 12: must(S.ship == 0 && P->Worn == 0, TEXT("the Wren came back out")); break;
			case 13: { static int q = 0; static const TCHAR* Q[] = {TEXT("Chart"), TEXT("Named rocks"), TEXT("n fridge"), TEXT("Try it")}; if (q < 4) { if (at > .9 && Choose(Q[q])) { q++; at = 0; } } else must(S.attempt.named == 1 && P->Target >= 0 && S.sites[P->Target].named == 1, TEXT("the named rock is out and is the target"), TEXT("tried")); break; } case 14: S.attempt.clean = .88 * S.attempt.tonnes;  /* one clean cut short of the mark */ go(TEXT("Fly there")); break; default: if (at > 8) { Must(false, TEXT("the ship did not leave")); return stop(); } } return true; }
	if (P->Mode != EMode::Docked) { static double out = 0; static int asked = 0; out += Dt; if (P->Mode == EMode::Flying && k == 1 && out > 4 + asked * 5) { const bool dock = !(asked++ & 1); Do(dock ? EAct::Use : EAct::Home, true); Tapped = All; Note(dock ? TEXT("dock, please") : TEXT("home, please")); } else if (Hnd == EHand::Touch && Finger[1] && All - Tapped > .2) Touch(1, false, Tip[1]); at = 0; if (Stuck > 120) { Must(false, TEXT("did not get home")); return stop(); } return true; }
	switch (k) { case 0: if (Story::Claim()) next(); else if (at > 2.5) go(TEXT("Launch")); break; case 1: if (Story::Claim()) { Must(true, TEXT("the form came once the ship was home")); next(); } else if (at > 90) { Must(false, TEXT("no form")); return stop(); } break; case 2: if (at > 6) next(TEXT("claim_1")); break; case 3: go(TEXT("Go on")); break; case 4: if (Story::Asked()) next(); else if (at > 2.5 && Choose(TEXT("Go on"))) at = 0; break; case 5: go(TEXT("name 2")); break; case 6: if (at > 1.2) next(TEXT("claim_2")); break; case 7: go(TEXT("Sign it")); break; case 8: if (at > 1.5) { Must(S.water == 0, TEXT("a short press does not sign")); next(); } break; case 9: if (HoldOn(TEXT("Sign it"))) next(); break; case 10: must(S.water == 2 && S.waterAt >= 0, TEXT("signed for the second name"), TEXT("claim_3")); break; case 11: if (at > 2) go(TEXT("Back to the yard")); break; case 12: must(!Story::Claim() && !P->FreeCam, TEXT("back in the yard"), TEXT("after")); break;
		case 13: { static int q = 0; static const TCHAR* Pq[] = {TEXT("Workshop"), TEXT("wFactory"), TEXT("u Second yard"), TEXT("Choose what it makes"), TEXT("Set the line")}, *Kq[] = {TEXT("Deck"), TEXT("cat Second yard"), TEXT("Set the line")}; const bool walk = Hnd == EHand::Pad; const TCHAR** Q = walk ? Pq : Kq;  /* two ways to the same page */ if (q < (walk ? 5 : 3)) { if (at > .9 && Choose(Q[q])) { q++; at = 0; } } else must(S.line >= 0, TEXT("the second yard is making something"), TEXT("line")); break; }
		case 14: go(TEXT("Works")); break; case 15: go(TEXT("p Vesta Tether")); break; case 16: go(TEXT("Deliver")); break; case 17: must(WorkReady(S, 1), TEXT("the braid took it all, strand by strand"), TEXT("delivered")); break; case 18: go(TEXT("Raise the stage")); break; case 19: must(S.works[1].stage == 2, TEXT("the stage is raised"), TEXT("raised")); break; default: return stop(); } return true;
}
#include "FactoryRun.inl"
#include "Earned.inl"
// Isolated equipment fixture. Use the same keyboard, pad and touch events as flight.
static bool CheckSupplies() {
    static int step = -1, taps = 0;
    static double next = 0;
    auto& s = G->S;
    if (step < 0) {
        if (!P->bCrack || P->Crack.soundings < 2 || Story::On()) return false;
        Idle();
        for (auto item : Supplies) s.store[int(item)] = 1;
        s.toolHeat = .6;
        s.hull = .5;
        s.hold[int(Item::Ice)] = 1;
        P->Crack.strain = .45;
        step = 0;
        next = All + .4;
    }
    if (All < next) return true;
    next = All + .42;
    Idle();
    if (++taps > 32) { Must(false, TEXT("Supply selector timed out")); End(); return true; }
    static const int order[] = {0, 1, 4, 5, 3, 2};
    static const FKey digits[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six};
    if (step == 6) {
        for (auto item : Supplies) Must(s.store[int(item)] == 0, TEXT("One supply spent"));
        Must(s.foam > 0 && s.hull > .8 && P->Relief, TEXT("Foam, patch and relief active"));
        End();
        return true;
    }
    const int i = order[step];
    if (s.store[int(Supplies[i])] < 1) {
        if (i == 1) Must(P->Crack.prime == Prime::Cryo && s.toolHeat == 0, TEXT("Coolant primed the seam"));
        if (i == 4) Snap(TEXT("foam_cryo"));
        if (i == 5) { Must(P->Crack.prime == Prime::Resonant, TEXT("Round primed the seam")); Snap(TEXT("resonant")); }
        ++step;
        return true;
    }
    Tapped = All;
    if (Hnd == EHand::Touch) Glass(EAct(int(EAct::One) + i), true);
    else if (Hnd == EHand::Keys) Key(digits[i], true);
    else {
        if (P->SupplySlot == 4) Snap(TEXT("pad_foam"));
        Key(P->SupplySlot == i ? EKeys::Gamepad_FaceButton_Bottom : EKeys::Gamepad_DPad_Left, true);
    }
    return true;
}

void RunDrive(float Dt) {
 static const bool own = FParse::Param(FCommandLine::Get(), TEXT("OreOwnYard"));
 static const bool earned = FParse::Param(FCommandLine::Get(), TEXT("OreEarned"));
	if (!Live || !G.IsValid() || !P.IsValid()) return;
	WallFrames(false);
	{ static const float idle = [] { float s = 0; FParse::Value(FCommandLine::Get(), TEXT("OreIdle="), s); return s; }(); static const double from = FPlatformTime::Seconds(); if (FPlatformTime::Seconds() - from < idle) return; }  /* test: sit still first, and hear what is said */ if (Film::On()) { static double sat = 0; static float after = -1; if (after < 0) { after = 0; FParse::Value(FCommandLine::Get(), TEXT("OreSkipFilm="), after); } sat += Dt; if (static bool took = false; !took && sat > 4) { took = true; Snap(TEXT("film")); } if (after > 0 && sat > after) { static bool down = false; down = !down; if (Hnd == EHand::Touch) Touch(1, down, FVector2D(900, 500)); else Key(Hnd == EHand::Pad ? EKeys::Gamepad_FaceButton_Bottom : Film::Playing_() ? EKeys::SpaceBar : EKeys::Enter, down); if (!down) { Note(FString::Printf(TEXT("film skipped by hand after %.0f s"), sat)); sat = FParse::Param(FCommandLine::Get(), TEXT("OreSkipAll")) ? 0 : -1e9; } } return; }
	if (Story::Beat() < 0 && Story::At() < 100 && Story::Far()) { static bool said = false; if (!said) { said = true; Must(false, TEXT("Rosa's jobs under the sky near the Earth")); } } if (Places(Dt)) return; All += Dt; T += Dt; auto& S = G->S; {  /* where the time goes, every five seconds: this game's own code, handing the picture over, the graphics chip */ static double g1 = 0, r1 = 0, c1 = 0, at = 0; static int n = 0; g1 += FPlatformTime::ToMilliseconds(GGameThreadTime); r1 += FPlatformTime::ToMilliseconds(GRenderThreadTime); c1 += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); n++; static const bool each = FParse::Param(FCommandLine::Get(), TEXT("OreTime")); if (each && FApp::GetDeltaTime() > .040 && All > 3) Note(FString::Printf(TEXT("stutter %.0f ms: game %.1f, render %.1f, gpu %.1f, at %.2f, mode %d tab %d"), FApp::GetDeltaTime() * 1000, FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), All, int(P->Mode), SScreen::Tab)); if (All - at > 5) { static const bool say = FParse::Param(FCommandLine::Get(), TEXT("OreTime")); if (say) Note(FString::Printf(TEXT("time: game %.1f, render %.1f, gpu %.1f ms, mode %d tab %d"), g1 / n, r1 / n, c1 / n, int(P->Mode), SScreen::Tab)); at = All; g1 = r1 = c1 = 0; n = 0; static int shots = 0; if (say && FParse::Param(FCommandLine::Get(), TEXT("OreProfile")) && (++shots == 4 || shots == 9)) { GEngine->Exec(G->GetWorld(), TEXT("r.ProfileGPU.ShowUI 0")); GEngine->Exec(G->GetWorld(), TEXT("ProfileGPU")); } } } { static float every = -1, gap = 0; static int in = -1; if (every < 0) { every = 0; FParse::Value(FCommandLine::Get(), TEXT("OreEvery="), every); FParse::Value(FCommandLine::Get(), TEXT("OreIn="), in); } if (every > 0 && Story::Beat() == in && (gap += Dt) >= every) { gap = 0; Snap(TEXT("run")); } } if (All > 3) { Ms.Add(Dt * 1000); if (Dt > Worst) { Worst = Dt; } if (Dt > .12) Note(FString::Printf(TEXT("slow frame, %.0f ms, beat %d"), Dt * 1000, Story::Beat())); } if (!Quit.IsEmpty()) { if (Story::On()) Story::Skip(); if (Hnd == EHand::Pad && !Input::Focus()) { Key(EKeys::Gamepad_DPad_Down, true); return; } for (auto& k : TArray<FName>{EKeys::Gamepad_DPad_Down.GetFName()}) if (Keys.FindRef(k)) Key(FKey(k), false); if (Hnd == EHand::Touch && All < 1) Touch(1, FMath::Fmod(All, .4) < .2, FVector2D(5, 5)); if (All > 2 && Pages(Dt)) End(); return; }
	if (static const bool steps = FParse::Param(FCommandLine::Get(), TEXT("OreSteps")); steps && Peek > 0) { Peek--; Note(FString::Printf(TEXT("hand %d walk %d point %.0f %.0f tap %d held %d tab %d"), int(Input::Hand()), int(Input::Focus()), Input::Point().X, Input::Point().Y, int(Input::Click()), int(Input::Held()), SScreen::Tab)); }
	if (static int held = 0; MouseAt > 0 && (held++, All - MouseAt > .08 && held > 3)) { held = 0; MouseAt = -9; Mouse(FVector2f(0, 0), 2); }
	if (G->Title) { if (All > 2) Choose(TEXT("Continue")); return; }
	if (static const bool late = FParse::Param(FCommandLine::Get(), TEXT("OreLate")); late) S.has[int(U::PairedBeam)] = true;
	const int b = Story::Beat(), j = Story::At(); if (b != Beat || j != JobWas) { Note(FString::Printf(TEXT("beat %d job %d"), b, j)); Beat = b; JobWas = j; T = 0; Stuck = 0; Idle(); if ((b >= 0 && b > Last) || (b < 0 && j + 100 > Last)) { Must(true, TEXT("this part played through")); End(); } return; } Stuck += Dt; for (double x : {1.5, 5.}) if (T >= x && T - Dt < x) Snap(FString::Printf(TEXT("b%d_j%d_%d"), b, j, int(x))); if (static double let = -99; P->LetTime != let && G->Clock - P->LetTime > 2.2 && P->LetTime > 0) { let = P->LetTime; Snap(TEXT("split")); } if (static double said = 0; P->bCrack && All - said > 8) { said = All; if (P->Crack.twin) Note(FString::Printf(TEXT("second arm %.2f, rest %d, slabs %d of %d clean"), P->Crack.strain2, int(P->Crack.rest), S.slabs, S.clean)); Note(FString::Printf(TEXT("strain %.2f of %.2f, tool %.2f, off %.0f, speed %.0f"), P->Crack.strain, P->Crack.est, S.toolHeat, P->HotRock >= 0 ? FVector::Dist(P->Aim, G->Rocks[P->HotRock].Mesh->GetComponentTransform().TransformPosition(P->HotLocal)) : -1, P->Vel.Size())); } if (Stuck > (j >= 15 && b < 0 ? 300 : 150)) { Must(false, *FString::Printf(TEXT("stuck at beat %d job %d"), b, j)); Snap(TEXT("stuck")); End(); return; }
	static double tap0 = 0; static uint64 tapF = 0; if (tap0 != Tapped) { tap0 = Tapped; tapF = GFrameCounter; }  // a press lasts three frames at least, or a slow frame swallows it
	if (All - Tapped > .12 && All > HoldTill && GFrameCounter > tapF + 3) for (auto& k : Keys) if (k.Value && k.Key != EKeys::W.GetFName() && k.Key != EKeys::S.GetFName() && k.Key != EKeys::LeftMouseButton.GetFName() && k.Key != EKeys::C.GetFName() && k.Key != EKeys::RightMouseButton.GetFName() && k.Key != EKeys::X.GetFName() && k.Key != EKeys::Gamepad_RightTrigger.GetFName() && k.Key != EKeys::Gamepad_LeftTrigger.GetFName() && k.Key != EKeys::Gamepad_LeftThumbstick.GetFName()) { k.Value = false; Pc->InputKey(FInputKeyEventArgs::CreateSimulated(FKey(k.Key), IE_Released, 0.f)); }
	if (static const bool supplies = FParse::Param(FCommandLine::Get(), TEXT("OreSupplyCheck")); supplies && CheckSupplies()) return;
	if (LatePlay(Dt)) return;
	if (Story::Card()) { if (b >= 20 && T > 2.5) Choose(b == 22 ? TEXT("Go to Ceres") : TEXT("Go on")); return; } static bool holding = false; if (P->Mode == EMode::Docked) { holding = false; if (Finger[1] && !G->Paused && All - FlewAt < 1) { Touch(1, false, Tip[1]); return; } if (T < 2 || All - FlewAt < 1.5) return; static int step = 0, forJob = -1; if (forJob != j) { forJob = j; step = 0; } auto seq = [&](std::initializer_list<const TCHAR*> s) { if (step < int(s.size())) { if (Choose(*(s.begin() + step))) step++; } else if (T > 8) step = 0; };
		// Exercise the actual correspondence buttons, including the receipt.
  static const bool investigate = FParse::Param(FCommandLine::Get(), TEXT("OreInquiry"));
  static const bool reverse = FParse::Param(FCommandLine::Get(), TEXT("OreReverse"));
  static int part = 0, file = -1;
  static double wait = 0;
  if (investigate && j == 100) {
   static int formStep = 0;
   static double pauseUntil = 0;
   if (All < pauseUntil) return;
   static double readingSince = -1;
   if (formStep >= 4) {
    if (readingSince < 0) readingSince = All;
    if (All - readingSince > 20) { Must(false,TEXT("signed claim correspondence round trip timed out")); End(); return; }
   }
   switch (formStep) {
    case 0:
     if (Story::Claim() && Story::Asked()) {
      Snap(TEXT("registry"));
      ++formStep;
      pauseUntil = All + 1;
     }
     break;
    case 1:
     if (Choose(reverse ? TEXT("name 3") : TEXT("name 1"))) {
      ++formStep;
      pauseUntil = All + 1;
     }
     break;
    case 2:
     if (HoldOn(TEXT("Sign it"))) {
      Must(S.water == (reverse ? 3 : 1), TEXT("claim filed with chosen holder"));
      Must(inquiry::Received(S, 3) && *inquiry::After(S), TEXT("final report and holder response available"));
      ++formStep;
      pauseUntil = All + 2;
     }
     break;
    case 3:
     if (Choose(TEXT("Back to the yard"))) {
      ++formStep;
      pauseUntil = All + 2;
     }
     break;
    case 4:
     // A queued press can miss a moving row during the closing fade.
     // Verify both screen transitions before recording a successful run.
     if (SScreen::Where.Contains(TEXT("leadBack"))) {
      Must(true,TEXT("signed claim correspondence opens"));
      Snap(TEXT("outcome"));
      ++formStep;
      pauseUntil = All + 1;
     } else if (SScreen::Where.Contains(TEXT("leadOpen")) && Choose(TEXT("leadOpen"))) {
      pauseUntil = All + 1;
     }
     break;
    default:
     if (SScreen::Where.Contains(TEXT("leadBack"))) {
      if (Choose(TEXT("leadBack"))) pauseUntil = All + 1;
     } else if (SScreen::Where.Contains(TEXT("leadOpen"))) {
      if (earned) {
       if (FParse::Param(FCommandLine::Get(),TEXT("OreUnassisted")))
        Must(!S.receivedAid && !S.rescues,TEXT("no emergency fuel, ore top-ups or rescues"));
       if (own) {
        Must(FullOrders == (1 << NPhases)-1,TEXT("all four full orders supplied without sharing"));
        std::array<double,NItems> bill{};
        for (const auto& phase : Phases) for (auto q : phase.need) bill[int(q.item)] += q.n;
        for (auto q : SailNeed(0)) bill[int(q.item)] += q.n;
        for (int i = 0; i < NItems; ++i) if (bill[i] > 0)
         Must(S.made[i] >= bill[i],*FString::Printf(TEXT("produced %.1f of %.1f %s"),S.made[i],bill[i],*Str(Items[i].name)));
        Note(FString::Printf(TEXT("releases %d clean %d burst %d"),S.cracks,S.clean,S.bursts));
       }
       Must(!Bad && S.phase == NPhases && S.sails && !S.outposts.empty() && S.water, TEXT("earned campaign complete"));
       Note(FString::Printf(TEXT("finished in %d trips with %d clean splits, %.0f cr and %.0f owing"), S.book.trips, S.clean, S.cash, S.lien));
      }
      End();
     }
     break;
   }
   return;
  }
  const int lead = inquiry::Current(j);
  if (investigate && lead >= 0 && j <= 20 && (!S.inquiry[lead] || part)) {
   if (file != lead) {
    file = lead; part = 0;
    if (file > 0 && S.inquiry[file - 1])
     Must(inquiry::Received(S, file - 1), TEXT("freight reply arrived"));
   }
   const int way = 1 + ((file + int(reverse)) % 2);
   if (All < wait) return;
   if (part == 0 && SScreen::Tab != PHome) { Choose(TEXT("Yard 3")); return; }
   if (part == 1 || part == 3) {
    Snap(part == 1 ? TEXT("question") : TEXT("answer"));
    if (part == 3) {
     Must(S.inquiry[file] == way, TEXT("investigation answer recorded"));
     // Sell correspondence rewards before planning. No gifted parts go into the builds.
     if (own && reverse && file < 3) {
      constexpr Item rewards[] = {Item::Circuit, Item::Motor, Item::Magnet};
      Sell(S,rewards[file],file == 2 ? 4 : 2);
     }
    }
    ++part; wait = All + .6; return;
   }
   if (Choose(part == 0 ? TEXT("leadOpen") : part == 2 ? (way == 1 ? TEXT("leadA") : TEXT("leadB")) : TEXT("leadBack"))) {
    part = part == 4 ? 0 : part + 1; wait = All + .6;
   }
   return;
  }
#if WITH_EDITOR
  static const bool factory = FParse::Param(FCommandLine::Get(), TEXT("OreFactory"));
  if (factory && !earned) { Must(false, TEXT("Factory requires OreEarned")); End(); return; }
  if (factory && (j == 8 || j == 12 || j == 13 || j == 14 || j == 16 || j == 17 || j == 20)) {
   static factorytest::Bot bot{{"factory", .045, 4, true, true, false}, State{}};
   static int done = -1;
   if (done == j && j == 16 && S.outposts.empty() &&
       (S.store[int(Item::Frame)] < 3 || S.store[int(Item::Motor)] < 1 || S.cash < RigCost)) {
    Must(false, TEXT("rig parts or cash lost during deployment")); End(); return;
   }
   if (done != j) {
    bot.orderJob = j;
    const int start = bot.sorties;
    // Simulate only the repeated material runs. Keep one continuous state
    // and return to the player's ship for the story flights and the rig.
    const int ship = S.ship;
    std::swap(bot.s, S);
    while (!bot.finished() && bot.sorties - start < 800) {
     bot.sortie();
     bot.dock();
    }
    if (bot.s.ship != ship) ob::Swap(bot.s, ship);
    const bool complete = bot.finished();
    std::swap(bot.s, S);
    Note(FString::Printf(TEXT("factory job %d, %d runs, %.2f h total, %.0f cr, %d machines"), j, bot.sorties - start, bot.t, S.cash, int(S.yard.size())));
    if (!complete) { Must(false, TEXT("factory stalled")); End(); return; }
    G->SyncRocks(); G->SyncYard(); G->SyncRigs();
    done = j;
    return;
   }
   if (j == 16) {
    if (S.outposts.empty()) {
     const int site = RigRun(S);
     if (site < 0) { Must(false, TEXT("no rig site")); End(); return; }
     P->Target = site; P->Launch();
    }
   } else if (j == 12) seq({TEXT("Awning"), TEXT("Send the sail")});
   else if (j != 13) seq({TEXT("Charter"), TEXT("cTo build"), TEXT("Finish the works")});
   return;
  }
#endif
  if (earned && j >= 3 && j <= 20) {
   if (!EarnedDock(j)) {
    if (step == 2 && j != 12) Snap(TEXT("share"));
    if (j == 12) seq({TEXT("Awning"), TEXT("Send the sail")});
    else if (own) seq({TEXT("Charter"), TEXT("cTo build"), TEXT("Finish the works")});
    else seq({TEXT("Charter"), TEXT("cShare"), TEXT("Share build")});
   }
   return;
  }
  // Isolated correspondence fixture. Never furnish parts in the earned run.
  if (static const bool checkBacker = FParse::Param(FCommandLine::Get(), TEXT("OreBackerCheck")); checkBacker && !earned) {
   static int stage = 0;
   static double again = 0;
   if (All < again) return;
   if (stage == 0) {
    Story::Set(99);
   }
   static int entered = -1;
   const bool firstVisit = entered != stage;
   entered = stage;
   if (stage == 2 && firstVisit) Snap(TEXT("offers"));
   if (stage == 3 && firstVisit) {
    Must(S.bargains[2] == 1 && G->Rocks.Num() == int(S.sites.size()), TEXT("Kent charted a live rock"));
    for (const auto& billItem : Phases[0].need) if (billItem.n > 0) S.store[int(billItem.item)] += billItem.n;
    for (int k=0;k<4;k++) if (Phases[0].need[k].n > 0) Give(S,k,Phases[0].need[k].n);
    Must(Advance(S),TEXT("Beacon line opens charters"));
    G->SyncRocks();
   }
   if (stage == 5 && firstVisit) Snap(TEXT("backers"));
   if (stage == 6 && firstVisit) Must(!S.backer,TEXT("Review leaves charter unsigned"));
   if (stage == 7) {
    Snap(TEXT("signed"));
    Must(S.backer == 2 && !S.water,TEXT("Cooperative charter leaves claim open"));
    End();
    return;
   }
   static const TCHAR* actions[] = {TEXT("Yard 3"),TEXT("leadOpen"),TEXT("offer2"),TEXT("Charter"),TEXT("cBacker"),TEXT("sign1"),TEXT("sign1")};
   if (Choose(actions[stage])) { ++stage; again = All + .8; Stuck = 0; }
   return;
  }
  // Start at job six and aim the placement cursor along the retort edge.
  if (static const bool yard = FParse::Param(FCommandLine::Get(), TEXT("OreYardCheck")); yard && j == 6) {
    static double start = -1;
    if (step < 3) {
      S.cash = 25000;
      SScreen::Pan = FVector2D((2.1 - YardW / 2.) * Cell, (9.1 - YardH / 2.) * Cell);
      seq({TEXT("Deck"), TEXT("cat Refine"), TEXT("build Smelter")});
    } else {
      if (start < 0) start = All;
      const double elapsed = All - start;
      if (Hnd == EHand::Keys) {
        FVector2D q; int vw,vh; Pc->GetViewportSize(vw,vh);
        if (Pc->ProjectWorldLocationToScreen(FVector((3.5 - YardW / 2.) * Cell, (9.5 - YardH / 2.) * Cell, 0), q))
          Mouse(FVector2f(q.X,q.Y) * SScreen::High / vh, 0);
      }
      static bool taken = false;
      if (!taken && elapsed > 1.5) {
        taken = true;
        Must(S.yard.size() == 6 && S.cash == 25000, TEXT("Preview costs nothing"));
        Snap(TEXT("yard_preview"));
      }
      if (elapsed > 3) End();
    }
    return;
  }
  // Exercise the first workshop visit before providing the purchase materials.
  static const bool shopCheck = FParse::Param(FCommandLine::Get(), TEXT("OreShopCheck"));
  static const bool buy = shopCheck || FParse::Param(FCommandLine::Get(), TEXT("OreBuy"));
  static int at = 0;
  if (buy && at < 11) {
   static const TCHAR* Q[] = {TEXT("Workshop"), TEXT("wFleet"), TEXT("u Long slip"), TEXT("u Wren"),
    TEXT("u Heron"), TEXT("Fit"), TEXT("u Wren"), TEXT("Swap"), TEXT("u Heron"), TEXT("Swap"), TEXT("Yard 3")};
   static double gap = 0;
   gap += Dt;
   if (at == 4) {
    S.has[int(U::Fabrication)] = true;
    S.cash = FMath::Max(S.cash, 70000.);
    S.store[int(Item::Frame)] = FMath::Max(S.store[int(Item::Frame)], 4.);
   }
   if (gap >= 1.6 && Choose(Q[at])) {
    Snap(FString::Printf(TEXT("buy%d"), at));
    if (at == 8) Must(S.ship == 0, TEXT("the Wren came back out"));
    if (at == 10) Must(S.ship == 1 && P->Worn == 1 && S.has[int(U::Heron)], TEXT("the Heron is bought and on the pad"));
    gap = 0;
    at++;
    Stuck = 0;
   }
   return;
  }
  if (shopCheck) {
   static double next = 0;
   if (at < 13) {
    if (All > next && Choose(at == 11 ? TEXT("Market") : TEXT("mBuy"))) { at++; next = All + 1; }
    return;
   }
   if (All < next) return;
   // Compare rendered row centres every frame, including the tick after a wheel event.
   static int frame = 0;
   static float edge = 0;
   static bool stable = true;
   // A carried market selection can start the list midway down.
   // Identify the two ends by row order, even when one is clipped.
   const TPair<FString, FVector2f>* first = nullptr;
   const TPair<FString, FVector2f>* last = nullptr;
   for (const auto& row : SScreen::Where) if (row.Key.StartsWith(TEXT("b "))) {
    if (!first || row.Value.Y < first->Value.Y) first = &row;
    if (!last || row.Value.Y > last->Value.Y) last = &row;
   }
   if (!first || !last) { Must(false, TEXT("purchase rows visible")); End(); return; }
   const auto* centre = &first->Value;
   const int half = 4 * (NItems + 6), tick = frame % half;
   const bool down = frame < half;
   if (tick == half - 16) { edge = centre->Y; Snap(down ? TEXT("buy_bottom") : TEXT("buy_top")); }
   if (tick >= half - 16) stable &= FMath::Abs(centre->Y - edge) < .5f;
   if (tick == half - 1) {
    Must(stable, down ? TEXT("purchase list stays at bottom") : TEXT("purchase list stays at top"));
    Must(!SScreen::Hid.Contains(down ? last->Key : first->Key) &&
         SScreen::Hid.Contains(down ? first->Key : last->Key), TEXT("wheel reached the requested edge"));
    stable = true;
    if (!down) { End(); return; }
   }
   for (const auto& row : SScreen::Where) if (row.Key.StartsWith(TEXT("b ")) && !SScreen::Hid.Contains(row.Key)) {
    Mouse(row.Value, 0); break;
   }
   Key(down ? EKeys::MouseScrollDown : EKeys::MouseScrollUp, tick % 4 == 0);
   frame++;
   return;
  }
		switch (j) { case 0: case 1: seq({TEXT("Launch")}); break; case 9: case 10: case 15: case 18: case 19: seq({TEXT("Yard 3"), TEXT("Launch")}); break; case 11: break;
			case 12: { static bool gave = false; if (!gave) { gave = true; for (auto q : SailNeed(S.sails)) if (q.n > 0) S.store[int(q.item)] += q.n; Note(TEXT("given the parts for a sail")); } seq({TEXT("Awning"), TEXT("Deliver"), TEXT("Send the sail")}); break; }
			case 13: { S.store[int(Item::Circuit)] = FMath::Max(S.store[int(Item::Circuit)], 6.); S.store[int(Item::Frame)] = FMath::Max(S.store[int(Item::Frame)], 6.); if (!Has(S, U::Netting)) { S.store[int(Item::Steel)] = FMath::Max(S.store[int(Item::Steel)], 3.); static double nets = 0; static int k = 0; nets += Dt; static const TCHAR* Q[] = {TEXT("Workshop"), TEXT("wDefence"), TEXT("u Debris nets"), TEXT("Fit")}; if (nets > 1.4 && Choose(Q[k % 4])) { nets = 0; k++; } break; } if (step < 4) seq({TEXT("Workshop"), TEXT("wDefence"), TEXT("u Watch posts"), TEXT("Fit")}); else if (step < 7) seq({TEXT("Workshop"), TEXT("wDefence"), TEXT("u Watch posts"), TEXT("Fit"), TEXT("Deck"), TEXT("cat Defend"), TEXT("build Watch post")}); else { static double w = 0; w += Dt; if (Hnd == EHand::Touch) { if (w > .8) Choose(TEXT("Place")); } else if (Hnd == EHand::Pad) { if (w > .8) { w = 0; Key(EKeys::Gamepad_FaceButton_Bottom, true); } } else if (w > .8) { w = 0; for (int x = 0; x < YardW; x++) for (int y = 0; y < YardH; y++) if (!CanPlace(S, M::Watch, x, y, 0)) { FVector2D q; int vw, vh; Pc->GetViewportSize(vw, vh); if (Pc->ProjectWorldLocationToScreen(FVector((x + .5 - YardW / 2.) * Cell, (y + .5 - YardH / 2.) * Cell, 0), q) && q.X > vw * .25 && q.X < vw * .75 && q.Y > vh * .3 && q.Y < vh * .7) { const FVector2f to = FVector2f(q.X, q.Y) * SScreen::High / vh; static bool there = false; there = !there; Mouse(to, there ? 0 : 1); if (!there) MouseAt = All; x = YardW; break; } } } } break; }
			case 8: case 14: case 17: case 20: { static int gave = -1; if (gave != j) { gave = j; for (auto q : Phases[S.phase].need) if (q.n > 0) S.store[int(q.item)] += q.n; Note(TEXT("given the parts for the works")); } seq({TEXT("Charter"), TEXT("Deliver"), TEXT("Finish the works")}); break; }
			case 16: { S.has[int(U::Outposts)] = true; S.store[int(Item::Frame)] = FMath::Max(S.store[int(Item::Frame)], 3.); S.store[int(Item::Motor)] = FMath::Max(S.store[int(Item::Motor)], 1.); S.cash = FMath::Max(S.cash, 60000.); if (S.sites[P->Target].mark) for (int k = 0; k < int(S.sites.size()); k++) if (!S.sites[k].mark && S.sites[k].zone == 0 && Rocks[int(S.sites[k].rock)].spin == 0) { P->Target = k; break; } seq({TEXT("Yard 3"), TEXT("Launch")}); break; } case 3: if (S.store[1] + S.store[2] + S.store[3] + S.store[4] < .1) { S.store[2] = 4; Note(TEXT("given ore to sell, this part starts after the first haul")); } seq({TEXT("Market"), TEXT("Sell all common ore")}); break; case 4: if (S.cash < 6000) { Note(TEXT("short of money for the saw, given the rest")); S.cash = 6500; } seq({TEXT("Workshop"), TEXT("u Trim saw"), TEXT("Fit")}); break; case 5: if (!Has(S, U::Smelting) && (S.store[int(Item::IronOre)] < 4 || S.cash < 9000)) {
    S.store[int(Item::IronOre)] = FMath::Max(4., S.store[int(Item::IronOre)]);
    S.cash = FMath::Max(S.cash, 9000.);
    Note(TEXT("given only the missing cost of the plans"));
   } seq({TEXT("Workshop"), TEXT("wFactory"), TEXT("u Smelting"), TEXT("Fit")}); break; case 6: { static bool put = false; if (step < 3) seq({TEXT("Deck"), TEXT("cat Refine"), TEXT("build Smelter")}); else if (!put) { int fx = -1, fy = 0; for (int x = 0; x < YardW - 3 && fx < 0; x++) for (int y = 1; y < YardH - 1; y++) if (fx < 0 && !CanPlace(S, M::Smelter, x, y, 0) && Joins(S, M::Smelter, x, y, 0)) { fx = x; fy = y; } FVector2D q; int vw, vh; Pc->GetViewportSize(vw, vh); if (Pc->ProjectWorldLocationToScreen(FVector((fx + 1.5 - YardW / 2.) * Cell, (fy + .5 - YardH / 2.) * Cell, 0), q)) { if (Hnd == EHand::Keys) { static double since = 0; const FVector2f to = FVector2f(q.X, q.Y) * SScreen::High / vh; if (since == 0) since = All; else if (All - since > 1.2) { Mouse(to, 1); MouseAt = All; put = true; } else if (All - since > .5) Mouse(to, 0); } else if (Hnd == EHand::Touch) { if (!Finger[1]) { Touch(1, true, q + FVector2D(0, 34. * vh / SScreen::High)); Tapped = All; } else if (All - Tapped > .3) { Touch(1, false, Tip[1]); put = true; step = 3; } } else if (All - Tapped > .8) { Tapped = All; Key(EKeys::Gamepad_FaceButton_Bottom, true); put = true; } } T = 3; } else if (T > 4.2) { if (step == 3 && Hnd == EHand::Touch) { if (Choose(TEXT("Place"))) { step = 4; T = 3; } } else { int r = -1; for (int i = 0; i < NRecipes; i++) if (Recipes[i].out == Item::Steel && !Recipes[i].alt) { r = i; break; } if (Choose(*FString::Printf(TEXT("make %d"), r))) T = -6; } } break; } case 7: break; default: if (T > 5) { Must(true, TEXT("first hours played through")); End(); } } return; }
	// -OreSwap: put one thing down and pick another up, mid-cut and between
	{ static const bool swap = FParse::Param(FCommandLine::Get(), TEXT("OreSwap")); static const EHand first = Hnd; static double at = 0; static int n = 0; if (swap && P->Mode == EMode::Flying && All - at > (P->bCrack ? 2.5 : 9)) { at = All; Idle(); holding = false; Hnd = Hnd == EHand::Pad ? first : EHand::Pad; if (n++ < 40) Note(FString::Printf(TEXT("now holding %s, crack %d, strain %.2f"), Hnd == EHand::Pad ? TEXT("pad") : TEXT("the other"), int(P->bCrack), P->Crack.strain)); return; } }
	// in flight: do what the prompt says
	FlewAt = All; static EMode mode = EMode::Docked; if (mode != P->Mode) { mode = P->Mode; Note(FString::Printf(TEXT("mode %d fuel %.2f near %d hold %.1f"), int(mode), S.fuel, P->Near, Load(S))); } FStep s = P->Next();
 if (earned && b < 0 && P->Mode == EMode::Flying) {
  static double cargo = -1;
  // Boil-off decreases weight every frame. Only a catch advances the trip.
  if (Load(S) > cargo + .01 || Load(S) < cargo - 1.) { cargo = Load(S); Stuck = 0; }
  if (Stuck > 27 && j >= 3 && s.Act == EAct::Sound && !P->bCrack && Load(S) < .1) {
   // Approach a different face if the centre has been cut away.
   if (FMath::Fmod(Stuck, 10.) < .8) { Move(.45f); return; }
  }
  if (Stuck > 30 && FMath::Fmod(Stuck, 10.) < Dt) Note(FString::Printf(TEXT("prompt %s cargo %.1f knocks %d"), *s.Text, Load(S), P->Crack.soundings));
  if (Stuck > 38 && j >= 3 && !P->Heating && s.Act != EAct::Use && s.Act != EAct::Rig &&
      (Load(S) > 0 || (own && S.queueOrder))) {
   Idle(); holding = false; Tap(EAct::Home); return;
  }
 }
 if (earned && P->Mode == EMode::Flying && P->Near >= 0 && S.sites[P->Near].tonnes < 1 && !P->bCrack && s.Act == EAct::Chart)
  s = {EAct::Home, TEXT("Fly home"), false};
 if (P->Mode != EMode::Flying) return; FVector at = P->Near >= 0 || Story::On() ? G->Rocks[FMath::Max(0, Story::On() ? 0 : P->Near)].Mesh->GetComponentLocation() : P->GetActorLocation() + P->Fore() * 1e4; const double dist = FVector::Dist(at, P->GetActorLocation()), skin = P->Near >= 0 ? S.sites[P->Near].radius * 100 : 0; if (P->bCrack && P->HotRock >= 0) at = G->Rocks[P->HotRock].Mesh->GetComponentTransform().TransformPosition(P->HotLocal); if (b >= 8 && b <= 10) {  /* the line in the gripper: take it when asked, let it go when asked (-OreGrip=hold: never), and between the two try what a player tries */
		static bool on = false; static const bool keep = [] { FString w; FParse::Value(FCommandLine::Get(), TEXT("OrePart="), w); return w == TEXT("hold"); }(); if (b == 8 && s.Act != EAct::Catch) on = on && Story::Grip() > 0; if (s.Act == EAct::Catch) on = s.Hold || keep; const int grip = Story::Grip(); const bool glass = Hnd == EHand::Touch, one = glass || !Input::Set().Grip;
		if (!one) Do(EAct::Catch, on); else if (glass && Finger[1]) { if (All - Tapped > .15) Touch(1, false, Tip[1]); } else if (!glass && All - Tapped > .15 && Keys.FindRef(Hnd == EHand::Pad ? EKeys::Gamepad_LeftTrigger.GetFName() : EKeys::C.GetFName())) Do(EAct::Catch, false); else if (grip >= 0 && on != (grip > 0) && (s.Act == EAct::Catch) && !Film::On()) Tap(EAct::Catch);
		static double tried = 0; tried = b == 10 && !Film::On() && s.Act == EAct::None ? tried + Dt : 0; Move(tried > 1.5 && tried < 2.6 ? -1.f : tried > 9 && tried < 10.1 ? 1.f : 0.f); if (tried > 0 && (!glass || !Finger[1])) Do(EAct::Cut, tried > 15.5 && tried < 16.6); else if (glass && tried > 16.6 && Finger[1]) Touch(1, false, Tip[1]); else if (!glass) Do(EAct::Cut, false); if (s.Act == EAct::Sound && (!glass || !Finger[1])) Tap(EAct::Sound); return; }
	bool piece = false; if (s.Act == EAct::Catch) { double bd = 1e18; for (auto& q : G->Pieces) if (q.Valuable && !q.Pull) { const double d = FVector::Dist(q.C->GetComponentLocation(), P->GetActorLocation()); if (d < bd) { bd = d; at = q.C->GetComponentLocation(); piece = true; } } const double off = piece ? Turn(at, Dt) : 0; Do(EAct::Catch, off < 9); Move(off < 9 && piece && bd > 2400 ? .8f : 0); return; }
	// the Tern: before the work, look across the field and listen to two rocks that are out of a common knock's reach
	{ static int far = 0; static double since = 0; if (P->Worn == 3 && !Story::On() && far < 2 && !P->bCrack && !P->Work) { int k = -1; double bd = 9e4; for (int i = 0; i < int(S.sites.size()) && i < G->Rocks.Num(); i++) { const double d = FVector::Dist(G->SitePos(i), P->GetActorLocation()); if (i != P->Near && S.sites[i].heard == 0 && d < bd) { bd = d; k = i; } } static int on = -1; if (on >= 0 && S.sites[on].heard > 0) { on = -1; far++; Snap(TEXT("ear")); return; } if (on < 0 && k >= 0) { on = k; since = All; Note(FString::Printf(TEXT("turning to rock %d, %.0f m off"), k, bd / 100)); } if (on >= 0) { if (All - since > 25) { far = 9; Bad++; Note(TEXT("FAIL the Tern got no echo from a far rock")); } Move(0); Do(EAct::Cut, false); if (Turn(G->SitePos(on), Dt) < 3 && s.Act == EAct::Sound && s.Text.StartsWith(TEXT("Listen"))) Tap(EAct::Sound); return; } far = 9; } }
	Do(EAct::Catch, false); const double off = Turn(at, Dt); static double lead = 0; const bool cut = s.Act == EAct::Cut && s.Hold, let = !s.Text.IsEmpty() && s.Text == TEXT("Let go"); if (b != 5 && !Story::On()) { }
	if (static const bool close = FParse::Param(FCommandLine::Get(), TEXT("OreClose")); close) P->Work = true; if (P->bCrack && holding) { const double to = Wrong ? 1.2 : P->Crack.est; bool go = P->Crack.strain >= to || let;
 if (own && j >= 8 && P->Crack.surge > 0) {
  // Vary the delay after the visible cue. Never read the true release bounds.
  static double cueAt = -1;
  if (!go) cueAt = -1;
  else {
   if (cueAt < 0) cueAt = All;
   const double delay = .070 + .011 * ((S.cracks * 7) % 9);
   go = All - cueAt >= delay;
   if (go) cueAt = -1;
  }
 }
  Do(EAct::Cut, !go || Wrong); if (P->Crack.twin && !Wrong) { const bool rest = !go && P->Crack.strain2 > P->Crack.strain + .012; if (Hnd == EHand::Touch) { bool hit = false; for (const auto& k : Input::Glass()) if (k.Act == EAct::Rest) { Touch(0, rest, FVector2D(k.At.X, k.At.Y)); hit = true; } if (!hit) Touch(0, false, Tip[0]); } else Do(EAct::Rest, rest); static double pic = 0; if (P->Crack.strain > P->Crack.est * .6 && All - pic > 12) { pic = All; Snap(TEXT("arms")); } } if (P->Crack.wedged && !Wrong && !go) { static double hop = 0; const int low = LowWedge(P->Crack); const bool move = P->GripWay == 2 && P->Crack.at != low && P->Crack.wedge[P->Crack.at] > P->Crack.wedge[low] + .05; if (All - hop > .09) { hop = All; static bool dn = false; dn = move && !dn; if (Hnd == EHand::Touch) { bool hit = false; for (const auto& k : Input::Glass()) if (k.Act == EAct::Rest) { Touch(0, dn, FVector2D(k.At.X, k.At.Y)); hit = true; } if (!hit) Touch(0, false, Tip[0]); } else Do(EAct::Rest, dn); } } static double wq = 0; if (P->GripWay == 2 && P->Crack.wedged && All - wq > .7) { wq = All; const auto& w = P->Crack.wedge; Note(FString::Printf(TEXT("wedges %.2f %.2f %.2f %.2f %.2f, on %d, shift %.2f"), w[0], w[1], w[2], w[3], w[4], P->Crack.at + 1, P->Crack.shift)); } static double wp = 0; if (P->GripWay && All - wp > 2.4) { wp = All; Snap(TEXT("auk")); } if (go && !Wrong) { holding = false; Tapped = All; } return; } holding = false; if (!cut) Do(EAct::Cut, false);
	if (cut || (P->bCrack && P->Crack.soundings >= 3 && s.Text.IsEmpty())) { if (off < 4 && All - Tapped > .8) { Do(EAct::Cut, true); holding = true; } return; } (void)lead; (void)piece;
	switch (s.Act) { case EAct::Move: Move(b == 10 ? -1 : off < 12 ? .8f : 0); break; case EAct::Stop: Move(0); Do(EAct::Stop, true); break; case EAct::Sound: Move(0); Do(EAct::Stop, false); if (dist > skin + 5600) Move(.5f); else if (off < 5) { if (Hnd == EHand::Touch && Finger[1]) { if (All - Tapped > .15) Touch(1, false, Tip[1]); } else Tap(EAct::Sound); } break; case EAct::None: Move(0); break; case EAct::Look: break; default: Move(0); if (Hnd == EHand::Touch && Finger[1]) { if (All - Tapped > .15) Touch(1, false, Tip[1]); } else if (T > 1.5) Tap(s.Act); }
}
