// What the player asks for, whatever they hold. Keys, controllers and fingers all end up as the same actions; nothing else in the game reads a device.
#pragma once
#include "CoreMinimal.h"
class APlayerController;
enum class EAct : uint8 { None, Cut, LetGo, Sound, Catch, Go, Home, Use, Stop, Ping, Chart, Pause, Tow, Rig, View, Take, Up, Down, One, Two, Three, Four, Five, Six, Yes, Back, Next, Prev, Second, Turn, Look, Move, Rest, Supply, Count };
enum class EHand : uint8 { Keys, Pad, Touch };
struct FTouchKey { EAct Act; FVector2f At; float R; };  // a round button on the glass, in pixels
struct FInputSet { bool Grip = true;  /* the gripper holds a line only while the button is held. Off: one press takes it, one lets it go */ bool Lift = true, Invert = false, Shake = true, Shapes = false; float Speed = 1, Text = 1; float Loud = 1; float Speech = 1; bool Subs = true; int Fine = 1;  /* Speech: how loud people talk. Subs: their words on the screen. Fine: picture, 0 faster, 1 as made, 2 sharper */ };  // Lift: letting go of the cutter lets the rock go. Shapes: PlayStation button marks
namespace Input {
	void Poll(APlayerController* Pc, float Dt, bool Menu, float Unit);  // once a frame, before anything asks. Unit: pixels to a layout unit
	EHand Hand(); bool Down(EAct A); bool Hit(EAct A); bool Up(EAct A); FVector Move(); FVector2D Look(float Dt); float Roll();
	FIntPoint Nav(); bool Focus(); bool Stick();  // Nav: one step through a menu. Focus: menus are being walked, not pointed at. Stick: the stick moved last, not the pad
	FVector2f Point(); void Drop();  /* a finger that is down now will press nothing when it lifts */ bool Click(); bool Held(); FVector2f Drag(); float Zoom();  // the pointer, in pixels
	void Glass(TArray<FTouchKey> Keys); const TArray<FTouchKey>& Glass(); FVector2f Thumb(FVector2f& From); FString Name(EAct A);  // Name: what the thing to press is called on the device in hand
	void Rumble(APlayerController* Pc, float Amount, float Time); FInputSet& Set(); void SaveSet(); void Clear();
	inline FVector2f Pin{-1, -1};  // used by the test pilot only: where its pointer is, in pixels, whatever the real one on this desk is doing
	void Fake(EAct A, bool On);  // used by the test pilot only
}
