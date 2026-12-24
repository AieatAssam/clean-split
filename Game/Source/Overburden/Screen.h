// Every screen and instrument, laid out from docs/07-interface.md. Logic builds a list of shapes each tick; painting only replays it.
#pragma once
#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SLeafWidget.h"
#include "Input.h"
#include "Rules/Rules.h"
class AOreGameMode; class AOrePawn; class UStaticMeshComponent; class UTexture2D;
struct FMark { enum { Box, Text, Line, Clip, Unclip, Disc, Poly, Fill, Pic } Kind; FVector2f A, B; FLinearColor C; FString T; float Size = 0; bool Bold = false; TArray<FVector2f> P; float Skew = 0; };
struct FKit { float Body, Label, Small, Head, Title, Hero, Row, Btn, Mx, My, Pad, Side, Dial, Line; bool Phone, Touch; };  // sizes for the device in hand
enum EPage { PHome, PMarket, PShop, PCharter, PChart, PAwning, PYard, PWorks, NPages };
class SScreen : public SLeafWidget {
public:
	SLATE_BEGIN_ARGS(SScreen) {} SLATE_END_ARGS()
	void Construct(const FArguments&); virtual int32 OnPaint(const FPaintArgs&, const FGeometry&, const FSlateRect&, FSlateWindowElementList&, int32, const FWidgetStyle&, bool) const override; virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(100, 100); }
	void Build(AOreGameMode* G, AOrePawn* P, float Dt); static bool Menu(AOreGameMode* G, AOrePawn* P); static float Units(int W, int H);
	static inline bool Open = false; static inline int Try = -1;  /* a ship shown on the pad before she is bought */ static inline int Tab = PHome; static inline FVector2D Pan = FVector2D(-4900, 200); static inline double Zoom = 7600; static inline FString Press; static inline FVector2f Poke = FVector2f(-1, -1); static inline FString Dump;  // Press: label the test pilot wants clicked. Poke: a point, in layout units
	static inline float SayEnd = 0;  // the lower edge of what is being said, 0 when nobody is speaking
	static inline bool Full = false;  // a phone page whose list fills the place where speech goes: the next line waits
	static inline float BagY = 0;  // where the Pelican's bag line ends (phone) or begins (desk), so the named rock's plate keeps clear of it. 0: not shown
	static inline FString Small;  // for the stand-in player: what is under 44 points on a phone
	static inline TMap<FString, FVector2f> Where; static inline TMap<FString, FVector3f> Hid;  /* rolled out of sight in a list: the middle of the list, and which way */ static inline FString Lit;  // for the stand-in player: what is on the screen, and what is lit
	static bool ToMain; static FString LastRow; static inline bool Book = false, LinePage = false;  /* the named rocks, over the chart; what the second yard makes, over the workshop */ static inline float High = 1080;  // height of the layout in units
