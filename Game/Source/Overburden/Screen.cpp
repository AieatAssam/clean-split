#include "Screen.h"
#include "Rules/Investigation.h"
#include "Ore.h"
#include "Film.h"
#include "Story.h"
#include "Look.h"
#include "Rules/Ending.h"
#include "Rules/Inquiry.h"
#include "Rules/Backers.h"
#include "Rules/Goals.h"
#include "World.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Buy.h"
#include "Misc/App.h"
#include "HAL/IConsoleManager.h"
using namespace ob;
static float TopEnd = 0;  // where the speech box stops, and the lowest thing in the band along the top, so nothing else lands on them
FString Num(double v) { FString s = FString::Printf(TEXT("%.0f"), FMath::Abs(v)), o; for (int i = 0; i < s.Len(); i++) { if (i && (s.Len() - i) % 3 == 0) o += TEXT(","); o += s[i]; } return (v <= -.5 ? TEXT("-") : TEXT("")) + o; }
static const TCHAR* const MeshOf[] = {TEXT("Conveyor"), TEXT("Hopper"), TEXT("Silo"), TEXT("Solar"), TEXT("Radiator"), TEXT("Retort"), TEXT("Electrolyser"), TEXT("Smelter"), TEXT("GlassFurnace"), TEXT("SinterPress"), TEXT("PolymerReactor"), TEXT("Separator"), TEXT("Fabricator"), TEXT("Assembly"), TEXT("Hangar"), TEXT("MassDriver"), TEXT("AutoCutter"), TEXT("Reactor"), TEXT("Net"), TEXT("Wall"), TEXT("Fence"), TEXT("Vault"), TEXT("Watch"), TEXT("Decoy")};
static constexpr FKit DeskKit{22, 20, 20, 28, 40, 64, 60, 60, 64, 48, 24, 620, 1, 2, false, false, 48, 42}, SlabKit{23, 21, 20, 30, 42, 64, 72, 72, 48, 44, 26, 600, 1.05f, 2, false, true, 64, 64}, PhoneKit{16, 13.5f, 13, 18, 24, 34, 48, 48, 59, 12, 14, 344, .59f, 1.2f, true, true, 44, 44};
// ---------------------------------------------------------------- drawing
void SScreen::Construct(const FArguments&) { FString d = FPaths::ProjectContentDir() / TEXT("Fonts/"); Reg = MakeShared<FStandaloneCompositeFont>(NAME_None, d + TEXT("Barlow-Regular.ttf"), EFontHinting::Default, EFontLoadingPolicy::LazyLoad); Med = MakeShared<FStandaloneCompositeFont>(NAME_None, d + TEXT("Barlow-Medium.ttf"), EFontHinting::Default, EFontLoadingPolicy::LazyLoad); White.DrawAs = ESlateBrushDrawType::Image; SetVisibility(EVisibility::HitTestInvisible); K = DeskKit;
 // Start one asynchronous request. Keep the textures resident for the widget's lifetime.
 TArray<FSoftObjectPath> paths;
 auto add = [&](const FString& name) { paths.Emplace(TEXT("/Game/Ui/T_") + name + TEXT(".T_") + name); };
 for (int i = 1; i <= 5; ++i) add(FString::Printf(TEXT("W_%d"), i));
 for (int i = 0; i < NItems; ++i) add(FString::Printf(TEXT("Item_%d"), i));
 for (const TCHAR* name : MeshOf) add(FString(TEXT("M_")) + name);
 Icons = UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(paths));
}
FSlateFontInfo SScreen::Font(float s, bool b) const { return FSlateFontInfo(b ? Med : Reg, s * .75f); }
float SScreen::Width(const FString& t, float s, bool b) const { const float k = Shown > 1 ? float(Shown / High) : 1; return FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(t, Font(s * k, b))).X / k; }  // measured at the size it is drawn: small letters are rounded up to whole pixels, and a line measured large runs past its box
void SScreen::Box(float x, float y, float w, float h, FLinearColor c) { L.Add({FMark::Box, {x, y}, {w, h}, c}); }
void SScreen::Line(float x, float y, float X, float Y, FLinearColor c, float t) { L.Add({FMark::Line, {x, y}, {X, Y}, c, FString(), t}); }
void SScreen::Disc(float x, float y, float r, FLinearColor c, float ring) { if (ring > 0) Arc(x, y, r - ring / 2, ring, -180, 181, c); else L.Add({FMark::Disc, {x, y}, {r, r}, c, FString(), 0}); }
void SScreen::Arc(float x, float y, float r, float t, float a, float b, FLinearColor c) { if (b - a < .1f) return; int n = FMath::Max(2, int((b - a) / 3)); FMark m{FMark::Poly, {x, y}, {0, 0}, c, FString(), t}; for (int i = 0; i <= n; i++) { float q = FMath::DegreesToRadians(FMath::Lerp(a, b, float(i) / n)); m.P.Add({x + r * FMath::Sin(q), y - r * FMath::Cos(q)}); } L.Add(MoveTemp(m)); }
void SScreen::Pane(float x, float y, float w, float h, FLinearColor c) { const float q = FMath::Min(K.Pad * .5f, h * .3f); FMark m{FMark::Fill, {x, y}, {w, h}, c}; m.P = {{x, y}, {x + w - q, y}, {x + w, y + q}, {x + w, y + h}, {x, y + h}}; L.Add(MoveTemp(m)); }
void SScreen::Tri(float x, float y, float s, FLinearColor c) { FMark m{FMark::Fill, {x, y}, {s, s}, c}; m.P = {{x, y - s * .55f}, {x + s * .58f, y + s * .45f}, {x - s * .58f, y + s * .45f}}; L.Add(MoveTemp(m)); }
bool SScreen::Pic(const FString& n, float x, float y, float w, float h, FLinearColor c) { auto* b = Pics.Find(n); if (!b) { TSharedPtr<FSlateBrush> q; auto* t = Cast<UTexture2D>(FSoftObjectPath(TEXT("/Game/Ui/T_") + n + TEXT(".T_") + n).ResolveObject());
 if (!t && Icons && !Icons->HasLoadCompleted()) return false;
 if (t) { Kept.Add(TStrongObjectPtr<UTexture2D>(t)); q = MakeShared<FSlateBrush>(); q->SetResourceObject(t); q->ImageSize = FVector2D(256, 256); q->DrawAs = ESlateBrushDrawType::Image; } b = &Pics.Add(n, q); } if (!b->IsValid()) return false; L.Add({FMark::Pic, {x, y}, {w, h}, c, n}); return true; }
float SScreen::Text(float x, float y, const FString& t, float s, FLinearColor c, int al, bool b) { float w = Width(t, s, b); L.Add({FMark::Text, {al == 1 ? x - w / 2 : al == 2 ? x - w : x, y}, {w, s}, c, t, s, b}); return w; }
float SScreen::Digits(float x, float y, const FString& t, float s, FLinearColor c, int al) { const float cell = Width(TEXT("0"), s, true); float w = 0; for (TCHAR q : t) w += FChar::IsDigit(q) ? cell : Width(FString(1, &q), s, true); float X = al == 1 ? x - w / 2 : al == 2 ? x - w : x; for (TCHAR q : t) { const FString g(1, &q); const float gw = Width(g, s, true), a = FChar::IsDigit(q) ? cell : gw; L.Add({FMark::Text, {X + (a - gw) / 2, y}, {gw, s}, c, g, s, true}); X += a; } return w; }
float SScreen::Wrap(float x, float y, float w, const FString& t, float s, FLinearColor c, int al, bool b) { TArray<FString> words; t.ParseIntoArray(words, TEXT(" ")); FString l; const float lh = s * 1.38f; for (auto& q : words) { FString n = l.IsEmpty() ? q : l + TEXT(" ") + q; if (Width(n, s, b) > w && !l.IsEmpty()) { Text(x, y, l, s, c, al, b); y += lh; l = q; } else l = n; } if (!l.IsEmpty()) { Text(x, y, l, s, c, al, b); y += lh; } return y; }
void SScreen::Bar(float x, float y, float w, float h, float f, FLinearColor c) { Box(x, y, w, h, Rule); Box(x, y, w * FMath::Clamp(f, 0.f, 1.f), h, c); }
int32 SScreen::OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& O, int32 Layer, const FWidgetStyle&, bool) const {
	const float k = Geo.GetLocalSize().Y / High; const auto T = Geo.ToPaintGeometry().GetAccumulatedRenderTransform(); const FSlateResourceHandle Plain = FSlateApplication::Get().GetRenderer()->GetResourceHandle(White);
	for (const auto& m : L) { const FVector2f a = m.A * k; switch (m.Kind) {
		case FMark::Clip: O.PushClip(FSlateClippingZone(Geo.ToPaintGeometry(m.B * k, FSlateLayoutTransform(a)))); break;
		case FMark::Unclip: O.PopClip(); break;
		case FMark::Box: FSlateDrawElement::MakeBox(O, Layer++, Geo.ToPaintGeometry(m.B * k, FSlateLayoutTransform(a)), &White, ESlateDrawEffect::None, m.C); break;
		case FMark::Pic: if (auto* b = Pics.Find(m.T)) if (b->IsValid()) FSlateDrawElement::MakeBox(O, Layer++, Geo.ToPaintGeometry(m.B * k, FSlateLayoutTransform(a)), b->Get(), ESlateDrawEffect::None, m.C); break;
		case FMark::Line: FSlateDrawElement::MakeLines(O, Layer++, Geo.ToPaintGeometry(), TArray<FVector2f>{a, m.B * k}, ESlateDrawEffect::None, m.C, true, m.Size * k); break;
		case FMark::Poly: { TArray<FVector2f> p; for (auto& q : m.P) p.Add(q * k); FSlateDrawElement::MakeLines(O, Layer++, Geo.ToPaintGeometry(), MoveTemp(p), ESlateDrawEffect::None, m.C, true, m.Size * k); break; }
		case FMark::Disc: { const int key = m.Size > 0 ? FMath::Max(1, FMath::RoundToInt(m.Size * k * 2)) : 0; auto& b = Rounds.FindOrAdd(key); if (!b) { b = MakeShared<FSlateBrush>(); b->DrawAs = ESlateBrushDrawType::RoundedBox; b->OutlineSettings.RoundingType = ESlateBrushRoundingType::HalfHeightRadius; b->TintColor = key ? FLinearColor::Transparent : FLinearColor::White; b->OutlineSettings.Width = key / 2.f; b->OutlineSettings.Color = key ? FLinearColor::White : FLinearColor::Transparent; b->OutlineSettings.bUseBrushTransparency = false; } FSlateDrawElement::MakeBox(O, Layer++, Geo.ToPaintGeometry(m.B * 2 * k, FSlateLayoutTransform((m.A - m.B) * k)), b.Get(), ESlateDrawEffect::None, key ? m.C : m.C); break; }
		case FMark::Fill: { TArray<FSlateVertex> v; TArray<SlateIndex> ix; const FColor c = m.C.ToFColor(true); for (int i = 0; i < m.P.Num(); i++) { const auto& q = m.P[i]; FColor c2 = c; if (m.Size < 0 && (i == 1 || i == 2)) c2.A = 0; v.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, q * k, FVector2f(0, 0), c2)); } for (int i = 2; i < v.Num(); i++) { ix.Add(0); ix.Add(i - 1); ix.Add(i); } FSlateDrawElement::MakeCustomVerts(O, Layer++, Plain, v, ix, nullptr, 0, 0); break; }
		default: FSlateDrawElement::MakeText(O, Layer++, Geo.ToPaintGeometry(FVector2f(m.B.X + 40, m.Size * 1.5f) * k, FSlateLayoutTransform(a)), m.T, [&] { auto f = Font(m.Size * k, m.Bold); f.SkewAmount = m.Skew; return f; }(), ESlateDrawEffect::None, m.C); } }
	if (Veil > 0) FSlateDrawElement::MakeBox(O, Layer++, Geo.ToPaintGeometry(), &White, ESlateDrawEffect::None, FLinearColor(0, 0, 0, FMath::Min(1.f, Veil)));  /* over everything, see World.cpp */
	return Layer;
}
bool SScreen::Project(FVector At, FVector2f& Out) const { auto* pc = Cast<APlayerController>(P->GetController()); FVector2D s; int w, h; if (!pc) return false; pc->GetViewportSize(w, h); if (!pc->ProjectWorldLocationToScreen(At, s) || h < 1) return false; Out = FVector2f(s.X / h * High, s.Y / h * High); return true; }
// ---------------------------------------------------------------- parts
float SScreen::Cap(float x, float y, EAct a, float s, bool draw) {  // the key or button to press, drawn as it looks on the device
	const FString n = Input::Name(a); if (n.IsEmpty()) return 0; const bool pad = Input::Hand() == EHand::Pad; const float h = s * 1.5f, cy = y + s * .62f; const FLinearColor f = Enamel;
	if (n == TEXT("Left button") || n == TEXT("Right button") || n == TEXT("Mouse")) { const float w = s * 1.05f; if (draw) { Box(x, cy - h / 2, w, h, Enamel); Box(x + 2 * K.Line, cy - h / 2 + 2 * K.Line, w - 4 * K.Line, h - 4 * K.Line, Ink); Line(x, cy - h * .06f, x + w, cy - h * .06f, Enamel, K.Line * 1.5f); Line(x + w / 2, cy - h / 2, x + w / 2, cy - h * .06f, Enamel, K.Line * 1.5f); if (n[0] != 'M') Box(n[0] == 'L' ? x + K.Line : x + w / 2, cy - h / 2 + K.Line, w / 2 - K.Line, h * .44f - K.Line, Orange); } return w; }
	if (pad && (n.Len() == 1 || n == TEXT("Cross") || n == TEXT("Circle") || n == TEXT("Square") || n == TEXT("Triangle"))) { const float r = h / 2; if (draw) { Disc(x + r, cy, r, Enamel); const float q = r * .42f, t = K.Line * 1.6f; if (n == TEXT("Cross")) { Line(x + r - q, cy - q, x + r + q, cy + q, Ink, t); Line(x + r - q, cy + q, x + r + q, cy - q, Ink, t); } else if (n == TEXT("Circle")) Disc(x + r, cy, q * 1.15f, Ink, t); else if (n == TEXT("Square")) { Box(x + r - q, cy - q, q * 2, q * 2, Ink); Box(x + r - q + t, cy - q + t, q * 2 - t * 2, q * 2 - t * 2, Enamel); } else if (n == TEXT("Triangle")) { Line(x + r, cy - q * 1.1f, x + r + q * 1.1f, cy + q * .8f, Ink, t); Line(x + r + q * 1.1f, cy + q * .8f, x + r - q * 1.1f, cy + q * .8f, Ink, t); Line(x + r - q * 1.1f, cy + q * .8f, x + r, cy - q * 1.1f, Ink, t); } else Text(x + r, y, n, s, Ink, 1, true); } return h; }
	if (pad && (n == TEXT("Up") || n == TEXT("Down") || n == TEXT("Left") || n == TEXT("Right"))) { if (draw) { const float r = h / 2, t = h * .34f; const FVector2f c(x + r, cy); Box(c.X - t / 2, c.Y - r, t, h, Rule); Box(c.X - r, c.Y - t / 2, h, t, Rule); const FVector2f d = n[0] == 'U' ? FVector2f(0, -1) : n[0] == 'D' ? FVector2f(0, 1) : n[0] == 'L' ? FVector2f(-1, 0) : FVector2f(1, 0); const FVector2f o = c + d * (r * .67f); const float l = r * .66f; Box(d.X ? o.X - l / 2 : o.X - t / 2, d.Y ? o.Y - l / 2 : o.Y - t / 2, d.X ? l : t, d.Y ? l : t, Enamel); } return h; }
	const float w = FMath::Max(h, Width(n, s * .9f, true) + s * .8f); if (draw) { Box(x, cy - h / 2, w, h, f); Text(x + w / 2, y + s * .05f, n, s * .9f, Ink, 1, true); } return w;
}
bool SScreen::Act(float x, float y, float w, float h, const FString& id, bool on, bool prime, bool* hot) {
	const float g = K.Phone ? FMath::Max(0.f, (44 - h) / 2) : 0; const bool vis = !InList || (y + h > ListY + 2 && y < ListY + ListH - 2); Hits.Add({x, y, w, h, id, InList, on, prime, !InList || (y + h * .5f > ListY && y + h * .5f < ListY + ListH), ListY, ListH}); const bool f = Input::Focus() && FocusId == id, o = f || (!Input::Focus() && vis && Over(x, y - g, w, h + g * 2) && (!InList || (Mouse.Y >= ListY && Mouse.Y < ListY + ListH))); if (hot) *hot = o; if (f && vis) { const float m = K.Line * 2; for (int i = 0; i < 2; i++) { Line(x - m, y - m + i * (h + m * 2), x + w + m, y - m + i * (h + m * 2), Ring, K.Line * 2); Line(x - m + i * (w + m * 2), y - m, x - m + i * (w + m * 2), y + h + m, Ring, K.Line * 2); } }
	const bool go = (Click && o) || (!Press.IsEmpty() && Press == id); static const bool steps = FParse::Param(FCommandLine::Get(), TEXT("OreSteps")); if (steps && (go || (Click && Input::Focus() && Hits.Num() == 1))) UE_LOG(LogTemp, Display, TEXT("OREPLAY 0 s  %s %s, %s"), go ? TEXT("pressed") : TEXT("click, focus on"), go ? *id : *FocusId, on ? TEXT("on") : TEXT("off")); if (!go) return false; if (!Press.IsEmpty() && Press == id) Press.Reset(); else Click = false; Fit = 0; G->Sound(on ? TEXT("Tick") : TEXT("Knock"), on ? .6f : .25f); if (!on) return false; return true;
}
bool SScreen::Btn(float x, float y, float w, float h, const FString& t, bool on, bool prime, const FString& tip, const FString& id) {
	bool hot = false; const int n = L.Num(); const bool was = Click; const bool go = Act(x, y, w, h, id.IsEmpty() ? t : id, on, prime, &hot); const FLinearColor c = !on ? A_(Raised, .9f) : prime ? (hot ? FLinearColor(1, .29f, .07f) : Orange) : hot ? FLinearColor(.055f, .057f, .052f) : Raised; TArray<FMark> ring; for (int i = n; i < L.Num(); i++) ring.Add(L[i]); L.SetNum(n);
	if (prime) Pane(x, y, w, h, c); else Box(x, y, w, h, c); float s = K.Body, tw = Width(t, s, true); if (tw > w - K.Pad * .7f) { s *= (w - K.Pad * .7f) / tw; } Text(x + w / 2, y + h / 2 - s * .62f, t, s, !on ? Dim : prime ? Ink : Enamel, 1, true); L.Append(ring); if (hot && !tip.IsEmpty()) Tip = tip; if (was && !Click && !on && !tip.IsEmpty()) G->Say(tip); return go;
}
int SScreen::Tabs(float x, float y, float w, std::initializer_list<const TCHAR*> t, int sel, const TCHAR* key) {
	float s = K.Body, all = 0, gap = K.Pad; for (auto* q : t) all += Width(q, s, true) + gap; if (all > w) { s *= w / all; gap *= w / all; } int i = 0; for (auto* q : t) { const float tw = FMath::Max(K.Touch ? K.Tab : 0.f, Width(q, s, true) + gap); bool hot = false; if (Act(x, y, tw, K.Tab, FString(key) + q, true, false, &hot)) sel = i; if (i == sel) Box(x, y, tw, K.Tab, Enamel); Text(x + tw / 2, y + K.Btn * .4f - s * .62f, q, s, i == sel ? Ink : hot ? Enamel : Dim, 1, true); x += tw; i++; } return sel;
}
void SScreen::Begin(const FString& key, float x, float y, float w, float h, float unit) { InList = true; SelEnd = -1; Blocks.Reset(); Unit = unit; if (unit > 0 && h > unit) { const float n = FMath::FloorToFloat(h / unit + (key == TEXT("options") ? .08f : .01f)); if (h / unit - n < (key == TEXT("options") ? 1.f : .55f)) h = n * unit; }  /* less than half of a row tells nobody anything; the options have no plate for a line to sink into */ ListKey = key; ListX = x; ListY = y; ListW = w; ListFull = h; { const float* v = unit > 0 ? nullptr : Shut.Find(key); ListH = v ? FMath::Min(h, *v) : h; } float& r = Roll.FindOrAdd(key); const float before = r; if (Over(x, y, w, h) && !Input::Focus()) { r -= Input::Drag().Y * (Input::Hand() == EHand::Touch ? High / FMath::Max(1.f, float(Shown)) : 0); r -= Input::Zoom() * (unit > 0 ? unit : K.Row); }
	// Layout and hit testing both consume this offset before End measures the list.
	r = FMath::Clamp(r, 0.f, RollLimit.FindRef(key));
	Moved = FMath::Abs(r - before) > .01f; ClipAt = L.Num(); L.Add({FMark::Clip, {x - K.Line * 3, y}, {w + K.Line * 6, ListH}, Ink}); }
void SScreen::End(float bottom) { float& r = Roll.FindOrAdd(ListKey); const float full = ListFull, all = bottom + r - ListY; float most = FMath::Max(0.f, all - full); if (Unit > 0 && most > 0) most = FMath::CeilToFloat(most / Unit - .01f) * Unit; RollLimit.Add(ListKey, most); const float sight = Unit > 0 ? FMath::Max(1.f, FMath::FloorToFloat(full / Unit + .01f)) * Unit : full;
	struct FSeen { FString Id; double At = -9; int N = 9; float H = 0; bool In = false; uint64 Frame = 0; }; static TMap<FString, FSeen> Seen; auto& v = Seen.FindOrAdd(ListKey); float up = 0, down = -1; bool in = false;
	if (Input::Focus()) for (const auto& q : Hits) if (q.List && q.Id == FocusId) { in = true; up = q.Y; down = q.Y + q.H; for (const auto& b : Blocks) if (up >= b.X - 1 && down <= b.Y + 1 && b.Y - b.X <= full) { up = b.X; down = b.Y; } if (Unit <= 0) { up -= K.Pad * .5f; down += K.Pad * .5f; } break; }
	const bool sel = SelEnd >= 0; if (sel && (v.Id != SelId || FMath::Abs(v.H - full) > .5f || v.In != in || v.Frame + 1 < GFrameCounter || G->Clock - PageAt < .25)) { v.At = G->Clock; v.N = 0; } v.Id = sel ? SelId : FString(); v.H = full; v.In = in; v.Frame = GFrameCounter; if (Moved) { v.At = -9; v.N = 99; }  /* the chosen line is brought into sight when it changes, when its page opens, when the list gets another height and when a controller leaves the list. Whoever rolls the list himself is left alone */
	if (!in && sel && (G->Clock - v.At < .3 || v.N++ < 4)) { up = SelTop; down = SelEnd; } if (down >= 0) { if (up < ListY) r -= ListY - up; else if (down > ListY + sight) r += down - ListY - sight; } r = FMath::Clamp(r, 0.f, most); if (Unit > 0 && !Input::Held()) { const float want = FMath::Clamp(FMath::RoundToFloat(r / Unit) * Unit, 0.f, most); r = FMath::Abs(want - r) < .6f ? want : FMath::FInterpTo(r, want, G->GetWorld()->GetDeltaSeconds(), 16.f); }
	float shut = full; if (Unit <= 0) for (const auto& b : Blocks) if (b.X > ListY + full * .25f && b.X < ListY + full && b.Y > ListY + full + 1 && b.Y - b.X <= full) shut = FMath::Min(shut, b.X - ListY - K.Pad * .2f); Shut.Add(ListKey, shut); if (L.IsValidIndex(ClipAt)) L[ClipAt].B.Y = shut;  /* what does not fit whole waits below */
	if (shut >= full - 1 && r < most - 1 && (Unit > 0 ? full - sight > 4 : full > K.Row * 2.2f)) { float top = Unit > 0 ? ListY + sight : ListY + ListH - K.Row * .6f; if (Unit <= 0) for (const auto& q : Hits) if (q.List && q.Y < ListY + ListH && q.Y + q.H <= ListY + ListH + 1) top = FMath::Max(top, FMath::Min(q.Y + q.H, ListY + ListH - 6)); if (Unit <= 0) for (const auto& q : Blocks) if (q.X < ListY + ListH && q.Y <= ListY + ListH + 1) top = FMath::Max(top, FMath::Min(q.Y, ListY + ListH - 6)); const float l = ListX - K.Line * 3, e = ListX + ListW + K.Line * 3, b = ListY + ListH; FMark m{FMark::Fill, {l, top}, {e - l, b - top}, A_(Plate, .92f)}; m.Size = -1; m.P = {{l, b}, {l, top}, {e, top}, {e, b}}; L.Add(MoveTemp(m)); }  /* more below: the list sinks into the plate, not cut through a line */ L.Add({FMark::Unclip, {0, 0}, {0, 0}, Ink}); InList = false; if (full - shut > K.Label * 1.9f) { const float cw = Width(TEXT("More below"), K.Label), tx = ListX + ListW / 2, ty = ListY + full - K.Label * 1.6f, q = K.Label * .3f; Text(tx, ty, TEXT("More below"), K.Label, Dim, 1); const float ax = tx + cw / 2 + K.Label * .8f, ay = ty + K.Label * .55f; Line(ax - q, ay, ax, ay + q, Dim, K.Line); Line(ax, ay + q, ax + q, ay, Dim, K.Line); } if (most > 1) { const float h = full * full / FMath::Max(all, 1.f); Box(ListX + ListW + K.Pad * .35f, ListY + (full - h) * r / most, K.Line * 1.5f, h, Dim); } }
