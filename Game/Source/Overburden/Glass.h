// What the canopies see: one picture all round, taken when she comes to rest, and which rock is near enough to stand in the analytic one. -OreGlass: a look at every boat's cabin from outside, then quit.
#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Glass.generated.h"
UCLASS() class UGlassLook : public UTickableWorldSubsystem {
	GENERATED_BODY()
public:
	virtual void Tick(float Dt) override; virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UGlassLook, STATGROUP_Tickables); }
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }
private:
	void Look(float Dt); void Crew(class AOrePawn* p, float Dt); void Mirror(class AOrePawn* p, float Dt);
	/* the captured picture: two atlases of six faces, one on show and one being taken */
	UPROPERTY() TObjectPtr<class USceneCaptureComponent2D> Lens; UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> One; UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> Atlas[2];
	FString Want, Have[2]; FVector4 Mid[2], Box[2]; float Weight[2] = {0, 0}, Mix = 0, Still = 0; int Face = -1, Front = 0, Side = 256;
	double Last = 0; TArray<float> Wall, Gpu; int Watch = 0; FString Walls; float WorstWall = 0, WorstGpu = 0;
  double Clock = 0, Breath = 0, Scan = 0; int Step = -1, Frame = 0; float Turned = 0, Yaw = 0;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Dash;
	struct FSeated { TWeakObjectPtr<class UStaticMeshComponent> Cab, Body, Head; int Hull; }; TArray<FSeated> Crews;
};
