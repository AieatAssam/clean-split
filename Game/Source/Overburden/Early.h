// The five ships' meshes, the fitted parts and the goods of the purchase shot: brought in in the background after the start and held, so that a change of ship never waits for the disk. Then the graphics pipelines each of them needs are asked for, a few a frame: the engine leaves a part out of the picture until its pipeline is built, so a ship brought out before that stood on the pad without her cabin. -OreNoEarly: off, to compare
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Early.generated.h"
struct FStreamableHandle;
UCLASS() class UEarlyShips : public UTickableWorldSubsystem {
	GENERATED_BODY()
public:
	virtual void Tick(float Dt) override; virtual void Deinitialize() override; virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UEarlyShips, STATGROUP_Tickables); }
	bool Ready(int Hull);  /* whether she can be drawn whole. The Workshop keeps the old ship until then, two seconds at most */
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
private:
	void Warm();
	TSharedPtr<FStreamableHandle> Held, Voyage; bool Asked = false, FilmQueued = false; int FilmStart = INDEX_NONE; double Since = 0, Ask = 0, Waited = 0; int Waiting = -1, Next = 0;
	UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> Stands; TArray<int> Of; TArray<class UStaticMesh*> ToDo;
};