private:
	struct FHit { float X, Y, W, H; FString Id; bool List, On, Prime, Seen = true; float LY = 0, LH = 0; };
	TArray<FMark> L; TArray<FHit> Hits; FKit K; float W = 1920, H = 1080; FVector2f Mouse = FVector2f(-1, -1); bool Click = false; int Hold = -1, Rot = 0, Pick = -1, Branch = 0, Sub[NPages] = {}, Sel[NPages] = {}, Cat = 0; FIntPoint Spot = FIntPoint(-1, -1); FString FocusId, Tip, Grab; UStaticMeshComponent* Ghost = nullptr; FSlateBrush White; mutable TMap<int, TSharedPtr<FSlateBrush>> Rounds; mutable TMap<FString, TSharedPtr<FSlateBrush>> Pics; TArray<TStrongObjectPtr<UTexture2D>> Kept; TSharedPtr<FCompositeFont> Reg, Med; AOreGameMode* G = nullptr; AOrePawn* P = nullptr;
	TMap<FString, float> Roll; bool InList = false, Options = false, Sure = false; float ListX = 0, ListY = 0, ListW = 0, ListH = 0; FString ListKey; double Shown = 0, Quiet = 0, RockAt = -99, LetAt = -99; float LetS = 0, LetLo = 0, LetHi = 0, Fade = 1; int RockWas = -1, HeardWas = 0; float CashNow = -1; ob::Crack Was; FVector2f DialAt; int Lets = 0; double PageAt = 0; int PageWas = -1; float Fit = 0, FitTop = 0, FitWas = 0; TArray<FTouchKey> Glass;
	struct FBit { float X, Y, W, H; }; TArray<FBit> Taken, TakenWas, Labels; FLinearColor Ring;  // Taken: glass and plates that no label may land on, this frame and the last. Labels: those already put down
	void Take(float x, float y, float w, float h) { Taken.Add({x, y, w, h}); } bool Room(float x, float y, float w, float h) const { for (const auto* s : {&TakenWas, &Labels}) for (const auto& b : *s) if (x < b.X + b.W && x + w > b.X && y < b.Y + b.H && y + h > b.Y) return false; return true; }
	FSlateFontInfo Font(float Size, bool Bold) const; float Width(const FString&, float Size, bool Bold = false) const;
	void Box(float x, float y, float w, float h, FLinearColor c); float Text(float x, float y, const FString& t, float size, FLinearColor c, int align = 0, bool bold = false); float Digits(float x, float y, const FString& t, float size, FLinearColor c, int align = 0); float Wrap(float x, float y, float w, const FString& t, float size, FLinearColor c, int align = 0, bool bold = false); void Line(float x, float y, float X, float Y, FLinearColor c, float t = 2); void Disc(float x, float y, float r, FLinearColor c, float ring = 0); void Arc(float x, float y, float r, float t, float a, float b, FLinearColor c); void Bar(float x, float y, float w, float h, float f, FLinearColor c); void Pane(float x, float y, float w, float h, FLinearColor c); bool Pic(const FString& n, float x, float y, float w, float h, FLinearColor c = FLinearColor::White); void Tri(float x, float y, float s, FLinearColor c);
	bool Over(float x, float y, float w, float h) const { return Mouse.X >= x && Mouse.X < x + w && Mouse.Y >= y && Mouse.Y < y + h; } bool Project(FVector At, FVector2f& Out) const; float Cap(float x, float y, EAct A, float size, bool draw = true);
	bool Act(float x, float y, float w, float h, const FString& Id, bool On = true, bool Prime = false, bool* Hot = nullptr); bool Btn(float x, float y, float w, float h, const FString& t, bool on = true, bool prime = false, const FString& tip = FString(), const FString& id = FString()); int Tabs(float x, float y, float w, std::initializer_list<const TCHAR*> t, int sel, const TCHAR* key); void Walk(); void Begin(const FString& Key, float x, float y, float w, float h); void End(float bottom);
	bool Panel(float& x, float& y, float& w, float& h, const FString& title); bool Pick_(float x, float& y, float w, const FString& id, const FString& a, const FString& b, const FString& c, const FString& d, bool sel, const FString& pic = FString(), FLinearColor cc = FLinearColor(.847f, .815f, .738f)); void Need(float x, float& y, float w, const FString& n, double have, double want, const FString& u);
	void Snug(float bottom, bool button); void Places(); void Flight(); void Dial(); void Wedges(); void GlassKeys(); void Prompt(EAct A, const FString& t, bool hold, float y); void Home(); void Yard(); void Market(); void Shop(); void Charter(); void Chart(); void Awning(); void Pause(); void Opts(float x, float y, float w); void Wreck(); void FilmWords(); void News(); void Story_();
	// Late.cpp: the late game
	bool Wants(int Unlock, float x, float& y, float w); void Fleet(float x, float y, float w, float bot); void Stand(int Ship); void Named(); int Try_(int Rock); static bool Known(const ob::State& S); bool Noted() const; void Records(); void Tried(); bool Moment(float cx, float& y, float room); void Works(); void Goods(int Work, float x, float& y, float w); void SecondYard(); void Surveys(float x, float y, float w, float bot); void Form(); void Scene(bool On); bool Sign(float x, float y, float w, float h, bool on, float& f); void Pencil(int From, float skew) { for (int i = From; i < L.Num(); i++) L[i].Skew = skew; }
};
