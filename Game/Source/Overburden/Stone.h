// Real cuts in real rock. A cutter with flat, rough faces is taken out of the rock mesh, and what it takes is the piece you catch, so the piece always fits its hole.
#pragma once
#include "CoreMinimal.h"
#include "DynamicMesh/DynamicMesh3.h"
class UStaticMesh; class UDynamicMeshComponent;
namespace Stone {
	using Mesh = UE::Geometry::FDynamicMesh3; using Ptr = TSharedPtr<Mesh, ESPMode::ThreadSafe>;
	struct Cut {  // all in the rock's own units
		FVector At = FVector::ZeroVector, Out = FVector::UpVector; double R = 1; uint32 Seed = 1; TArray<FVector4> Face; FVector Mid = FVector::ZeroVector; TArray<FVector> Part[2];  // Face: outward normal and distance from Mid. Part: where the freed rock comes apart, for a clean split and for a burst
		Cut() {} Cut(FVector at, FVector out, double r, uint32 seed);
	};
	struct Bit { Ptr M; FVector Mid; double Size = 0, Volume = 0; TArray<FVector> Hull; };
	struct Result { Ptr Rock; TArray<Bit> Bits[2]; double Ms = 0; };
	struct Source { TArray<FVector3f> P, N; TArray<FVector2f> UV; TArray<uint32> I; };  // copied out of the asset on the game thread
	Source Read(UStaticMesh* From); Ptr Base(const Source& From);  // Base runs anywhere
	Ptr Hollow(const Ptr& Rock, const TArray<Cut>& Old);  // cuts made before, with nothing kept
	Result Split(const Ptr& Rock, const Cut& C);
	double Within(const Cut& C, const FVector& P);  // under 1: this point comes away with the cut
}
