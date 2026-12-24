// The opening film, played by the engine: sets built far from the yard, one table of shots, words over the picture.
#pragma once
#include "CoreMinimal.h"
class AOreGameMode; class AOrePawn;
namespace Film {
	constexpr int Opening = 10; constexpr int Launch = 10, Voyage = 11;  // shots 0 to 9 are the opening, 10 is a sail leaving Ceres, 11 and 12 the flight from the Earth to Ceres
	void Start(AOreGameMode* G, AOrePawn* P, int First = 0, int Last = Opening - 1); void Stop(); void Tick(float Dt); bool On(); void Globe(AOreGameMode* G, AOrePawn* P, bool Up);  // Globe: the first shift borrows the Earth and hides Ceres
	struct FWords { FString Year, Line; float Alpha = 0, Black = 0, Title = 0, Split = 0, Bars = 1; double Time = 0; }; const FWords& Words();
}
