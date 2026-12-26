// The five ships' meshes, the fitted parts and the goods of the purchase shot: brought in in the background after the start and held, so that a change of ship never waits for the disk. -OreNoEarly: off, to compare
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Early.generated.h"
struct FStreamableHandle;
UCLASS() class UEarlyShips : public UTickableWorldSubsystem {
	GENERATED_BODY()
public:
	virtual void Tick(float Dt) override; virtual void Deinitialize() override; virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UEarlyShips, STATGROUP_Tickables); }
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
private:
	TSharedPtr<FStreamableHandle> Held; bool Asked = false; double Since = 0, Ask = 0;
};
