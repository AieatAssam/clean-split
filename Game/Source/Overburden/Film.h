// The opening film, played by the engine: sets built far from the yard, one table of shots, words over the picture.
#pragma once
#include "CoreMinimal.h"
class AOreGameMode; class AOrePawn;
namespace Film {
	constexpr int Opening = 10; constexpr int Launch = 10, Voyage = 11, Dawn = 13, Close = 14, Holder = 15;  // shots 0 to 9 are the opening, 10 is a sail leaving Ceres, 11 and 12 the flight from the Earth to Ceres, 13 the first daylight over the crater city, 14 the end, 15 to 17 what the claim on fourteen does: for the city, for the Awning, for Water and Power
	void Start(AOreGameMode* G, AOrePawn* P, int First = 0, int Last = Opening - 1); void Stop(bool restoreYard = true); void Tick(float Dt); bool On(); void Globe(AOreGameMode* G, AOrePawn* P, bool Up, bool restoreYard = true);  // Globe: the first shift borrows the Earth and hides Ceres
	struct FWords { FString Year, Line; float Alpha = 0, Black = 0, Title = 0, Split = 0, Bars = 1; double Time = 0; }; const FWords& Words(); bool Playing_();
	void Table(bool On, float Laid = 0, float Wide = 1, bool Phone = false);  // the crate at the edge of the pad with the piece from fourteen on it. Laid, Wide: how far the paper has come over the picture
	void Hold(bool On, const FString& Line = FString(), float Alpha = 0, float Black = 0); bool Skipped();  // Hold: a scene that Story plays in the running game, with the film's bars and caption and none of the flight instruments. Skipped: asked for twice, so one stray press does not lose it
}
