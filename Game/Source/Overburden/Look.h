// The colours of the interface and the few words every page builds out of numbers. One job for each colour, see docs/07-interface.md
#pragma once
#include "CoreMinimal.h"
#include "Ore.h"
static const FLinearColor Ink(.004f, .005f, .005f), Plate(.010f, .011f, .010f, .94f), Raised(.019f, .020f, .019f), Rule(.068f, .070f, .063f), Dim(.381f, .366f, .319f), Enamel(.847f, .815f, .738f), Orange(.807f, .175f, .025f), Gold(.768f, .445f, .045f), Green(.275f, .571f, .352f), Red(.871f, .080f, .045f), Sky(.337f, .546f, .745f), Lifted(.055f, .057f, .052f);
inline FLinearColor A_(FLinearColor c, float a) { c.A *= a; return c; }
inline FString Tonnes(double v) { return v <= 0 ? FString(TEXT("0")) : v < .995 ? FString::Printf(TEXT("%.2f"), v) : v < 9.95 ? FString::Printf(TEXT("%.1f"), v) : FString::Printf(TEXT("%.0f"), v); }
inline FString Much(ob::Item i, double v) { return i >= ob::Item::Frame ? FString::Printf(TEXT("%.0f"), v) : Tonnes(v) + TEXT(" t"); }
inline FString Low(const char* s) { FString t = Str(s); if (t.Len() > 1 && !FChar::IsUpper(t[1])) t[0] = FChar::ToLower(t[0]); return t; }
FString ToBeat(int Named, bool Words = true);  // "90% of the rock split clean"
inline FString Pct(double v) { return FString::Printf(TEXT("%.0f%%"), v * 100); }
