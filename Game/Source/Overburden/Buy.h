// The moment something is bought: the panel goes away and the picture shows what the money was for.
#pragma once
#include "CoreMinimal.h"
class AOreGameMode; class AOrePawn;
namespace Bought {
	void Ship(AOreGameMode* G, AOrePawn* P, int Ship); void Part(AOreGameMode* G, AOrePawn* P, int Unlock); bool Shown(int Unlock);  // Shown: a part that goes on the boat, so there is a place to look at
	void Tick(AOreGameMode* G, AOrePawn* P, float Dt); bool On(); double At(); void Skip(); FString Title(FString& Under, float& Alpha);
}
