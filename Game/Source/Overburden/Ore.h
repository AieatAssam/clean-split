// The playable game: Rules/ decides what happens, this shows it and lets you do it.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Pawn.h"
#include "Rules/Rules.h"
#include "Async/Future.h"
#include "Stone.h"
#include "Input.h"
#include "Ore.generated.h"
class UInstancedStaticMeshComponent; class UMaterialInstanceDynamic; class UStaticMeshComponent; class UStaticMesh; class UCameraComponent; class USpotLightComponent; class UPointLightComponent; class UAudioComponent; class SScreen;
constexpr double Cell = 600; 
inline FString Str(const std::string& s) { return FString(UTF8_TO_TCHAR(s.c_str())); }
inline FString Str(const char* s) { return FString(UTF8_TO_TCHAR(s)); }
FString Num(double v);  // 12,400
inline double Rnd(double a, double b) { return a + (b - a) * FMath::FRand(); }
struct FRock {  // Unit: centimetres per mesh unit
	UPrimitiveComponent* Mesh = nullptr; UMaterialInstanceDynamic *Mat = nullptr, *Fresh = nullptr; FVector Home; double Unit = 1; FVector Axis; double Rate = 0; const TCHAR* Shape = TEXT("rubble_a"); TArray<UInstancedStaticMeshComponent*> Loose; void Drop();
	Stone::Ptr Solid; TArray<Stone::Cut> Old; TFuture<Stone::Ptr> Digging; Stone::Cut Cut; TFuture<Stone::Result> Next; Stone::Cut Slab; TFuture<Stone::Result> NextSlab; bool Twin = false, Wide = false, Slabbed = false; double Size = 1; void Edge(const Stone::Cut& C); bool Marked = false; int Made = 0;  // Solid: the rock as geometry, once someone comes near. Next: the piece now being heated, worked out while you heat it
	void Set(const TCHAR* N, float V); void Set(const TCHAR* N, FLinearColor V);
};
struct FPiece { UPrimitiveComponent* C = nullptr; ob::Piece Ore{}; double Tonnes = 0, Age = 0, Size = 100; bool Valuable = false, Pull = false, Drone = false; UMaterialInstanceDynamic *Mat = nullptr, *Fresh = nullptr; float Hot = 0; double Hang = 0, Ring = 0; FVector Out = FVector::ZeroVector, Rim = FVector::ZeroVector, Face = FVector::ZeroVector; };  // Hang: seconds a cleanly split piece stays in its bed before it lifts
struct FGrain { FVector P = FVector::ZeroVector, V = FVector::ZeroVector; FQuat Q = FQuat::Identity; FVector W = FVector::ZeroVector; double Size = 0, Life = 0, Max = 1, Grow = 0; float Alpha = 1, Lit = 1; };
UCLASS() class AOreGameMode : public AGameModeBase {
	GENERATED_BODY()
public:
	AOreGameMode(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void EndPlay(const EEndPlayReason::Type Why) override;
	ob::State S; UPROPERTY() TObjectPtr<AActor> Stage; TArray<FRock> Rocks; TArray<FPiece> Pieces; int Intro = -1; bool Fresh = false, Paused = false, Title = false; double Clock = 0;
	void SyncRocks(); void Strew(int Rock); void Sweep(int Rock, const Stone::Cut& C, FVector Out); void SyncYard(); void SyncRigs(); void Near(int Rock); void Mark(int Rock, FVector Local, FVector Normal); void Unmark(int Rock); void Widen(int Rock, bool On); void TakeSlab(int Rock); void Chunk(int Rock, ob::Release How); void Free(int Rock, ob::Release How, int Times, FVector Local, FVector Normal); bool Freeing(int Rock) const; bool Beside(int Rock, FVector& Local, FVector& Normal) const; int Broken = 0;  /* pieces that have come away so far */ double SunSize = 1; bool Poor = false;  /* the next piece was saved by a relief cut */ struct FDue { int Rock; ob::Release How; int Times; FVector Local, Normal; double At; }; TArray<FDue> Due; void Dust(FVector P, FVector V, double Size, double Life, float Alpha, float Lit); void Pebble(FVector P, FVector V, double Size, double Life);
	void Sound(const TCHAR* Name, float Vol = 1, float Pitch = 1); UAudioComponent* Loop(const TCHAR* Name); bool SaveGame(); bool LoadGame(); double GoodAt = -99; FString GoodTop, GoodSub; void Clean(const FString& a, const FString& b); void Say(const FString& T); void Log(int Id);
	FVector SitePos(int i) const { const auto& t = S.sites[i]; return FVector(t.x, t.y, t.z) * 100; } FVector WreckPos(int i) const { const auto& t = S.wrecks[i]; return FVector(t.x, t.y, t.z) * 100; } static FVector Pad() { return FVector(-9400, 0, 0); } FTransform YardSpot(ob::M T, int X, int Y, int Turn) const;
	UStaticMesh* Mesh(const TCHAR* Path); UStaticMeshComponent* Put(UStaticMesh* M, const FTransform& T, bool Solid = true); void SkySun(FVector Dir); FVector Lens() const; void SkyAt(FVector Cam, double SunSize = 1); void SkyOn(bool On); void Dress(bool Yard); void Opening(AOrePawn* P); void NewGame(); void ShowGrains(); FString LogText, Toast; double ToastAt = -99, LogAt = -99; uint32 Logs = 0; FString SavePath() const;
private:
	UPROPERTY() TMap<FString, TObjectPtr<UObject>> Cache; UPROPERTY() TMap<int32, UStaticMeshComponent*> Caps; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;  /* two for each rock; the inside one hangs on nothing until the rock is opened, so it must be held here */ UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> DustC; UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> PebbleC; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> YardC; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> RigC; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> WreckC;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> StarsC; UPROPERTY() TObjectPtr<UStaticMeshComponent> SunC; UPROPERTY() TObjectPtr<UStaticMeshComponent> GlareC; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GlareM; float Glare = 0; UPROPERTY() TObjectPtr<UStaticMeshComponent> CeresC; FVector SunDir = FVector(.52, .24, .82); TMap<FString, Stone::Ptr> Whole; TArray<FGrain> DustP, PebbleP[3]; int DustNext = 0, PebbleNext = 0; TArray<ob::Site> Seen; uint32 YardHash = 0; double SaveAt = 60, Peb = 0; bool Stopped = false; size_t NewsSeen = 0; double NewsLast = 0; UPROPERTY() TObjectPtr<UAudioComponent> WorksLoop; void Grains(float Dt); void Lift(FPiece& Q, float Dt);
};
struct FStep { EAct Act = EAct::None; FString Text; bool Hold = false; };  // the one thing to do next
enum class EMode : uint8 { Docked, Flying, Transit, Docking };
UCLASS() class AOrePawn : public APawn {
	GENERATED_BODY()
public:
	int FarRock() const;  // the rock the Tern could listen to, or -1
	AOrePawn(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	UPROPERTY() TObjectPtr<UCameraComponent> Cam; UPROPERTY() TMap<FName, TObjectPtr<UStaticMeshComponent>> Part; UPROPERTY() TObjectPtr<USpotLightComponent> Lamp; UPROPERTY() TObjectPtr<USpotLightComponent> Lamp2; UPROPERTY() TObjectPtr<UPointLightComponent> Glow; UPROPERTY() TObjectPtr<UStaticMeshComponent> Beam; UPROPERTY() TObjectPtr<UStaticMeshComponent> Beam2; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BeamMat; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Flame; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> FlameMat; UPROPERTY() TObjectPtr<UAudioComponent> Thrust; UPROPERTY() TObjectPtr<UAudioComponent> Hum; UPROPERTY() TObjectPtr<UAudioComponent> HabHum;
	EMode Mode = EMode::Docked; FVector Vel = FVector::ZeroVector, Aim = FVector::ZeroVector, CamPos, CamLook; FRotator Look = FRotator::ZeroRotator; int Target = 0, Near = -1, HotRock = -1, LastRock = -1; FVector HotLocal, HotOut = FVector::UpVector; double HeatNow = 0; bool bCrack = false, Work = false, Heating = false, Relief = false; ob::Crack Crack{}; double Shake = 0, Leg = 0, LegTime = 1, Push = 0, CutHeat = 0, PingAt = -99; FVector LegA, LegB, LegUp, LastP = FVector::ZeroVector; FQuat LegQA, LegQB; bool Homeward = false, FreeCam = false, GoAfter = false, Cutting = false, Choke = false; double LetTime = -99, LetS = 0, LetLo = 0, LetHi = 0, FreeAt = 0; ob::Release LetHow = ob::Release::Nothing; bool Aimed() const; FStep Next() const; int WreckNear = -1, Choice = -1, RigNear = -1;
	// orders: the player's keys and the test pilot both call these
	void Launch(); void Retarget(); bool Transit(int Site, bool Home); void DoDock(); void Ping(); void DoSound(); void Fire(float Dt); void Release(bool Lifted = false); void Catch(); void PowerUp(int Slot); void Stop(float Dt); void Broke(); void Settle(); bool Waiting = false, Eased = false; int BrokenAt = 0; FVector LetAt = FVector::ZeroVector; int LetRock = -1; double WorkAt = -99, EaseAt = -99; bool AutoWork = false, KeepFar = false; void Rescue(); FVector Tip() const; FVector Fore() const { return GetActorForwardVector(); }
	FVector Wish = FVector::ZeroVector; FVector2D Turn = FVector2D::ZeroVector; double Roll = 0; bool WantRest = false; double LetS2 = -1; bool LetSlab = false, LetBlock = false, Tilt = false; int Worn = -1; void Wear(int Ship); static FVector Berth(int Ship); bool Paired() const { return bCrack && (Crack.twin || Crack.wedged) && Cutting; } bool WantFire = false, WantCatch = false, WantStop = false, Player = true; double Speed() const { return Vel.Size() / 100; } double LegCost(int Site) const; double HomeCost() const;  /* what getting home still costs: nothing once that leg is paid for */ double Paid = 0; int PaidFor = -2;  /* a leg already burned for: -1 home, or a rock */ AOreGameMode* G() const;
	// the Auk: on the rock with four feet. GripWay: 0 free, 1 getting on, 2 on, 3 getting off
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Claw; int GripWay = 0, GripRock = -1, Then = -9; double Grip = 0, Blow = 0, Reach_[5] = {}, Sunk[5] = {}; FTransform GripFrom, GripRel; FVector Foot[4], FootN[4]; bool Held[4] = {}; void GetOn(); void GetOff();
private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ear; float Dimmer = 1; double EarYaw = 0, EarNod = 0, EarAt = -99; int EarRock = -1;  void Listen(int Rock); void TurnEar(float Dt);  // the Tern's listening mirror
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Sack; double Shut = 1, SackBig = 1, SackTear = 0; void MakeSack(); void TurnSack(float Dt);  // the Pelican's bag: six hoops, the open cloth, the folded cloth. Shut: 0 open, 1 folded
	void MakeClaws(); void WearClaws(bool On); bool Feel(const FTransform& P, double X, double Y, double& Z, FVector* N = nullptr) const; void Hold(float Dt); void Drive(float Dt); void Legs(float Dt);
	void Keys(float Dt); void Fly(float Dt); void Arms(float Dt); void Camera(float Dt); void Flames(float Dt, FVector Push); double KnockAt = -9, DockT = 0; bool Vented = false; TSet<int> Relieved;
};
