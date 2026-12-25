// What the player's one-time answers leave behind: things in the yard, parts and paint on the ship. Starts by itself with the game; needs no call from anywhere.
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Keeps.generated.h"
class UInstancedStaticMeshComponent; class UStaticMeshComponent; class UMaterialInstanceDynamic;
UCLASS() class UKeeps : public UTickableWorldSubsystem {
	GENERATED_BODY()
public:
	virtual void Tick(float Dt) override; virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UKeeps, STATGROUP_Tickables); } virtual bool DoesSupportWorldType(const EWorldType::Type T) const override { return T == EWorldType::Game || T == EWorldType::PIE; }
private:
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Yard; UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Ship; UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Flaps; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Coats; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Coated;
	uint32 YardKey = 0, ShipKey = 0; int Nudge = 0, Figures[2] = {-1, -1}, Bursts = -1; double BurstAt = 0; bool Seen = true; TWeakObjectPtr<AActor> On; TArray<FVector> Clocks; TArray<int> ClockRow;
	UInstancedStaticMeshComponent* Many(AActor* Owner, USceneComponent* To, const TCHAR* Mesh, const TCHAR* Mat, const TArray<FTransform>& T, bool Shadow); void SetYard(class AOreGameMode* G); void SetShip(class AOreGameMode* G, class AOrePawn* P); void Turn(class AOreGameMode* G); void Meter(const FVector& Eye); TSet<TWeakObjectPtr<UInstancedStaticMeshComponent>> Lit;
};