bool SScreen::ToMain = false; FString SScreen::LastRow;  // choosing a line with a controller moves on to the page's main button, and up from there comes back
void SScreen::Walk() {  // move the focus one step, to the nearest thing that way
	static bool was = false; if (Open != was) { was = Open; if (Open) { ToMain = true; LastRow.Reset(); } }  /* back at the yard: start on the button that matters now */
	if (!Input::Focus() || Hits.IsEmpty()) return; int cur = -1; for (int i = 0; i < Hits.Num(); i++) if (Hits[i].Id == FocusId) cur = i; if (cur < 0) { for (int i = 0; i < Hits.Num() && cur < 0; i++) if (Hits[i].Prime && Hits[i].On) cur = i; if (cur < 0) cur = 0; FocusId = Hits[cur].Id; return; }
	if (ToMain) { ToMain = false; for (auto& h : Hits) if (h.Prime && h.On && !h.List && h.Id != LastRow) { FocusId = h.Id; return; } }
	const FIntPoint d = Input::Nav(); if (d.Y < 0 && Hits[cur].Prime && !Hits[cur].List) for (auto& h : Hits) if (h.Id == LastRow) { FocusId = LastRow; G->Sound(TEXT("Tick"), .22f, 1.35f); return; }
	if (d == FIntPoint(0, 0) || (Tab == PYard && Open && Input::Stick())) return; const auto& a = Hits[cur]; int best = -1; float bs = 1e9; auto gap = [](float a0, float a1, float b0, float b1) { return FMath::Max(0.f, FMath::Max(b0 - a1, a0 - b1)); };
	for (int i = 0; i < Hits.Num(); i++) { const auto& b = Hits[i]; if (i == cur || (!a.List && !b.Seen)) continue; const float cx = (b.X + b.W / 2) - (a.X + a.W / 2), cy = (b.Y + b.H / 2) - (a.Y + a.H / 2), run = d.X ? cx * d.X : cy * d.Y; if (run < 3) continue; const float off = d.X ? gap(a.Y, a.Y + a.H, b.Y, b.Y + b.H) : gap(a.X, a.X + a.W, b.X, b.X + b.W), side = d.X ? FMath::Abs(cy) : FMath::Abs(cx), s = run + off * 3 + side * .3f + ((d.X > 0 ? b.X < a.X + a.W - 6 : d.X < 0 ? b.X + b.W > a.X + 6 : d.Y > 0 ? b.Y < a.Y + a.H - 6 : b.Y + b.H > a.Y + 6) ? High : 0);  /* what lies wholly that way comes before what only leans that way */ if (s < bs) { bs = s; best = i; } }
	if (best >= 0) { FocusId = Hits[best].Id; G->Sound(TEXT("Tick"), .22f, 1.35f); }
}
bool SScreen::Panel(float& x, float& y, float& w, float& h, const FString& title) {  // the one panel of a menu, on the right. Gives back the room inside it
	const float in = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(float(G->Clock - PageAt) / .18f, 0.f, 1.f), 3.f); w = K.Side; x = W - K.Mx * (K.Phone ? .8f : 1) - w + (1 - in) * 40; y = K.Phone ? K.My : K.My + K.Btn + K.Pad; const float full = High - y - K.My; if (Fit > 0) h = FMath::Clamp(Fit, full * .36f, full); else h = full; FitTop = y; FitWas = h; Fit = 0; Pane(x, y, w, h, Plate); x += K.Pad; w -= K.Pad * 2; y += K.Pad * .8f; h -= K.Pad * 1.6f; if (!title.IsEmpty()) { Text(x, y, title, K.Phone ? K.Head : K.Title, Enamel, 0, true); const float d = (K.Phone ? K.Head : K.Title) * 1.45f; y += d; h -= d; } return true;
}
bool SScreen::Pick_(float x, float& y, float w, const FString& id, const FString& a, const FString& b, const FString& c, const FString& d, bool sel, const FString& pic, FLinearColor cc) {  // a line in a list: picture, name, note, figure
	bool hot = false; const int n = L.Num(); const bool go = Act(x, y, w, K.Row, id, true, sel, &hot); if (go && Input::Focus()) { ToMain = true; LastRow = id; }  /* chosen on a controller: on to the button that acts on it, and Up comes back */ TArray<FMark> ring; for (int i = n; i < L.Num(); i++) ring.Add(L[i]); L.SetNum(n); if (sel) Box(x, y, w, K.Row, Enamel); else if (hot) Box(x, y, w, K.Row, Raised); if (!sel) Box(x, y + K.Row - K.Line * .5f, w, K.Line * .5f, Rule); float X = x + K.Pad * .5f; if (!pic.IsEmpty() && Pic(pic, x + K.Pad * .2f, y + K.Row * .06f, K.Row * .88f, K.Row * .88f)) X = x + K.Row + K.Pad * .25f;
	const float mid = y + K.Row / 2; const bool two = !b.IsEmpty(); Text(X, two ? mid - K.Body * 1.12f : mid - K.Body * .62f, a, K.Body, sel ? Ink : Enamel, 0, true); if (two) Text(X, mid + K.Label * .02f, b, K.Label * .94f, sel ? Ink : Dim); const float R = x + w - K.Pad * .5f; const bool two2 = !d.IsEmpty(); if (!c.IsEmpty()) Digits(R, two2 ? mid - K.Body * 1.12f : mid - K.Body * .62f, c, K.Body, sel ? Ink : cc, 2); if (two2) Text(R, mid + K.Label * .02f, d, K.Label * .94f, sel ? Ink : Dim, 2); L.Append(ring); y += K.Row; if (sel) { LastRow = id; SelId = id; SelTop = y - K.Row; SelEnd = y; }  /* End() brings it into sight */ if (go && Input::Focus() && Tab != PYard) { ToMain = true; LastRow = id; } return go;
}
void SScreen::Snug(float bottom, bool button) { Fit = bottom - FitTop + (button ? K.Btn + K.Pad * 1.4f : K.Pad); }  // what this page really needed, for the next frame
void SScreen::Need(float x, float& y, float w, const FString& n, double have, double want, const FString& u, int item, double incoming) { const bool ok = have + 1e-6 >= want; if (u.IsEmpty()) have = FMath::FloorToDouble(have + 1e-6);  /* the bar shows what the figure says: half a motor does not count */ const float s = K.Body;
 const float indent = item >= 0 ? s * 1.75f : 0;
 if (item >= 0) Pic(FString::Printf(TEXT("Item_%d"), item), x, y - s * .13f, s * 1.5f, s * 1.5f, FLinearColor::White);
 Text(x + indent, y, n, s, Enamel); const FString t = u.IsEmpty() ? FString::Printf(TEXT("%.0f of %.0f"), FMath::FloorToDouble(FMath::Min(have, want) + 1e-6), want) : FString::Printf(TEXT("%s of %s%s"), *(want >= 100 ? Num(FMath::Min(have, want)) : Tonnes(ok ? want : FMath::FloorToDouble(have * 100 + 1e-6) / 100)), *(want >= 100 ? Num(want) : Tonnes(want)), *u); Text(x + w, y, t, s, ok ? Green : Gold, 2, true); y += s * 1.45f; Bar(x, y, w, K.Line * 2, have / FMath::Max(want, 1e-6), ok ? Green : Gold);
 if (!ok && incoming > 0 && want > 0) Box(x + w * have / want, y, w * FMath::Min(incoming, want - have) / want, K.Line * 2, Sky); if (!ok && have > 0) { const float r = K.Line * 2.5f, cx = x + w * FMath::Clamp(float(have / want), 0.f, 1.f); Line(cx - r, y - r + K.Line, cx + r, y + r + K.Line, Gold, K.Line); Line(cx - r, y + r + K.Line, cx + r, y - r + K.Line, Gold, K.Line); } y += K.Pad * .75f; }
