// The first shift with Gunnel, played near Earth, and Rosa's jobs after it. Each step waits for the player to do the thing, not for a clock.
#pragma once
#include "CoreMinimal.h"
#include "Input.h"
class AOreGameMode; class AOrePawn; struct FStep;
namespace Story {
	struct FSay { FString Who, Text; float Alpha = 0; }; struct FCard { TArray<FString> Text; float Black = 1, Alpha = 1; bool Wait = false; FString Button; };
	void Start(AOreGameMode* G, AOrePawn* P, bool Again); void Bind(AOreGameMode* G, AOrePawn* P); void Skip(); void Jump(int Beat); void Tick(float Dt); bool On(); bool Card(); const FCard& Words(); void Go(); FSay Say(); void Speak(const TCHAR* Who, const FString& Text, const TCHAR* Voice = nullptr);
	bool Next(FStep& S); bool Can(EAct A); bool Shows(int What); bool Allow(int Page); int Points(); void Let(int How); void Sounded(); void SeamOpened(int mark); void Push(float Dt, FVector& Vel);  // Let and Sounded: the ship tells the story what just happened
	int Destination(); int At(); void Set(int Job); void Resume(int Job); FString Hint(); bool Homeward(); bool FourKnocks(); FString Job(); FString JobName(); bool JobCount(double& Have, double& Want, FString& Unit); double JobPay(); bool CanLaunch(); bool Flights();
	// the claim on number fourteen: 0 not on the table, 1 open, 2 signed and still being looked at
	int Claim(); void OpenClaim(bool First = false); void CloseClaim(); bool Waiting(); bool Asked(); void SignClaim(int Who); void Hurry(); bool Talking();  // Waiting: the form lies there unsigned. Asked: Rosa has said her piece and the names may show. Hurry: on to the next line
	int Opener(); void Opener(int Who);  // who parted the line on the first shift: 1 the player, 2 Gunnel. It goes into the save
	int Grip(); bool LineTo(FVector& To); double LineOut(); double Lamps();  // the line in the gripper, first shift. Grip: -1 there is none, 0 the jaws are open, 1 shut on it. LineTo: where it runs to. LineOut: metres of it, or less than nothing
	bool MayCut();  // whether a knock starts to work out a cut. Not when she stands at the anchor: that rock goes where the scene wants it
	int Beat(); bool Far();  // Far: the sky is still the one near the Earth
}
