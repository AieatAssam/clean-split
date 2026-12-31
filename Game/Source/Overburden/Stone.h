// Real cuts in real rock. A cutter with flat, rough faces is taken out of the rock mesh, and what it takes is the piece you catch, so the piece always fits its hole.
#pragma once
#include <atomic>
#include "CoreMinimal.h"
#include "Async/Future.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "HAL/RunnableThread.h"
#include "Tasks/Task.h"
class UStaticMesh; class UDynamicMeshComponent;
namespace Stone {
	using Mesh = UE::Geometry::FDynamicMesh3; using Ptr = TSharedPtr<Mesh, ESPMode::ThreadSafe>;
	struct Cut {  // all in the rock's own units
		FVector At = FVector::ZeroVector, Out = FVector::UpVector; double R = 1; uint32 Seed = 1; int Sides = 0; bool Blunt = true; TArray<FVector4> Face; FVector Mid = FVector::ZeroVector; TArray<FVector> Part[2];  // Face: outward normal and distance from Mid. Part: where the freed rock comes apart, for a clean split and for a burst
		Cut() {} Cut(FVector at, FVector out, double r, uint32 seed);
	};
	struct Bit { Ptr M, Display; FVector Mid; double Size = 0, Volume = 0; TArray<FVector> Hull; };
	// The cutter retains the source. SetMesh takes ownership of a separate
 // copy, prepared on the same worker so the game thread only moves it.
 struct Prepared {
  Ptr Source, Display;
  Prepared() = default;
  explicit Prepared(const Ptr& rock) : Source(rock) {
   if (rock) Display = MakeShared<Mesh, ESPMode::ThreadSafe>(*rock);
  }
 };
 struct Result { Ptr Rock, Display; TArray<Bit> Bits[2]; double Ms = 0; };
	struct Source { TArray<FVector3f> P, N; TArray<FVector2f> UV; TArray<uint32> I; };  // copied out of the asset on the game thread
	using Feel = TFunctionRef<bool(const FVector& From, const FVector& Dir, FVector& Hit)>;  // where a line meets the rock, in the rock's own units
	void Fit(Cut& C, Feel Ground);  // sets the side walls square to the ground they come out through, as a real break does: no feather edges
	Source Read(UStaticMesh* From); Ptr Base(const Source& From);  // Base runs anywhere
	Ptr Hollow(const Ptr& Rock, const TArray<Cut>& Old);  // cuts made before, with nothing kept
	struct Late { TFuture<TArray<Bit>> Bits; std::atomic<bool> Cancelled{false}; bool Speculative = false; };  // the pieces of a burst: seldom wanted, so they are worked out after the clean ones and nobody waits for them
	Result Split(const Ptr& Rock, const Cut& C, TSharedPtr<Late, ESPMode::ThreadSafe> Rest = nullptr);
	struct Job { TFuture<Result> First; TSharedPtr<Late, ESPMode::ThreadSafe> Rest; bool IsValid() const { return First.IsValid(); } bool IsReady(bool Burst) const { return First.IsReady() && (!Burst || !Rest || !Rest->Bits.IsValid() || Rest->Bits.IsReady()); } void Reset() { if (Rest) Rest->Cancelled = true; First.Reset(); Rest.Reset(); } Result Get(bool Burst); };
	Job Begin(const Ptr& Rock, const Cut& C, bool Speculative = false);  // a cut worked out behind the picture
	struct Crumbs { TArray<Bit> Bits; int Lumps = 0; }; Crumbs Crumble(const Ptr& Piece, double R, const FVector& Grip, int Lumps, double Small, uint32 Seed);  // a caught piece breaks in the claw: small lumps next to the grip first, then the large rest. All cut out of the piece itself
	// Rock is worked out behind the picture. The loops inside a cut take the rank of the task that runs them: started from a plain thread they took the foreground workers, and the renderer stood waiting for those, up to a quarter of a second.
	struct Brisk { LowLevelTasks::FOversubscriptionScope More; FRunnableThread* T; EThreadPriority Was; Brisk(); ~Brisk(); static void Up(); };  // such a task sits on a slow core, and a cut took five times as long: for as long as it works at one, its thread goes at the common pace, and another worker may stand in for it
	extern std::atomic<bool> Calm;  // nobody waits for the cut being worked out: it stays on the slow cores, so that the picture keeps its pace
	void Track(UE::Tasks::FTask task);
	void FinishJobs();
	template <class F> auto Quiet(F&& f, LowLevelTasks::ETaskPriority rank = LowLevelTasks::ETaskPriority::BackgroundHigh) {
		using R = decltype(f());
		auto p = MakeShared<TPromise<R>, ESPMode::ThreadSafe>();
		TFuture<R> out = p->GetFuture();
		Track(UE::Tasks::Launch(TEXT("Stone"), [p, f = Forward<F>(f)]() mutable {
			const Brisk pace;
			p->SetValue(f());
		}, rank));
		return out;
	}
	double Within(const Cut& C, const FVector& P);  // under 1: this point comes away with the cut
}
