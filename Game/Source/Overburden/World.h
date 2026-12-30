// Shows what the player's deliveries have changed.
#pragma once
#include "CoreMinimal.h"
#include "Rules/Rules.h"
class AOreGameMode; class UStaticMeshComponent;
namespace World {
struct FlybyRock { FVector At; double R; };
TConstArrayView<FlybyRock> FlybyRocks();
 void Start(AOreGameMode* G, UStaticMeshComponent* Ceres); void Tick(double Dt); void Far(FVector Cam); float Lit(); void Show(bool On); const ob::Impact& Seen(); FVector SailBerth(); void Refresh(); bool Showing(); bool Plot(FVector& Eye, FVector& See, float& Fov);  /* the lens for what the charter is building, false when nothing is */ FString Title(float& Alpha); /* a short look at a finished stage of the Works is on: no page over it */ }