// ---------------------------------------------------------------- the frame
bool SScreen::Menu(AOreGameMode* g, AOrePawn* p) { return Film::On() || g->Paused || g->Title || Open || p->Choice >= 0 || p->Mode == EMode::Docked || Story::Card(); }
float SScreen::Units(int w, int h) { const float a = float(w) / FMath::Max(1, h); const bool touch = Input::Hand() == EHand::Touch; return touch && a > 1.62f ? 393 : 1080 / Input::Set().Text; }
void SScreen::Build(AOreGameMode* g, AOrePawn* p, float Dt) {
	G = g; P = p; Where.Reset(); for (auto& q : Hits) Where.Add(q.Id, FVector2f(q.X + q.W / 2, q.Y + q.H / 2)); Small.Reset(); if (K.Touch) for (auto& q : Hits) if (FMath::Min(q.W, q.H) < (K.Phone ? 43.5f : 88 * High / FMath::Max(1., Shown) - .5f) /* as drawn; a tablet has two pixels to a point */ && !q.Id.StartsWith(TEXT("map "))) Small += FString::Printf(TEXT(" [%s %.0f x %.0f]"), *q.Id, q.W, q.H); BagY = FuelEnd = 0; Air = false; Hid.Reset(); for (auto& q : Hits) if (q.List && !q.Seen) Hid.Add(q.Id, FVector3f(q.X + q.W / 2, q.LY + q.LH / 2, q.Y + q.H / 2 < q.LY + q.LH / 2 ? -1 : 1)); Lit = FocusId; Full = K.Phone && Open && (Tab == PWorks || Tab == PChart); L.Reset(); Hits.Reset(); Ring = Enamel; TakenWas = Taken; Taken.Reset(); Labels.Reset(); Tip.Reset(); Glass.Reset(); auto* pc = Cast<APlayerController>(P->GetController()); if (!pc) return; int w = 1920, h = 1080; pc->GetViewportSize(w, h); if (h < 1) return; High = H = Units(w, h); W = High * w / h; Shown = h; const bool touch = Input::Hand() == EHand::Touch; K = High < 500 ? PhoneKit : touch ? SlabKit : DeskKit; if (K.Phone && W < 740) { K.Mx = 24; K.Side = 310; }
	const float u = High / h; Mouse = Input::Point().X < 0 ? FVector2f(-1, -1) : Input::Point() * u; const bool focus = Input::Focus(); Click = focus ? Input::Hit(EAct::Yes) : Input::Click(); if (Poke.X >= 0) { Mouse = Poke; Click = true; } const bool menu = Menu(G, P);
	if (pc->bShowMouseCursor != (menu && !focus && !touch && !Film::On())) { pc->bShowMouseCursor = !pc->bShowMouseCursor; } static int mode = -1; if (mode != int(menu)) { mode = menu; if (menu) { FInputModeGameAndUI m; m.SetHideCursorDuringCapture(false); pc->SetInputMode(m); } else pc->SetInputMode(FInputModeGameOnly()); }
	static bool veil = false; if (Film::On() || World::Showing() || Bought::On()) veil = true;  /* a tap meant for a shot does not press what lies under it */
	if (Film::On()) { FilmWords(); if (Input::Hit(EAct::Yes) || Input::Hit(EAct::Back) || Input::Hit(EAct::Up) || Input::Hit(EAct::Pause) || (touch && Input::Click()) || Press == TEXT("Skip film")) { Press.Reset(); Film::Stop(); } return; }
	if (static const bool plain = FParse::Param(FCommandLine::Get(), TEXT("OrePlain")); plain && World::Showing()) { Press.Reset(); return; } if (World::Showing()) { float al = 0; const FString t = World::Title(al); const float z = K.Phone ? 20 : 40, tw = Width(t, z, true) + K.Pad * 2, ty = K.Phone ? 26 : 84; Box(W / 2 - tw / 2, ty, tw, z * 1.62f, A_(Ink, .9f * al)); Text(W / 2, ty + z * .04f, t, z, A_(Enamel, al), 1, true); Box(W / 2 - tw / 2, ty + z * 1.32f, tw, K.Line * 1.6f, A_(Orange, al)); Press.Reset(); Poke = FVector2f(-1, -1); return; }  // a stage of the Works was raised: a few seconds to look at it
	Bought::Tick(G, P, Dt); if (Bought::On()) {  // something was just bought: the panel makes room for it. Any button, key or tap goes on
		float al = 0; FString un; const FString t = Bought::Title(un, al); if (al > 0) { const float z = K.Phone ? 22 : 44, s = K.Phone ? K.Label : K.Body, tw = FMath::Max(Width(t, z, true), Width(un, s)) + K.Pad * 1.6f, h2 = z * 1.4f + (un.IsEmpty() ? 0 : s * 1.6f) + K.Pad * .5f, tx = K.Phone ? K.Mx : K.Mx + 8, ty = High - (K.Phone ? 26 : 84) - h2; Box(tx, ty, tw, h2, A_(Ink, .84f * al)); Box(tx, ty, K.Line * 2.5f, h2, A_(Orange, al)); Text(tx + K.Pad * .8f, ty + K.Pad * .2f, t, z, A_(Enamel, al), 0, true); if (!un.IsEmpty()) Text(tx + K.Pad * .8f, ty + K.Pad * .2f + z * 1.4f, un, s, A_(Enamel, al * .85f)); }
		if (Bought::At() > .4 && (Input::Hit(EAct::Yes) || Input::Hit(EAct::Back) || Input::Hit(EAct::Pause) || Input::Click() || Press == TEXT("Go on"))) Bought::Skip(); Story_(); Input::Glass({}); Press.Reset(); Poke = FVector2f(-1, -1); return; }
	// Drop the release that dismissed the shot. The next deliberate click belongs to the menu.
 if (veil) { veil = false; Input::Drop(); Click = false; }
	{ static IConsoleVariable* cv = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")); static const float made = cv ? cv->GetFloat() : 100; static int fine = 1; static int want = -1; if (want < 0 && !FParse::Value(FCommandLine::Get(), TEXT("OreFine="), want)) want = 9; const int now = want < 3 ? want : FMath::Clamp(Input::Set().Fine, 0, 2); if (cv && fine != now) { fine = now; cv->Set(FMath::Min(100.f, made * (fine == 0 ? .75f : fine == 2 ? 1.25f : 1.f)), ECVF_SetByCode); } }  /* Picture in the options: how many of the screen's pixels are really drawn */
	if (!Soon.IsEmpty()) { G->Say(Soon); Soon.Reset(); }
	if (P->Mode != EMode::Docked || Tab != PCharter) Sel[PCharter] = 0;
	if (P->Mode != EMode::Docked || Tab != PHome) Sub[PHome] = 0; if (P->Mode != EMode::Docked) LinePage = false; if (!Story::Claim()) Scene(false); const int page = G->Title ? 100 : G->Paused ? 101 : Story::Claim() ? 103 : Open || P->Mode == EMode::Docked ? (Tab == PChart && Book ? 104 : Tab == PShop && LinePage ? 105 : Tab) : 102; if (page != PageWas) { PageWas = page; PageAt = G->Clock; Fit = 0; FocusId.Reset(); Sure = false; }
	if (Ghost && (G->Title || Story::Card())) { Ghost->DestroyComponent(); Ghost = nullptr; Hold = -1; }
	if (Story::Card()) { Story_(); Walk(); Press.Reset(); Poke = FVector2f(-1, -1); return; } if (G->Title || G->Paused) { Pause(); Walk(); News(); Press.Reset(); Poke = FVector2f(-1, -1); return; }
	const bool docked = P->Mode == EMode::Docked, back = Input::Hit(EAct::Back), pause = Input::Hit(EAct::Pause); Records();
	if (Story::Claim()) { Open = true; Form(); Story_(); News(); Walk(); Input::Glass({}); Press.Reset(); Poke = FVector2f(-1, -1); return; }
	if (back || pause) { if (Hold >= 0) Hold = -1; else if (P->Choice >= 0) P->Choice = -1; else if (Open && Tab == PChart && Book) Book = false; else if (docked && Tab == PShop && LinePage) LinePage = false; else if (Tab == PYard && docked && Pick >= 0) Pick = -1; else if (Open && !docked) Open = false; else if (docked && Tab != PHome && !Input::Hit(EAct::Pause)) { Tab = PHome; } else if (pause) { G->Paused = true; PageAt = G->Clock; Options = false; } }
	if (Input::Hit(EAct::Chart) && Story::Allow(PChart)) { if (docked) Tab = Tab == PChart ? PHome : PChart; else if (P->Mode == EMode::Flying) { Open = !Open; Tab = PChart; } }
	const bool yard = Tab == PYard && docked; if (!yard && Ghost) { Ghost->DestroyComponent(); Ghost = nullptr; Hold = -1; }
	if (docked) Open = true; else if (Open) Tab = PChart;
	if (P->Choice >= 0) Wreck(); else if (Open) { switch (Tab) { case PHome: Home(); break; case PMarket: Market(); break; case PShop: if (LinePage) SecondYard(); else Shop(); break; case PWorks: Works(); break; case PCharter: Charter(); break; case PAwning: Awning(); break; case PYard: Yard(); break; default: if (Book) Named(); else Chart(); } if (Film::On()) return; if (P->Mode == EMode::Docked) Places(); } else { Air = true; Flight(); }
	if (Air) { News(); Story_(); } else { Story_(); News(); }  /* in flight the words stand on top of what has just happened */ Walk(); if (!Tip.IsEmpty() && Input::Hand() == EHand::Keys && !focus) { const float s = K.Label, tw = FMath::Min(520.f, Width(Tip, s) + 28), hx = FMath::Clamp(Mouse.X + 18, 8.f, W - tw - 8), hy = Mouse.Y + 24; const int n = L.Num(); Box(hx, hy, tw, 32, Ink); float e = Wrap(hx + 14, hy + 7, tw - 26, Tip, s, Enamel); L[n].B.Y = e - hy + 7; if (e > High - 10) for (int i = n; i < L.Num(); i++) L[i].A.Y -= e - hy + 34; }
	Input::Glass(MoveTemp(Glass)); Press.Reset(); Poke = FVector2f(-1, -1);
}
void SScreen::Places() {  // where you can stand in the yard, along the top; on a phone, down the left
	const auto& S = G->S; static const TCHAR* T[] = {TEXT("Yard 3"), TEXT("Market"), TEXT("Workshop"), TEXT("Charter"), TEXT("Chart"), TEXT("Awning"), TEXT("Deck"), TEXT("Works")}; const int order[] = {PHome, PMarket, PShop, PYard, PCharter, PAwning, PWorks, PChart}; TArray<int> on; for (int i : order) if (Story::Allow(i)) on.Add(i); const int at = on.Find(Tab); if (at < 0) Tab = PHome;
	if (on.Num() > 1 && Hold < 0) { int go = Input::Hit(EAct::Next) - Input::Hit(EAct::Prev); if (go && at >= 0) { Tab = on[(at + go + on.Num()) % on.Num()]; G->Sound(TEXT("Tick"), .5f); Pick = -1; Book = LinePage = false; } }
	auto pick = [&](int i) { Tab = i; Pick = -1; Hold = -1; Book = LinePage = false; };
	if (K.Phone) { const float w = 82, h = FMath::Min(48.f, (High - 12 - 21) / FMath::Max(1, on.Num()));  /* the last one ends above the bar that swipes the game away */ float y = 12; for (int i : on) { bool hot; if (Act(K.Mx - 6, y, w, h, T[i], true, false, &hot)) pick(i); Box(K.Mx - 6, y, w, h - 2, Tab == i ? Enamel : A_(Ink, .8f)); Text(K.Mx - 6 + w / 2, y + h / 2 - 10, T[i], 15, Tab == i ? Ink : Enamel, 1, true); if (Story::Points() == i && Tab != i) Disc(K.Mx - 6 + w - 7, y + 8, 4, Orange); y += h; } }
	else { float x = K.Mx; if (Input::Hand() == EHand::Pad && on.Num() > 1) x += Cap(x, K.My + K.Btn / 2 - K.Label * .62f, EAct::Prev, K.Label) + 14; for (int i : on) { const float w = Width(T[i], K.Body, true) + 40; bool hot; if (Act(x, K.My, w, K.Btn, T[i], true, false, &hot)) pick(i); Box(x, K.My, w, K.Btn, Tab == i ? Enamel : hot ? Raised : A_(Ink, .86f)); Text(x + w / 2, K.My + K.Btn / 2 - K.Body * .62f, T[i], K.Body, Tab == i ? Ink : Enamel, 1, true); if (Story::Points() == i && Tab != i) Disc(x + w - 10, K.My + 10, 5, Orange); x += w; } if (Input::Hand() == EHand::Pad && on.Num() > 1) Cap(x + 14, K.My + K.Btn / 2 - K.Label * .62f, EAct::Next, K.Label); }
	if (CashNow < 0) CashNow = S.cash; CashNow = FMath::FInterpTo(CashNow, S.cash, G->GetWorld()->GetDeltaSeconds(), 8); if (FMath::Abs(CashNow - S.cash) < 1) CashNow = S.cash; const FString c = Num(CashNow) + TEXT(" cr"), l = S.lien > 0 ? Num(S.lien) + TEXT(" cr still owed") : FString(TEXT("Nothing owed")); 
	if (K.Phone) { const float w = FMath::Max(Width(c, 20, true) + 8, Width(l, 13)) + 20, x = K.Mx + 86; MoneyR = x + w; Box(x, 12, w, 46, A_(Ink, .86f)); Digits(x + 10, 14, c, 20, Enamel); Text(x + 10, 37, l, 13, Dim); } else { const float w = FMath::Max(Width(c, 34, true) + 14, Width(l, K.Label)) + 32; Box(W - K.Mx - w, K.My - 6, w, K.Btn + 12, A_(Ink, .86f)); Digits(W - K.Mx - 16, K.My - 5, c, 34, Enamel, 2); Text(W - K.Mx - 16, K.My + 36, l, K.Label, Dim, 2); }
}
void SScreen::News() {
	const double t = G->Clock; const auto say = Story::Say(); const bool talk = say.Alpha > 0, form = Story::Claim(), docked = Open && !form && P->Mode == EMode::Docked, slot = Air && K.Phone, deck = K.Phone && docked && Tab == PYard && Pick < 0, corner = K.Phone && docked && (Tab == PWorks || Tab == PChart); TopEnd = talk ? SayEnd : 0; SlotEnd = RowTop = FootTop = 0;
	const float foot = !Air || K.Phone ? 0 : talk ? High - LowAt + 31 : High - LowAt - 24;  /* what happens is told over the prompt, or in its place while somebody speaks */ const float top = slot ? 10 : deck || corner ? 16 : K.Phone ? 62 : 176, right = W - K.Side - K.Mx; float y = slot ? top : talk && SayEnd > 0 ? FMath::Max(top, SayEnd + K.Pad * .6f) : top, cx = form ? (K.Phone ? (PaperR > 0 ? (PaperR + W) / 2 : W / 2) : (W - 760 - K.Mx) / 2) : deck ? (MoneyR + W - K.Mx) / 2 : corner ? (MoneyR + right + K.Mx * .2f) / 2 : Open ? (K.Phone ? (K.Mx + 80 + right) / 2 : right / 2) : W / 2; if (corner) y = top; /* two panes fill these pages on a phone: the notice goes beside the money */
	if (Open && !K.Phone && !form) y = FMath::Max(y, Tab == PChart ? High - 110.f : 190.f);  /* the chart keeps its buttons at the top, so words go to the foot of it */ const float room0 = form ? (K.Phone ? (PaperR > 0 ? W - PaperR - 40 : 420.f) : W - 760 - K.Mx * 3) : deck ? W - K.Mx - MoneyR - K.Pad * 3 : Open && K.Phone ? W - K.Side - K.Mx * 2 - 90 : K.Phone ? 440.f : FMath::Min(W * .6f, 900.f); const double hold = FMath::Max(3.5, G->Toast.Len() * .065); const int other = Other();
	if (slot) y = 6; if (Moment(cx, y, room0, foot)) { if (!foot) TopEnd = FMath::Max(TopEnd, y); if (slot) SlotEnd = y; } else if (const float ga = float(t - G->GoodAt); ga >= 0 && ga < 2.6f && !Open) {  /* the one thing this game is about: the words part along a line, as the rock did */
		if (Noted()) G->ToastAt = FMath::Max(G->ToastAt, t - .1);  /* a notice waits its turn */ const bool row = (slot || (foot > 0 && talk)) && !G->GoodSub.IsEmpty();  /* all on one line along the top edge of a phone, and under somebody's words */ const float z = K.Phone ? 25 : 52, s = K.Body, a = FMath::Clamp(FMath::Min(ga * 9, (2.6f - ga) * 4), 0.f, 1.f), k = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(ga / .5f, 0.f, 1.f), 3.f), w1 = Width(G->GoodTop, z, true), w2 = Width(G->GoodSub, s), w = (row ? w1 + w2 + K.Pad : FMath::Max(w1, w2)) + K.Pad * 2, h = z * 1.42f + (row ? 0.f : G->GoodSub.IsEmpty() ? K.Pad * .3f : s * 1.9f), x = cx - w / 2; if (foot > 0) { y = foot - h; (talk ? FootTop : RowTop) = y; }
		Box(x, y, w, h, A_(Ink, .9f * a)); Take(x, y, w, h); if (!foot) TopEnd = FMath::Max(TopEnd, y + h); if (slot) SlotEnd = y + h; Text(row ? x + K.Pad + w1 / 2 : cx, y + z * .04f, G->GoodTop, z, A_(Enamel, a), 1, true); Box(cx - w * .5f * k, y + z * 1.32f, w * k, K.Line * 1.6f, A_(Orange, a)); if (row) Text(x + w - K.Pad, y + z * .04f + (z - s) * .95f, G->GoodSub, s, A_(Enamel, a), 2); else if (!G->GoodSub.IsEmpty()) Text(cx, y + z * 1.32f + s * .45f, G->GoodSub, s, A_(Enamel, a), 1); }
	else if (Air && Noted() && !other) G->ToastAt = FMath::Max(G->ToastAt, t - .1);  /* letting go comes first */
	else if (Noted() && !(K.Phone && Open && (Tab == PShop || form) && talk)) { if (slot) y = top; const float a = FMath::Clamp(hold - (t - G->ToastAt), 0., .25) * 4, s = corner ? K.Label : K.Body, room = corner ? right + K.Mx * .2f - MoneyR - K.Pad * 2.6f : room0, w = FMath::Min(room, Width(G->Toast, s, true)); const int n = L.Num(); Box(cx - w / 2 - K.Pad * .7f, y - K.Pad * .3f, w + K.Pad * 1.4f, 10, A_(Ink, .9f * a)); const float e = Wrap(cx, y, room + 2, G->Toast, s, A_(Enamel, a), 1, true); L[n].B.Y = e - y + K.Pad * .6f; if (foot > 0) { const float up = foot - L[n].A.Y - L[n].B.Y; for (int i = n; i < L.Num(); i++) L[i].A.Y += up; (talk ? FootTop : RowTop) = L[n].A.Y; } else TopEnd = FMath::Max(TopEnd, L[n].A.Y + L[n].B.Y); if (slot) SlotEnd = L[n].A.Y + L[n].B.Y; Take(L[n].A.X, L[n].A.Y, L[n].B.X, L[n].B.Y); }
	const auto& S = G->S; if (S.threat != Threat::None && !G->Paused && !G->Title) { FString s = Str(ThreatNames[int(S.threat)]); if (S.threat == Threat::Stream) { const TCHAR* F[] = {TEXT("west"), TEXT("east"), TEXT("north"), TEXT("south")}; s += FString(TEXT(" from the ")) + F[S.threatSide]; } const int left = FMath::Max(1, FMath::CeilToInt((S.threatAt - S.hours) / HoursPerSecond));
 s += FString::Printf(TEXT("   %d:%02d"), left / 60, left % 60); const float z = K.Body, w = Width(s, z, true), X = (Open && !K.Phone) || (Air && K.Phone) ? K.Mx : W / 2 - w / 2 - z, Y = Open ? High - K.My - z * 2.2f : K.Phone ? High - 30 : K.My; if (Open && Tab == PYard && !K.Phone) {
   const float alertY = High - K.My * .5f - (K.Touch ? 206 : 178) - z * 2.25f;
   Box(K.Mx, alertY, w + z * 3, z * 1.9f, A_(Ink, .94f));
   Tri(K.Mx + z, alertY + z * .95f, z * .9f, Red);
   Text(K.Mx + z * 2.1f, alertY + z * .3f, s, z, Enamel, 0, true);
  } else if (!(Open && Tab == PYard)) { Box(X, Y, w + z * 3, z * 1.9f, A_(Ink, .9f)); Tri(X + z, Y + z * .95f, z * .9f, Red); Text(X + z * 2.1f, Y + z * .3f, s, z, Enamel, 0, true); } }
}
void SScreen::Story_() {  // what is being said, and the black cards between places
	if (Story::Card()) { const auto& c = Story::Words(); Box(0, 0, W, High, A_(FLinearColor(0, 0, 0, 1), c.Black)); const int beat = Story::Beat();
  if ((beat == 21 || beat == 22) && c.Text.Num() == 2) {
   const bool log = beat == 22;
   const float unit = FMath::Min(High / 760.f, W / 1360.f);
   const float width = unit * 1110, height = unit * 548, x = (W-width)/2, y = (High-height)/2;
   const auto paper = A_(log ? FLinearColor(.016f,.026f,.034f) : Enamel, c.Alpha);
   const auto ink = A_(log ? Enamel : Ink, c.Alpha);
   const auto accent = A_(log ? Gold : FLinearColor(.36f,.055f,.008f), c.Alpha);
   const auto ruling = A_(ink,.23f);
   Pane(x, y, width, height, paper);
   const float left = x+unit*52, right = x+width-unit*52;
   Box(x,y,unit*9,height,accent);
   Text(left, y+unit*35, log ? TEXT("Gunnel Niemi") : TEXT("Ceres Water and Power"), 23*unit, ink, 0, true);
   Text(right, y+unit*35, log ? TEXT("Survey log") : TEXT("Wren"), 23*unit, ink, 2);
   Line(left,y+unit*83,right,y+unit*83,ruling,K.Line);
   Text(left,y+unit*108,log ? TEXT("No. 14") : TEXT("Transfer of ownership"), 45*unit, ink, 0, true);
   const float next = Wrap(left,y+unit*191,right-left,c.Text[0],29*unit,ink);
   Wrap(left,next+unit*18,right-left,c.Text[1],26*unit,ink);
   Line(left,y+unit*354,right,y+unit*354,ruling,K.Line);
   const float row = y+unit*380;
   Text(left,row,log ? TEXT("Destination") : TEXT("Balance due"),23*unit,ink);
   Text(left,row+unit*40,log ? TEXT("Yard 3, Ceres") : Num(LienStart)+TEXT(" cr"),32*unit,accent,0,true);
   Text(left+unit*380,row,log ? TEXT("Freighter passage") : TEXT("Deducted from pay"),23*unit,ink);
   Text(left+unit*380,row+unit*40,log ? TEXT("16 months") : Pct(LienShare),32*unit,accent,0,true);
   if (c.Wait && Btn(right-unit*270,row,unit*270,FMath::Max(44.f,unit*82),c.Button,true,true,FString(),log ? TEXT("Go to Ceres") : TEXT("Go on"))) Story::Go();
   return;
  }
  const float s = K.Phone ? 19 : 32, w = FMath::Min(W * .62f, K.Phone ? 520.f : 980.f); float y = High * .36f; for (const auto& t : c.Text) y = Wrap(W / 2 - w / 2, y, w, t, s, A_(Enamel, c.Alpha)) + s * .55f; if (c.Wait) { const float bw = K.Phone ? 150 : 240; if (Btn(W / 2 - w / 2, y + s, bw, K.Btn, c.Button, true, true)) Story::Go(); } return; }
	SayEnd = 0; const auto s = Story::Say(); if (s.Alpha <= 0 || !Input::Set().Subs) return; if (Bought::On()) {  /* somebody comes in to land: the words stand low beside her name, clear of the ship */ const float z = K.Phone ? 14 : 24, x0 = K.Mx + (K.Phone ? 236 : 420), ww = FMath::Min(W - x0 - K.Mx, FMath::Max(Width(s.Text, z) + 4, Width(s.Who, z * .78f, true))); const int n = L.Num(); Box(0, 0, 1, 1, A_(Ink, .84f * s.Alpha)); Text(x0, 0, s.Who, z * .78f, A_(Dim, s.Alpha), 0, true); const float e = Wrap(x0, z * 1.05f, ww + 2, s.Text, z, A_(Enamel, s.Alpha)), up = High - (K.Phone ? 26 : 84) - e - K.Pad * .4f; L[n].A = {x0 - K.Pad * .8f, -K.Pad * .5f}; L[n].B = {ww + K.Pad * 1.6f, e + K.Pad * .9f}; for (int i = n; i < L.Num(); i++) L[i].A.Y += up; return; } const bool low = Air && !(K.Phone && P->Paired());  /* in flight the words stand low, and the upper middle is left to the rock */ const bool form = Story::Claim(), side = Open && (Tab != PYard || Pick >= 0), deck = K.Phone && Open && !side && !form; const float z = K.Phone ? (Open && Tab == PYard && Pick >= 0 ? 13 : 16) : 26 /* smaller beside an open machine, so the machine stays in sight */, room = form ? (K.Phone ? (PaperR > 0 ? W - PaperR - K.Pad * 1.6f - 16 : 640.f) : W - 760 - K.Mx * 3) : K.Phone ? FMath::Min(W * .52f, 430.f) : 880;
	const float cx = form ? (K.Phone ? (PaperR > 0 ? (PaperR + W) / 2 : W / 2) : (W - 760 - K.Mx) / 2) : deck ? (MoneyR + W - K.Mx) / 2 : low && K.Phone ? (150 + W - 262) / 2 : !side ? W / 2 : K.Phone ? (K.Mx + 86 + W - K.Side - K.Mx) / 2 : (W - K.Side - K.Mx) / 2, rw = form ? room : deck ? W - K.Mx - MoneyR - K.Pad * 3 : side ? (K.Phone ? W - K.Side - K.Mx * 2 - 100 : FMath::Min(room, W - K.Side - K.Mx * 3 - K.Pad * 1.6f)) : low && K.Phone ? W - 262 - 150 - K.Pad * 1.6f : low && K.Touch ? FMath::Min(room, W - 818 - K.Pad * 1.6f) : !K.Phone && W < 1700 ? FMath::Min(room, W - 780) : room;
	const float y = form ? (K.Phone ? 16 : High * .74f) : K.Phone ? (deck ? 19 : Open && Tab == PChart ? High - 118 : Open ? 70 : FMath::Max(52.f, SlotEnd + K.Pad)) : Open ? (Tab == PChart || Tab == PShop ? High - 262 /* in the workshop the boat is what the page is about: the words stand under her, not over her cabin */ : K.Touch ? 157 : 136) : W < 1700 ? 178 : 96; const FString who = s.Who; const float wide = FMath::Min(rw, FMath::Max(Width(s.Text, z) + 4, Width(who, z * .78f, true))); const float lx = low && !K.Touch && !Open && !form ? Story::Grip() >= 0 ? K.Mx + K.Pad * .8f /* with the line in the gripper: she is in the middle, the gripper lower right */ : FMath::Max(cx - wide / 2, FMath::Min(W * .47f, W - K.Mx - wide - K.Pad * 1.6f)) : cx - wide / 2;  /* in flight with keys or a pad her own boat fills the lower left: the words start right of the middle and leave her in sight */ const int n = L.Num(); Box(0, 0, 1, 1, A_(Ink, (Open ? K.Phone ? 1.f : .96f : .88f) * s.Alpha)); Text(lx, y, who, z * .78f, A_(Dim, s.Alpha), 0, true); const float e = Wrap(lx, y + z * 1.05f, wide + 2, s.Text, z, A_(Enamel, s.Alpha)); L[n].A = {lx - K.Pad * .8f, y - K.Pad * .5f}; L[n].B = {wide + K.Pad * 1.6f, e - y + K.Pad * .9f}; if (low) { const float up = (K.Phone ? High - (LowAt > 104 ? 72 : 8) : FMath::Min(High - LowAt - 52, FootTop > 0 ? FootTop - 10 : High)) - L[n].A.Y - L[n].B.Y; for (int i = n; i < L.Num(); i++) L[i].A.Y += up; RowTop = L[n].A.Y; } else SayEnd = !K.Phone && Open && Tab == PShop ? 0 : L[n].A.Y + L[n].B.Y; if (form && K.Phone) { const float down = High - 10 - L[n].A.Y - L[n].B.Y; for (int i = n; i < L.Num(); i++) L[i].A.Y += down; }  /* at the foot, under the ice */ Take(L[n].A.X, L[n].A.Y, L[n].B.X, L[n].B.Y);
}
void SScreen::Recut(bool film) { L.Reset(); Hits.Reset(); if (film) FilmWords(); }  // the scene cut after this frame's words were laid out: lay them out again, without reading the controls twice
void SScreen::FilmWords() {  // the year and one line, low on the left, clear of the picture
	const auto& w = Film::Words(); const float q = High / 1080; float bar = FMath::Max(0.f, (High - W / 2.39f) / 2); if (w.Black > 0) Box(0, 0, W, High, FLinearColor(0, 0, 0, FMath::Min(1.f, w.Black))); Box(0, 0, W, bar, FLinearColor::Black); Box(0, High - bar, W, bar, FLinearColor::Black);
	FLinearColor c = Enamel; c.A = w.Alpha; const float z = K.Phone ? 17 : 26; float x = W * .085f, y = High - FMath::Max(bar, 120.f * q) + 30 * q - (K.Phone ? 12 : 0); if (w.Alpha > .01f) { const int n = L.Num(); if (K.Touch) Box(0, 0, 1, 1, A_(Ink, .84f * w.Alpha)); float in = 0; if (!w.Year.IsEmpty()) { Text(x, y - z * .27f, w.Year, z * 1.46f, c, 0, true); in = z * 4.9f; } Wrap(x + in, y + (K.Phone && Film::On() && !Film::Playing_() ? 14 : 0), W * (K.Phone ? .83f : .64f), w.Line, z, c); if (K.Touch && L.Num() > n + 1) {  /* on glass the words stand on a plate of their own, clear of the bar that swipes the game away */ float x0 = W, x1 = 0, y0 = High, y1 = 0; for (int i = n + 1; i < L.Num(); i++) { const auto& m = L[i]; x0 = FMath::Min(x0, m.A.X); x1 = FMath::Max(x1, m.A.X + m.B.X); y0 = FMath::Min(y0, m.A.Y); y1 = FMath::Max(y1, m.A.Y + m.Size * 1.3f); } const float px = K.Pad * .8f, py2 = K.Pad * .45f, up = FMath::Min(0.f, High - (K.Phone ? 24.f : 36.f) - py2 - y1); for (int i = n + 1; i < L.Num(); i++) L[i].A.Y += up; L[n].A = {x0 - px, y0 + up - py2}; L[n].B = {x1 - x0 + px * 2, y1 - y0 + py2 * 2}; } }
	if (w.Title > .01f) {  // the name, whole, then parted along one line
		c.A = w.Title; const FString t = TEXT("CLEAN SPLIT"); const float s = 96 * q, sp = 24 * q; float tw = -sp; for (int i = 0; i < t.Len(); i++) tw += (t[i] == ' ' ? 34 * q : Width(t.Mid(i, 1), s, true)) + sp; const float X0 = W / 2 - tw / 2, y0 = 196 * q, cut = y0 + s * .66f, g = 6 * w.Split * q;
		for (int half = 0; half < 2; half++) { L.Add({FMark::Clip, {0, half ? cut + g : 0}, {W, half ? High - cut - g : cut - g}, c}); float X = X0 + (half ? g * .5f : -g * .5f); for (int i = 0; i < t.Len(); i++) { if (t[i] == ' ') { X += 34 * q + sp; continue; } X += Text(X, y0 + (half ? g : -g), t.Mid(i, 1), s, c, 0, true) + sp; } L.Add({FMark::Unclip, {0, 0}, {0, 0}, c}); }
	}
	if (w.Time < 6) { FLinearColor d = Dim; d.A = FMath::Clamp(6 - float(w.Time), 0.f, 1.f); const FString n = Input::Hand() == EHand::Touch ? FString(TEXT("Tap to skip")) : (Input::Hand() == EHand::Pad ? Input::Name(EAct::Yes) : FString(Film::Playing_() ? TEXT("Space") : TEXT("Enter"))) + TEXT(" to skip"); if (K.Touch) { const float tw = Width(n, K.Label), ty = K.Phone ? 24.f : 40.f; Box(W - K.Mx - tw - K.Pad * .6f, ty - K.Pad * .35f, tw + K.Pad * 1.2f, K.Label * 1.3f + K.Pad * .7f, A_(Ink, .84f * d.A)); d = Enamel; d.A = FMath::Clamp(6 - float(w.Time), 0.f, 1.f); Text(W - K.Mx, ty, n, K.Label, d, 2); } else Text(W - K.Mx, High - K.Label * 2.2f, n, K.Label, d, 2); }
}
// ---------------------------------------------------------------- title, pause, options
void SScreen::Opts(float x, float y, float w) {
	auto& s = Input::Set(); bool ch = false; if (!K.Touch) K.Btn = 50; const float foot = High - (K.Phone ? 24.f : K.My) - K.Btn, rh = K.Btn + K.Pad * .35f; Begin(TEXT("options"), x, y, w, foot - y - K.Pad * .4f, rh); y -= Roll.FindRef(ListKey); auto row = [&](const TCHAR* n, const FString& v, TFunctionRef<void(int)> f) { Text(x, y + K.Btn / 2 - K.Body * .62f, n, K.Body, Enamel); const float b = K.Btn, X = x + w - b; if (Btn(X, y, b, b, TEXT("+"), true, false, FString(), FString(n) + TEXT(" more"))) { f(1); ch = true; } if (Btn(X - w * .34f - b, y, b, b, TEXT("-"), true, false, FString(), FString(n) + TEXT(" less"))) { f(-1); ch = true; } Box(X - w * .34f, y, w * .34f, K.Btn, A_(Ink, .78f)); Text(X - w * .17f, y + K.Btn / 2 - K.Body * .62f, v, K.Body, Enamel, 1, true); y += rh; };
	auto flip = [&](const TCHAR* n, bool& b, const TCHAR* yes, const TCHAR* no) { Text(x, y + K.Btn / 2 - K.Body * .62f, n, K.Body, Enamel); if (Btn(x + w - w * .34f - K.Btn * 2, y, w * .34f + K.Btn * 2, K.Btn, b ? yes : no, true, false, FString(), n)) { b = !b; ch = true; } y += rh; };
	flip(TEXT("Split the rock by"), s.Lift, TEXT("Letting go of the cutter"), TEXT("A second button")); if (!K.Touch) flip(TEXT("Hold to grip"), s.Grip, TEXT("On"), TEXT("Off")); row(TEXT("Look speed"), Pct(s.Speed), [&](int d) { s.Speed = FMath::Clamp(FMath::RoundToFloat((s.Speed + d * .1f) * 10) / 10, .4f, 2.f); }); flip(TEXT("Look up and down"), s.Invert, TEXT("Turned over"), TEXT("Normal")); if (!K.Phone) row(TEXT("Volume"), Pct(s.Loud), [&](int d) { s.Loud = FMath::Clamp(FMath::RoundToFloat((s.Loud + d * .1f) * 10) / 10, 0.f, 1.f); FApp::SetVolumeMultiplier(s.Loud); }); if (!K.Phone) row(TEXT("Text size"), Pct(s.Text), [&](int d) { s.Text = FMath::Clamp(FMath::RoundToFloat((s.Text + d * .1f) * 10) / 10, 1.f, 1.3f); }); row(TEXT("Speech"), Pct(s.Speech), [&](int d) { s.Speech = FMath::Clamp(FMath::RoundToFloat((s.Speech + d * .1f) * 10) / 10, 0.f, 1.f); }); flip(TEXT("Subtitles"), s.Subs, TEXT("On"), TEXT("Off")); static const TCHAR* Finer[] = {TEXT("Faster"), TEXT("As made"), TEXT("Sharper")}; row(TEXT("Picture"), Finer[FMath::Clamp(s.Fine, 0, 2)], [&](int d) { s.Fine = FMath::Clamp(s.Fine + d, 0, 2); }); flip(TEXT("Vibration"), s.Shake, TEXT("On"), TEXT("Off")); flip(TEXT("Controller marks"), s.Shapes, TEXT("PlayStation"), TEXT("Xbox")); End(y); if (ch) Input::SaveSet(); if (Btn(x, foot, w * .34f, K.Btn, TEXT("Back")) || Input::Hit(EAct::Back)) { Options = false; FocusId.Reset(); }
}
void SScreen::Pause() {
	const bool t = G->Title; if (K.Phone) K.Btn = 44; Box(0, 0, W, High, FLinearColor(0, 0, 0, t && !Options ? .0f : .82f)); const float x = K.Phone ? K.Mx : 96; float y = K.Phone ? 22 : 130; if (t && !Options) { FMark m{FMark::Fill, {0, 0}, {W, High}, FLinearColor(0, 0, 0, .5f)}; const float fx = K.Phone ? 480 : 1150; m.B = {fx, High}; m.C = FLinearColor(0, 0, 0, .86f); m.Size = -1; m.P = {{0, 0}, {fx, 0}, {fx, High}, {0, High}}; L.Add(m); } Text(x, y, Options ? TEXT("Options") : TEXT("Clean Split"), K.Phone ? 34 : 88, Enamel, 0, true); y += K.Phone ? 54 : 150;
	if (!t && !Options && (Input::Hit(EAct::Back) || Input::Hit(EAct::Pause)) && G->Clock > PageAt - 1) { G->Paused = false; return; } if (Options) { Opts(x, y, K.Phone ? 560 : 860); return; }
	const float w = K.Phone ? 230 : 420, g = K.Btn + (K.Phone ? 5 : 14); auto item = [&](const TCHAR* n, bool prime = false, const TCHAR* id = nullptr) { const bool r = Btn(x, y, w, K.Btn, n, true, prime, FString(), id ? id : n); y += g; return r; };
	if (Sure) { Wrap(x, y, w * 1.6f, TEXT("Start again from the beginning? Your present game is kept in a file beside the new one."), K.Body, Enamel); y += K.Body * 3.4f; if (item(TEXT("Start a new game"), true)) { G->NewGame(); return; } if (item(TEXT("Keep playing this one"))) Sure = false; return; }
	if (item(t ? TEXT("Continue") : TEXT("Carry on"), true)) { G->Paused = G->Title = false; return; }
	if (!t && P->Mode == EMode::Flying && !Story::On()) if (item(TEXT("Call a tow"))) { G->Paused = false; P->Rescue(); return; } if (Story::On() && !t) if (item(TEXT("Skip the first shift"))) { G->Paused = false; Story::Skip(); return; }
	if (P->Mode == EMode::Docked) { if (item(TEXT("Watch the opening"))) { G->Paused = G->Title = false; Film::Start(G, P); return; } if (item(TEXT("Play the first shift again"))) { G->Paused = G->Title = false; Story::Start(G, P, true); return; } }
	if (item(TEXT("New game"))) { Sure = true; FocusId.Reset(); } if (item(TEXT("Options"))) { Options = true; FocusId.Reset(); } if (!PLATFORM_IOS && item(t ? TEXT("Quit") : TEXT("Save and quit"))) { G->SaveGame(); UKismetSystemLibrary::QuitGame(G, Cast<APlayerController>(P->GetController()), EQuitPreference::Quit, false); }
	if (t || W < 700) return; struct R { EAct a; const TCHAR* t; }; static const R Q[] = {{EAct::Look, TEXT("Look")}, {EAct::Move, TEXT("Push, and slide sideways")}, {EAct::Up, TEXT("Rise")}, {EAct::Down, TEXT("Sink")}, {EAct::Stop, TEXT("Stop dead")}, {EAct::Sound, TEXT("Sound the rock")}, {EAct::Cut, TEXT("Heat it, let go to split it")}, {EAct::Catch, TEXT("Catch the pieces")}, {EAct::Rest, TEXT("Rest the Heron's quick arm")}, {EAct::Go, TEXT("Fly to the marked rock")}, {EAct::Home, TEXT("Fly home")}, {EAct::Use, TEXT("Dock, collect, board")}, {EAct::Ping, TEXT("Survey pulse")}, {EAct::Rig, TEXT("Set up or shield an outpost")}, {EAct::View, TEXT("Close camera")}, {EAct::Chart, TEXT("Chart")}, {EAct::One, TEXT("Supplies")}};
	const float X = K.Phone ? 330 : 720, s = K.Phone ? 14 : 23; float Y = K.Phone ? 26 : 172; if (Input::Hand() == EHand::Touch) { for (const TCHAR* l : {TEXT("Left thumb, anywhere: push and slide"), TEXT("Right thumb, anywhere: look"), TEXT("Hold Cut to heat, slide the same thumb to aim, lift to split"), TEXT("Pinch to zoom on the deck")}) { Y = Wrap(X, Y, W - X - K.Mx, l, s * 1.12f, Enamel) + s * .6f; } return; }
	for (auto& q : Q) { const float cw = Cap(X, Y, q.a == EAct::One && Input::Hand() == EHand::Pad ? EAct::Supply : q.a, s * .86f); float e = X + cw; if (q.a == EAct::Move && Input::Hand() == EHand::Keys) for (const TCHAR* k : {TEXT("A"), TEXT("S"), TEXT("D")}) { Box(e + 4, Y + s * .53f - s * .645f, s * 1.29f, s * 1.29f, Enamel); Text(e + 4 + s * .645f, Y + s * .04f, k, s * .77f, Ink, 1, true); e += s * 1.29f + 4; } Text(X + s * 8.2f, Y - s * .04f, q.t, s, Enamel); Y += s * 1.95f; }
}
// ---------------------------------------------------------------- flying
void SScreen::Prompt(EAct a, const FString& t, bool hold, float y, float mid) {  // the one thing to do now
	const float s = K.Phone ? 17 : 26; const bool glass = Input::Hand() == EHand::Touch; const FString lead = glass || !hold ? FString() : FString(TEXT("Hold")); float cw = 0; if (!glass && a != EAct::None && a != EAct::Look) cw = Cap(0, 0, a, s, false); const float lw = lead.IsEmpty() ? 0 : Width(lead, s) + s * .4f, gap = cw > 0 ? s * .55f : 0, tw = Width(t, s, true), all = lw + cw + gap + tw; float x = (mid > 0 ? mid : W / 2) - all / 2; Box(x - s * .7f, y - s * .45f, all + s * 1.4f, s * 2.1f, A_(Ink, .9f)); Take(x - s * .7f, y - s * .45f, all + s * 1.4f, s * 2.1f); if (lw > 0) x += Text(x, y, lead, s, Dim) + s * .4f; if (cw > 0) { if (a == EAct::Move && t.StartsWith(TEXT("Pull")) && Input::Hand() == EHand::Keys) { Box(x, y + s * .62f - s * .75f, cw, s * 1.5f, Enamel); Text(x + cw / 2, y + s * .05f, TEXT("S"), s * .9f, Ink, 1, true); } else Cap(x, y, a, s); x += cw + gap; } Text(x, y, t, s, Enamel, 0, true);
}
void SScreen::PrimerBadge(float x, float y, float size) {
    const auto prime = P->Crack.prime;
    if (prime == Prime::None) return;
    const bool cryo = prime == Prime::Cryo;
    const FString name = cryo ? TEXT("Cryo") : TEXT("Resonant");
    const float w = Width(name, size, true) + 2 * size;
    Box(x - w / 2, y, w, size * 1.6f, A_(Ink, .9f));
    const float cx = x - w / 2 + size * .75f, cy = y + size * .8f;
    if (cryo) Tri(cx, cy, size * .7f, Enamel);
    else Disc(cx, cy, size * .4f, Gold, size * .14f);
    Text(cx + size * .6f, y + size * .15f, name, size, Enamel, 0, true);
}
void SScreen::Wedges() {  // the Auk: five wedges side by side against the same marks. Level is what matters, so they stand on one line
	const auto& c = P->Crack; double lo, hi; Window(c, lo, hi); const float q = K.Dial, bw = 34 * q, gap = 16 * q, h = (K.Phone ? 200 : 230) * q, w = 5 * bw + 4 * gap, x = K.Mx + 30 * q + (K.Phone ? 134.f : 0.f), y = K.Phone ? 112.f : K.Touch ? 500.f : High * .36f; const bool on = P->GripWay == 2; double top = 0, low = 9; for (double v : c.wedge) { top = FMath::Max(top, v); low = FMath::Min(low, v); } const bool level = top - low <= LevelSet, in = c.strain >= lo && c.strain <= hi; const FLinearColor go(.40f, .80f, .50f);
	auto Yy = [&](double s) { return y + h - h * float(FMath::Clamp(s, 0., 1.)); }; Box(x - 22 * q, y - 46 * q, w + 44 * q, h + 104 * q, A_(Ink, .86f)); Take(x - 22 * q, y - 46 * q, w + 44 * q, h + 104 * q); Text(x, y - 38 * q, !on ? TEXT("Getting on") : level ? TEXT("Level") : TEXT("Uneven"), 24 * q, !on ? Dim : level ? go : top - low > WedgeBurst * .7 ? Red : Orange, 0, true);
	Box(x - 10 * q, Yy(hi), w + 20 * q, Yy(lo) - Yy(hi), in && level ? go : A_(Green, .55f)); Box(x - 10 * q, Yy(lo), w + 20 * q, 2 * q, Enamel); Box(x - 10 * q, Yy(hi), w + 20 * q, 2 * q, Enamel);
	for (int i = 0; i < NWedges; i++) { const float a = x + i * (bw + gap); const bool at = i == c.at; const double v = c.wedge[i]; Box(a, y, bw, h, A_(Enamel, .10f)); Box(a, Yy(v), bw, y + h - Yy(v), v - low > WedgeBurst * .7 ? Red : at ? Orange : Enamel); if (at) { Tri(a + bw / 2, y + h + 20 * q, 16 * q, Orange); } }
	PrimerBadge(x + w * .5f, y + h + 60 * q, 22 * q);
	const float heat = G->S.toolHeat; Box(x, y + h + 40 * q, w, 7 * q, Rule); Box(x, y + h + 40 * q, w * heat, 7 * q, heat > .8f ? Red : Orange);
}
void SScreen::Dial() {  // strain, drawn round the place being heated
	if (P->bCrack && P->Crack.wedged && P->GripWay) { Wedges(); return; }
	const auto& c = P->Crack; const bool live = P->bCrack && P->HotRock >= 0 && P->HotRock == P->Near && (c.prime != Prime::None || P->Heating || c.strain > .02 || (P->Next().Act != EAct::Catch && !P->Waiting && !P->Still && G->Clock - FMath::Max(P->LetTime, G->Last.At) > 5)); const double since = G->Clock - P->LetTime; const float q = K.Dial; if (!live) return; FVector2f at; if (live) { if (!Project(G->Rocks[P->HotRock].Mesh->GetComponentTransform().TransformPosition(P->HotLocal), at) || at.X < 60 || at.X > W - 60 || at.Y < 30 || at.Y > High - 30) return;  // looked away: the dial belongs to the rock, not the glass
		 at.X = FMath::Clamp(at.X, K.Phone ? 290.f : 260.f, W - (K.Phone ? 340.f : K.Touch ? 552.f : 260.f)); const float most = K.Phone ? FMath::Min(240.f, (RowTop > 0 ? RowTop : High) - 112) : FMath::Min(700.f, (RowTop > 0 ? RowTop : High - LowAt) - 202); at.Y = FMath::Clamp(at.Y, K.Phone ? FMath::Min(most, FMath::Clamp(TopEnd + 100, 130.f, 240.f)) : FMath::Min(most, FMath::Max3(330.f, TopEnd + 178, K.Touch && at.X < 541 ? 490.f : 0.f)), most);  /* over what is being said and the prompt, clear of the gauges and the buttons */ DialAt = at; }
	const float x = DialAt.X, y = DialAt.Y; auto ang = [](double s) { return float(-135 + 270 * FMath::Clamp(s, 0., 1.)); }; auto spoke = [&](float a, float r0, float r1, FLinearColor k, float t) { a = FMath::DegreesToRadians(a); Line(x + r0 * q * FMath::Sin(a), y - r0 * q * FMath::Cos(a), x + r1 * q * FMath::Sin(a), y - r1 * q * FMath::Cos(a), k, t * q); }; const float f = live ? 1 : FMath::Clamp(float(1.1 - since) * 4, 0.f, 1.f);
	if (live) Disc(x, y, 158 * q, A_(Ink, .64f), 48 * q); for (int i = 0; i <= 10; i++) spoke(ang(i / 10.), 143, 151, A_(Enamel, .4f * f), 2);
	if (live) {
		double lo, hi; Window(c, lo, hi); static double sl = 0, sh = 1; if (Was.soundings != c.soundings || Was.rock != c.rock) Was = c; const float d = G->GetWorld()->GetDeltaSeconds(); sl = FMath::FInterpTo(sl, lo, d, 9); sh = FMath::FInterpTo(sh, hi, d, 9); if (c.surge > 0) { sl = lo; sh = hi; } const float a = ang(sl), b = ang(sh); const bool in = c.strain >= lo && c.strain <= hi; const FLinearColor gr = c.surge > 0 && c.err > 0 ? Gold : in ? FLinearColor(.40f, .80f, .50f) : Green;
		Arc(x, y, 126 * q, 3 * q, b, ang(.985), Red); Arc(x, y, 138 * q, 3 * q, b, ang(.985), Red); spoke(ang(.985), 116, 148, Red, 6); for (float k = a; k <= b; k += 3) spoke(k, 121, 143, gr, 2); spoke(a, 114, 150, Enamel, 3); spoke(b, 114, 150, Enamel, 3); const double half = Rocks[int(c.rock)].half; if (c.surge > 0) { Arc(x, y, 132 * q, 18 * q, a, b, gr); } else if (c.err <= .45 * half) { const double m = FMath::Max(.012, half * .55); Arc(x, y, 132 * q, 18 * q, ang(c.est - m), ang(c.est + m), gr); }
		if (Has(G->S, U::StrainGauge) && c.last > 0) spoke(ang(c.last), 151, 160, Dim, 4); Arc(x, y, 132 * q, 6 * q, ang(0), ang(c.strain), Enamel); spoke(ang(c.strain), 104, 156, Ink, 10); spoke(ang(c.strain), 104, 156, c.strain > hi ? Red : Enamel, 5);
		if (c.twin) {  // the second arm, on its own ring inside the first, against the same marks
			const bool in2 = c.strain2 >= lo && c.strain2 <= hi; const float r2 = 98 * q; Disc(x, y, 98 * q, A_(Enamel, .16f), 16 * q); Arc(x, y, r2, 16 * q, a, b, in2 ? FLinearColor(.40f, .80f, .50f) : Green); Text(x + 139 * q * FMath::Sin(FMath::DegreesToRadians(-145.f)), y - 139 * q * FMath::Cos(FMath::DegreesToRadians(-145.f)) - 14 * q, TEXT("L"), 22 * q, Enamel, 1, true); Text(x + 70 * q * FMath::Sin(FMath::DegreesToRadians(-137.f)), y - 70 * q * FMath::Cos(FMath::DegreesToRadians(-137.f)) - 14 * q, TEXT("R"), 22 * q, Orange, 1, true); spoke(a, 88, 108, Enamel, 3); spoke(b, 88, 108, Enamel, 3); const FLinearColor n2 = c.rest ? Dim : c.strain2 > hi ? Red : Orange; Arc(x, y, r2, 6 * q, ang(0), ang(c.strain2), n2); spoke(ang(c.strain2), 82, 114, Ink, 10); spoke(ang(c.strain2), 82, 114, n2, 5);
			if (in && in2) Text(x, y + 28 * q, TEXT("Slab"), 30 * q, FLinearColor(.40f, .80f, .50f), 1, true); else if (c.rest) { Box(x - 58 * q, y + 26 * q, 116 * q, 36 * q, A_(Ink, .88f)); Text(x, y + 30 * q, TEXT("Resting"), 24 * q, Enamel, 1, true); } }
		PrimerBadge(x, y + 65 * q, 22 * q);
		const float heat = G->S.toolHeat; Arc(x, y, 132 * q, 8 * q, 146, 214, Rule); Arc(x, y, 132 * q, 8 * q, 214 - 68 * heat, 214, heat > .8f ? Red : Orange); if (heat > .8f) Tri(x, y + 112 * q, 18 * q, Red); const int n = FMath::Min(5, c.soundings + 0); const float z = 13 * q, gx = x - 2.5f * z * 1.5f; Box(gx - 8 * q, y + 172 * q, z * 7.5f + 12 * q, z + 14 * q, A_(Ink, .88f)); for (int i = 0; i < 5; i++) if (i < n) Box(gx + i * z * 1.5f, y + 179 * q, z, z, Enamel); else Box(gx + i * z * 1.5f, y + 179 * q + z * .4f, z, z * .2f, Dim);
	} else { spoke(ang(P->LetLo), 110, 154, A_(Enamel, f), 4); spoke(ang(P->LetHi), 110, 154, A_(Enamel, f), 4); Arc(x, y, 132 * q, 16 * q, ang(P->LetLo), ang(P->LetHi), A_(Green, f)); spoke(ang(P->LetS), 104, 156, A_(P->LetHow == Release::Burst ? Red : Enamel, f), 6); if (P->LetS2 >= 0) spoke(ang(P->LetS2), 82, 114, A_(P->LetHow == Release::Burst ? Red : Orange, f), 6); if (P->LetSlab) Text(x, y + 28 * q, TEXT("Slab"), 30 * q, A_(Green, f), 1, true); }
}
void SScreen::GlassKeys() {  // touch: only what can be done now, under the thumbs
	auto& S = G->S; const float px = Shown / High; const bool ph = K.Phone; const float R = W - (ph ? 0 : 0); auto key = [&](EAct a, const TCHAR* t, float x, float y, float r, bool hot = false, float fill = -1) { Glass.Add({a, FVector2f(x, y) * px, r * px}); Take(x - r, y - r, r * 2, r * 2); const bool d = Input::Down(a); Disc(x, y, r, d ? Enamel : A_(Ink, .62f)); Disc(x, y, r, hot ? Orange : Enamel, ph ? 1.6f : 2.4f); if (fill >= 0) Arc(x, y, r - (ph ? 5 : 8), ph ? 4 : 7, -180, -180 + 360 * fill, Orange); const float s = FMath::Max(ph ? 11.5f : 17.f, FMath::Min(r * .42f, r * 1.5f / FMath::Max(1.f, Width(t, 1, true)))); Text(x, y - s * .62f, t, s, d ? Ink : Enamel, 1, true); };
	const float m = ph ? 1 : 1.55f; auto X = [&](float a) { return R - (852 - a) * m; }; auto Y = [&](float b) { return High - (393 - b) * m; }; const FStep n = P->Next(); const bool fly = P->Mode == EMode::Flying;
	if (Story::Allow(PChart)) key(EAct::Chart, TEXT("Chart"), X(700), ph ? 34 : 60, 24 * m); key(EAct::Pause, TEXT("II"), X(765), ph ? 34 : 60, 24 * m); if (P->Mode == EMode::Transit) { key(EAct::Take, TEXT("Take over"), X(735), Y(300), 38 * m); if (P->Ahead().Act != EAct::None) key(EAct::Cut, TEXT("Ahead"), X(628), Y(334), 38 * m, P->LegRun > 1.5); return; } if (!fly) return;
	const bool rock = P->Near >= 0 && S.sites[P->Near].tonnes >= 1 && !S.sites[P->Near].outpost; if (rock && Story::Can(EAct::Cut)) key(EAct::Cut, P->Worn == 2 ? TEXT("Drive") : TEXT("Cut"), X(725), Y(298), 46 * m, true, S.toolHeat); if (rock && Story::Can(EAct::Sound) && !P->GripWay) key(EAct::Sound, TEXT("Knock"), X(628), Y(334), 31 * m, n.Act == EAct::Sound); if (!Input::Set().Lift && P->bCrack) key(EAct::LetGo, TEXT("Split"), X(628), Y(258), 31 * m);
	if (rock) key(EAct::View, P->Work ? TEXT("Far") : TEXT("Close"), X(700), Y(118), 24 * m);
	if (P->Paired()) key(EAct::Rest, P->Crack.wedged ? TEXT("Next") : TEXT("Rest"), ph ? K.Mx + 192 : K.Mx + 110, Y(298), 46 * m, true);  // the left thumb is free while the right one cuts
	static const TMap<EAct, const TCHAR*> T = {{EAct::Catch, TEXT("Catch")}, {EAct::Go, TEXT("Go")}, {EAct::Home, TEXT("Home")}, {EAct::Use, TEXT("Dock")}, {EAct::Rig, TEXT("Rig")}, {EAct::Stop, TEXT("Stop")}}; EAct c = n.Act; if (c == EAct::Cut || c == EAct::Sound || c == EAct::LetGo || !T.Contains(c)) c = Load(S) > .3 && Story::Can(EAct::Home) ? EAct::Home : EAct::Stop; const bool board = c == EAct::Use && P->WreckNear >= 0, take = c == EAct::Use && P->RigNear >= 0; if (const int grip = Story::Grip(); grip >= 0) { if (Story::Can(EAct::Catch)) key(EAct::Catch, grip ? TEXT("Let go") : TEXT("Hold"), X(640), Y(190), 38 * m, n.Act == EAct::Catch); } else if (Story::Can(c)) key(c, board ? TEXT("Board") : take ? TEXT("Collect") : T[c], X(rock ? 640 : 725), Y(rock ? 190 : 298), (rock ? 31 : 44) * m, n.Act == c);
	if (const EAct back = FVector::Dist(P->GetActorLocation(), AOreGameMode::Pad()) < (Has(S, U::DockComputer) ? 30000 : 9000) ? EAct::Use : EAct::Home; !rock && !Story::On() && c != back && P->WreckNear < 0 && P->RigNear < 0) key(back, back == EAct::Use ? TEXT("Dock") : TEXT("Home"), X(628), Y(334), 31 * m);  // the way in is always there, with an empty hold too
	if (!P->GripWay) key(EAct::Up, TEXT("Up"), X(768), Y(150), 26 * m); if (!P->GripWay) key(EAct::Down, TEXT("Down"), X(768), Y(210), 26 * m);
	const auto& I = Supplies; static const TCHAR* N[] = {TEXT("Relief"), TEXT("Cool"), TEXT("Kick"), TEXT("Patch"), TEXT("Foam"), TEXT("Round")}; float sx = X(560); for (int i = 0; i < 6; i++) if (S.store[int(I[i])] >= 1 && fly) { key(EAct(int(EAct::One) + i), N[i], sx, Y(352), 23 * m); sx -= 52 * m; }
	FVector2f from, th = Input::Thumb(from); if (from.X >= 0) { from = from / px; th = th / px; Disc(from.X, from.Y, 54 * (ph ? 1 : 1.55f), A_(Enamel, .35f), 1.6f); Disc(th.X, th.Y, 20 * m, A_(Enamel, .55f)); }
}
void SScreen::Flight() {
	auto& S = G->S; const bool fly = P->Mode == EMode::Flying, ph = K.Phone; const float s = K.Body, lh = s * 1.35f; const double load = Load(S), cap = HoldCap(S); auto plate = [&](float x, float y, float w, float h) { Box(x - s * .5f, y - s * .25f, w + s, h + s * .4f, A_(Ink, .82f)); Take(x - s * .5f, y - s * .25f, w + s, h + s * .4f); };
	const FStep next = P->Next(); float low = 104; for (Item q : {Item::Relief, Item::Coolant, Item::Kick, Item::Patch, Item::Foam, Item::Round}) if (S.store[int(q)] >= 1) low = K.Touch ? 176 : 150;  /* the tools have the bottom row, the prompt stands above them */ const bool talking = Story::Say().Alpha > 0; LowAt = low + (!ph && !talking && P->Mode == EMode::Transit && !next.Text.IsEmpty() ? 60 : 0); { static int broke = -1; if (broke != G->Broken) { broke = G->Broken; const FString now = Story::Say().Text; for (const TCHAR* old : {TEXT("Good. Put the heat"), TEXT("Hold the heat on."), TEXT("Again. Every knock")}) if (now.StartsWith(old)) Story::Hurry(); } }  /* it has split, so how to split it is no longer news */ Dial();
	if (fly && !P->Work) { FVector2f a; float cx = W / 2, cy = High / 2; double far_ = 9000; if (P->Near >= 0) { FHitResult h; const FVector o = P->GetActorLocation(); if (G->GetWorld()->LineTraceSingleByChannel(h, o + P->Fore() * 250, o + P->Fore() * 9000, ECC_Visibility)) far_ = h.Distance + 250; else far_ = FMath::Min(9000., FVector::Dist(o, G->Rocks[P->Near].Mesh->GetComponentLocation())); } static double far2 = 9000; far2 = FMath::FInterpTo(far2, far_, G->GetWorld()->GetDeltaSeconds(), 10); if (Project(P->GetActorLocation() + P->Fore() * far2, a)) { cx = a.X; cy = a.Y; } if (!(P->bCrack && P->Heating)) { const float r = ph ? 7 : 11; Disc(cx, cy, r + K.Line * 1.6f, A_(Ink, .75f), K.Line * 4.2f); Disc(cx, cy, r, Enamel, K.Line); Disc(cx, cy, K.Line * .9f, Enamel); } }
	// what is around you
	auto mark = [&](FVector at, const FString& t, const FString& u, FLinearColor c, bool edge) {  // a label looks for room: beside its mark, then under it, then over it. None, and only the mark is drawn
		FVector2f q; const FVector rel = P->Cam->GetComponentTransform().InverseTransformPosition(at); const float z = K.Label; const bool on = rel.X > 0 && Project(at, q) && q.X > K.Mx && q.X < W - K.Mx && q.Y > 40 && q.Y < High - 40;
		if (on) { const float r = ph ? 9 : 15; if (!Room(q.X - r, q.Y - r, r * 2, r * 2)) return; Labels.Add({q.X - r, q.Y - r, r * 2, r * 2}); for (int k = 0; k < 2; k++) for (int i = -1; i < 2; i += 2) for (int j = -1; j < 2; j += 2) { const FLinearColor h = k ? c : A_(Ink, .8f); const float t2 = k ? K.Line : K.Line * 3; Line(q.X + i * r, q.Y + j * r, q.X + i * r * .45f, q.Y + j * r, h, t2); Line(q.X + i * r, q.Y + j * r, q.X + i * r, q.Y + j * r * .45f, h, t2); } if (t.IsEmpty()) return;
			const float w = FMath::Max(Width(t, z, true), Width(u, z)) + z * .7f, h = z * 2.75f; const FVector2f way[] = {{q.X + r + z * .4f, q.Y - h / 2}, {q.X - r - z * .4f - w, q.Y - h / 2}, {q.X - w / 2, q.Y + r + z * .4f}, {q.X - w / 2, q.Y - r - z * .4f - h}}; for (const auto& p : way) if (p.X > 4 && p.X + w < W - 4 && p.Y > 4 && p.Y + h < High - 4 && Room(p.X, p.Y, w, h)) { Labels.Add({p.X, p.Y, w, h}); Box(p.X, p.Y, w, h, A_(Ink, .8f)); Text(p.X + z * .35f, p.Y + z * .05f, t, z, c, 0, true); Text(p.X + z * .35f, p.Y + z * 1.33f, u, z, Dim); return; } return; }
		if (!edge) return; FVector2f d(rel.Y, -rel.Z); d.Normalize(); const float k = FMath::Min((W / 2 - K.Mx - (ph ? 100 : 70)) / FMath::Max(.01f, FMath::Abs(d.X)), (High / 2 - (ph ? 40 : 150)) / FMath::Max(.01f, FMath::Abs(d.Y))); const FVector2f e0(W / 2 + d.X * k, High / 2 + d.Y * k); const bool flank = FMath::Abs(e0.X - W / 2) > (W / 2 - K.Mx - (ph ? 100 : 70)) - 2; const float w = Width(t, z, true) + z, h = z * 1.6f;
		for (int i = 0; i < 25; i++) { const float o = (i + 1) / 2 * (i % 2 ? 1 : -1) * (flank ? z * 1.1f : z * 2.2f); const FVector2f e = e0 + (flank ? FVector2f(0, o) : FVector2f(o, 0)); const float X = e.X - w / 2, Y = e.Y - z * .75f; if (X < 4 || X + w > W - 4 || Y < 4 || Y + h > High - 4 || !Room(X - z * .7f, Y - z * .7f, w + z * 1.4f, h + z * 1.4f)) continue; Labels.Add({X, Y, w, h}); Box(X, Y, w, h, A_(Ink, .85f)); Text(e.X, e.Y - z * .62f, t, z, c, 1, true); const FVector2f n(-d.Y, d.X), b = e + d * (FMath::Abs(d.X) * (w / 2 + z * .5f) + FMath::Abs(d.Y) * z * 1.3f); FMark m{FMark::Fill, b, {0, 0}, c}; m.P = {b + d * z * .7f, b + n * z * .45f, b - n * z * .45f}; L.Add(m); return; } };
	auto km = [&](FVector at) { const double d = FVector::Dist(at, P->GetActorLocation()) / 100; return d < 1000 ? FString::Printf(TEXT("%.0f m"), d) : FString::Printf(TEXT("%.1f km"), d / 1000); };
	if (const bool busy = P->bCrack && (P->Heating || P->Work); !busy && (fly || P->Mode == EMode::Transit)) {  /* while the beam is on, only the cut is marked */ if (P->Target >= 0 && P->Target < int(S.sites.size()) && (P->Near != P->Target || (fly && !P->bCrack && !P->Aimed()))) { const auto& t = S.sites[P->Target]; mark(G->SitePos(P->Target), Str(Called(t)), km(G->SitePos(P->Target)), Enamel, true); } if (const int far = fly ? P->FarRock() : -1; far >= 0 && far != P->Target && far != P->Near) mark(G->SitePos(far), Str(Called(S.sites[far])), km(G->SitePos(far)), Enamel, true); if (!Story::On()) mark(AOreGameMode::Pad(), TEXT("Yard 3"), km(AOreGameMode::Pad()), Sky, fly && P->Near < 0); if (!Story::On()) for (int i = 0; i < int(S.wrecks.size()); i++) if (!S.wrecks[i].done && S.wrecks[i].zone <= S.phase && FVector::Dist(G->WreckPos(i), P->GetActorLocation()) < 250000) mark(G->WreckPos(i), TEXT("Wreck"), km(G->WreckPos(i)), Enamel, false);
		int n = 0; if (fly && Story::Beat() < 8) for (auto& p : G->Pieces) if (p.Valuable && !p.Pull && FVector::DistSquared(p.C->GetComponentLocation(), P->GetActorLocation()) < 9e8 && n++ < 8) { int v = -1; for (int k = 5; k < NRaw; k++) if (p.Ore[k] > .001) v = k; mark(p.C->GetComponentLocation(), p.Age < .7 ? FString() : v > 0 ? FString::Printf(TEXT("%.1f t, "), p.Tonnes) + Str(Items[v].name).ToLower() : FString::Printf(TEXT("%.1f t"), p.Tonnes), km(p.C->GetComponentLocation()), Enamel, true); } }
	// the ship: speed, then the one number that decides when to go home
	const double m = Margin(S, P->HomeCost()); float x = K.Mx + s * .5f; const bool wasQuiet = Quiet > 6; (void)wasQuiet;
	if (fly) { const FString v = FString::Printf(TEXT("%.0f"), P->Speed()); const float y = ph ? 124 : K.My + s * .25f, z = ph ? 22 : 34, w = FMath::Max(3 * Width(TEXT("0"), z, true), Width(v, z, true)) + Width(TEXT(" m/s"), s); plate(x, y, w, z * 1.25f); const float d = Digits(x, y, v, z, Enamel); Text(x + d + s * .3f, y + (z - s) * .95f, TEXT("m/s"), s, Dim); if (const double out = Story::LineOut(); out >= 0) { const FString l = FString::Printf(TEXT("Line %.0f m"), out); const bool by = K.Touch && !ph; const float lx = by ? x + w + s * 1.6f + Width(TEXT("Hull 100%"), s, true) + s * 1.6f : x, ly = by ? y : y + z * 1.25f + s * .7f + (S.hull < .995 ? lh + s * .7f : 0); plate(lx, ly, Width(TEXT("Line 00 m"), s, true), by ? z * 1.25f : lh); Text(lx, by ? ly + z * .26f : ly, l, s, Enamel, 0, true); } if (S.hull < .995) { const bool by = K.Touch && !ph; const float hy = by ? y : y + z * 1.25f + s * .7f, hx = by ? x + w + s * 1.6f : x; plate(hx, hy, by ? Width(TEXT("Hull 100%"), s, true) : w, by ? z * 1.25f : lh); Text(hx, by ? hy + z * .26f : hy, FString::Printf(TEXT("Hull %.0f%%"), S.hull * 100), s, S.hull < .35 ? Red : Enamel, 0, true); } }
	if (Story::Shows(0)) { const float bw = ph ? 136 : 280, hw = Width(TEXT("0"), K.Hero, true), y = ph ? 15 : K.Touch ? K.My + s * 1.75f + 34 * 1.25f : High - 216;  /* on a tablet the left thumb rests where a desk has its gauges */ const bool warn = m < .25; if (K.Touch && !ph) FuelEnd = y + 176; plate(x, y, bw, ph ? 100 : 176); const float d = Digits(x, y - K.Hero * .12f, FString::Printf(TEXT("%.0f"), FMath::Max(0., m) * 100), K.Hero, m < .10 ? Red : warn ? Gold : Enamel); Text(x + d + hw * .1f, y + K.Hero * .1f, TEXT("%"), K.Hero * .5f, Dim, 0, true); if (warn) Tri(x + bw - s * .7f, y + K.Hero * .45f, s, m < .1 ? Red : Gold); Text(x, y + K.Hero * 1.08f, m < 0 ? (ph ? TEXT("not enough") : TEXT("not enough to get home")) : m < .02 ? (ph ? TEXT("just enough") : TEXT("just enough to get home")) : ph ? TEXT("left once home") : TEXT("propellant left once home"), K.Label, m < .1 ? Enamel : Dim); Bar(x, y + K.Hero * 1.08f + K.Label * 1.4f, bw, ph ? 3.f : 6.f, m, m < .1 ? Red : warn ? Gold : Green);
		const float hy = y + K.Hero * 1.08f + K.Label * 1.4f + (ph ? 7 : 16); Text(x, hy, TEXT("Cargo"), K.Label, Dim); if (const double up = StreakBonus(S); up > 0 && !Story::On()) Text(x + Width(TEXT("Cargo"), K.Label) + K.Label * .5f, hy, FString::Printf(TEXT("+%.0f%%"), up * 100) + (ph ? TEXT("") : TEXT(" ore")), K.Label, Green, 0, true); Digits(x + bw, hy, FString::Printf(TEXT("%.1f / %.0f t"), load, cap), K.Label, load > cap * .9 ? Gold : Enamel, 2); const int cells = int(FMath::RoundToDouble(cap / (cap > 40 ? 6 : cap > 14 ? 3 : 1))); const float cw = bw / cells, by = hy + K.Label * 1.4f; for (int i = 0; i < cells; i++) { const float f = FMath::Clamp(float(load / cap * cells - i), 0.f, 1.f); Box(x + i * cw, by, cw - (ph ? 1.f : 2.f), ph ? 5 : 12, Rule); if (f > 0) Box(x + i * cw, by, (cw - (ph ? 1.f : 2.f)) * f, ph ? 5 : 12, Enamel); }
		const float statusX = x + bw + K.Label * 1.4f;
        auto status = [&](float sy, const FString& label, FLinearColor colour, bool warning) {
            const float pad = warning ? K.Label * 1.15f : 0.f;
            const float sw = Width(label, K.Label, true) + pad;
            plate(statusX, sy, sw, K.Label * 1.3f);
            if (warning) Tri(statusX + K.Label * .4f, sy + K.Label * .65f, K.Label * .75f, colour);
            Text(statusX + pad, sy, label, K.Label, colour, 0, true);
        };
        if (!S.book.home && S.hold[int(Item::Ice)] + S.hold[int(Item::Ammonia)] > .05)
            status(hy, TEXT("Boiling"), S.toolHeat > .25 ? Gold : Dim, true);
        if (S.foam > 0) status(hy - K.Label * 2, FString::Printf(TEXT("Foam %d s"), int(FMath::CeilToInt(S.foam))), Enamel, false);
        if (const double bag = S.vapour + (P->bCrack ? P->Crack.bag : 0); P->Worn == 4 && bag > .05) { const float gy = ph ? 124 + 22 * 1.25f + 2 * (s * .7f + lh) : K.Touch ? FuelEnd + s * 1.1f : y - lh - s * 1.5f; plate(x, gy, bw, lh); BagY = K.Touch ? gy + lh : gy; Text(x, gy, S.foam > 0 ? TEXT("Sealed bag") : TEXT("Vapour in the bag"), s, Dim); Digits(x + bw, gy, FString::Printf(TEXT("%.1f t"), bag), s, bag > BagCap * .95 ? Gold : Enamel, 2); } }
	// the rock in front, for a few seconds whenever something new is known about it
	if (P->Near >= 0 && fly && Story::Shows(1)) { const auto& t = S.sites[P->Near]; if (RockWas != P->Near || HeardWas != t.heard) { RockWas = P->Near; HeardWas = t.heard; RockAt = G->Clock; } if (G->Last.Rock == P->Near && G->Clock - G->Last.At > 1.7 && RockAt < G->Last.At + 1.7) RockAt = G->Clock; if (G->Last.Rock == P->Near && G->Clock - G->Last.At > 1.7 && RockAt < G->Last.At + 1.7) RockAt = G->Clock; /* and again after each cut, once the split has been seen */ const bool wait = ph && (SayEnd > 0 || SlotEnd > 50); if (wait) RockAt = G->Clock; const float a = FMath::Clamp(7 - float(G->Clock - RockAt), 0.f, 1.f); if (!wait && (a > 0 || !P->bCrack)) { const float f = FMath::Max(a, P->bCrack ? 0.f : 1.f), R = ph ? W - K.Mx - 142 : W - K.Mx - s * .5f - (Input::Hand() == EHand::Touch ? 252 : 0), y = ph ? 58 : K.My + s * .25f; const bool some = G->Hint(P->Near).Left > .03 && G->Last.Rock == P->Near; const FString n = Str(Called(t)), e = some ? FString::Printf(TEXT("%.1f t of %s in it"), G->Hint(P->Near).Left, *G->Hint(P->Near).Name) : FString(Str(Echo(S, t))), l = FString::Printf(TEXT("%.0f t of rock left"), t.tonnes) + (t.heard > 1 && t.grade != Grade::Normal ? TEXT(", ") + FString(Str(GradeNames[int(t.grade)])).ToLower() : FString()); const float w = FMath::Max3(Width(n, K.Head, true), Width(e, s), Width(l, K.Label)); Box(R - w - s * .5f, y - s * .25f, w + s, K.Head * 1.3f + lh + K.Label * 1.6f, A_(Ink, .82f * f)); Take(R - w - s * .5f, y - s * .25f, w + s, K.Head * 1.3f + lh + K.Label * 1.6f); Text(R, y, n, K.Head, A_(Enamel, f), 2, true); Text(R, y + K.Head * 1.3f, e, s, A_(t.vein != Item::Rock && t.heard >= 2 && t.left > 0 ? Gold : Enamel, f), 2); Text(R, y + K.Head * 1.3f + lh, l, K.Label, A_(Dim, f), 2); } } else RockWas = -1;
	if (fly) Tried();
	if (Input::Hand() == EHand::Touch) GlassKeys();
    else if (Input::Hand() == EHand::Pad) {
        const int i = P->SupplySlot >= 0 ? P->SupplySlot : NextSupply(S, -1);
        if (fly && i >= 0) {
            const bool open = P->SupplySlot >= 0;
            const int item = int(Supplies[i]);
            const FString label = open ? FString::Printf(TEXT("%s  %d"), *Str(Items[item].name), int(S.store[item])) : FString(TEXT("Supplies"));
            const float z = K.Label, py = High - K.My - z * 1.65f;
            const float pw = Width(label, z, true) + z * (open ? 5.5f : 3.f);
            const float px = W - K.Mx - pw;
            plate(px, py, pw, z * 1.5f);
            Cap(px, py, EAct::Supply, z * .9f);
            Text(px + 2 * z, py, label, z, open ? Gold : Enamel, 0, true);
            if (open) Cap(px + pw - 1.7f * z, py, EAct::Use, z * .9f);
        }
    } else { const auto& I = Supplies; float R = W - K.Mx; for (int i = 5; i >= 0; i--) { const int n = S.store[int(I[i])]; if (n < 1) continue; const FString t = FString::Printf(TEXT("%s  %d"), *Str(Items[int(I[i])].name), n); const float w = Width(t, K.Label, true) + K.Label * 3.2f; R -= w; Box(R, High - K.My - K.Label * 2, w - 8, K.Label * 2, A_(Ink, .85f)); Take(R, High - K.My - K.Label * 2, w - 8, K.Label * 2); if (Input::Hand() == EHand::Keys) Cap(R + 8, High - K.My - K.Label * 1.6f, EAct(int(EAct::One) + i), K.Label * .8f); Text(R + K.Label * 2.1f, High - K.My - K.Label * 1.65f, t, K.Label, P->Relief && !i ? Orange : Enamel, 0, true); } }
	const bool free = !Other() || (!ph && Story::Say().Alpha <= 0);  /* one thing to say at a time, and one person speaking */ if (free && P->Mode == EMode::Transit && !Story::On() && (ph || !talking || next.Text.IsEmpty())) Prompt(EAct::None, P->Homeward ? FString(TEXT("Autopilot: flying home")) : P->Target >= 0 && P->Target < int(S.sites.size()) ? FString(TEXT("Autopilot: flying to ")) + (S.sites[P->Target].mark ? Str(Called(S.sites[P->Target])) : FString(TEXT("the marked rock"))) : FString(TEXT("Autopilot")), false, ph ? 14 : next.Text.IsEmpty() ? High - low : High - low - 60);
	if (P->Mode == EMode::Transit && P->LegFar > 1 && !(ph && Input::Set().Subs && Story::Say().Alpha > 0)) {  /* how fast, how far, how long: digits in fixed cells, so that the line stands still while they run */ const double v = P->LegSpeed, d = P->LegFar; const FString l = TEXT("Speed ") + (v < 1000 ? FString::Printf(TEXT("%.0f m/s"), v) : FString::Printf(TEXT("%.1f km/s"), v / 1000)) + TEXT("     ") + (d < 1000 ? FString::Printf(TEXT("%.0f m"), d) : FString::Printf(TEXT("%.1f km"), d / 1000)) + TEXT(" to go     ") + FString::Printf(TEXT("%.0f s"), FMath::CeilToDouble(FMath::Max(0., P->LegLeft))); const float z = K.Label, w = Width(l, z, true) + z * 1.6f, ly = ph ? High - 30 : High - low + K.Body * 2.1f; Box(W / 2 - w / 2, ly, w, z * 1.75f, A_(Ink, .82f)); Digits(W / 2, ly + z * .22f, l, z, Enamel, 1); }
	const FStep ahead = P->Mode == EMode::Transit ? P->Ahead() : FStep(); if (!K.Touch && free && ahead.Act != EAct::None && !next.Text.IsEmpty()) { Prompt(next.Act, next.Text, next.Hold, High - low, W / 2 - 170); Prompt(ahead.Act, ahead.Text, ahead.Hold, High - low, W / 2 + 170); return; }
	if (free && !next.Text.IsEmpty()) Prompt(next.Act, next.Text, next.Hold, ph ? 14 : High - low);
}
int SScreen::Other() const {  // the prompt gives its place to whatever has just happened, but never when it is time to let go
	if (!Air) return 0; if (Tagged()) return 3; if (G->Clock - G->GoodAt < 2.6) return 2; return Noted() && P->Next().Text != TEXT("Let go") ? 1 : 0;
}
// ---------------------------------------------------------------- docked
void SScreen::Home() {
 const int caseIndex = inquiry::Current(Story::At());
 const bool pending = caseIndex >= 0 && !G->S.water && !G->S.inquiry[caseIndex];
 int& reading = Sub[PHome];
 if (reading) {
  auto& state = G->S;
  float left, top, width, height;
  Fit = 0;
  Panel(left, top, width, height, TEXT("Yard correspondence"));
  const float bottom = top + height - K.Btn;
  const FString key = TEXT("inquiry");
  Begin(key, left, top, width, bottom - top - K.Pad);
  float row = top - Roll.FindRef(key);
  auto para = [&](const char* str, FLinearColor color, float size) {
   row = Wrap(left, row, width, Str(str), size, color) + K.Pad * .55f;
  };
  if (*inquiry::After(state)) para(inquiry::After(state), Green, K.Body);
  int choice = 0;
  for (int i = InquiryCount - 1; i >= 0; --i) {
   const auto* picked = inquiry::Chosen(state, i);
   if (!picked && !(pending && caseIndex == i)) continue;
   const auto& file = inquiry::files[i];
   const float start = row;
   para(file.title, Gold, K.Head);
   para(file.speaker, Sky, K.Label);
   if (const char* context = inquiry::Context(state, i, Story::Opener()); *context)
    para(context, Enamel, K.Label);
   para(file.opening, Enamel, K.Body);
   Whole(start, row);
   if (picked) {
    para(picked->action, Green, K.Label);
    para(picked->answer, Enamel, K.Body);
    para(picked->terms, Dim, K.Label);
    para(inquiry::Update(state, i), inquiry::Received(state, i) ? Sky : Dim, K.Label);
   } else {
    para(inquiry::deadline[i], Dim, K.Label);
    for (int k = 0; k < 2; ++k) {
     const auto& reply = file.replies[k];
     const float y0 = row;
     if (Btn(left, row, width, K.Btn, Str(reply.action), true, false, FString(), k ? TEXT("leadB") : TEXT("leadA"))) choice = k + 1;
     row += K.Btn + K.Pad * .25f;
     para(reply.terms, Enamel, K.Label);
     if (!state.backer && i < 2) {
      if (!i) para(k ? "Cooperative +1, company -1" : "Company +1, Cooperative -1",Sky,K.Label);
      else para(k ? "Company +1, independent -1" : "Independent +1, company -1",Sky,K.Label);
     }
     Whole(y0, row);
    }
   }
   row += K.Pad * .5f;
   Box(left, row, width, K.Line, Rule);
   row += K.Pad;
  }
  auto action = [&](const FString& label, const FString& id, bool enabled = true) {
   const bool hit = Btn(left,row,width,K.Btn,label,enabled,false,FString(),id);
   row += K.Btn + K.Pad * .35f;
   return hit;
  };
  bool signedOffer = false;
  if (backers::RelayDue(state)) {
   para("Cooperative   /   Beacon relay",Sky,K.Body);
   para("We need a circuit for the distress channel. Decline and board orders pay 10% less for 24 hours.",Enamel,K.Label);
   if (action(TEXT("Send one circuit"),TEXT("relaySend"),state.store[int(Item::Circuit)] >= 1)) signedOffer = backers::Relay(state,true);
   if (action(TEXT("Decline relay duty"),TEXT("relayPass"))) signedOffer = backers::Relay(state,false);
  }
  bool firstOffer = true;
  for (int i=0; i<4; ++i) if (backers::Available(state,i)) {
   if (firstOffer) para("Offers close when the beacons go on. At -2 standing a charter closes.",Gold,K.Label);
   firstOffer = false;
   const auto& offer = backers::offers[i];
   para(offer.name,Sky,K.Body);
   para(offer.terms,Enamel,K.Label);
   const FString id = FString::Printf(TEXT("offer%d"),i);
   if (i == 3) {
    if (action(TEXT("Accept Water and Power cover"),id)) signedOffer = backers::Answer(state,i,1);
    if (action(TEXT("Accept Cooperative cover"),id+TEXT("coop"))) signedOffer = backers::Answer(state,i,3);
    if (action(TEXT("Decline"),id+TEXT("pass"))) signedOffer = backers::Answer(state,i,2);
   } else {
    const float halfWidth = (width-K.Pad)*.5f;
    if (Btn(left,row,halfWidth,K.Btn,TEXT("Accept"),true,false,FString(),id)) signedOffer = backers::Answer(state,i,1);
    if (Btn(left+halfWidth+K.Pad,row,halfWidth,K.Btn,TEXT("Decline"),true,false,FString(),id+TEXT("pass"))) signedOffer = backers::Answer(state,i,2);
    row += K.Btn;
   }
   row += K.Pad;
  }
  if (state.bargains[0] == 1) {
   row = Wrap(left,row,width,TEXT("Yard output at list price   ") + Num(state.metered) + TEXT(" cr"),K.Label,Dim);
   if (state.lienPauseLeft) row = Wrap(left,row,width,TEXT("Lien resumes after another ") + Num(state.lienPauseLeft) + TEXT(" cr"),K.Label,Sky);
  }
  if (state.hours < state.relayUntil)
   row = Wrap(left,row,width,FString::Printf(TEXT("Relay duty declined. Board pay down 10%% for %.1f hours."),state.relayUntil-state.hours),K.Label,Gold);
  if (state.freeRepairs) row = Wrap(left,row,width,FString::Printf(TEXT("Hull repairs left   %d. Refined sales pay 5%% for cover."),state.freeRepairs),K.Label,Sky);
  if (state.bargains[2] == 1 && !state.phase) para("Kent’s seam is on the Drift chart. A tow costs 20% unless the crew shares proceeds.",Dim,K.Label);
  End(row);
  if (signedOffer) {
   if (G->Rocks.Num() != int(state.sites.size())) G->SyncRocks();
   G->SaveGame();
   G->Sound(TEXT("Good"));
   reading = 0;
   FocusId.Reset();
  }
  if (choice && inquiry::Answer(state, Story::At(), caseIndex, choice)) {
   Roll.FindOrAdd(key) = 0;
   G->Sound(TEXT("Good"));
   G->SaveGame();
  }
  if (Btn(left, bottom, width, K.Btn, TEXT("Back to Yard 3"), true, false, FString(), TEXT("leadBack"))) reading = 0;
  return;
 }
	auto& S = G->S; float x, y, w, h; Panel(x, y, w, h, Story::Job().IsEmpty() ? TEXT("Yard 3") : *Story::JobName()); const int pt = Story::Points(); const int route = Story::Destination(); const bool go = pt >= 0 && (pt != PChart || route >= 0) && pt != PHome && Story::Allow(EPage(pt)); const bool ph = K.Phone, waits = LifeOn && (Waiting(S, LifeSort::Find) >= 0 || Waiting(S, LifeSort::Ask) >= 0 || S.found_.state == 1 || S.caller.state == 1), first = ph && waits, pair = go && first;  /* on a phone an open question stands first and alone, so that both answers and what they bring are seen at once */
	const float foot = y + h - K.Btn * (go && !pair ? 2.35f : 1.15f); Cut = false;
	struct FAhead { Aims A; std::string More; std::vector<Made_> Done; double At = -9, Cash = -1; }; static FAhead N;  /* worked out twice a second, and at once when money moves */ if (G->Clock < N.At || G->Clock - N.At > .5 || N.Cash != S.cash) N = {Ahead(S), OneMore(S), SinceDock(S), G->Clock, S.cash};
	auto gives = [&](const LifeWay& t) { if (t.gain.perk != Perk::None) return FString(Str(Says(S, t.gain).c_str())); switch (t.where) { case LifeSpot::Shelf: return FString(TEXT("No bonus. It goes on the shelf by the pad.")); case LifeSpot::Deck: return FString(TEXT("No bonus. You will see it on the deck.")); case LifeSpot::Hab: return FString(TEXT("No bonus. You will see it by the hab.")); case LifeSpot::Ship: return FString(TEXT("No bonus. You will see it on your ship.")); case LifeSpot::Sky: return FString(TEXT("No bonus. You will see it off the deck.")); case LifeSpot::Inside: return FString(TEXT("No bonus. It stays in the hab.")); default: return FString(TEXT("No bonus.")); } };
	int seen = 0; auto fits = [&] { if (first && !seen++ && y + Roll.FindRef(ListKey) > ListY + ListH + 1) Cut = true; };
	auto pays = [&](const LifeDef& d, const LifeWay& t) { FString a; const FString n = FString::Printf(TEXT("%.0f"), t.n); switch (t.task) { case LifeTask::Bring: a = n + TEXT(" t of ") + Str(Items[t.what].name).ToLower(); break; case LifeTask::Clean: a = n + TEXT(" clean splits") + (t.what < 0 ? FString() : TEXT(" in ") + Str(Rocks[t.what].name).ToLower() + TEXT(" rock")); break; case LifeTask::There: a = n + TEXT(" clean splits in ") + Str(Zones[t.what].name); break; case LifeTask::Row: a = n + TEXT(" clean splits in a row"); break; default: break; } if (d.sort == LifeSort::Build) a = Num(d.price) + TEXT(" cr and ") + a; return a; };
	auto pick = [&](int i) { const auto& d = Life[i]; const bool find = d.sort == LifeSort::Find; const float y00 = d.sort == LifeSort::Build ? y - K.Head * 1.3f : y; Text(x, y, Str(d.name), K.Body, Enamel, 0, true); y += K.Body * 1.4f; y = Wrap(x, y, w, Str(d.text), K.Label, Dim) + K.Pad * .3f; const float bw = (w - K.Pad * .5f) / 2; FString says[2], lack[2]; for (int k = 0; k < 2; k++) { const auto& t = d.ways[k]; const char* no = CanPick(S, i, k + 1); const FString sub = no && d.sort != LifeSort::Build ? Str(no) : find ? (k ? Num(d.price) + TEXT(" cr") : FString()) : pays(d, t); says[k] = sub; if (d.sort == LifeSort::Build && no) { const double goods = t.task == LifeTask::Bring ? t.n - S.store[t.what] : 0, money = d.price - S.cash; if (money > .5) lack[k] = Num(FMath::CeilToDouble(money)) + TEXT(" cr"); if (goods > 1e-6) lack[k] += (lack[k].IsEmpty() ? TEXT("") : TEXT(" and ")) + Much(Item(t.what), goods); lack[k] = lack[k].IsEmpty() ? Str(no) : lack[k] + TEXT(" short"); } if (Btn(x + k * (bw + K.Pad * .5f), y, bw, K.Btn, Str(t.name), !no, false, sub, FString::Printf(TEXT("life %d %d"), i, k)) && ob::Pick(S, i, k + 1)) { G->Sound(TEXT("Good"), .6f); G->Say(find ? Str(t.seen) : Str(t.name) + TEXT(". The other offer is closed")); G->SaveGame(); N.At = -9; } } y += K.Btn + K.Pad * .3f; { float low = y; for (int k = 0; k < 2; k++) { const float at = x + k * (bw + K.Pad * .5f); float to = says[k].IsEmpty() ? y : Wrap(at, y, bw, says[k], K.Label, Enamel); if (!lack[k].IsEmpty()) to = Wrap(at, to, bw, lack[k], K.Label, Gold); if (!find || !k) to = Wrap(at, to, bw, gives(d.ways[k]), K.Label, d.ways[k].gain.perk != Perk::None ? Green : Dim); low = FMath::Max(low, to); } y = low; } fits(); Whole(y00, y); y += K.Pad * .6f; };
	auto asks = [&](LifeTask k, int what, double n) { const FString c = FString::Printf(TEXT("%.0f"), n); switch (k) { case LifeTask::Bring: return FString::Printf(TEXT("%.4g"), n) + TEXT(" t of ") + Str(Items[what].name).ToLower(); case LifeTask::Clean: return c + TEXT(" clean splits"); case LifeTask::Row: return c + TEXT(" clean splits in a row"); default: return FString(); } };
	auto door = [&] {  /* who is at the door, and what was in the rock */ int n = 0; for (const LifeSort k : {LifeSort::Find, LifeSort::Ask}) if (const int i = Waiting(S, k); i >= 0) { if (first && n++) break; pick(i); }
		for (const bool caller : {false, true}) if (const Extra& from = caller ? S.caller : S.found_; from.state == 1) { if (first && n++) break; const Telling tell = Spell(S, from); const float y00 = y; Text(x, y, Str(tell.name), K.Body, Enamel, 0, true); y += K.Body * 1.4f; y = Wrap(x, y, w, Str(tell.text), K.Label, Dim) + K.Pad * .3f; const float bw = (w - K.Pad * .5f) / 2; int chose = 0;
			for (int k = 0; k < 2; k++) if (Btn(x + k * (bw + K.Pad * .5f), y, bw, K.Btn, Str(tell.ways[k].name), true, false, tell.ways[k].task != LifeTask::None ? asks(tell.ways[k].task, tell.ways[k].what, tell.ways[k].n) : FString(), FString::Printf(TEXT("stray %d %d"), int(caller), k))) chose = k + 1;
			y += K.Btn + K.Pad * .3f; float low = y; for (int k = 0; k < 2; k++) { const auto& tw = tell.ways[k]; const float at = x + k * (bw + K.Pad * .5f), to = tw.task != LifeTask::None ? Wrap(at, y, bw, asks(tw.task, tw.what, tw.n), K.Label, Enamel) : y; low = FMath::Max(low, Wrap(at, to, bw, Str(tw.gain), K.Label, tw.task != LifeTask::None ? Green : Enamel)); } y = low; fits(); Whole(y00, y); y += K.Pad * .6f;  /* what each answer brings stands under its button */
			if (chose && ob::Answer(S, caller, chose)) { if (S.tip.sort != Sort_::None) { ob::Refresh(S); G->SyncRocks(); }  /* a rock from a log or a seam is on the chart at once, not at the next docking */ G->Sound(TEXT("Good"), .6f); G->Say(Str(tell.ways[chose - 1].task == LifeTask::None ? tell.ways[chose - 1].seen : tell.ways[chose - 1].name)); G->SaveGame(); N.At = -9; } } };
	auto rosa = [&] { const FString job = Story::Job(); if (!job.IsEmpty()) { y = Wrap(x, y, w, job, K.Body, Enamel) + K.Pad * .5f; double a = 0, b = 0; FString u; if (const FString hint = Story::Hint(); !hint.IsEmpty()) { const float y0 = y; Box(x, y0 + K.Body * .15f, K.Line * 2, K.Body, Orange); y = Wrap(x + K.Pad * .5f, y, w - K.Pad * .5f, hint, K.Body, Enamel) + K.Pad * .5f; } if (Story::JobCount(a, b, u)) Need(x, y, w, u, a, b, u == TEXT("Money") ? TEXT(" cr") : Story::At() == 5 || Story::At() == 1 ? TEXT(" t") : TEXT("")); if (Story::At() == 5) Need(x, y, w, TEXT("Smelting"), S.cash, 9000, TEXT(" cr")); if (Story::JobPay() > 0) { Text(x, y, FString::Printf(TEXT("Your share of the job: %s cr"), *Num(TakeHome(S, Story::JobPay()))), K.Label, Dim); y += K.Label * 2.2f; } }
	if (Story::Waiting()) { y = Wrap(x, y, w, Str(words::ClaimWaiting), K.Body, Enamel) + K.Pad * .5f; if (Btn(x, y, w, K.Btn, TEXT("Read the form"))) { Story::OpenClaim(); return; } y += K.Btn + K.Pad; } };
	if (!first) rosa();
	Begin(TEXT("home"), x, y, w, foot - y - K.Pad * .5f); y -= Roll.FindRef(TEXT("home")); if (first) { y += K.Pad * .1f; door(); y += K.Pad * .5f; rosa(); }
	bool archive = false;
 for (int answer : S.inquiry) archive |= answer != 0;
 if (S.threat == Threat::Stream) {
  const auto exposed = ExposedMachines(S);
  if (S.braceCell >= 0) {
   y = Wrap(x,y,w,FString::Printf(TEXT("Plate fixed at %d, %d. It can stop one hit."),S.braceCell % YardW + 1,S.braceCell / YardW + 1),K.Label,Sky) + K.Pad;
  } else if (exposed[0] >= 0) {
   y = Wrap(x,y,w,TEXT("One plate stops one hit. Which machine should the crew shield?"),K.Label,Gold) + K.Pad*.4f;
   for (int i : exposed) if (i >= 0) {
    const auto& m = S.yard[i];
    const FString text = FString::Printf(TEXT("%s   /   %d, %d   /   %.0f%% intact"),*Str(Machines[int(m.type)].name),m.x+1,m.y+1,m.health*100);
    if (Btn(x,y,w,K.Btn,text,true,false,FString(),FString::Printf(TEXT("brace%d"),i)) && Brace(S,i)) {
     G->SaveGame();
     G->Sound(TEXT("Clank"));
    }
    y += K.Btn + K.Pad*.35f;
   }
  }
 }
 bool offerDue = backers::RelayDue(S);
 for (int i=0; i<4; ++i) offerDue |= backers::Available(S,i);
 if (pending || archive || offerDue || S.freeRepairs || S.bargains[0] == 1 || (!S.phase && S.bargains[2] == 1) || S.hours < S.relayUntil) {
  const FString title = pending ? FString(TEXT("Read   ")) + Str(inquiry::files[caseIndex].title) : backers::RelayDue(S) ? FString(TEXT("Distress relay   /   Reply due")) : offerDue ? FString(TEXT("Yard correspondence   /   Offers")) : FString(TEXT("Yard correspondence"));
  if (Btn(x, y, w, K.Btn, title, true, false, FString(), TEXT("leadOpen"))) {
   reading = 1;
   Roll.FindOrAdd(TEXT("inquiry")) = 0;
  }
  y += K.Btn + K.Pad * .55f;
 }
 if (*inquiry::After(S)) y = Wrap(x, y, w, Str(inquiry::After(S)), K.Label, Sky) + K.Pad * .65f;
 else if (inquiry::Chosen(S, caseIndex))
  y = Wrap(x, y, w, Str(inquiry::Update(S, caseIndex)), K.Label, Sky) + K.Pad * .65f;
 if (S.phase && !S.backer) y = Wrap(x,y,w,TEXT("Backer offers are under Charter. Signing is permanent."),K.Label,Sky) + K.Pad;
 // The notebook follows the saved job, so reloading never reveals a later discovery.
 const int jobAt = Story::At();
 if ((jobAt >= 0 && jobAt <= 20) || jobAt == 100) {
  const float top = y, r = K.Line * 3;
  Text(x, y, TEXT("Gunnel's log"), K.Head * .86f, Enamel, 0, true);
  y += K.Head * 1.35f;
  const int marks[] = {6, 11, 14}, done[] = {11, 16, 20};
  const int stage = jobAt < 11 ? 0 : jobAt < 16 ? 1 : 2;
  const float span = w / 3;
  for (int i = 0; i < 3; ++i) {
   const float X = x + i * span, Y = y + K.Label * .65f;
   const bool found = jobAt >= done[i];
   const auto color = found ? Green : i == stage ? Gold : Dim;
   Disc(X + r, Y, r, color, found ? 0 : K.Line);
   Text(X + r * 3.5f, y, FString::FromInt(marks[i]), K.Label, color, 0, true);
   if (i < 2) Line(X + K.Label * 2.5f, Y, X + span - r, Y, found ? Green : Rule, K.Line);
  }
  y += K.Label * 1.6f;
  const FString entry = S.water ? FString::Printf(TEXT("Claim holder   %s"), *Str(words::Answers[S.water].name)) :
   jobAt >= 20 ? TEXT("Fourteen holds thirty years of water. The claim has room for one name.") :
   jobAt >= 19 ? TEXT("Fourteen rang solid. Rosa wants a piece on her table.") :
   jobAt >= 16 ? TEXT("Frost on the cutter at eleven. If we find ice out here, the city can stop pumping it from under its own streets.") :
   jobAt >= 11 ? TEXT("Six was hollow behind the cap. Somebody took the trouble to seal an empty rock. What did they leave in eleven?") :
   jobAt >= 8 ? TEXT("Her first mark lies beyond the Shoals. Listen for the echo under the steel.") :
   Story::Opener() == 2 ? TEXT("I held on. She had to cut the line herself. Sixteen months to read her log and I still hear the snap.") :
   TEXT("She told me to let go. I did. Sixteen months later I still wake up with my hand closed.");
  y = Wrap(x, y, w, entry, K.Label, Enamel) + K.Pad * .7f;
  Whole(top, y);
 }
	if (S.slip.shown) {  /* the last trip, as a pay slip */ const auto& q = S.slip; Text(x, y, TEXT("Last trip"), K.Head * .86f, Enamel, 0, true); y += K.Head * 1.3f; auto li = [&](const FString& a, const FString& b, FLinearColor c) { Text(x, y, a, K.Body, Dim); Text(x + w, y, b, K.Body, c, 2, true); y += K.Body * 1.45f; }; li(TEXT("Landed"), FString::Printf(TEXT("%.1f t"), q.tonnes), Enamel); if (q.vented >= .0005) li(TEXT("Ice lost"), FString::Printf(TEXT("%.0f kg"), q.vented * 1000), Enamel); if (q.cuts) li(TEXT("Split clean"), FString::Printf(TEXT("%d of %d"), q.clean, q.cuts), q.clean == q.cuts ? Green : Enamel); if (q.worth > 0) li(TEXT("Worth at the market"), Num(q.worth) + TEXT(" cr"), Enamel); if (S.streak > 1) li(FString::Printf(TEXT("Clean in a row, %d"), S.streak), FString::Printf(TEXT("+%.0f%% ore"), StreakBonus(S) * 100), Green); y += K.Pad * .5f; }
	if (!N.Done.empty()) {  /* what this trip changed, the weightiest first, and what now stands outside because of it */ Text(x, y, TEXT("Since you left"), K.Head * .86f, Enamel, 0, true); y += K.Head * 1.3f; const int most = K.Phone ? 2 : 3; int n = 0; for (const auto& d : N.Done) { if (n++ == most) break; Text(x, y, Str(d.name.c_str()), K.Body, Enamel, 0, true); y += K.Body * 1.35f; if (!K.Phone && n == 1 && !d.text.empty()) y = Wrap(x, y, w, Str(d.text.c_str()), K.Label, Dim) + K.Pad * .1f; if (!d.leaves.empty()) y = Wrap(x, y, w, Str(d.leaves.c_str()), K.Label, Green); y += K.Pad * .35f; } if (const int over = int(N.Done.size()) - most; over > 0) { Text(x, y, FString::Printf(TEXT("and %d more"), over), K.Label, Dim); y += K.Label * 1.6f; } y += K.Pad * .5f; }
	auto bench = [&](int b) {  /* one bench, two fittings, one mounted */ const auto& d = Benches[b]; const float y00 = y; Text(x, y, Str(d.name), K.Body, Enamel, 0, true); y += K.Body * 1.4f; if (!S.way[b]) y = Wrap(x, y, w, Str(d.ask), K.Label, Dim) + K.Pad * .3f; const float bw = (w - K.Pad * .5f) / 2; for (int k = 0; k < 2; k++) { const float bx = x + k * (bw + K.Pad * .5f); const bool on = S.way[b] == k + 1, can = !CanMount(S, b, k + 1); if (Btn(bx, y, bw, K.Btn, Str(d.way[k].name), can, can && !S.way[b], on ? FString(TEXT("Mounted now")) : Str(CanMount(S, b, k + 1) ? CanMount(S, b, k + 1) : ""), FString::Printf(TEXT("bench %d %d"), b, k)) && Mount(S, b, k + 1)) { G->Sound(TEXT("Good"), .6f); G->Say(Str(d.way[k].name) + TEXT(", mounted")); G->SaveGame(); N.At = -9; } } y += K.Btn + K.Pad * .3f; float low = y; for (int k = 0; k < 2; k++) { const bool on = S.way[b] == k + 1; low = FMath::Max(low, Wrap(x + k * (bw + K.Pad * .5f), y, bw, (on ? FString(TEXT("Mounted. ")) : S.way[b] ? Num(d.fee) + TEXT(" cr to change. ") : FString()) + Str(d.way[k].what), K.Label, on ? Green : Dim)); if (!on) if (const char* no = CanMount(S, b, k + 1)) low = FMath::Max(low, Wrap(x + k * (bw + K.Pad * .5f), low, bw, S.cash < d.fee && S.way[b] ? Num(FMath::CeilToDouble(d.fee - S.cash)) + TEXT(" cr short") : Str(no), K.Label, Gold)); } Whole(y00, low); y = low + K.Pad * .8f; };
	if (WaysReady) for (int b = 0; b < NBenches; b++) if (Open_(S, b) && !S.way[b]) bench(b);
	if (LifeOn) {  /* who is at the door, what was in the rock, and what the crew could build. Every row is a choice of two */
		if (!first) door();
		if (Job work; S.ask.row < 0 && Working(S, work)) { Text(x, y, Str(work.name), K.Body, Enamel, 0, true); Text(x + w, y, FString::Printf(TEXT("%.4g of %.4g%s"), FMath::FloorToDouble(work.have * 10 + 1e-6) / 10, work.want, work.task == LifeTask::Bring ? TEXT(" t") : TEXT("")), K.Body, Dim, 2); y += K.Body * 1.4f; y = Wrap(x, y, w, asks(work.task, work.what, work.want) + FString::Printf(TEXT(", within %.0f min"), FMath::Max(0., FMath::CeilToDouble(work.due - S.hours))), K.Label, Dim) + K.Pad * .1f; Bar(x, y, w, K.Line * 2, work.have / work.want, Green); y += K.Pad * .6f;
			if (work.task == LifeTask::Bring) { const bool can = S.store[work.what] > .01; if (Btn(x, y, w, K.Btn, can ? FString(TEXT("Hand it over")) : TEXT("No ") + Low(Items[work.what].name) + TEXT(" in store"), can, can, FString::Printf(TEXT("%.1f t in store, paid over list price"), S.store[work.what]), TEXT("stray give")) && Deliver(S) > 0) { G->Sound(TEXT("Good"), .6f); G->SaveGame(); N.At = -9; } y += K.Btn + K.Pad * .6f; } }
		if (double have, want; Asked(S, have, want)) { const int i = S.ask.row; const auto& t = Life[i].ways[S.life[size_t(i)] - 2]; Text(x, y, Str(t.name), K.Body, Enamel, 0, true); Text(x + w, y, FString::Printf(TEXT("%.0f of %.0f%s"), FMath::FloorToDouble(have + 1e-6), want, t.task == LifeTask::Bring ? TEXT(" t") : TEXT("")), K.Body, Dim, 2); y += K.Body * 1.4f; y = Wrap(x, y, w, pays(Life[i], t), K.Label, Dim) + K.Pad * .1f; Bar(x, y, w, K.Line * 2, have / want, Green); y += K.Pad * .6f; if (t.task == LifeTask::Bring) { const bool can = S.store[t.what] > .01; if (Btn(x, y, w, K.Btn, can ? FString(TEXT("Hand it over")) : TEXT("No ") + Low(Items[t.what].name) + TEXT(" in store"), can, can, FString::Printf(TEXT("%.1f t in store, paid over list price"), S.store[t.what]), TEXT("life give")) && Deliver(S) > 0) { G->Sound(TEXT("Good"), .6f); G->SaveGame(); N.At = -9; } y += K.Btn + K.Pad * .6f; } }
		if (S.crew.row >= 0) { const auto& t = Life[S.crew.row].ways[S.life[size_t(S.crew.row)] - 2]; Text(x, y, TEXT("The crew is on it"), K.Label, Dim); y += K.Label * 1.4f; Text(x, y, Str(t.name), K.Body, Enamel, 0, true); const double left = FMath::Max(0., S.crew.until - S.hours); Text(x + w, y, left > 0 ? FString::Printf(TEXT("%.0f hours left"), FMath::CeilToDouble(left)) : FString(TEXT("Done at your next docking")), K.Body, Dim, 2); y += K.Body * 1.8f; }
		y += K.Pad * .3f; }
	if (Story::Allow(PShop)) { Text(x, y, TEXT("Ahead"), K.Head * .86f, Enamel, 0, true); y += K.Head * 1.3f; if (!N.More.empty()) y = Wrap(x, y, w, Str(N.More.c_str()), K.Body, Gold) + K.Pad * .5f; auto aim = [&](const Aim& a, bool first_) {  /* a name, what is missing, a bar. Only the nearest says what it is good for: the rest can be read where they are bought */ if (a.name.empty() || a.page == 6) return; const FString nm = Str(a.name.c_str()), left = a.left.empty() ? FString() : FString(TEXT("Needs ")) + Str(a.left.c_str()); const bool beside = !left.IsEmpty() && Width(nm, K.Body, true) + Width(left, K.Label) + K.Pad < w; Text(x, y, nm, K.Body, Enamel, 0, true); if (a.ready) Text(x + w, y, TEXT("Ready"), K.Body, Green, 2); else if (beside) Text(x + w, y + (K.Body - K.Label) * .9f, left, K.Label, Dim, 2); y += K.Body * 1.4f; if (!left.IsEmpty() && !beside) y = Wrap(x, y, w, left, K.Label, Dim) + K.Pad * .1f; if (first_ && !K.Phone && !a.gives.empty()) y = Wrap(x, y, w, Str(a.gives.c_str()), K.Label, Dim) + K.Pad * .15f; Bar(x, y + K.Pad * .1f, w, K.Line * 2, a.progress, Green); y += K.Pad * 1.05f; }; aim(N.A.near, true); aim(N.A.middle, false); aim(N.A.far, false); y += K.Pad * .3f; }
	if (LifeOn && S.crew.row < 0) { const auto offers = Offers(S); if (!offers.empty()) { Text(x, y, TEXT("What the crew could build"), K.Head * .86f, Enamel, 0, true); y += K.Head * 1.3f; int lead = offers[0]; for (int i : offers) { bool can = false; for (const auto& q : Life[i].ways) can |= S.cash >= Life[i].price && S.store[q.what] >= q.n; if (can) { lead = i; break; } } pick(lead);  /* one at a time, and one that can be started comes before one that cannot */ y += K.Pad * .3f; } }  /* these can wait, so they stand below what comes next */
	if (Story::Allow(PShop) && FuelPrice(S) < Waters[0].fuel) { Text(x, y, TEXT("Dock propellant"), K.Body, Dim); Text(x + w, y, Num(FuelPrice(S)) + TEXT(" cr a tonne"), K.Body, Enamel, 2, true); y += K.Body * 1.4f + K.Pad * .8f; }
	if (WaysReady) for (int b = 0; b < NBenches; b++) if (S.way[b]) bench(b);
	if (const bool fresh = S.water > 0 && S.hours - S.waterAt < words::LetterHours[0] * 60; fresh || S.news.size()) { Text(x, y, TEXT("In the yard"), K.Head * .86f, Enamel, 0, true); y += K.Head * 1.3f; if (fresh) y = Wrap(x, y, w, Str(words::Answers[S.water].seen), K.Label, Enamel) + K.Pad * .4f; for (int i = int(S.news.size()) - 1, n = fresh; i >= 0 && n < 6; i--, n++) { y = Wrap(x, y, w, Str(S.news[i].text), K.Label, n ? Dim : Enamel) + K.Pad * .4f; } } { const float r = Roll.FindRef(TEXT("home")); End(y); Snug(y + r, true); Fit += K.Btn * (go && !pair ? 1.35f : .15f); }
	if (go && pt == PChart) {
  const float bw = pair ? (w - K.Pad * .5f) / 2 : w;
  const int mark = S.sites[route].mark;
  const FString label = mark ? FString::Printf(TEXT("Chart no. %d"), mark) : Story::At() == 16 ? TEXT("Show rig site") : TEXT("Show metal on chart");
  if (Btn(x, foot, bw, K.Btn * 1.15f, label, true, true)) { P->Target = route; Tab = PChart; Pick = -1; Book = false; return; }
  if (Btn(pair ? x + w - bw : x, pair ? foot : foot + K.Btn * 1.3f, bw, K.Btn * 1.05f, TEXT("Launch"), Story::CanLaunch())) { Open = false; P->Launch(); }
  return;
 }
 if (pair) { const float bw = (w - K.Pad * .5f) / 2; static const TCHAR* To[] = {TEXT(""), TEXT("Market"), TEXT("Workshop"), TEXT("Charter"), TEXT(""), TEXT("Awning"), TEXT("Deck")}; if (Btn(x, foot, bw, K.Btn * 1.15f, To[pt], true, true)) { Tab = pt; Pick = -1; return; } if (Btn(x + bw + K.Pad * .5f, foot, bw, K.Btn * 1.15f, TEXT("Launch"), Story::CanLaunch(), false, Story::CanLaunch() ? FString() : TEXT("Finish what Rosa asked for first"))) { Open = false; P->Launch(); } return; }
	if (static const TCHAR* Go[] = {TEXT(""), TEXT("Go to the market"), TEXT("Go to the workshop"), TEXT("Read the charter"), TEXT(""), TEXT("See the Awning"), TEXT("Go to the deck")}; go && Btn(x, foot, w, K.Btn * 1.15f, Go[pt], true, true)) { Tab = pt; Pick = -1; return; }
	if (Btn(x, go ? foot + K.Btn * 1.3f : foot, w, K.Btn * (go ? 1.05f : 1.15f), TEXT("Launch"), Story::CanLaunch(), !go, Story::CanLaunch() ? FString() : TEXT("Finish what Rosa asked for first"))) { Open = false; P->Launch(); }
}
void SScreen::Market() {
	auto& S = G->S; float x, y, w, h; Panel(x, y, w, h, K.Phone ? FString() : FString(TEXT("Market"))); int& sub = Sub[PMarket]; const bool ear = Owns(S, int(Hull_::Tern)); if (sub > 2 && !ear) sub = 0; sub = !Story::Allow(PShop) ? 0 : ear ? Tabs(x, y, w, {TEXT("Sell"), TEXT("Buy"), TEXT("Your split"), TEXT("Surveys")}, sub, TEXT("m")) : Tabs(x, y, w, {TEXT("Sell"), TEXT("Buy"), TEXT("Your split")}, sub, TEXT("m")); if (Story::Allow(PShop)) y += K.Tab + K.Pad * .6f; else Story::Allow(PMarket); const float bot = FitTop + FitWas - K.Pad * .8f;
	if (sub == 3) { Surveys(x, y, w, bot); return; }
	if (sub == 2) { y = Wrap(x, y, w, S.split ? TEXT("The crew gets a fifth of your pay. The yard runs a fifth faster, mends its own damage, and a tow costs you nothing.") : (S.lien > 0 ? TEXT("Give the crew a fifth after debt payments and the yard runs a fifth faster, mends its own damage, and a tow costs you nothing.") : TEXT("Give the crew a fifth and the yard runs a fifth faster, mends its own damage, and a tow costs you nothing.")), K.Body, Enamel) + K.Pad; const double lien = S.lien > 0 && !S.lienPauseLeft ? LienShare : 0, crew = S.split ? (1 - lien) * CrewShare : 0; const float bh = K.Phone ? 14 : 26; Box(x, y, w, bh, Enamel); Box(x + w * (1 - lien - crew), y, w * crew, bh, Sky); Box(x + w * (1 - lien), y, w * lien, bh, Gold); y += bh + K.Pad * .5f; auto li = [&](FLinearColor c, const FString& a, double v) { Box(x, y + K.Body * .3f, K.Body * .7f, K.Body * .7f, c); Text(x + K.Body * 1.2f, y, a, K.Body, Enamel); Text(x + w, y, Pct(v), K.Body, Enamel, 2, true); y += K.Body * 1.6f; }; li(Enamel, TEXT("You"), 1 - lien - crew); if (crew > 0) li(Sky, TEXT("The crew"), crew); if (lien > 0) li(Gold, TEXT("What Gunnel owed"), lien); if (S.shared > 0) { Text(x, y, Num(S.shared) + TEXT(" cr shared so far"), K.Label, Dim); y += K.Label * 1.6f; } Snug(y, true); const float bw = (w - K.Pad * .5f) / 2; if (Btn(x, bot - K.Btn, bw, K.Btn, TEXT("Split it clean"), !S.split, !S.split)) { S.split = true; G->Log(11); G->SaveGame(); } if (Btn(x + bw + K.Pad * .5f, bot - K.Btn, bw, K.Btn, TEXT("Keep it all"), S.split)) S.split = false; return; }
    if (sub == 0 && S.fuel + .01 < TankCap(S) && Story::Allow(PShop)) {
        const double own = FMath::Max(0., S.store[int(Item::Propellant)] - S.keep[int(Item::Propellant)]);
        const double amount = FMath::Min(TankCap(S) - S.fuel, own + FMath::Max(0., S.cash) / FuelPrice(S));
        const FString label = amount < .01 ? FString(TEXT("Sell cargo for fuel")) :
            own > 0 ? FString::Printf(TEXT("Refuel %.2f t (%.2f stored) for %s cr"), amount, FMath::Min(amount, own), *Num(FMath::Max(0., amount - own) * FuelPrice(S))) :
            FString::Printf(TEXT("Refuel %.2f t for %s cr"), amount, *Num(FMath::Max(0., amount - own) * FuelPrice(S)));
        if (Btn(x, y, w, K.Btn, label, amount >= .01, false)) {
            const double used = PaidRefuel(S);
            G->Sound(TEXT("Good"), .6f);
            if (used > 0) G->Say(FString::Printf(TEXT("%.2f t from stores"), used));
        }
        y += K.Btn + K.Pad * .5f;
    }
	const bool buy = sub == 1; TArray<int> on; for (int k = 1; k <= NItems; k++) if (const int i = k % NItems; /* waste goes last */ buy ? Items[i].buyable : S.store[i] > .005) on.Add(i); int& sel = Sel[PMarket]; if (!on.Contains(sel) || (sel == 0 && G->Clock - PageAt < .05)) sel = on.Num() ? on[0] : -1; static int amt = 0; const FString takes = buy ? FString() : S.lienPauseLeft > 0 ? TEXT("Lien paused for ") + Num(S.lienPauseLeft) + TEXT(" cr") : S.lien > 0 && S.split ? TEXT("A fifth goes to the debt, then a fifth to the crew.") : S.lien > 0 ? TEXT("A fifth of every sale goes to the debt.") : S.split ? TEXT("A fifth of every sale goes to the crew.") : TEXT(""); const float foot = K.Btn * 2 + K.Pad * 1.6f + (K.Phone ? takes.IsEmpty() ? 0 : K.Label * 1.1f : K.Label * 3.2f); float top = y; Begin(buy ? TEXT("buy") : TEXT("sell"), x, y, w, bot - foot - y, on.IsEmpty() ? 0.f : K.Row); y -= Roll.FindRef(ListKey);
	if (on.IsEmpty()) Snug(Wrap(x, y + K.Pad, w, TEXT("Store empty. Dock with cargo to sell it here."), K.Body, Dim), false); for (int i : on) { const auto& d = Items[i]; const double p = buy ? d.price * BuyMarkup : Price(S, Item(i)); const FString pr = i == 0 ? FString(TEXT("no price")) : Num(p) + (Item(i) >= Item::Frame ? TEXT(" cr each") : TEXT(" cr a tonne")); const FString note = buy ? FString() : S.freeRepairs && i >= NRaw && i < int(Item::Frame) ? FString(TEXT("Cover -5%")) : S.demand[i] < .6 ? FString(TEXT("They have plenty")) : S.demand[i] < .85 ? FString(TEXT("Price is slipping")) : FString(); if (Pick_(x, y, w, FString(buy ? TEXT("b ") : TEXT("s ")) + d.name, Str(d.name), int(d.tier) ? Str(TierNames[int(d.tier)]) : FString(), buy && S.store[i] < .005 ? FString() : Much(Item(i), S.store[i]), pr + (note.IsEmpty() ? FString() : TEXT(". ") + note), sel == i, FString(TEXT("Item_")) + FString::FromInt(i))) sel = i; } End(y); (void)top;
	if (sel < 0) return; const auto& d = Items[sel]; y = bot - foot + K.Pad * .4f; if (!K.Phone) { if (*d.note) y = Wrap(x, y, w, Str(d.note), K.Label, Dim); } if (sel > 0 && !takes.IsEmpty()) Text(x, y, takes, K.Label, Dim); y = bot - K.Btn * 2 - K.Pad * .5f; const double N[] = {1, 5, 20, 1e9}; const TCHAR* T[] = {TEXT("1"), TEXT("5"), TEXT("20"), TEXT("All")}; const int nt = buy ? 3 : 4; const float tw = w / nt; if (buy && amt > 2) amt = 0; for (int i = 0; i < nt; i++) { bool hot; if (Act(x + i * tw, y, tw - K.Line * 2, FMath::Max(K.Btn * .84f, K.Tab), FString(TEXT("n ")) + T[i], true, false, &hot)) amt = i; Box(x + i * tw, y, tw - K.Line * 2, FMath::Max(K.Btn * .84f, K.Tab), amt == i ? Enamel : hot ? FLinearColor(.055f, .057f, .052f) : Raised); Text(x + i * tw + tw / 2, y + FMath::Max(K.Btn * .84f, K.Tab) / 2 - K.Body * .62f, i < 3 && sel < int(Item::Frame) ? FString(T[i]) + TEXT(" t") : FString(T[i]), K.Body, amt == i ? Ink : Enamel, 1, true); }
	y = bot - K.Btn; const double n = buy ? N[amt] : FMath::Min(N[amt], S.store[sel]); if (buy) { const double cost = n * d.price * BuyMarkup; if (Btn(x, y, w, K.Btn, !CanBuy(S, Item(sel), n) ? FString::Printf(TEXT("Buy %s for %s cr"), *Much(Item(sel), n), *Num(cost)) : S.cash < cost ? Num(FMath::CeilToDouble(cost - S.cash)) + TEXT(" cr short") : Str(CanBuy(S, Item(sel), n)), !CanBuy(S, Item(sel), n), true, CanBuy(S, Item(sel), n) ? Str(CanBuy(S, Item(sel), n)) : FString(), TEXT("Buy"))) { Buy(S, Item(sel), n); G->Sound(TEXT("Good"), .5f); } }
	else if (sel == 0) { if (Btn(x, y, w, K.Btn, TEXT("Dump the waste"), true, true)) { ob::Dump(S, Item::Rock, S.store[0]); G->Say(TEXT("Dumped. Loose rock near the yard draws debris")); } }
	else { const float a = w * .5f; const bool reserve = Story::At() == 5 && !Has(S, U::Smelting); const double comes[] = {CommonNet(S, reserve), SaleNet(S, Item(sel), n)};
		const bool common = comes[0] > 0; if (Btn(x, y, a - K.Pad * .25f, K.Btn, common ? FString(reserve || S.reserveShare ? TEXT("Spare ore, ") : TEXT("All common ore, ")) + Num(comes[0]) + TEXT(" cr") : FString(reserve ? TEXT("Iron set aside") : S.reserveShare ? TEXT("No spare ore") : TEXT("No common ore")), common, false, FString(), TEXT("Sell all common ore"))) { double c = S.cash; SellCommon(S, reserve); G->Sound(TEXT("Good"), .6f); G->Say(FString::Printf(TEXT("%s cr to you"), *Num(S.cash - c))); } if (Btn(x + a + K.Pad * .25f, y, w - a - K.Pad * .25f, K.Btn, TEXT("Sell ") + Much(Item(sel), n) + TEXT(", ") + Num(comes[1]) + TEXT(" cr"), n > 0, true, FString(), TEXT("Sell"))) { const double c = S.cash; Sell(S, Item(sel), n); G->Sound(TEXT("Good"), .5f); G->Say(FString::Printf(TEXT("%s cr to you"), *Num(S.cash - c))); } }
}
void SScreen::Shop() {
	auto& S = G->S; float x, y, w, h; Panel(x, y, w, h, K.Phone ? FString() : FString(TEXT("Workshop"))); const float bot = y + h; Branch = Tabs(x, y, w, {TEXT("Ship"), TEXT("Factory"), TEXT("Drones"), TEXT("Defence"), TEXT("Fleet")}, Branch, TEXT("w")); y += K.Tab + K.Pad * .5f; Try = -1; if (Branch == int(Branch::Fleet)) { Fleet(x, y, w, bot); return; } TArray<int> on; for (int k = 0; k < 3; k++) for (int i = 0; i < NUnlocks; i++) { const auto& d = Unlocks[i]; if (int(d.branch) != Branch || !d.playable) continue; const bool need = (d.need1 >= 0 && !S.has[d.need1]) || (d.need2 >= 0 && !S.has[d.need2]); if ((S.has[i] ? 2 : need ? 1 : 0) == k) on.Add(i); }
	static int sel = 0, was = -1; if ((was != Branch || !on.Contains(sel)) && on.Num()) { sel = on[0]; was = Branch; } static TMap<int, float> Tall;  /* what the words under the list took, last frame */ const float foot = FMath::Max(K.Phone ? 152.f : 372.f, on.Contains(sel) ? Tall.FindRef(sel) : 0.f), y00 = bot - foot; auto tall = [&](float low, bool button) { Tall.Add(sel, low - y00 + (button ? K.Btn + K.Pad * .4f : 0.f)); }; Begin(FString::Printf(TEXT("shop%d"), Branch), x, y, w, bot - foot - y, on.IsEmpty() ? 0.f : K.Row); y -= Roll.FindRef(ListKey); if (on.IsEmpty()) Wrap(x, y + K.Pad, w, TEXT("Advance the Works to unlock these fittings."), K.Body, Dim);
	for (int i : on) { const auto& d = Unlocks[i]; const bool need = (d.need1 >= 0 && !S.has[d.need1]) || (d.need2 >= 0 && !S.has[d.need2]); const char* why = CanUnlock(S, U(i)); if (Pick_(x, y, w, TEXT("u ") + Str(d.name), Str(d.name), FString(), S.has[i] ? TEXT("Fitted") : need ? TEXT("Later") : Num(backers::Credits(S,U(i))) + TEXT(" cr"), FString(), sel == i, FString(), S.has[i] ? Green : need ? Dim : why ? Enamel : Green)) sel = i; } End(y); if (!on.Contains(sel)) return;
	const auto& d = Unlocks[sel]; y = bot - foot + K.Pad * .5f; Text(x, y, Str(d.name), K.Head, Enamel, 0, true); y += K.Head * 1.35f; y = Wrap(x, y, w, Str(d.what), K.Phone ? K.Label : K.Body, Enamel) + K.Pad * .5f; if (S.has[sel] && sel == int(U::SecondYard)) { Text(x, y, S.line < 0 ? FString(TEXT("Standing idle")) : TEXT("Making ") + Low(Items[int(Recipes[S.line].out)].name), K.Body, S.line < 0 ? Gold : Green, 0, true); tall(y + K.Body * 1.4f, true); if (Btn(x, bot - K.Btn, w, K.Btn, TEXT("Choose what it makes"), true, true)) LinePage = true; return; } if (S.has[sel]) { Text(x, y, TEXT("Fitted and working"), K.Body, Green, 0, true); tall(y + K.Body * 1.4f, false); return; } const bool asks = Wants(sel, x, y, w); tall(y, asks); if (!asks) return; const char* why = CanUnlock(S, U(sel));
	if (Btn(x, bot - K.Btn, w, K.Btn, TEXT("Fit it for ") + Num(backers::Credits(S,U(sel))) + TEXT(" cr"), !why, true, why ? Str(why) : FString(), TEXT("Fit"))) { Unlock(S, U(sel)); if (Bought::Shown(sel) && P->Worn == S.ship) Bought::Part(G, P, sel); else { G->Sound(TEXT("Clank"), .9f, .8f); G->Sound(TEXT("Good")); Soon = Str(d.name) + TEXT(" fitted"); } G->SaveGame(); }
}
bool SScreen::Wants(int sel, float x, float& y, float w) {  // what an unlock still asks for. False: something else has to be fitted first
	auto& S = G->S; const auto& d = Unlocks[sel]; const bool n1 = d.need1 >= 0 && !S.has[d.need1], n2 = d.need2 >= 0 && !S.has[d.need2]; if (n1 || n2) { y = Wrap(x, y, w, TEXT("First fit ") + FString(Low(Unlocks[n1 ? d.need1 : d.need2].name)) + (n1 && n2 ? TEXT(" and ") + Low(Unlocks[d.need2].name) : FString()), K.Body, Dim); return false; }
	const char* why = CanUnlock(S, U(sel)); if (K.Phone) { FString t; if (S.cash < backers::Credits(S,U(sel))) t = FString::Printf(TEXT("%s cr short. "), *Num(backers::Credits(S,U(sel)) - S.cash)); /* only what is missing, once something is */ if (d.parts > 0 && (!why || S.store[int(d.part)] < d.parts)) t += d.part >= Item::Frame ? FString::Printf(TEXT("%.0f of %.0f %s%s. "), FMath::FloorToDouble(FMath::Min<double>(S.store[int(d.part)], d.parts)), d.parts, *Low(Items[int(d.part)].name), d.parts == 1 ? TEXT("") : TEXT("s")) : FString::Printf(TEXT("%s of %s %s. "), *Tonnes(FMath::Min<double>(S.store[int(d.part)], d.parts)), *Much(d.part, d.parts), *Low(Items[int(d.part)].name)); if (d.rank > 0 && (!why || S.know[int(d.rock)] < 8. * d.rank * d.rank)) t += FString::Printf(TEXT("%s rock learned %.0f of %.0f."), *Str(Rocks[int(d.rock)].name), FMath::Min(FMath::FloorToDouble(S.know[int(d.rock)]), 8. * d.rank * d.rank), 8. * d.rank * d.rank); y = Wrap(x, y, w, t, K.Label, why ? Gold : Green); } else { Need(x, y, w, TEXT("Money"), S.cash, backers::Credits(S,U(sel)), TEXT(" cr")); if (d.parts > 0) Need(x, y, w, Str(Items[int(d.part)].name), S.store[int(d.part)], d.parts, d.part >= Item::Frame ? TEXT("") : TEXT(" t")); if (d.rank > 0) Need(x, y, w, TEXT("Knowledge of ") + Low(Rocks[int(d.rock)].name), S.know[int(d.rock)], 8. * d.rank * d.rank, TEXT("")); } return true;
}
// Charter and sail bills have distinct materials. Quote the four lines without
// cloning the yard, survey records and news on every frame of the menu.
static FString Delivery(const State& s, const std::array<Stack, 4>& bill, const std::array<double, 4>& paid) {
 FString cargo;
 for (int k = 0; k < 4; ++k) {
  const auto q = bill[k];
  if (q.n <= paid[k]) continue;
  const double n = FMath::Min(q.n - paid[k], s.store[int(q.item)]);
  if (n < .005) continue;
  if (!cargo.IsEmpty()) cargo += TEXT(", ");
  cargo += Named_(q.item, n);
 }
 return cargo;
}

