// What the player has bought for the boat, seen on the boat: each unlock of the ship branch has its own part, bolted to the hull or to the arm it serves.
#pragma once
#include "CoreMinimal.h"
class AOrePawn; namespace ob { struct State; }
namespace Fit {
	void Show(AOrePawn* P, const ob::State& S, int Hull);  // puts on what S.has says. Cheap to call every frame: nothing happens until the hull or the list changes. Test: -OreFit=all, none, or names of parts with commas
	bool Where(const AOrePawn* P, int Unlock, FVector& At, FVector& Way, float& Size);  // the middle of a part in the world, the clear side of it to look from, and its radius in centimetres. False: nothing of that name goes on this hull. Works before the part is on
	void Away(AOrePawn* P, int Unlock, float Cm);  // for the shot when it is bought: the part stands this far off its seat, towards the clear side. 0 is seated. Under zero hides it
}
