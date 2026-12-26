// Rosa's bench with the piece from fourteen on it, and its test: -OreClaim opens the form at once, takes its pictures, measures and quits.
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Claim.generated.h"
UCLASS() class UClaimLook : public UTickableWorldSubsystem {
	GENERATED_BODY()
public:
	virtual void Tick(float Dt) override; virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UClaimLook, STATGROUP_Tickables); }
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
private:
	void Scout(class AOrePawn* p, float Dt); void Look(class AOrePawn* p, float Dt);
	double Clock = 0; int Step = -1, Frame = 0; bool Asked = false; TArray<float> Ms;
};