void SScreen::Charter() {
	auto& S = G->S; float x, y, w, h; Panel(x, y, w, h, K.Phone ? FString() : FString(TEXT("Charter"))); const float bot = y + h; int& sub = Sub[PCharter]; sub = Tabs(x, y, w, {TEXT("To build"), TEXT("Contracts"), TEXT("Drawings"), TEXT("Share"), TEXT("Queue"), TEXT("Backer")}, sub, TEXT("c")); y += K.Tab + K.Pad * .7f;
 const char* commission = casework::Commission(S.phase,Story::At());
 int& reviewing = Sel[PCharter];
 if (sub != 5) reviewing = 0;
 if (sub == 5) {
  if (!S.phase) { Wrap(x,y,w,TEXT("Finish the beacon line to open charter offers."),K.Body,Dim); return; }
  Begin(TEXT("backers"),x,y,w,bot-y);
  y -= Roll.FindRef(ListKey);
  if (!S.backer) y = Wrap(x,y,w,TEXT("Signing is permanent. The water claim stays separate."),K.Label,Gold) + K.Pad;
  for (int f=0; f<3; ++f) {
   if (S.backer && S.backer != f+1) continue;
   const auto& route = backers::routes[f];
   const char* why = S.backer ? nullptr : backers::Refusal(S,f);
   const FString name = Str(route.name);
   y = Wrap(x,y,w,name + (S.backer ? FString(TEXT("   /   Signed")) : FString::Printf(TEXT("   /   Standing %+d"),backers::Standing(S,f))),K.Body,Sky);
   y = Wrap(x,y,w,Str(why ? why : route.terms),K.Label,why ? Gold : Enamel) + K.Pad * .4f;
   if (!S.backer && !why) {
    const FString id = FString::Printf(TEXT("sign%d"),f);
    const bool confirm = reviewing == f+1;
    const FString label = confirm ? TEXT("Sign permanently   /   ") + name : TEXT("Choose   /   ") + name;
    if (Btn(x,y,w,K.Btn,label,true,false,FString(),id)) {
     if (!confirm) reviewing = f+1;
     else if (backers::Sign(S,f+1)) {
      reviewing = 0;
      G->SaveGame();
      G->Sound(TEXT("Good"));
      Roll.FindOrAdd(TEXT("backers")) = 0;
     }
    }
    y += K.Btn;
   }
   y += K.Pad;
  }
  End(y);
  return;
 }
 if (sub == 4) {
  if (S.phase >= NPhases) { Wrap(x,y,w,TEXT("Charter complete."),K.Body,Enamel); return; }
  const FString title = S.queueJob ? Story::JobName() : Str(Phases[S.phase].name);
  y = Wrap(x,y,w,title,K.Head,Enamel) + K.Pad;
  y = Wrap(x,y,w,TEXT("Queue speed: 36× docked, 18× in flight. Auto-sales pause."),K.Body,Dim) + K.Pad;
  const auto missing = OrderShortfall(S);
  Begin(TEXT("shortfall"), x, y, w, bot - y - K.Btn - K.Pad);
  y -= Roll.FindRef(ListKey);
  const int job = Story::At();
  if (!Workshop(job).plans.empty()) {
   if (Btn(x,y,w,K.Btn,S.queueJob ? TEXT("Queue charter only") : TEXT("Queue job parts and equipment"),true,true,FString(),TEXT("jobQueue"))) {
    S.queueJob = S.queueJob ? 0 : job;
    S.queueOrder = true;
    G->SaveGame();
   }
   y += K.Btn + K.Pad;
  }
  const auto& plan = Workshop(S.queueJob);
  for (U u : plan.plans) if (!Has(S,u)) {
   const auto& unlock = Unlocks[int(u)];
   y = Wrap(x,y,w,TEXT("Unlock ") + Str(unlock.name) + TEXT("    ") + Much(unlock.part,unlock.parts),K.Label,Enamel) + K.Pad * .35f;
  }
  for (M type : plan.machines) {
   bool built = false;
   for (const auto& m : S.yard) built |= m.type == type;
   if (!built) y = Wrap(x,y,w,TEXT("Build ") + Str(Machines[int(type)].name),K.Label,Enamel) + K.Pad * .35f;
  }
  bool listed = false;
  for (int i = 0; i < NItems; ++i) if (missing[i] > 1e-6) {
   listed = true;
   FString action = i < NRaw ? TEXT("Mine") : TEXT("Make");
   for (int k = 0; k < FirstAlt; ++k) {
    const auto& r = Recipes[k];
    if (int(r.out) != i) continue;
    bool installed = false;
    for (const auto& m : S.yard) installed |= m.type == r.at;
    action = (installed ? FString() : Allowed(S,r.at) ? FString(TEXT("Build ")) : FString(TEXT("Unlock "))) + Str(Machines[int(r.at)].name);
    break;
   }
   y = Wrap(x,y,w,action + TEXT("    ") + Much(Item(i),missing[i]),K.Label,i < NRaw ? Gold : Sky) + K.Pad * .35f;
  }
  if (!listed) y = Wrap(x,y,w,PhaseReady(S) ? TEXT("Collect payment under To build.") : TEXT("All materials are in store or in production."),K.Label,Sky);
  End(y);
  if (Btn(x,bot-K.Btn,w,K.Btn,S.queueOrder ? TEXT("Stop queue") : TEXT("Queue this order"),S.queueOrder || listed,true,FString(),TEXT("orderQueue"))) {
   S.queueJob = 0; S.queueOrder = !S.queueOrder;
   G->SaveGame();
  }
  return;
 }
 if (sub == 3) {
  if (S.phase >= NPhases || PhaseReady(S)) {
   Wrap(x, y, w, S.phase >= NPhases ? TEXT("Charter complete.") : TEXT("All parts delivered. Collect the full fee under To build."), K.Body, Enamel);
   return;
  }
  const auto& d = Shared[S.phase];
  const auto& p = Phases[S.phase];
  Begin(TEXT("shareBill"),x,y,w,bot-y-K.Btn-K.Pad);
  y -= Roll.FindRef(ListKey);
  y = Wrap(x, y, w, Str(p.name), K.Head, Enamel) + K.Pad;
  y = Wrap(x, y, w, FString::Printf(TEXT("A second yard will finish the order. You earn %s of %s cr. Delivered parts stay on site."), *Num(d.fee), *Num(p.reward)), K.Body, Dim) + K.Pad;
  for (auto q : {d.ore, d.part}) {
   double held = S.store[int(q.item)];
   if (q.item == d.part.item) held += q.n - PartnerParts(S);
   Need(x, y, w, Str(Items[int(q.item)].name), FMath::Min(held, q.n), q.n, q.item >= Item::Frame ? TEXT("") : TEXT(" t"), int(q.item), 0);
  }
  const bool ready = CanPartner(S) && !commission;
  const FString hint = commission ? Str(commission) : ready
   ? FString::Printf(TEXT("You keep %s cr after deductions."), *Num(TakeHome(S, d.fee)))
   : S.store[int(d.ore.item)] < d.ore.n
    ? FString::Printf(TEXT("Look for %s on the chart."), *Str(Rocks[int(d.source)].name))
    : FString::Printf(TEXT("Make or buy %s."), *Str(Items[int(d.part.item)].name).ToLower());
  y = Wrap(x, y, w, hint, K.Label, Sky) + K.Pad;
  if (Btn(x,y,w,K.Btn,S.reserveShare ? TEXT("Release reserved ore") : TEXT("Reserve ore for this build"),true,false,FString(),TEXT("reserveShare"))) {
   S.reserveShare = !S.reserveShare;
   G->SaveGame();
  }
  y += K.Btn + K.Pad;
  y = Wrap(x,y,w,TEXT("Machines and bulk sales leave reserved ore in storage."),K.Label,Dim);
  End(y);
  if (Btn(x, bot - K.Btn, w, K.Btn, FString::Printf(TEXT("Share the build for %s cr"), *Num(d.fee)), ready, true, FString(), TEXT("Share build")) && Partner(S)) {
   G->Sound(TEXT("Good")); G->SyncRocks(); G->Log(7 + S.phase); G->SaveGame();
  }
  return;
 }
	if (sub == 0) { if (S.phase >= NPhases) { Wrap(x, y, w, Has(S, U::Works) ? TEXT("Charter complete. Choose a project under Works.") : TEXT("Charter complete. Unlock Works under Workshop, Fleet."), K.Body, Enamel); return; } const auto& p = Phases[S.phase]; Text(x, y, Str(p.name), K.Head, Enamel, 0, true); y += K.Head * 1.4f; y = Wrap(x, y, w, Str(p.what) + TEXT(" For a smaller order and fee, choose Share."), K.Body, Dim) + K.Pad * .7f; bool any = false; for (int k = 0; k < 4; k++) { auto q = p.need[k]; if (q.n <= 0) continue; Need(x, y, w, Str(Items[int(q.item)].name), S.given[k], q.n, q.item >= Item::Frame ? TEXT("") : TEXT(" t"), int(q.item), S.store[int(q.item)]); } const FString goes = Delivery(S, p.need, S.given); if (!goes.IsEmpty()) y = Wrap(x, y, w, TEXT("Ready to deliver    ") + goes, K.Label, Sky) + K.Pad * .3f; Snug(y, true); any = !goes.IsEmpty(); if (PhaseReady(S) && commission) { Wrap(x,bot-K.Btn,w,Str(commission),K.Label,Gold); } else if (PhaseReady(S)) { if (Btn(x, bot - K.Btn, w, K.Btn, FString::Printf(TEXT("Finish it. Pays %s cr"), *Num(p.reward)), true, true, FString(), TEXT("Finish the works"))) if (Advance(S)) { G->Sound(TEXT("Good")); G->SyncRocks(); G->Log(7 + S.phase); G->SaveGame(); } } else if (Btn(x, bot - K.Btn, w, K.Btn, any ? TEXT("Deliver what is in store") : TEXT("Nothing in store that it needs"), any, true, TEXT("Nothing in store that it needs"), TEXT("Deliver"))) { const bool hadLetter = inquiry::Received(S, S.phase);
   for (int k = 0; k < 4; k++) Give(S, k, 1e9);
   if (!hadLetter && inquiry::Received(S, S.phase)) {
    G->Say(TEXT("Reply delivered to Yard 3"));
    G->SaveGame();
   }
   G->Sound(TEXT("Clank"), .7f); } return; }
	if (sub == 1) { static int sel = 0; sel = FMath::Clamp(sel, 0, FMath::Max(0, int(S.board.size()) - 1)); for (int i = 0; i < int(S.board.size()); i++) { const auto& c = S.board[i]; const bool ok = S.store[int(c.item)] >= c.n; if (Pick_(x, y, w, FString::Printf(TEXT("k %d"), i), Much(c.item, c.n) + (c.item >= Item::Frame ? TEXT(" ") : TEXT(" of ")) + Low(Items[int(c.item)].name), FString::Printf(TEXT("%.0f hours left. In store: %s"), FMath::Max(0., c.due - S.hours), *Much(c.item, S.store[int(c.item)])), Num(backers::Pay(S,c)) + TEXT(" cr"), FString(), sel == i, FString::Printf(TEXT("Item_%d"), int(c.item)), ok ? Green : Enamel)) sel = i; } if (S.board.empty()) { Wrap(x, y, w, TEXT("No one is asking for anything today."), K.Body, Dim); return; } Snug(y, true); const auto& c = S.board[sel]; if (const double lack = c.n - S.store[int(c.item)]; Btn(x, bot - K.Btn, w, K.Btn, lack <= 0 ? FString(TEXT("Hand it over")) : Named_(c.item, c.item >= Item::Frame ? FMath::CeilToDouble(lack - 1e-6) : lack) + TEXT(" short"), lack <= 0, true, TEXT("Not enough in store"), TEXT("Hand over"))) { Fill(S, sel); G->Sound(TEXT("Good")); G->Log(5); } return; }
	Begin(TEXT("draw"), x, y, w, bot - y); y -= Roll.FindRef(ListKey); int n = 0; for (int i = FirstAlt; i < NRecipes; i++) if (S.drawings[i]) { n++; Text(x, y, Str(Recipes[i].alt), K.Body, Enamel, 0, true); y += K.Body * 1.35f; y = Wrap(x, y, w, Str(Recipes[i].why), K.Label, Dim) + K.Pad * .5f; } if (!n) y = Wrap(x, y, w, TEXT("Salvage a survey wreck to unlock an alternate recipe."), K.Body, Dim); End(y);
}
void SScreen::Awning() {
	auto& S = G->S; const auto& m = World::Seen(); float x, y, w, h; Panel(x, y, w, h, K.Phone ? FString() : FString(TEXT("The Awning"))); const float bot = y + h; int& sub = Sub[PAwning]; sub = Tabs(x, y, w, {TEXT("Next sail"), TEXT("Section 19"), TEXT("Letters")}, sub, TEXT("a")); y += K.Tab + K.Pad * .7f;
	if (sub == 0) { if (S.sails >= NSails) { Wrap(x, y, w, TEXT("Section 19 complete. All 48 lead sails deployed."), K.Body, Enamel); return; } Text(x, y, FString::Printf(TEXT("Lead sail %d of %d"), S.sails + 1, NSails), K.Head, Enamel, 0, true); y += K.Head * 1.4f; if (!SailReady(S)) {
   Text(x, y, TEXT("Your share at launch"), K.Label, Dim);
   Text(x + w, y, Num(TakeHome(S, SailReward(S))) + TEXT(" cr"), K.Label, Green, 2, true);
   y += K.Label * 1.65f;
  } auto need = SailNeed(S.sails); bool any = false; for (int k = 0; k < 4; k++) { auto q = need[k]; if (q.n <= 0) continue; Need(x, y, w, Str(Items[int(q.item)].name), S.sailGiven[k], q.n, q.item >= Item::Frame ? TEXT("") : TEXT(" t"), int(q.item), S.store[int(q.item)]); } const FString goes = Delivery(S, need, S.sailGiven); if (!goes.IsEmpty()) y = Wrap(x, y, w, TEXT("Ready to deliver    ") + goes, K.Label, Sky) + K.Pad * .3f; Snug(y, true); any = !goes.IsEmpty();
		if (SailReady(S)) { if (Btn(x, bot - K.Btn, w, K.Btn, FString::Printf(TEXT("Launch sail  +%s cr"), *Num(TakeHome(S, SailReward(S)))), true, true, FString(), TEXT("Send the sail"))) if (LaunchSail(S)) { G->Sound(TEXT("Good")); G->SaveGame(); Film::Start(G, P, Film::Launch, Film::Launch); } } else if (Btn(x, bot - K.Btn, w, K.Btn, any ? TEXT("Deliver what is in store") : TEXT("Nothing in store that it needs"), any, true, TEXT("Nothing in store that it needs"), TEXT("Deliver"))) { for (int k = 0; k < 4; k++) GiveSail(S, k, 1e9); G->Sound(TEXT("Clank"), .7f); } return; }
	Begin(sub == 1 ? TEXT("sect") : TEXT("lett"), x, y, w, bot - y); y -= Roll.FindRef(ListKey);
	if (sub == 1) { const float r = w / 17.5f, cx = x + w / 2, cy = y + r * 7.5f; struct Hx { float d; FVector2f p; }; TArray<Hx> hx; for (int a = -4; a <= 4; a++) for (int b = -4; b <= 4; b++) if (FMath::Abs(a + b) <= 4) { FVector2f p((a + b * .5f) * r * 1.86f, b * r * 1.61f); hx.Add({p.Size() + a * .01f + b * .1f, p}); } hx.Sort([](const Hx& a, const Hx& b) { return a.d < b.d; }); for (int i = 0; i < NSails; i++) { const FVector2f c(cx + hx[i].p.X, cy + hx[i].p.Y); const bool up = i < S.sails, next = i == S.sails && S.phase > 0; FMark q{FMark::Fill, c, {r, r}, up ? Enamel : Rule}; for (int e = 0; e < 6; e++) { const double A = (e + .5) * PI / 3; q.P.Add(c + FVector2f(FMath::Cos(A), FMath::Sin(A)) * r * .92f); } if (up) L.Add(q); else { FMark o{FMark::Poly, c, {0, 0}, next ? Orange : Rule, FString(), next ? K.Line * 1.6f : K.Line * .8f}; o.P = q.P; o.P.Add(q.P[0]); L.Add(o); } } y = cy + r * 7.6f;
		auto li = [&](const TCHAR* n, const FString& v, double f) { Text(x, y, n, K.Body, f > 0 ? Enamel : Dim); Text(x + w, y, v, K.Body, f > 0 ? Enamel : Dim, 2, true); y += K.Body * 1.6f; }; li(TEXT("Warming each decade on Earth"), FString::Printf(TEXT("%.2f \u00B0C"), m.warming), 1); li(TEXT("Of the Awning standing"), FString::Printf(TEXT("%.1f%%"), m.awning * 100), 1); li(TEXT("Plain sails following yours"), Num(S.sails * 900.), S.sails); li(TEXT("Beacons lit to the Drift"), FString::Printf(TEXT("%d of 14"), int(m.beacons * 14 + .001)), m.beacons); li(TEXT("Repair dock"), m.dock >= 1 ? FString(TEXT("Working")) : Pct(m.dock), m.dock); li(TEXT("Relay station"), m.relay >= 1 ? FString(TEXT("On the air")) : Pct(m.relay), m.relay); li(TEXT("Mirror panels"), FString::Printf(TEXT("%d of 37"), int(m.mirror * 37 + .001)), m.mirror); li(TEXT("Lights on in the crater city"), Pct(m.city), m.city); }
	else { int shown = 0, wait = 0; auto mail = [&](FString t) {  /* who writes, as a heading, then what they say. One sheet can hold two letters */ while (!t.IsEmpty()) { const int next = t.Find(TEXT(". From "), ESearchCase::CaseSensitive); const FString one = next >= 0 ? t.Left(next + 1) : t; t = next >= 0 ? t.Mid(next + 2) : FString(); FString who, said; if (one.StartsWith(TEXT("From ")) && one.Split(TEXT(": "), &who, &said)) { y = Wrap(x, y, w, who, K.Body, Enamel, 0, true) + K.Pad * .1f; said[0] = FChar::ToUpper(said[0]); } else said = one; y = Wrap(x, y, w, said, K.Body, Dim) + K.Pad * .8f; } }; if (S.water > 0) for (int i = 2; i >= 0; i--) if (S.hours - S.waterAt >= words::LetterHours[i] * 60) { mail(Str(words::Answers[S.water].letter[i])); shown++; } for (int i = int(UE_ARRAY_COUNT(Dispatches)) - 1; i >= 0; i--) { const auto& d = Dispatches[i]; if (d.sails > S.sails) { wait = d.sails; continue; } mail(Str(d.text)); shown++; } if (!shown) y = Wrap(x, y, w, TEXT("None yet."), K.Body, Dim); if (wait) { Text(x, y, FString::Printf(TEXT("The next one comes after lead sail %d"), wait), K.Label, Dim); y += K.Label * 2; } } { const float r = Roll.FindRef(ListKey); End(y); Snug(y + r, false); }
}
void SScreen::Chart() {  // the field as it lies, seen from above and to one side, with the chosen rock itself behind it
	auto& S = G->S; const bool docked = P->Mode == EMode::Docked; const int zmax = S.bargains[2] == 1 && !S.phase ? 1 : FMath::Min(S.phase, NZones - 1); static int Z = 0; if (P->Target >= 0 && P->Target < int(S.sites.size()) && PageAt > G->Clock - .1) Z = S.sites[P->Target].zone; Z = FMath::Clamp(Z, 0, zmax); TArray<int> on; for (int i = 0; i < int(S.sites.size()); i++) if (S.sites[i].zone == Z && S.sites[i].tonnes >= 1) on.Add(i); on.Sort([&](int a, int b) { return Dist(S.sites[a]) < Dist(S.sites[b]); }); if (!on.Contains(P->Target) && on.Num()) P->Target = on[0];
	float px, py, pw, phh; const int n0 = L.Num(); const bool port = !K.Phone && P->Mode == EMode::Docked; Panel(px, py, pw, phh, FString()); if (port) { const float cut = High * .27f; L.SetNum(n0); const float X = px - K.Pad, Y = FitTop, Wd = pw + K.Pad * 2; Box(X, Y, Wd, K.Line, Rule); Box(X, Y, K.Line, cut, Rule); Box(X + Wd - K.Line, Y, K.Line, cut, Rule); Box(X, Y + cut, Wd, FitWas - cut, Plate); py += cut; phh -= cut; } const float bot = py + phh, mx = K.Phone ? K.Mx + (docked ? 88 : 0) : K.Mx, my = K.Phone ? (docked ? 64 : 12) : K.My + K.Btn + K.Pad, mw = W - K.Side - mx - K.Mx - K.Pad, mh = High - my - K.My; TArray<FMark> panel; for (int i = n0; i < L.Num(); i++) panel.Add(L[i]); L.SetNum(n0);
	const float cx = mx + mw / 2, cy = my + mh * (K.Phone && Known(S) ? .53f : .56f), R = FMath::Min(mw * .47f, mh * .80f); const double far_ = Zones[Z].far * 1.08; const float lean = K.Touch ? FMath::Clamp(mh * (K.Phone && Known(S) ? .30f : .36f) / R, .52f, .82f) : .52f;  /* a tall map is looked at from higher up */ auto to = [&](double x, double y, double z) { return FVector2f(cx + x / far_ * R, cy + y / far_ * R * lean - z / far_ * R * .85f); };
	{ FMark m{FMark::Fill, {mx, my}, {mw, mh}, A_(Ink, .93f)}; m.P = {{mx, my}, {mx + mw - K.Pad * .5f, my}, {mx + mw, my + K.Pad * .5f}, {mx + mw, my + mh}, {mx, my + mh}}; L.Add(m); } for (int k = 1; k < 4; k++) { FMark m{FMark::Poly, {0, 0}, {0, 0}, k == 3 ? Rule : A_(Rule, .6f), FString(), K.Line * .8f}; for (int i = 0; i <= 72; i++) { const double a = i / 72. * 2 * PI; m.P.Add(to(FMath::Cos(a) * far_ * k / 3.1, FMath::Sin(a) * far_ * k / 3.1, 0)); } L.Add(m); }
	{  /* each ring says its distance where nothing else stands: the first free place on it, in a fixed order, so it never moves while you choose */ TArray<FBit> busy; const auto o0 = to(0, 0, 0); const float yw = Width(TEXT("Yard 3"), K.Label, true); busy.Add({o0.X - K.Line * 9 - yw, o0.Y - K.Label, yw + K.Line * 14, K.Label * 2}); busy.Add({mx, my, mw, K.Chip + K.Pad}); if (K.Phone && Known(S)) busy.Add({mx + mw * .5f, my + mh - K.Chip - K.Pad * .8f, mw * .5f, K.Chip + K.Pad});
		for (int i : on) { const auto& t = S.sites[i]; const auto f = to(t.x, t.y, 0), q = to(t.x, t.y, t.z); const float r = (K.Phone ? 4 : 6) + t.radius * (K.Phone ? .12f : .26f) + K.Line * 5; busy.Add({q.X - r, FMath::Min(f.Y, q.Y) - r, r * 2, FMath::Abs(f.Y - q.Y) + r * 2}); }
		for (const auto& d : S.wrecks) if (d.zone == Z && !d.done && Story::Allow(PShop)) { const auto q = to(d.x, d.y, d.z); busy.Add({q.X - K.Line * 6, q.Y - K.Label, K.Line * 14 + Width(TEXT("Wreck"), K.Label), K.Label * 2}); }
		for (int k = K.Phone ? 3 : 1; k < 4; k++) { const FString t = FString::Printf(TEXT("%.1f km"), far_ * k / 3100); const float tw = Width(t, K.Label), bw = tw + K.Label * .7f, bh = K.Label * 1.3f; static const int Turns[] = {90, 75, 105, 60, 120, 45, 135, 30, 150, 270, 285, 255, 300, 240, 315, 225, 15, 165, 345, 195}; FVector2f at = to(0, far_ * k / 3.1, 0); for (int a : Turns) { const double A = FMath::DegreesToRadians(double(a)); const FVector2f q = to(FMath::Cos(A) * far_ * k / 3.1, FMath::Sin(A) * far_ * k / 3.1, 0); const float X = q.X - bw / 2, Y = q.Y - bh / 2; if (X < mx + 4 || X + bw > mx + mw - 4 || Y + bh > my + mh - 4) continue; bool hit = false; for (const auto& b : busy) hit |= X < b.X + b.W && X + bw > b.X && Y < b.Y + b.H && Y + bh > b.Y; if (!hit) { at = q; break; } } Box(at.X - bw / 2, at.Y - bh / 2, bw, bh, Ink); Text(at.X, at.Y - K.Label * .62f, t, K.Label, Dim, 1); } }
	const auto o = to(0, 0, 0);
 // Put the name opposite the outbound leg so the route stays legible at short range.
 bool labelRight = false;
 if (docked && on.Contains(P->Target)) labelRight = S.sites[P->Target].x < 0;
 Box(o.X - K.Line * 3, o.Y - K.Line * 3, K.Line * 6, K.Line * 6, Sky); Text(o.X + (labelRight ? 7 : -7) * K.Line, o.Y - K.Label * .6f, TEXT("Yard 3"), K.Label, Sky, labelRight ? 0 : 2, true); const FVector ps = P->GetActorLocation() / 100;
	const int objective = Story::Destination(); int thumb = -1; const float reach = K.Phone ? 24.f : 34.f; if (K.Touch && !Input::Focus()) { float best = reach; for (int i : on) { const auto& t = S.sites[i]; const auto q = to(t.x, t.y, t.z); const float d = FMath::Sqrt(FMath::Square(q.X - Mouse.X) + FMath::Square(q.Y - Mouse.Y)); if (d < best) { best = d; thumb = i; } } }  // rocks lie closer together than a thumb is wide, so the nearest one is meant
	for (int i : on) { const auto& t = S.sites[i]; const auto f = to(t.x, t.y, 0), q = to(t.x, t.y, t.z); const float r = (K.Phone ? 4 : 6) + t.radius * (K.Phone ? .12f : .26f); const bool sel = P->Target == i, rare = t.vein != Item::Rock && (t.heard >= 2 || (t.saved && t.zone > 0 && !t.mark && t.named < 0 && Has(S, U::Fabrication))) && t.left > 0; Line(f.X, f.Y, q.X, q.Y, sel ? Dim : Rule, K.Line * .7f); Line(f.X - r * .5f, f.Y, f.X + r * .5f, f.Y, sel ? Dim : Rule, K.Line * .7f); if (sel) { const auto a = docked ? o : to(ps.X, ps.Y, ps.Z); const FVector2f delta = q - a;
   const float length = delta.Size();
   if (length > r + 10 * K.Line) {
    const FVector2f direction = delta / length;
    const auto end = q - direction * (r + 6 * K.Line);
    Line(a.X, a.Y, end.X, end.Y, Sky, K.Line * 1.4f);
    if (length > r + 28 * K.Line) {
     const auto tip = a + (end - a) * .62f;
     for (float side : {-1.f, 1.f}) {
      const auto wing = tip - direction * (6 * K.Line) + FVector2f(-direction.Y, direction.X) * (side * 4 * K.Line);
      Line(wing.X, wing.Y, tip.X, tip.Y, Sky, K.Line * 1.5f);
     }
    }
   } } const float hr = !K.Touch || Input::Focus() ? r + 4 : thumb == i ? reach : 0.f; bool hot; if (Act(q.X - hr, q.Y - hr, hr * 2, hr * 2, FString::Printf(TEXT("map %d"), i), true, false, &hot)) P->Target = i; FRandomStream rs(i * 77 + Z); FMark m{FMark::Fill, q, {r, r}, sel ? Enamel : t.saved ? FLinearColor(.30f, .285f, .25f) : FLinearColor(.11f, .11f, .10f)}; for (int k = 0; k < 9; k++) { const float a = k * 2 * PI / 9, d = r * rs.FRandRange(.74f, 1.1f); m.P.Add(q + FVector2f(FMath::Cos(a), FMath::Sin(a) * .86f) * d); } L.Add(m); if (sel || i == objective) {
   const float radius = r + K.Line * 5;
   for (int j = 0; j < 4; ++j) Arc(q.X, q.Y, radius, K.Line * 1.6f, j * 90 - 29, j * 90 + 29, i == objective ? Orange : Sky);
  }
  if (hot && !sel) Disc(q.X, q.Y, r * 1.5f, Dim, K.Line); if (rare) { Disc(q.X + r, q.Y - r, K.Line * 2.6f, Gold); } if (t.outpost) Box(q.X - K.Line * 2, q.Y - r - K.Line * 5, K.Line * 4, K.Line * 4, Sky); }
	for (int i = 0; i < int(S.wrecks.size()); i++) if (S.wrecks[i].zone == Z && !S.wrecks[i].done && Story::Allow(PShop)) { const auto q = to(S.wrecks[i].x, S.wrecks[i].y, S.wrecks[i].z); const float r = K.Line * 3; Line(q.X - r, q.Y - r, q.X + r, q.Y + r, Enamel, K.Line); Line(q.X - r, q.Y + r, q.X + r, q.Y - r, Enamel, K.Line); Text(q.X + r * 1.8f, q.Y - K.Label * .6f, TEXT("Wreck"), K.Label, Dim); }
	if (!docked) { const auto q = to(ps.X, ps.Y, ps.Z); Tri(q.X, q.Y, K.Line * 8, Enamel); Text(q.X + K.Line * 7, q.Y - K.Label * .6f, TEXT("You"), K.Label, Enamel, 0, true); } float tx = mx + K.Pad * .6f; if (zmax > 0) for (int i = 0; i <= zmax; i++) { FString nm = Str(Zones[i].name); if (K.Phone) nm.RemoveFromStart(TEXT("The ")); const float w = FMath::Max(K.Touch ? K.Chip : 0.f, Width(nm, K.Label, true) + K.Pad); bool hot; if (objective >= 0 && S.sites[objective].zone == i) Box(tx, my + K.Pad * .5f + K.Chip, w, K.Line * 2, Orange); if (Act(tx, my + K.Pad * .5f, w, K.Chip, TEXT("zone ") + nm, true, false, &hot)) { Z = i; P->Target = -1; } Box(tx, my + K.Pad * .5f, w, K.Chip, Z == i ? Enamel : Raised); Text(tx + w / 2, my + K.Pad * .5f + K.Chip / 2 - K.Label * .62f, nm, K.Label, Z == i ? Ink : Enamel, 1, true); tx += w + 4; } else Text(tx, my + K.Pad * .5f, Str(Zones[Z].name), K.Head * .86f, Enamel, 0, true);
	if (Known(S)) { const FString nm = TEXT("Named rocks"); const float w = Width(nm, K.Label, true) + K.Pad * 1.4f, h = K.Chip, X = mx + mw - w - K.Pad * .6f, Y = K.Phone ? my + mh - h - K.Pad * .5f : my + K.Pad * .5f; bool hot; if (Act(X, Y, w, h, nm, true, false, &hot)) Book = true; Box(X, Y, w, h, hot ? Lifted : Raised); Text(X + w / 2, Y + h / 2 - K.Label * .62f, nm, K.Label, Enamel, 1, true); }
	L.Append(panel); if (P->Target < 0 || P->Target >= int(S.sites.size())) return; const auto& t = S.sites[P->Target]; float y = py; const float x = px, w = pw; Text(x, y, Str(Called(t)), K.Phone ? K.Head : K.Title * .85f, Enamel, 0, true); y += (K.Phone ? K.Head : K.Title * .85f) * 1.4f; y = Wrap(x, y, w, t.outpost ? FString(TEXT("Your outpost works this one")) : t.saved ? Str(Echo(S, t)) : FString(TEXT("Fly near it, or send a survey pulse, to chart it")), K.Body, t.vein != Item::Rock && t.heard >= 2 && t.left > 0 ? Gold : Dim) + K.Pad * .4f;
	auto li = [&](const TCHAR* n, const FString& v, FLinearColor c) { Text(x, y, n, K.Body, Dim); Text(x + w, y, v, K.Body, c, 2, true); y += K.Body * 1.5f; }; const double dv = P->LegCost(P->Target), after = (S.fuel - BurnFuel(S, dv * (docked ? 2 : 2))) / TankCap(S); if (!K.Phone && t.heard > 1) li(TEXT("Grade"), Str(GradeNames[int(t.grade)]), Enamel); li(TEXT("Rock left"), FString::Printf(TEXT("%.0f t"), t.tonnes), Enamel); li(TEXT("Distance"), FString::Printf(TEXT("%.1f km"), Dist(t) / 1000), Enamel); li(K.Phone ? TEXT("Tank left once home") : TEXT("Left once home"), Pct(FMath::Max(0., after)), after < .1 ? Red : after < .25 ? Gold : Green); if (K.Phone && t.named >= 0) li(TEXT("To beat"), ToBeat(t.named, false), Enamel); if (!K.Phone && t.saved) y = Wrap(x, y + K.Pad * .3f, w, t.named >= 0 ? TEXT("To beat: ") + ToBeat(t.named) : Str(Rocks[int(t.rock)].tip), K.Label, Dim) + K.Pad * .5f;
	const bool can = Story::CanLaunch() && after > 0; const float fy = bot - K.Btn; if (Btn(x, fy, w, K.Btn, after <= 0 ? TEXT("Not enough propellant") : docked ? TEXT("Launch and fly there") : TEXT("Fly there"), can && P->Mode != EMode::Transit, true, can ? FString() : after > 0 ? TEXT("Not now") : TEXT("Not enough propellant for the trip"), TEXT("Fly there"))) { Open = false; if (docked) { P->Launch(); P->GoAfter = true; } else P->Transit(P->Target, false); return; } float lb = fy - K.Pad * .5f; if (!docked && Btn(x, fy - K.Btn - K.Pad * .4f, w, K.Btn, TEXT("Send a survey pulse"))) { P->Ping(); } if (!docked) lb -= K.Btn + K.Pad * .4f;
	int rig = -1; for (int i = 0; i < int(S.outposts.size()); i++) if (S.outposts[i].site == P->Target) rig = i;  // one of your rigs stands on this rock
	if (rig >= 0) { const auto& rg = S.outposts[rig]; const double bill = (1 - rg.health) * RigMend; const bool worn = rg.health < .995, pay = worn && S.cash >= bill; const FString sound = FString::Printf(TEXT("%.0f%% sound"), rg.health * 100); li(TEXT("Rig"), sound + FString::Printf(TEXT(", %.0f t held"), rg.stored), rg.health < .35 ? Red : rg.health < .7 ? Gold : Enamel);
		static int Twice = -1; static double TwiceAt = -99; const bool sure = Twice == P->Target && G->Clock >= TwiceAt && G->Clock - TwiceAt < 5;  /* bringing it home cannot be undone, so it takes two presses */ const float bw = (w - K.Pad * .5f) / 2; lb -= K.Btn; const bool mend = Btn(x, lb, bw, K.Btn, !worn ? FString(TEXT("Nothing to mend")) : pay ? TEXT("Mend for ") + Num(bill) + TEXT(" cr") : Num(FMath::CeilToDouble(bill - S.cash)) + TEXT(" cr short"), pay, false, !worn ? FString(TEXT("Nothing on it needs mending")) : pay ? FString(TEXT("Below 35% sound it stops digging")) : FString(TEXT("Not enough money")), TEXT("rig mend"));
		const bool home = Btn(x + bw + K.Pad * .5f, lb, bw, K.Btn, sure ? TEXT("Press again") : TEXT("Bring it home"), true, false, TEXT("You get back 3 frames, a motor and what ore there is room for, but not the money or the shields"), TEXT("rig home")); lb -= K.Pad * .5f;
		if (mend && ob::MendRig(S, rig)) { G->Sound(TEXT("Clank"), .7f); G->Say(TEXT("The rig is mended")); G->SaveGame(); } else if (home && !sure) { Twice = P->Target; TwiceAt = G->Clock; } else if (home && ob::Recall(S, rig)) { Twice = -1; G->SyncRigs(); G->Sound(TEXT("Clank"), .9f, .8f); G->Say(TEXT("The rig is home. Its parts are in store")); G->SaveGame(); return; } }
	if (K.Phone) { Fit = y - FitTop + (bot - lb) + K.Pad * 1.1f; return; }  /* no list here: every rock is on the map, and the chosen one is all this side is about */ if (lb - y > K.Row * 1.5f) { Begin(TEXT("rocks"), x, y, w, lb - y, K.Row); y -= Roll.FindRef(ListKey); for (int i : on) { const auto& q = S.sites[i]; if (Pick_(x, y, w, FString::Printf(TEXT("r %d"), i), Str(Called(q)), q.outpost ? FString(TEXT("Your outpost")) : q.heard ? Str(Echo(S, q)) : FString(TEXT("Not sounded")), FString::Printf(TEXT("%.1f km"), Dist(q) / 1000), FString(), P->Target == i)) P->Target = i; } End(y); }
}
void SScreen::Wreck() { const auto& k = G->S.wrecks[P->Choice]; const float w = FMath::Min(W - K.Mx * 2, K.Phone ? 660.f : 1100.f), x = W / 2 - w / 2, h = K.Phone ? 300 : 460; float y = High / 2 - h / 2; Pane(x - K.Pad, y - K.Pad, w + K.Pad * 2, h + K.Pad * 2, Plate); Text(x, y, TEXT("A dead survey ship"), K.Title, Enamel, 0, true); y = Wrap(x, y + K.Title * 1.4f, w, TEXT("Two drawing cases are still strapped down. One will come free before the frame gives way."), K.Body, Dim) + K.Pad; const int r[] = {k.a, k.b}; const float cw = (w - K.Pad) / 2; for (int i = 0; i < 2; i++) { const float X = x + i * (cw + K.Pad); const auto& q = Recipes[r[i]]; float Y = y; Text(X, Y, Str(q.alt), K.Head, Enamel, 0, true); Y += K.Head * 1.4f; Text(X, Y, Str(Machines[int(q.at)].name), K.Label, Dim); Y += K.Label * 1.6f; Wrap(X, Y, cw, Str(q.why), K.Body, Enamel); if (Btn(X, High / 2 + h / 2 - K.Btn, cw, K.Btn, TEXT("Take this one"), true, i == 0, FString(), Str(q.alt))) { Salvage(G->S, P->Choice, i == 0); P->Choice = -1; G->Sound(TEXT("Good")); G->Log(6); G->SaveGame(); return; } } }
// ---------------------------------------------------------------- the deck
static FString Plenty(int n, const TCHAR* one) { return FString::Printf(TEXT("%d %s%s short"), n, one, n == 1 ? TEXT("") : TEXT("s")); }
FString SScreen::Feeds(int r, float room) const {  // what a recipe takes, as fully as the line has room for
	FString s; for (int k = 0; k < 3; k++) { s.Reset(); for (auto z : Recipes[r].in) if (z.n > 0) s += (s.IsEmpty() ? TEXT("") : TEXT(", ")) + (k == 0 ? Named_(z.item, z.n) : k == 1 ? Much(z.item, z.n) + TEXT(" ") + Low(Items[int(z.item)].name) : Low(Items[int(z.item)].name)); if (Width(s, K.Label * .94f) <= room) break; } return s;
}
void SScreen::Yard() {
	auto& S = G->S; auto* pc = Cast<APlayerController>(P->GetController()); const float dt = G->GetWorld()->GetDeltaSeconds(); const EHand hand = Input::Hand(); const float s = K.Body; const float sh = K.Phone ? 108 : K.Touch ? 206 : 178, sx = K.Phone ? K.Mx + 86 : K.Mx, sw = W - sx - K.Mx, sy = High - (K.Phone ? 17 : K.My * .5f) - sh; if (Pick >= int(S.yard.size())) Pick = -1; const bool side = Pick >= 0 && Hold < 0; const float pw = K.Phone ? 300 : 520, pxl = W - K.Mx - pw, top = K.Phone ? 12 : K.My + K.Btn + K.Pad;
	const FVector mv = Input::Move(); if (hand != EHand::Pad || Input::Stick()) { Pan.X += mv.Y * dt * Zoom * .7; Pan.Y -= mv.X * dt * Zoom * .7; } const bool over = Mouse.Y > sy - 6 || (side && Mouse.X > pxl) || Mouse.Y < (K.Phone ? 0 : K.My + K.Btn) || (K.Phone && Mouse.X < K.Mx + 80) || (hand == EHand::Touch && Hold >= 0 && Mouse.X > W - K.Mx - K.Btn * 2.1f - 12 && Mouse.Y > High * .30f - 12 && Mouse.Y < High * .30f + K.Btn * 3 + 28); static bool Stay = false; if (!mv.IsNearlyZero(.05) || hand != EHand::Pad) Stay = false;  // the spot offered first holds until the stick moves
	if (hand == EHand::Touch && !over && Hold < 0) { const FVector2f d = Input::Drag() * High / Shown; Pan.X -= d.X * Zoom / High * .95; Pan.Y -= d.Y * Zoom / High * 1.15; } if (!over || hand != EHand::Keys) Zoom *= FMath::Pow(.88f, Input::Zoom()); if (hand == EHand::Pad) Zoom *= FMath::Pow(2.4f, (Input::Down(EAct::Catch) - Input::Down(EAct::Cut)) * dt); { static int was = -1; static bool glide = false; static FVector2D to; if (Pick != was) { was = Pick; glide = Pick >= 0 && Pick < int(S.yard.size()); if (glide) { int mw, mh; Size(S.yard[Pick], mw, mh); to = FVector2D((S.yard[Pick].x + mw * .5 - YardW / 2.) * Cell + Zoom * .13, (S.yard[Pick].y + mh * .5 - YardH / 2.) * Cell - Zoom * .04); } } if (!mv.IsNearlyZero(.05) || (hand == EHand::Touch && Input::Drag().Size() > 2)) glide = false; if (glide) { Pan += (to - Pan) * FMath::Min(1., dt * 7.); if ((to - Pan).Size() < 5) glide = false; } }  // what you choose slides into the open part of the picture
	Zoom = FMath::Clamp(Zoom, 3200., 15000.); Pan.X = FMath::Clamp(Pan.X, -9500., 9000.); Pan.Y = FMath::Clamp(Pan.Y, -6000., 6500.);
	// Keep the production clock attached to its machine, even while panning.
 if (Hold < 0 && !side) for (const auto& m : S.yard) {
  if (m.recipe < 0 || m.rate <= 0 || *m.why || m.health <= .7) continue;
  FVector2f centre;
  if (!Project(G->YardSpot(m.type, m.x, m.y, m.turn).GetLocation() + FVector(0, 0, 700), centre)) continue;
  const float r = K.Phone ? 13.f : 22.f;
  if (centre.Y < K.My + K.Btn + r || centre.Y > sy - 2*r || centre.X < sx+r || centre.X > sx+sw-r) continue;
  Disc(centre.X, centre.Y, r, A_(Ink, .88f));
  const int output = int(Recipes[m.recipe].out);
  Pic(FString::Printf(TEXT("Item_%d"), output), centre.X - .78f*r, centre.Y - .78f*r, 1.56f*r, 1.56f*r, FLinearColor::White);
  Arc(centre.X, centre.Y, r, K.Line*1.6f, 0, 360*m.done, Green);
 }
 for (const auto& m : S.yard) { if (!*m.why && m.health > .7) continue; FVector2f a; if (Project(G->YardSpot(m.type, m.x, m.y, m.turn).GetLocation() + FVector(0, 0, 700), a) && a.Y < sy - 20) { const float r = K.Phone ? 9 : 14; Disc(a.X, a.Y, r * 1.5f, A_(Ink, .9f)); if (m.health <= .7) { Line(a.X - r * .6f, a.Y - r * .6f, a.X + r * .6f, a.Y + r * .6f, Red, K.Line * 1.6f); Line(a.X + r * .6f, a.Y - r * .6f, a.X - r * .6f, a.Y + r * .6f, Red, K.Line * 1.6f); } else Tri(a.X, a.Y, r * 1.3f, Gold); if (hand == EHand::Keys && Over(a.X - r * 1.5f, a.Y - r * 1.5f, r * 3, r * 3)) Tip = m.health <= .7 ? FString::Printf(TEXT("Damaged: %.0f%% sound"), m.health * 100) : Str(m.why); } }
	// the cell under the pointer; under the middle of the view for a controller; above the finger for touch
	const bool free_ = hand == EHand::Pad && (Input::Stick() || Hold >= 0); FVector2f aim = Mouse; if (hand == EHand::Pad) aim = FVector2f(W * (side ? .36f : .5f), High * .46f); if (hand == EHand::Touch && Hold >= 0 && Mouse.X >= 0) aim.Y -= K.Phone ? 34 : 60; FVector o, d; FIntPoint at(-1, -1); int vw, vh; pc->GetViewportSize(vw, vh); if (aim.X >= 0 && (hand == EHand::Pad || !over) && pc->DeprojectScreenPositionToWorld(aim.X * vh / High, aim.Y * vh / High, o, d) && d.Z < -.01) { const FVector q = o - d * (o.Z / d.Z); at = FIntPoint(FMath::FloorToInt(q.X / Cell + YardW / 2.), FMath::FloorToInt(q.Y / Cell + YardH / 2.)); }
	if (free_) { Disc(aim.X, aim.Y, 12, Enamel, 2); Disc(aim.X, aim.Y, 15, A_(Ink, .7f), 3); }
	if (Hold >= 0) { static const bool tour = [] { int n = 0; return FParse::Value(FCommandLine::Get(), TEXT("OrePages="), n) && n > 0; }(); const bool drv = tour && hand == EHand::Keys;  /* the page tour has no mouse to point with: it takes the spot offered */ Machine m{M(Hold), 0, 0, Rot}; int w, h; Size(m, w, h); if (at.X > -900 && aim.X >= 0 && (hand != EHand::Touch || Input::Held()) && at != FIntPoint(-1, -1) && !Stay && !drv) { Spot = FIntPoint(at.X - (w - 1) / 2, at.Y - (h - 1) / 2); const int give = hand == EHand::Keys ? 1 : 2; if (CanPlace(S, M(Hold), Spot.X, Spot.Y, Rot)) { double bd = 99; const FIntPoint was = Spot; for (int y = -give; y <= give; y++) for (int x = -give; x <= give; x++) if (!CanPlace(S, M(Hold), was.X + x, was.Y + y, Rot)) { const double q = x * x + y * y + (Joins(S, M(Hold), was.X + x, was.Y + y, Rot) ? 0 : 6); if (q < bd) { bd = q; Spot = was + FIntPoint(x, y); } } } }  // a little off is forgiven: it slides to the nearest place that works
		 if (Input::Hit(EAct::Turn)) { Rot ^= 1; G->Sound(TEXT("Tick"), .4f); } const char* why = CanPlace(S, M(Hold), Spot.X, Spot.Y, Rot); if (!Ghost) { Ghost = G->Put(nullptr, FTransform::Identity, false); Ghost->SetCastShadow(false); } auto* mesh = G->Mesh(*(FString(TEXT("/Game/Yard/SM_")) + MeshOf[Hold]));
        const bool changed = Ghost->GetStaticMesh() != mesh;
        if (changed) Ghost->SetStaticMesh(mesh);
        auto* mat = changed ? nullptr : Cast<UMaterialInstanceDynamic>(Ghost->GetMaterial(0));
        if (!mat) {
            mat = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Play/M_ghost")), Ghost);
            for (int i = 0; i < Ghost->GetNumMaterials(); i++) Ghost->SetMaterial(i, mat);
        }
        mat->SetVectorParameterValue(TEXT("Tint"), why ? FLinearColor(.6f, .05f, .02f) : FLinearColor(.65f, .66f, .62f));
        Ghost->SetWorldTransform(G->YardSpot(M(Hold), Spot.X, Spot.Y, Rot));
		if (why) Prompt(EAct::None, Str(why), false, sy - s * 2.4f);
        else {
            const M type = M(Hold);
            const auto v = PreviewPlace(S,type,Spot.X,Spot.Y,Rot);
            const float z = K.Label, right = W - K.Mx - (K.Touch ? K.Btn * 2.1f + K.Pad : 0.f);
            const float left = K.Mx + (K.Phone ? 90 : 0);
            const float mid = (left + right) * .5f;
            for (int index : v.partners) {
                const auto& partner = S.yard[index];
                int mw,mh; Size(partner,mw,mh);
                const FVector centre = G->YardSpot(partner.type,partner.x,partner.y,partner.turn).GetLocation();
                for (int dx : {-1,1}) for (int dy : {-1,1}) {
                    const FVector corner = centre + FVector(dx*mw*Cell*.5,dy*mh*Cell*.5,30);
                    FVector2f a,b,c;
                    if (!Project(corner,a) || !Project(corner-FVector(dx*Cell*.38,0,0),b) ||
                        !Project(corner-FVector(0,dy*Cell*.38,0),c)) continue;
                    for (const auto end : {b,c}) {
                        Line(a.X,a.Y,end.X,end.Y,Ink,5*K.Line);
                        Line(a.X,a.Y,end.X,end.Y,v.dustPenalty ? Gold : Green,2*K.Line);
                    }
                }
            }
            auto number = [](double n) {
                return FMath::Abs(n - FMath::RoundToDouble(n)) < .001 ? FString::Printf(TEXT("%+.0f"), n) : FString::Printf(TEXT("%+.1f"), n);
            };
            FString title = Str(Machines[Hold].name);
            if (!v.joins) title += TEXT("   No belt connection");
            else {
                title += TEXT("   At load ") + number(v.powerDelta) + TEXT(" kW");
                if (v.heatDelta != 0) title += TEXT("   Heat ") + number(v.heatDelta);
            }
            FString links;
            auto add = [&](const FString& line) { if (!links.IsEmpty()) links += TEXT("    "); links += line; };
            if (v.heatLink) add(type == M::Retort || type == M::SinterPress ? TEXT("Heat +20% speed") : TEXT("Heat load -15%"));
            if (v.slagLink) add(TEXT("Press saves 15% rock"));
            if (v.waterLink) add(TEXT("Warm water -12% power"));
            if (v.dustPenalty) add(TEXT("Dust -10% speed. Add a fence"));
            if (v.busScale < 1) add(FString::Printf(TEXT("Bus -%.0f%%"), 100*(1-v.busScale)));
            const float yy = sy - 2.4f*z;
            Prompt(EAct::Yes,title,false,yy,mid);
            if (!links.IsEmpty()) {
                const float size = FMath::Min(z, z*(right-left-2*z)/Width(links,z,true));
                const float width = Width(links,size,true) + 2*z;
                Box(mid-width*.5f, yy-2.55f*z,width,z*1.8f,A_(Ink,.94f));
                Text(mid,yy-2.3f*z,links,size,v.busScale < 1 || v.dustPenalty ? Gold : Green,1,true);
            }
        }
        bool put = false; if (hand == EHand::Touch) { const float b = K.Btn * 2.1f, X = W - K.Mx - b, Y = FMath::Min(High * .30f, sy - K.Btn * 3 - 28); if (Btn(X, Y, b, K.Btn, TEXT("Place"), !why, true)) put = true; if (Btn(X, Y + K.Btn + 8, b, K.Btn, TEXT("Turn"))) Rot ^= 1; if (Btn(X, Y + K.Btn * 2 + 16, b, K.Btn, TEXT("Put away"))) { Hold = -1; return; } } else if (hand == EHand::Pad) put = Input::Hit(EAct::Yes); else { put = Click && !over; if (drv && Press == TEXT("Place")) { Press.Reset(); put = true; } } if (put) { Click = false; if (Place(S, M(Hold), Spot.X, Spot.Y, Rot)) { G->Sound(TEXT("Place")); G->SyncYard(); if (Hold != int(M::Conveyor) || !Allowed(S, M(Hold))) { Pick = S.yard.size() - 1; Hold = -1; } else Spot.X++; } else { G->Sound(TEXT("Knock"), .4f); if (why) G->Say(Str(why)); } } if (hand == EHand::Keys && Input::Hit(EAct::LetGo)) Hold = -1; }
	else { if (Ghost) { Ghost->DestroyComponent(); Ghost = nullptr; } if ((hand == EHand::Pad ? Input::Stick() && Click : Click && !over) && at.X >= 0) { Click = false; Pick = -1; for (int i = 0; i < int(S.yard.size()); i++) { int w, h; Size(S.yard[i], w, h); if (at.X >= S.yard[i].x && at.X < S.yard[i].x + w && at.Y >= S.yard[i].y && at.Y < S.yard[i].y + h) Pick = i; } if (Pick >= 0) G->Sound(TEXT("Tick"), .5f); } }
	// what can be built, along the bottom
	static const TArray<int> Cats[] = {{int(M::Conveyor), int(M::Hopper), int(M::Silo), int(M::Hangar), int(M::MassDriver)}, {int(M::Retort), int(M::Electrolyser), int(M::Smelter), int(M::GlassFurnace), int(M::SinterPress), int(M::PolymerReactor), int(M::Separator)}, {int(M::Fabricator), int(M::Assembly), int(M::AutoCutter)}, {int(M::Solar), int(M::Radiator), int(M::Reactor)}, {int(M::Net), int(M::Wall), int(M::Fence), int(M::Vault), int(M::Watch), int(M::Decoy)}}; static const TCHAR* CN[] = {TEXT("Move"), TEXT("Refine"), TEXT("Make"), TEXT("Power"), TEXT("Defend")}; TArray<int> cs; for (int c = 0; c < 5; c++) for (int i : Cats[c]) if (Allowed(S, M(i))) { cs.AddUnique(c); } if (!cs.Contains(Cat)) Cat = cs[0];
	const float stripW = side ? pxl - sx - K.Pad * .5f : sw; Pane(sx, sy, stripW, sh, Plate); float cx = sx + K.Pad * .4f; const float th = K.Phone ? 44 : K.Touch ? 64 : 44; for (int c : cs) { const float w = Width(CN[c], K.Label, true) + K.Pad; bool hot; if (Act(cx, sy + 3, w, th, FString(TEXT("cat ")) + CN[c], true, false, &hot)) Cat = c; Box(cx, sy + 3, w, th, Cat == c ? Enamel : Plate); Text(cx + w / 2, sy + 3 + th / 2 - K.Label * .62f, CN[c], K.Label, Cat == c ? Ink : hot ? Enamel : Dim, 1, true); cx += w; } if (Has(S, U::SecondYard)) { const float w = Width(TEXT("Second yard"), K.Label, true) + K.Pad; bool hot; if (Act(cx, sy + 3, w, th, TEXT("cat Second yard"), true, false, &hot)) { Tab = PShop; Branch = int(Branch::Factory); LinePage = true; Pick = -1; return; } Text(cx + w / 2, sy + 3 + th / 2 - K.Label * .62f, TEXT("Second yard"), K.Label, hot ? Enamel : Dim, 1, true); cx += w; }
	{ const FString pwr = FString::Printf(TEXT("%.0f of %.0f kW"), S.use, S.power), st = FString::Printf(TEXT("%.0f of %.0f t stored"), Stored(S), StoreCap(S)); float rx = sx + stripW - K.Pad; if (cx + Width(pwr + st, K.Label) + K.Pad * 3 < rx) { Text(rx, sy + th / 2 - K.Label * .5f, st, K.Label, Stored(S) > StoreCap(S) * .95 ? Gold : Dim, 2); rx -= Width(st, K.Label) + K.Pad; Text(rx, sy + th / 2 - K.Label * .5f, pwr, K.Label, S.use > S.power + .5 ? Red : Dim, 2); if (S.use > S.power + .5) Tri(rx - Width(pwr, K.Label) - K.Label, sy + th / 2 + 2, K.Label * .8f, Red); } }
	cx = sx + K.Pad * .4f; const float ty = sy + th + 6, tH = sh - th - 12, full = K.Phone ? 104 : 178, least = K.Phone ? 84 : 150, room = stripW - K.Pad * .8f; int many = 0; for (int i : Cats[Cat]) many += Allowed(S, M(i)); const float tW = FMath::Clamp(room / FMath::Max(1, many), least, full); const int fits = FMath::FloorToInt(room / tW + .01f); int put_ = 0; for (int i : Cats[Cat]) { if (!Allowed(S, M(i))) continue; if (many > fits && put_ == fits - 1) { if (Btn(cx, ty, tW - 4, tH, TEXT("More"), true, false, FString(), TEXT("More machines"))) Pick = -1; break; }  /* an open machine takes half the strip: closing it shows them all */ put_++; const auto& q = Machines[i]; const bool can = S.cash >= q.credits && S.store[int(Item::Frame)] >= q.frames && S.store[int(Item::Circuit)] >= q.circuits && S.store[int(Item::Motor)] >= q.motors; bool hot; if (Act(cx, ty, tW, tH, TEXT("build ") + Str(q.name), true, false, &hot)) { if (Hold == i) Hold = -1; else if (can) { Hold = i; Pick = -1; Rot = 0; Spot = FIntPoint(FMath::FloorToInt(Pan.X / Cell + YardW / 2.), FMath::FloorToInt(Pan.Y / Cell + YardH / 2.)); int near_ = 1 << 30; const FIntPoint mid = Spot; for (int yy = 0; yy < YardH; yy++) for (int xx = 0; xx < YardW; xx++) { const int dd = (xx - mid.X) * (xx - mid.X) + (yy - mid.Y) * (yy - mid.Y); if (dd < near_ && !CanPlace(S, M(i), xx, yy, 0) && Joins(S, M(i), xx, yy, 0)) { near_ = dd; Spot = FIntPoint(xx, yy); } } if (hand != EHand::Keys) { Machine m{M(i), 0, 0, 0}; int w, h; Size(m, w, h); Pan = FVector2D((Spot.X + w * .5 - YardW / 2.) * Cell, (Spot.Y + h * .5 - YardH / 2.) * Cell); Stay = hand == EHand::Pad; } } else { FString t = S.cash < q.credits ? TEXT("Not enough money") : TEXT("Needs"); if (S.cash >= q.credits) { if (q.frames) t += FString::Printf(TEXT(" %d frames"), q.frames); if (q.circuits) t += FString::Printf(TEXT(" %d circuits"), q.circuits); if (q.motors) t += FString::Printf(TEXT(" %d motors"), q.motors); } G->Say(t); } }
		const bool lit = Hold == i; Box(cx, ty, tW - 4, tH, lit ? Enamel : hot ? FLinearColor(.055f, .057f, .052f) : Raised); const bool pic = Pic(FString(TEXT("M_")) + MeshOf[i], cx + tW - tH * .86f - 4, ty + tH * .22f, tH * .78f, tH * .78f, can ? FLinearColor::White : FLinearColor(.45f, .45f, .45f)); (void)pic; const float ns = FMath::Min(K.Label, K.Label * (tW - 18) / FMath::Max(1.f, Width(Str(q.name), K.Label, true))); Wrap(cx + 8, ty + 5, tW, Str(q.name), ns, lit ? Ink : can ? Enamel : Dim, 0, true); { const int lf = q.frames - int(S.store[int(Item::Frame)]), lc = q.circuits - int(S.store[int(Item::Circuit)]), lm = q.motors - int(S.store[int(Item::Motor)]); const bool money = S.cash >= q.credits; const FString less = !money || can ? Num(q.credits) + TEXT(" cr") : lf > 0 ? Plenty(lf, TEXT("frame")) : lc > 0 ? Plenty(lc, TEXT("circuit")) : Plenty(FMath::Max(1, lm), TEXT("motor")); const float lw = tW - 16 - tH * .78f, ls = K.Label * FMath::Clamp(lw / FMath::Max(1.f, Width(less, K.Label)), .82f, 1.f); Text(cx + 8, ty + tH - K.Label * 1.45f, less, ls, lit ? Ink : can ? Dim : Gold); } if (hot) { Tip = Str(q.what); if (q.power) Tip += FString::Printf(TEXT(" %s %.0f kW."), q.power > 0 ? TEXT("Makes") : TEXT("Uses"), FMath::Abs(q.power)); if (q.frames) Tip += FString::Printf(TEXT(" Needs %d frames."), q.frames); } cx += tW; }
	if (!side) return; auto& m = S.yard[Pick]; const auto& q = Machines[int(m.type)]; static float tall = 0; static int of = -1; if (of != Pick) { of = Pick; tall = 0; } const float most = High - top - (K.Phone ? 10 : K.My * .5f), ph = tall > 0 ? FMath::Min(most, tall) : most;  /* no taller than what it says */ Pane(pxl, top, pw, ph, Plate); const float x = pxl + K.Pad, w = pw - K.Pad * 2, bot = top + ph - K.Pad * .8f; float y = top + K.Pad * .7f; Text(x, y, Str(q.name), K.Head, Enamel, 0, true); y += K.Head * 1.35f; if (!K.Phone) y = Wrap(x, y, w, Str(q.what), K.Label, Dim) + K.Pad * .4f; if (!*m.why && m.rate <= 0 && q.power == 0) { if (K.Phone) y = Wrap(x, y, w, Str(q.what), s, Enamel) + s * .5f; }  /* a radiator or a silo draws no power and is never standing by */ else Text(x, y, *m.why ? Str(m.why) : m.rate > 0 ? FString::Printf(TEXT("Running at %.0f%%"), m.rate * 100) : FString(TEXT("Standing by")), s, *m.why ? Gold : Green, 0, true), y += s * 1.6f;
    FString gains, losses;
    auto effect = [](FString& row, const FString& text) {
        if (!row.IsEmpty()) row += TEXT("   ");
        row += text;
    };
    if (m.heatLink) effect(gains, m.type == M::Retort || m.type == M::SinterPress ? TEXT("Heat +20% speed") : TEXT("Heat load -15%"));
    if (m.waterLink) effect(gains,TEXT("Warm water -12% power"));
    if (m.slagLink) effect(gains,TEXT("Slag saves 15% rock"));
    if (m.dustPenalty) effect(losses,TEXT("Dust -10% speed. Add a fence"));
    if (m.busScale < 1) effect(losses,FString::Printf(TEXT("Bus -%.0f%%"), 100*(1-m.busScale)));
    if (!gains.IsEmpty()) y = Wrap(x,y,w,gains,K.Label,Green) + K.Pad*.35f;
    if (!losses.IsEmpty()) y = Wrap(x,y,w,losses,K.Label,Gold) + K.Pad*.35f;
    if (!FCStringAnsi::Strncmp(m.why, "Running hot", 11)) {  // say what the words mean, and offer the cure
		const auto& R = Machines[int(M::Radiator)]; y = Wrap(x, y, w, TEXT("Overheating slows production. Place a radiator within two squares."), K.Label, Dim) + K.Pad * .4f;
		if (Btn(x, y, w, K.Btn, S.cash >= R.credits ? TEXT("Add a radiator, ") + Num(R.credits) + TEXT(" cr") : TEXT("Radiator, ") + Num(FMath::CeilToDouble(R.credits - S.cash)) + TEXT(" cr short"), S.cash >= R.credits, true, TEXT("Not enough money"), TEXT("Add radiator"))) { int w0, h0; Size(m, w0, h0); const double mx = m.x + w0 * .5, my = m.y + h0 * .5; double near_ = 1e9; for (int yy = 0; yy < YardH; yy++) for (int xx = 0; xx < YardW; xx++) { const double dd = FMath::Square(xx + .5 - mx) + FMath::Square(yy + 1 - my); if (dd < near_ && !CanPlace(S, M::Radiator, xx, yy, 0)) { near_ = dd; Spot = FIntPoint(xx, yy); } } Hold = int(M::Radiator); Pick = -1; Rot = 0; Cat = 3; if (hand != EHand::Keys) { Pan = FVector2D((Spot.X + .5 - YardW / 2.) * Cell, (Spot.Y + 1 - YardH / 2.) * Cell); Stay = hand == EHand::Pad; } return; } y += K.Btn + K.Pad * .5f; }
	const float half = (w - K.Pad * .4f) / 2; if (Btn(x, bot - K.Btn, half, K.Btn, TEXT("Take it down"), m.type != M::Hopper || S.yard.size() < 2, false, TEXT("Money and parts come back"), TEXT("Remove"))) { Remove(S, Pick); Pick = -1; G->SyncYard(); G->Sound(TEXT("Clank"), .6f, .8f); return; } if (m.health >= .995) Text(x + half + K.Pad * .4f + half / 2, bot - K.Btn / 2 - s * .62f, TEXT("Undamaged"), s, Green, 1); else if (Btn(x + half + K.Pad * .4f, bot - K.Btn, half, K.Btn, FString::Printf(TEXT("Mend, %.0f%% sound"), m.health * 100), true, m.health < .7, FString(), TEXT("Mend"))) { if (Mend(S, Pick)) G->Sound(TEXT("Clank"), .5f); }
	if (Has(S, U::Overdrive) && q.power < 0 && m.recipe >= -1) { Text(x, y + K.Btn * .4f - s * .62f, FString::Printf(TEXT("Speed %.0f%%"), m.clock * 100), s, Enamel); if (Btn(x + w - K.Tab * 2 - K.Pad * .4f, y, K.Tab, K.Tab, TEXT("-"), true, false, FString(), TEXT("Slower"))) SetClock(S, Pick, m.clock - .25); if (Btn(x + w - K.Tab, y, K.Tab, K.Tab, TEXT("+"), true, false, FString(), TEXT("Faster"))) SetClock(S, Pick, m.clock + .25); y += K.Btn; }
	Begin(TEXT("machine"), x, y, w, bot - K.Btn - K.Pad * .5f - y, m.type == M::Hangar ? 0.f : K.Row); y -= Roll.FindRef(ListKey); for (int r = 0; r < NRecipes; r++) { const auto& R = Recipes[r]; if (R.at != m.type || !RecipeAllowed(S, r)) continue; const bool ok = HasInputs(S, R); const FString in = Feeds(r, w - K.Row - K.Pad - (ok ? 0 : Width(TEXT("Short"), K.Label))); const float yy = y; if (Pick_(x, y, w, FString::Printf(TEXT("make %d"), r), R.alt ? Str(R.alt) : Str(Items[int(R.out)].name), in, FString::Printf(TEXT("%.1f%s a day"), 24 / R.hours * R.n * Pace(S, m.type) * (m.recipe == r && m.has ? m.rate : m.clock), R.out < Item::Frame ? TEXT(" t") : TEXT("")), ok ? FString() : FString(TEXT("Short")), m.recipe == r, FString::Printf(TEXT("Item_%d"), int(R.out)))) { if (S.queueOrder) G->Say(TEXT("Stop the queue under Charter to change recipes.")); else { SetRecipe(S, Pick, r); G->Sound(TEXT("Tick")); } } if (m.recipe == r && m.has) Box(x, yy + K.Row - K.Line * 2, w * FMath::Min(1., m.done), K.Line * 2, Orange); }
	if (m.type == M::Hangar) { const TCHAR* J[] = {TEXT("Catch"), TEXT("Haul"), TEXT("Repair")}; for (int j = 0; j < 3; j++) { Text(x, y + K.Btn * .4f - s * .62f, FString::Printf(TEXT("%s: %d"), J[j], S.drones[j]), s, Enamel); if (Btn(x + w - K.Tab * 2 - K.Pad * .4f, y, K.Tab, K.Tab, TEXT("-"), S.drones[j] > 0, false, FString(), FString(TEXT("Recall ")) + J[j])) Assign(S, j, -1); if (Btn(x + w - K.Tab, y, K.Tab, K.Tab, TEXT("+"), true, false, FString(), FString(TEXT("Send ")) + J[j])) { if (!Assign(S, j, 1)) G->Say(TEXT("Needs a drone in store, a free berth and the unlock")); } y += K.Btn; } } tall = y + Roll.FindRef(ListKey) - top + K.Btn + K.Pad * 1.5f; End(y);
}
