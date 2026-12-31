#include "Stone.h"
#include "CompGeom/ConvexHull3.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "DynamicMesh/MeshNormals.h"
#include "DynamicMesh/DynamicMeshAABBTree3.h"
#include "DynamicMeshEditor.h"
#include "Engine/StaticMesh.h"
#include "Generators/BoxSphereGenerator.h"
#include "DynamicMesh/Operations/MergeCoincidentMeshEdges.h"
#include "MeshBoundaryLoops.h"
#include "Operations/MeshBoolean.h"
#include "Selections/MeshConnectedComponents.h"
#include "Async/ParallelFor.h"
#include "DynamicSubmesh3.h"
#include "HAL/IConsoleManager.h"
#include "Spatial/FastWinding.h"
#include "StaticMeshResources.h"
#include <atomic>
#include <stdlib.h>
using namespace UE::Geometry; using V3 = FVector; using namespace Stone;
#if !UE_BUILD_SHIPPING
static int32 OldLip = 0; static FAutoConsoleVariableRef OldLipVar(TEXT("ob.OldLip"), OldLip, TEXT("1: the rim of a break as it was, to compare")); static int32 OldCut = 0; static FAutoConsoleVariableRef OldCutVar(TEXT("ob.OldCut"), OldCut, TEXT("1: cut the way it was done before 25 December, to compare"));
#else
static constexpr int32 OldCut = 0, OldLip = 0;
#endif
std::atomic<bool> Stone::Calm{false};

// A split can schedule fragments after the pilot has already left the rock.
// Keep task handles even when the corresponding future has been discarded.
static FCriticalSection StoneLock;
static TArray<UE::Tasks::FTask> StoneJobs;
void Stone::Track(UE::Tasks::FTask task) {
	FScopeLock lock(&StoneLock);
	StoneJobs.RemoveAllSwap([](const UE::Tasks::FTask& job) { return job.IsCompleted(); });
	StoneJobs.Add(MoveTemp(task));
}
void Stone::FinishJobs() {
	// Never hold the lock across Wait. A worker may enqueue the second half
	// of a split while we wait for the first half to finish.
	for (;;) {
		TArray<UE::Tasks::FTask> pending;
		{
			FScopeLock lock(&StoneLock);
			if (StoneJobs.IsEmpty()) return;
			pending = MoveTemp(StoneJobs);
		}
		for (auto& job : pending) job.Wait();
	}
}
Stone::Brisk::Brisk() : T(IsInGameThread() || Calm ? nullptr : FRunnableThread::GetRunnableThread()), Was(T ? T->GetThreadPriority() : TPri_Normal) { if (T && Was != TPri_Normal) T->SetThreadPriority(TPri_Normal); }
void Stone::Brisk::Up() { if (Calm) return; const auto* job = LowLevelTasks::FTask::GetActiveTask(); if (auto* t = job && job->IsBackgroundTask() ? FRunnableThread::GetRunnableThread() : nullptr; t && t->GetThreadPriority() != TPri_Normal) t->SetThreadPriority(TPri_Normal); }  // from inside the engine's own loops, which borrow other workers. The scheduler sets them back itself after each task
Stone::Brisk::~Brisk() { if (T && Was != TPri_Normal) T->SetThreadPriority(Was); }
// One field for every face, so the two sides of a break always match. M_rock_*_play draws the crack with the same sums: change both or neither.
static V3 Swirl(const V3& q) { return V3(FMath::Sin(q.Y * 1.9 + 1.3 * FMath::Sin(q.Z * 1.3 + .7)), FMath::Sin(q.Z * 2.1 + 1.2 * FMath::Sin(q.X * 1.7 + 2.1)), FMath::Sin(q.X * 1.8 + 1.4 * FMath::Sin(q.Y * 1.5 + 4.))); }
static V3 Warp(const V3& p, double R) { const V3 q = p / R; return p + R * (Swirl(q * 1.7) * .050 + Swirl(V3(q.Z, q.X, q.Y) * 4.6 + V3(3)) * .022 + Swirl(q * 12.5 + V3(1)) * .008); }
Cut::Cut(FVector at, FVector out, double r, uint32 seed) : At(at), Out(out.GetSafeNormal()), R(r), Seed(seed) {
	FRandomStream q(seed); V3 a, b; Out.FindBestAxisVectors(a, b); Mid = At - Out * R * .12; const int n = 6 + q.RandRange(0, 1); Sides = n; const double turn = q.FRandRange(0, 6.28);
	for (int i = 0; i < n; i++) { const double t = turn + (i + q.FRandRange(-.28, .28)) * 2 * PI / n; const V3 s = (a * FMath::Cos(t) + b * FMath::Sin(t) - Out * q.FRandRange(.30, .85)).GetSafeNormal(); Face.Add(FVector4(s, R * q.FRandRange(.74, 1.02))); }
	for (int i = 0; i < 3; i++) { const double t = turn + i * 2.1 + q.FRandRange(0, .6); Face.Add(FVector4((-Out + (a * FMath::Cos(t) + b * FMath::Sin(t)) * q.FRandRange(.12, .42)).GetSafeNormal(), R * q.FRandRange(.36, .54))); } Face.Add(FVector4(Out, R * 1.5));
	const double t = q.FRandRange(0, 6.28); const V3 s = a * FMath::Cos(t) + b * FMath::Sin(t); Part[0] = {Mid - s * R * .28, Mid + s * R * .72}; if (q.FRand() < .5) Part[0].Add(Mid - s.Cross(Out) * R * .9 + s * R * .2);
	for (int i = 0; i < 8; i++) { const double u = turn + i * 2.4, d = R * .78 * FMath::Sqrt((i + .4) / 8.); Part[1].Add(Mid + (a * FMath::Cos(u) + b * FMath::Sin(u)) * d - Out * R * q.FRandRange(-.18, .28)); }
}
void Stone::Fit(Cut& c, Feel ground) {
	for (int i = 0; i < c.Sides; i++) {
		const V3 f(c.Face[i]), d = V3::VectorPlaneProject(f, c.Out).GetSafeNormal(); const double r = FMath::Clamp((c.Face[i].W - (f | c.Out) * c.R * .12) / FMath::Max(f | d, .2), c.R * .66, c.R * 1.02); double reach = r, n = 0, sx = 0, sy = 0, xx = 0, xy = 0;
		for (double k : {.6, .8, 1., 1.2, 1.4, 1.6}) { V3 h; const bool some = ground(c.Mid + d * r * k + c.Out * c.R * 1.6, -c.Out, h); const double y = some ? (h - c.Mid) | c.Out : -9 * c.R, x = r * k; if (k > .9 && y < -.45 * c.R) { reach = FMath::Min(x, c.R * 1.45); break; }  /* an old hole or the edge of the rock just beyond: break through to it and leave no thin shelf between */ if (y < -c.R || k > 1.5) continue; n++; sx += x; sy += y; xx += x * x; xy += x * y; }
		double fall = .3, high = c.R * .12; if (n > 2) { const double slope = (n * xy - sx * sy) / FMath::Max(1e-9, n * xx - sx * sx); fall = -slope; high = sy / n + slope * (r - sx / n); }  // the ground falls away outwards: the wall leans out with it. It rises: the wall stands almost straight, so that the piece can still lift
		const V3 s = (d - c.Out * FMath::Clamp(fall, .07, .8)).GetSafeNormal(); c.Face[i] = FVector4(s, FMath::Max((d * reach + c.Out * FMath::Clamp(high, -.35 * c.R, .6 * c.R)) | s, c.R * .5)); }
	for (int i = c.Sides; i < c.Sides + 3; i++) c.Face[i].W *= 1.18;
}
static Ptr Solid(const V3& mid, const TArray<FVector4>& face, double R, int n, bool part = false) {  // a stone with these flat faces, corners slightly eased, surface roughened
	FBoxSphereGenerator g; g.Box = FOrientedBox3d(FVector3d::Zero(), FVector3d::One()); g.EdgeVertices = FIndex3i(n, n, n); g.Radius = 1; g.Generate(); auto m = MakeShared<Mesh, ESPMode::ThreadSafe>(&g);
	for (int v : m->VertexIndicesItr()) { const V3 u = V3(m->GetVertex(v)).GetSafeNormal(); double s = 0; for (const auto& f : face) { const double c = (u | V3(f)) / FMath::Max(f.W, 1e-6); if (c > 0) s += FMath::Pow(c, 26); } m->SetVertex(v, Warp(mid + u * FMath::Pow(s, -1. / 26), R)); }
	m->EnableAttributes(); m->Attributes()->EnableMaterialID(); auto* id = m->Attributes()->GetMaterialID(); for (int t : m->TriangleIndicesItr()) id->SetValue(t, 1); m->Attributes()->PrimaryUV()->ClearElements(); auto* uv = m->Attributes()->PrimaryUV();
	uv->ClearElements(); for (int t : m->TriangleIndicesItr()) uv->SetTriangle(t, FIndex3i(uv->AppendElement(FVector2f(0, 0)), uv->AppendElement(FVector2f(0, 0)), uv->AppendElement(FVector2f(0, 0))));
	auto* no = m->Attributes()->PrimaryNormals(); FMeshNormals::InitializeOverlayTopologyFromOpeningAngle(&*m, no, 34); FMeshNormals::QuickRecomputeOverlayNormals(*m); return m;
}
static double Solidity(const Mesh& m) {  // how much of its own hull a piece fills: a hook or a bowl fills little of it
	TArray<FVector3d> p; const int every = OldCut ? 1 : FMath::Max(1, m.VertexCount() / 700); int count = 0; for (int v : m.VertexIndicesItr()) if (count++ % every == 0) p.Add(m.GetVertex(v)); FConvexHull3d h;  /* seven hundred points give the same answer to about a hundredth */ if (p.Num() < 8 || !h.Solve(p.Num(), [&p](int32 i) { return p[i]; })) return 1; const FVector3d o = p[0]; double all = 0, own = 0; for (const FIndex3i& t : h.GetTriangles()) all += (p[t.A] - o).Dot((p[t.B] - o).Cross(p[t.C] - o)); for (int t : m.TriangleIndicesItr()) { FVector3d a, b, c; m.GetTriVertices(t, a, b, c); own += (a - o).Dot((b - o).Cross(c - o)); }
	return FMath::Abs(all) > 1e-12 ? FMath::Abs(own / all) : 1;
}
static void Seal(Mesh& m) {  // slivers the cutter drops on the seam leave slits with three or four sides: a patch takes the look of what lies beside it
	for (int go = 0; go < (OldCut ? 1 : 5) && !m.IsClosed(); go++) {
		if (go) { FDynamicMeshEditResult apart; FDynamicMeshEditor(&m).SplitBowties(apart); TArray<int> lone; for (int t : m.TriangleIndicesItr()) { const FIndex3i e = m.GetTriEdges(t); if (m.IsBoundaryEdge(e.A) && m.IsBoundaryEdge(e.B) && m.IsBoundaryEdge(e.C)) lone.Add(t); } for (int t : lone) m.RemoveTriangle(t); if (go > 2) { TSet<int> rim; for (int e : m.EdgeIndicesItr()) if (m.IsBoundaryEdge(e)) for (int t : m.VtxTrianglesItr(m.GetEdgeV(e).A)) rim.Add(t); for (int t : rim) m.RemoveTriangle(t); }  /* still open after three tries, so it is a knot that has no clear outline: take out the few triangles round it, and what is left is a plain hole */ }  /* two holes that touch in one point hide each other: part them there and look again */
		FMeshBoundaryLoops L(&m); auto* no = m.Attributes()->PrimaryNormals(); auto* uv = m.Attributes()->PrimaryUV(); auto* id = m.Attributes()->GetMaterialID();
		for (const auto& l : L.Loops) {
			const int n = l.Vertices.Num(); if (n < 3 || n > (go ? 900 : 160)) continue; TMap<int, int> N, U; int mat = 1; for (int e : l.Edges) { const int t = m.GetEdgeT(e).A; const FIndex3i v = m.GetTriangle(t); mat = id->GetValue(t); if (!no->IsSetTriangle(t) || !uv->IsSetTriangle(t)) continue; const FIndex3i a = no->GetTriangle(t), b = uv->GetTriangle(t); for (int k = 0; k < 3; k++) { N.Add(v[k], a[k]); U.Add(v[k], b[k]); } }
			const FIndex2i o = m.GetOrientedBoundaryEdgeV(l.Edges[0]); const int at = l.Vertices.Find(o.A); const bool along = at >= 0 && l.Vertices[(at + 1) % n] == o.B;
			auto put = [&](int a, int b, int c) { const int t = m.AppendTriangle(a, b, c); if (t < 0) return; id->SetValue(t, mat); if (N.Contains(a) && N.Contains(b) && N.Contains(c)) { no->SetTriangle(t, FIndex3i(N[a], N[b], N[c])); uv->SetTriangle(t, FIndex3i(U[a], U[b], U[c])); } };
			int from = 0; if (!OldCut) for (from = 0; from < n; from++) { bool free = true; for (int k = 2; k + 1 < n && free; k++) free = m.FindEdge(l.Vertices[from], l.Vertices[(from + k) % n]) < 0; if (free) break; } if (!OldCut && n == 3 && m.FindTriangle(l.Vertices[0], l.Vertices[1], l.Vertices[2]) >= 0) from = n;  /* a three-sided hole right behind a triangle on the same corners: the same triangle again is refused, a fan is not */
			if (from < n) { for (int k = 1; k + 1 < n; k++) { const int p = l.Vertices[(from + k) % n], q = l.Vertices[(from + k + 1) % n]; put(l.Vertices[from], along ? q : p, along ? p : q); } continue; }
			FVector3d mid = FVector3d::Zero(); FVector3f way = FVector3f::Zero(); for (int v : l.Vertices) { mid += m.GetVertex(v) / n; if (N.Contains(v)) way += no->GetElement(N[v]); }  /* the rock already has an edge across from every corner: a fan from a new point in the middle */
			const int c = m.AppendVertex(mid); if (const int* u = U.Find(l.Vertices[0])) { N.Add(c, no->AppendElement(way.GetSafeNormal())); const FVector2f same = uv->GetElement(*u); U.Add(c, uv->AppendElement(same)); } for (int k = 0; k < n; k++) { const int p = l.Vertices[k], q = l.Vertices[(k + 1) % n]; put(c, along ? q : p, along ? p : q); } } }
}
#if !UE_BUILD_SHIPPING
static int32 CutCheck = 0; static FAutoConsoleVariableRef CutCheckVar(TEXT("ob.CutCheck"), CutCheck, TEXT("1: look over every mesh between the steps of a cut and name the first bad one"));
static void Sane(const Mesh& m, const TCHAR* at) { if (!CutCheck) return; const auto* A = m.Attributes(); if (!A) { UE_LOG(LogTemp, Error, TEXT("CUTCHECK %s: no attributes"), at); return; } auto over = [&](const auto* o, const TCHAR* what) { int bad = 0, first = -1; for (int t : m.TriangleIndicesItr()) if (o->IsSetTriangle(t)) { const FIndex3i e = o->GetTriangle(t); for (int k = 0; k < 3; k++) if (!o->IsElement(e[k])) { bad++; if (first < 0) first = t; } } if (bad) UE_LOG(LogTemp, Error, TEXT("CUTCHECK %s: %d bad %s corners, the first at triangle %d of %d (%d), element %d of %d"), at, bad, what, first, m.TriangleCount(), m.MaxTriangleID(), o->GetTriangle(first).A, o->MaxElementID()); }; over(A->PrimaryNormals(), TEXT("normal")); over(A->PrimaryUV(), TEXT("uv")); }
#else
static void Sane(const Mesh&, const TCHAR*) {}
#endif
// Closing a seam can fold a sliver flat: two triangles back to back on the same three corners, or two edges between the same two corners. The engine's patch copy is refused such a triangle and then writes to it all the same, which brought the game down. A flake has no volume, so it can go.
#if !UE_BUILD_SHIPPING
static int32 KeepFlakes = 0; static FAutoConsoleVariableRef KeepFlakesVar(TEXT("ob.KeepFlakes"), KeepFlakes, TEXT("1: leave flat slivers in, to show the fault they caused before 25 December"));
#else
static constexpr int32 KeepFlakes = 0;
#endif
static bool Flake(const Mesh& m, int t) { const FIndex3i n = m.GetTriNeighbourTris(t); return n.A >= 0 && n.A == n.B && n.B == n.C; }
static bool Doubled(const Mesh& m, int t) { const FIndex3i e = m.GetTriEdges(t); for (int k = 0; k < 3; k++) { const FIndex2i v = m.GetEdgeV(e[k]); if (m.FindEdge(v.A, v.B) != e[k]) return true; } return false; }
static void Told(const TCHAR* at, int flakes, int doubled, int of) {
#if !UE_BUILD_SHIPPING
	if (CutCheck && flakes + doubled) UE_LOG(LogTemp, Display, TEXT("CUTFLAKE %s: %d flat, %d on a doubled edge, of %d triangles%s"), at, flakes, doubled, of, KeepFlakes ? TEXT(", left in") : TEXT(""));
#endif
}
static void Weld(Mesh& m) {
	Sane(m, TEXT("cutter's result"));
	for (double t : {.02, .2, 1.}) { if (m.IsClosed()) break; FMergeCoincidentMeshEdges w(&m); w.MergeVertexTolerance = t; w.MergeSearchTolerance = t * 2; w.OnlyUniquePairs = false; w.Apply(); } { TArray<int> flat; for (int t : m.TriangleIndicesItr()) if (Flake(m, t)) flat.Add(t); Told(TEXT("after closing the seam"), flat.Num(), 0, m.TriangleCount()); if (!KeepFlakes) for (int t : flat) m.RemoveTriangle(t); } Sane(m, TEXT("seam closed")); Seal(m); Sane(m, TEXT("holes filled"));  // hairline gaps left along the cut add up over a shift: close them, a centimetre at most
	m.CompactInPlace(); Sane(m, TEXT("compacted")); }
static Ptr Do(const Mesh& a, const Mesh& b, FMeshBoolean::EBooleanOp op) { auto r = MakeShared<Mesh, ESPMode::ThreadSafe>(); FMeshBoolean q(&a, &b, &*r, op); q.bPutResultInInputSpace = true; q.Compute(); Weld(*r); return r; }
// Cuts only the patch of rock round the tool and puts the rest back untouched: a cut costs what the cut is worth, not what the whole rock is. Inside and outside are still asked of the whole rock.
struct FBite { Ptr Rock, Free; };
static FBite Bite(const Ptr& rock, const Mesh& tool, FDynamicMeshAABBTree3& near, bool free, TFastWindingTree<FDynamicMesh3>* known = nullptr) {  // known: only the piece that comes free is wanted, and the inside of the rock has been worked out before
	Sane(*rock, TEXT("rock to cut")); Sane(tool, TEXT("tool")); if (!OldCut) {
		FAxisAlignedBox3d box = tool.GetBounds(true); box.Expand(box.MaxDim() * .02); TArray<int> in; for (int t : rock->TriangleIndicesItr()) if (box.Intersects(rock->GetTriBounds(t))) in.Add(t);
		TArray<int> fit; fit.Reserve(in.Num()); { int flat = 0, twice = 0; for (int t : in) { const bool f = Flake(*rock, t), d = !f && Doubled(*rock, t); flat += f; twice += d; if (KeepFlakes || !(f || d)) fit.Add(t); } Told(TEXT("in the patch to copy"), flat, twice, in.Num()); }  /* nothing the copy would refuse may reach it */
		FBite o; if (in.IsEmpty()) { if (!known) o.Rock = MakeShared<Mesh, ESPMode::ThreadSafe>(*rock); return o; } Ptr rest, patch; TUniquePtr<TFastWindingTree<FDynamicMesh3>> mine;
		ParallelFor(known ? 1 : 3, [&](int k) { const Brisk pace; if (k == 0) { FDynamicSubmesh3 part(&*rock, fit); patch = MakeShared<Mesh, ESPMode::ThreadSafe>(MoveTemp(part.GetSubmesh())); } else if (k == 1) mine = MakeUnique<TFastWindingTree<FDynamicMesh3>>(&near); else { rest = MakeShared<Mesh, ESPMode::ThreadSafe>(*rock); for (int t : in) rest->RemoveTriangle(t); } }, EParallelForFlags::Unbalanced);
		TFastWindingTree<FDynamicMesh3>* const whole = known ? known : mine.Get(); FAxisAlignedBox3d both = patch->GetBounds(true); both.Contain(tool.GetBounds(true)); const double k = FMath::Clamp(both.MaxDim(), .01, 1e6); const FVector3d mid = both.Center();
		const FMeshBoolean::FCustomInsideMeshTest inRock([whole, k, mid](const FVector3d& p, const FMeshBoolean::FCustomInsideTestContext&) { Brisk::Up(); return whole->IsInside(p * k + mid, .5); }, false), inTool([](const FVector3d& p, const FMeshBoolean::FCustomInsideTestContext& c) { Brisk::Up(); return c.OptionalWindingTree->IsInside(p, .5); }, true);
		auto run = [&](FMeshBoolean::EBooleanOp op) { auto r = MakeShared<Mesh, ESPMode::ThreadSafe>(); FMeshBoolean q(&*patch, &tool, &*r, op); q.bPutResultInInputSpace = true; q.ComputeWithCustomInside(inRock, inTool); return r; };
		if (known) { o.Free = run(FMeshBoolean::EBooleanOp::Intersect); Weld(*o.Free); return o; }
		ParallelFor(free ? 2 : 1, [&](int j) { const Brisk pace; if (j) { o.Free = run(FMeshBoolean::EBooleanOp::Intersect); Weld(*o.Free); return; } const Ptr hole = run(FMeshBoolean::EBooleanOp::Difference); FMeshIndexMappings maps; FDynamicMeshEditor e(&*rest); e.AppendMesh(&*hole, maps); Weld(*rest); o.Rock = rest; }, EParallelForFlags::Unbalanced); return o;  /* the small part goes into the large one, not the other way round */
	}
	FAxisAlignedBox3d box = tool.GetBounds(true); box.Expand(box.MaxDim() * .02); auto patch = MakeShared<Mesh, ESPMode::ThreadSafe>(*rock); auto rest = MakeShared<Mesh, ESPMode::ThreadSafe>(*rock); TArray<int> in, out; for (int t : rock->TriangleIndicesItr()) (box.Intersects(rock->GetTriBounds(t)) ? in : out).Add(t);
	FBite o; if (in.IsEmpty()) { o.Rock = rest; return o; } for (int t : out) patch->RemoveTriangle(t); for (int t : in) rest->RemoveTriangle(t); patch->CompactInPlace(); rest->CompactInPlace();
	FAxisAlignedBox3d both = patch->GetBounds(true); both.Contain(tool.GetBounds(true)); const double k = FMath::Clamp(both.MaxDim(), .01, 1e6); const FVector3d mid = both.Center();  /* FMeshBoolean asks in its own unit space */ TFastWindingTree<FDynamicMesh3> whole(&near);
	const FMeshBoolean::FCustomInsideMeshTest inRock([&whole, k, mid](const FVector3d& p, const FMeshBoolean::FCustomInsideTestContext&) { return whole.IsInside(p * k + mid, .5); }, false), inTool([](const FVector3d& p, const FMeshBoolean::FCustomInsideTestContext& c) { Brisk::Up(); return c.OptionalWindingTree->IsInside(p, .5); }, true);
	auto run = [&](FMeshBoolean::EBooleanOp op) { auto r = MakeShared<Mesh, ESPMode::ThreadSafe>(); FMeshBoolean q(&*patch, &tool, &*r, op); q.bPutResultInInputSpace = true; q.ComputeWithCustomInside(inRock, inTool); return r; };
	o.Rock = run(FMeshBoolean::EBooleanOp::Difference); { FMeshIndexMappings maps; FDynamicMeshEditor e(&*o.Rock); e.AppendMesh(&*rest, maps); } Weld(*o.Rock); if (free) { o.Free = run(FMeshBoolean::EBooleanOp::Intersect); Weld(*o.Free); } return o;
}
// A wedge of stone cannot end in a point: the thin rim crumbles off as it breaks. Fresh faces that lie close under the old surface are pushed out into a rounded lip. What sticks out was inside the rock, so nothing shows until the piece has risen.
static void Round(Mesh& m, const FDynamicMeshAABBTree3& near, double lip) {
	auto* uv = m.Attributes()->PrimaryUV(); auto* no = m.Attributes()->PrimaryNormals(); const auto* id = m.Attributes()->GetMaterialID(); auto fresh = [&](int t) { return id->GetValue(t) == 1 && (!uv->IsSetTriangle(t) || uv->GetElement(uv->GetTriangle(t).A).Y < .5f); };
	if (!OldLip) for (int go = 0; go < 2; go++) {  // the lip is only four corners of the cutter wide: where the edge ran slantwise over them, its crest jumped from one row to the next and stood as teeth and steps. Smaller triangles there first
		TArray<double> gap; gap.Init(-1, m.MaxVertexID()); auto by = [&](int v) { if (gap[v] < 0) { double q = 0; gap[v] = near.FindNearestTriangle(m.GetVertex(v), q, IMeshSpatial::FQueryOptions(lip)) < 0 ? lip * 9 : FMath::Sqrt(q); } return gap[v]; };
		TArray<int> wide; for (int e : m.EdgeIndicesItr()) { const FIndex2i t = m.GetEdgeT(e), v = m.GetEdgeV(e); if (t.B < 0 || !fresh(t.A) || !fresh(t.B) || DistanceSquared(m.GetVertex(v.A), m.GetVertex(v.B)) < FMath::Square(lip * .13)) continue; if (FMath::Min(by(v.A), by(v.B)) < lip) wide.Add(e); }
		for (int e : wide) { FDynamicMesh3::FEdgeSplitInfo done; m.SplitEdge(e, done); } }
	TArray<V3> way; way.Init(V3::ZeroVector, m.MaxVertexID()); TBitArray<> fixed(false, m.MaxVertexID()); for (int t : m.TriangleIndicesItr()) { const FIndex3i v = m.GetTriangle(t); if (fresh(t)) { const V3 n = m.GetTriNormal(t) * m.GetTriArea(t); for (int k = 0; k < 3; k++) way[v[k]] += n; } else for (int k = 0; k < 3; k++) fixed[v[k]] = true; }
	TArray<V3> to; to.SetNum(m.MaxVertexID()); for (int v : m.VertexIndicesItr()) { const V3 p = m.GetVertex(v); to[v] = p; if (fixed[v] || way[v].IsNearlyZero(1e-12)) continue; double q = 0; if (near.FindNearestTriangle(p, q, IMeshSpatial::FQueryOptions(lip)) < 0) continue; const double d = FMath::Sqrt(q) / lip; to[v] = p + way[v].GetSafeNormal() * (OldLip ? lip * FMath::Min(.45, FMath::Sqrt(FMath::Max(0., 1 - FMath::Square(1 - d))) - d) : lip * 1.75 * d * FMath::Square(1 - d) * (1 + .55 * FMath::PerlinNoise3D(p * (.73 / lip) + V3(7.3)) + .22 * FMath::PerlinNoise3D(p * (1.9 / lip) + V3(3.1))));  /* it leaves the edge at an angle, not straight up: straight up, the first row of corners stood as teeth. Uneven, as a crumbled edge is, but from noise with no beat in it: two waves of one length made a saw of it */ }
	for (int v : m.VertexIndicesItr()) m.SetVertex(v, to[v]);
	TArray<V3> sum; sum.Init(V3::ZeroVector, no->MaxElementID()); TBitArray<> old(false, no->MaxElementID()); for (int t : m.TriangleIndicesItr()) if (no->IsSetTriangle(t)) { const FIndex3i e = no->GetTriangle(t); const bool f = fresh(t); const V3 n = m.GetTriNormal(t) * m.GetTriArea(t); for (int k = 0; k < 3; k++) if (f) sum[e[k]] += n; else old[e[k]] = true; } for (int e : no->ElementIndicesItr()) if (!old[e] && !sum[e].IsNearlyZero(1e-12)) no->SetElement(e, FVector3f(sum[e].GetSafeNormal()));
}
// How deep each point of a fresh face lies under the old skin. The material draws the burnt crust from it. Faces of earlier cuts already carry theirs.
static void Depth(Mesh& m, const Mesh& was, const FDynamicMeshAABBTree3& near, double far, const FDynamicMeshAABBTree3* only = nullptr) {  // only: the old skin round this cut by itself. Asking the whole rock is slow where most of what lies near is broken face
	auto* uv = m.Attributes()->PrimaryUV(); const auto* id = m.Attributes()->GetMaterialID(); const auto* skin = was.Attributes()->GetMaterialID(); IMeshSpatial::FQueryOptions o(far, [skin](int t) { return skin->GetValue(t) == 0; }); TArray<float> d; d.Init(-1, m.MaxVertexID());
	for (int t : m.TriangleIndicesItr()) { if (id->GetValue(t) != 1 || !uv->IsSetTriangle(t)) continue; const FIndex3i e = uv->GetTriangle(t), v = m.GetTriangle(t); if (uv->GetElement(e.A).Y > .5f) continue; for (int k = 0; k < 3; k++) { if (d[v[k]] < 0) { double q = 0; d[v[k]] = (only ? only->FindNearestTriangle(m.GetVertex(v[k]), q, IMeshSpatial::FQueryOptions(far)) : near.FindNearestTriangle(m.GetVertex(v[k]), q, o)) < 0 ? far : FMath::Sqrt(q); } } uv->SetTriangle(t, FIndex3i(uv->AppendElement(FVector2f(d[v.A], 1)), uv->AppendElement(FVector2f(d[v.B], 1)), uv->AppendElement(FVector2f(d[v.C], 1)))); }
	uv->FreeUnusedElements();
}
double Stone::Within(const Cut& c, const FVector& at) { V3 p = at - (Warp(at, c.R) - at); p = at - (Warp(p, c.R) - p); double g = 0; for (const auto& f : c.Face) g = FMath::Max(g, ((p - c.Mid) | V3(f)) / FMath::Max(f.W, 1e-6)); return g; }
Source Stone::Read(UStaticMesh* s) {
	Source o; const auto& L = s->GetRenderData()->LODResources[0]; const auto& vb = L.VertexBuffers; const int n = L.GetNumVertices(); o.P.SetNum(n); o.N.SetNum(n); o.UV.SetNum(n); for (int i = 0; i < n; i++) { o.P[i] = vb.PositionVertexBuffer.VertexPosition(i); o.N[i] = FVector3f(FVector4f(vb.StaticMeshVertexBuffer.VertexTangentZ(i))); o.UV[i] = vb.StaticMeshVertexBuffer.GetVertexUV(i, 0); }
	L.IndexBuffer.GetCopy(o.I); return o;
}
Ptr Stone::Base(const Source& s) {
	auto m = MakeShared<Mesh, ESPMode::ThreadSafe>(); m->EnableAttributes(); m->Attributes()->EnableMaterialID(); auto* no = m->Attributes()->PrimaryNormals(); auto* uv = m->Attributes()->PrimaryUV(); TMap<FIntVector, int> at; TArray<int> v; v.SetNum(s.P.Num()); at.Reserve(s.P.Num());
	double big = 0; for (auto& p : s.P) big = FMath::Max(big, double(p.GetAbsMax())); const double k = 4e5 / FMath::Max(big, 1e-6); for (int i = 0; i < s.P.Num(); i++) { const FIntVector h(FMath::RoundToInt(s.P[i].X * k), FMath::RoundToInt(s.P[i].Y * k), FMath::RoundToInt(s.P[i].Z * k)); if (int* w = at.Find(h)) v[i] = *w; else { v[i] = m->AppendVertex(FVector3d(s.P[i])); at.Add(h, v[i]); } no->AppendElement(s.N[i]); uv->AppendElement(s.UV[i]); }
	for (int i = 0; i + 2 < s.I.Num(); i += 3) { const int a = s.I[i], b = s.I[i + 1], c = s.I[i + 2]; if (v[a] == v[b] || v[b] == v[c] || v[a] == v[c]) continue; const int t = m->AppendTriangle(v[a], v[b], v[c]); if (t < 0) continue; no->SetTriangle(t, FIndex3i(a, b, c)); uv->SetTriangle(t, FIndex3i(a, b, c)); m->Attributes()->GetMaterialID()->SetValue(t, 0); }
	no->FreeUnusedElements(); uv->FreeUnusedElements(); return m;
}
Ptr Stone::Hollow(const Ptr& rock, const TArray<Cut>& old) { Ptr r = rock; if (old.IsEmpty()) return r; const FDynamicMeshAABBTree3 near(&*rock); for (const auto& c : old) { FDynamicMeshAABBTree3 now(&*r); r = Bite(r, *Solid(c.Mid, c.Face, c.R, 26), now, false).Rock; } Depth(*r, *rock, near, old[0].R * .4); return r; }
static double StageMs[4], StageCpu[4], StageOne[4]; static std::atomic<int64> JobUs[5]; static bool bStages = false;  /* only the test turns this on */
static void Lap(int i) { static double w = 0; static clock_t k = 0; if (!bStages) return; const double n = FPlatformTime::Seconds(); const clock_t m = clock(); if (i >= 0) { StageOne[i] = (n - w) * 1000; StageMs[i] += (n - w) * 1000; StageCpu[i] += double(m - k) * 1000 / CLOCKS_PER_SEC; } w = n; k = m; }
static TArray<Bit> Keep(Ptr m, const V3& s, double least) {  /* a loose stone, about its own middle */ TArray<Bit> out; Bit b; b.M = m; if (b.M->TriangleCount() < 12) return out; V3 mid = V3::ZeroVector; double w = 0; for (int t : b.M->TriangleIndicesItr()) { FVector3d p, q, r; b.M->GetTriVertices(t, p, q, r); const double a = ((p - s).Cross(q - s)).Dot(r - s) / 6; w += a; mid += (p + q + r + s) / 4 * a; } if (FMath::Abs(w) < least) return out; b.Mid = mid / w; b.Volume = FMath::Abs(w);
		for (int v : b.M->VertexIndicesItr()) { const V3 p = b.M->GetVertex(v) - b.Mid; b.M->SetVertex(v, p); b.Size = FMath::Max(b.Size, p.Size()); } for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) for (int z = -1; z < 2; z++) if (x || y || z) { const V3 d = V3(x, y, z); double best = -1e18; V3 h; for (int v : b.M->VertexIndicesItr()) { const V3 p = b.M->GetVertex(v); if ((p | d) > best) { best = p | d; h = p; } } b.Hull.AddUnique(h); }
 // Shape consumes Display. Keep M intact for the gripper, which can
 // start another cut as soon as the loose piece comes within reach.
 b.Display = MakeShared<Mesh, ESPMode::ThreadSafe>(*b.M);
 out.Add(MoveTemp(b));
 return out;
}
Crumbs Stone::Crumble(const Ptr& whole, double R, const V3& grip, int lumps, double r, uint32 seed) {
	Crumbs o; if (!whole || whole->TriangleCount() < 20) return o; FDynamicMeshAABBTree3 near(&*whole); TFastWindingTree<FDynamicMesh3> in(&near); FRandomStream q(seed); struct FSite { V3 P; bool Small; }; TArray<FSite> at; { TArray<V3> spot; const double g = r * 1.86; const V3 turn = q.VRand(); const FQuat Q(turn, q.FRandRange(0, 3)); const int n = 5;
		for (int x = -n; x <= n; x++) for (int y = -n; y <= n; y++) for (int z = -n; z <= n; z++) { const V3 p = grip + Q.RotateVector(V3(x + .5 * ((y + z) & 1), y * .87, z * .82) * g) + q.VRand() * r * .22; if (in.IsInside(p, .5)) spot.Add(p); }
		spot.Sort([&](const V3& a, const V3& b) { return V3::DistSquared(a, grip) < V3::DistSquared(b, grip); }); for (int k = 0; k < FMath::Min(lumps, spot.Num()); k++) at.Add({spot[k], true}); }
	const int small = at.Num(); { TArray<V3> spot; const FAxisAlignedBox3d box = whole->GetBounds(true); for (int k = 0; k < 400 && spot.Num() < 70; k++) { const V3 p(q.FRandRange(box.Min.X, box.Max.X), q.FRandRange(box.Min.Y, box.Max.Y), q.FRandRange(box.Min.Z, box.Max.Z)); if (in.IsInside(p, .5)) spot.Add(p); } for (int k = 0; k < 6; k++) { double best = r * 1.5; int w = -1; for (int j = 0; j < spot.Num(); j++) { double d = 1e18; for (const auto& a : at) d = FMath::Min(d, V3::Dist(a.P, spot[j]) * (a.Small ? 1.4 : 1.)); if (d > best) { best = d; w = j; } } if (w < 0) break; at.Add({spot[w], false}); } }  /* each large one as far from the others as it can be */
	for (int i = 0; i < at.Num(); i++) { TArray<FVector4> f; for (int j = 0; j < at.Num(); j++) if (j != i) { const V3 d = at[j].P - at[i].P; const double D = d.Size(); if (D < 1e-6) continue; f.Add(FVector4(d / D, at[i].Small == at[j].Small ? D / 2 : at[i].Small ? FMath::Min(D / 2, r * 1.1) : D - FMath::Min(D / 2, r * 1.1))); } for (const V3& a : {V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)}) { f.Add(FVector4(a, R * 3)); f.Add(FVector4(-a, R * 3)); }
		const Ptr one = Bite(whole, *Solid(at[i].P, f, at[i].Small ? R * .5 : R, at[i].Small ? 11 : 20), near, true, &in).Free; if (!one) continue; TArray<Bit> got = Keep(one, at[i].P, r * r * r * .08); if (i < small) o.Lumps += got.Num(); o.Bits.Append(MoveTemp(got)); }
	return o;
}
struct FWork {  // what every piece of one cut asks, worked out once
	Ptr Rock, Free; Cut C; FDynamicMeshAABBTree3 Near; TUniquePtr<FDynamicSubmesh3> Crust; TUniquePtr<FDynamicMeshAABBTree3> Skin, NearFree; TUniquePtr<TFastWindingTree<FDynamicMesh3>> InFree; FWork(const Ptr& rock, const Cut& c) : Rock(rock), C(c), Near(&*rock) {} };
static TArray<Bit> Piece(const FWork& W, int k, int i) {  // no piece needs another, so they are all shaped at once
	const Brisk pace; const Cut& c = W.C; TArray<Bit> made;
		const V3 s = c.Part[k][i]; TArray<FVector4> f; for (int j = 0; j < c.Part[k].Num(); j++) if (j != i) { const V3 d = c.Part[k][j] - s; f.Add(FVector4(d.GetSafeNormal(), d.Size() / 2)); } for (const V3& a : {V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)}) { f.Add(FVector4(a, c.R * 3)); f.Add(FVector4(-a, c.R * 3)); }
		TArray<Ptr> got; double w0 = FPlatformTime::Seconds(); auto took = [&w0](int j) { const double n = FPlatformTime::Seconds(); JobUs[j] += int64((n - w0) * 1e6); w0 = n; }; const Ptr cell = Solid(s, f, c.R, k ? 20 : 26); took(0);
		if (OldCut) got.Add(Do(*W.Free, *cell, FMeshBoolean::EBooleanOp::Intersect)); else if (const Ptr one = Bite(W.Free, *cell, *W.NearFree, true, W.InFree.Get()).Free) got.Add(one); took(1);
		if (c.Blunt && !k) for (int g = 0; g < got.Num() && got.Num() < 4; g++) { const Ptr whole = got[g]; if (whole->TriangleCount() < 60 || Solidity(*whole) > .56) continue;  /* a hook snaps where it bends */
			V3 mid = V3::ZeroVector, x, y; double w = 0; for (int t : whole->TriangleIndicesItr()) { const double q = whole->GetTriArea(t); mid += whole->GetTriCentroid(t) * q; w += q; } mid /= FMath::Max(w, 1e-9); c.Out.FindBestAxisVectors(x, y); V3 way = x; double wide = 0; for (int e = 0; e < 8; e++) { const V3 a = x * FMath::Cos(e * PI / 8) + y * FMath::Sin(e * PI / 8); double lo = 1e18, hi = -1e18; for (int v : whole->VertexIndicesItr()) { const double q = whole->GetVertex(v) | a; lo = FMath::Min(lo, q); hi = FMath::Max(hi, q); } if (hi - lo > wide) { wide = hi - lo; way = a; } }
			TArray<FVector4> half; half.Add(FVector4(way, c.R * .02)); for (const V3& a : {V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)}) { half.Add(FVector4(a, c.R * 3)); half.Add(FVector4(-a, c.R * 3)); } const Ptr blade = Solid(mid, half, c.R, 26); Ptr a, b; if (OldCut) { a = Do(*whole, *blade, FMeshBoolean::EBooleanOp::Intersect); b = Do(*whole, *blade, FMeshBoolean::EBooleanOp::Difference); } else { FDynamicMeshAABBTree3 nearIt(&*whole); const FBite both = Bite(whole, *blade, nearIt, true); a = both.Free; b = both.Rock; if (!a || !b) continue; } if (a->TriangleCount() < 12 || b->TriangleCount() < 12) continue; got[g] = a; got.Add(b); }
		took(4); for (const Ptr& m : got) { if (c.Blunt) Round(*m, W.Near, c.R * .17); Depth(*m, *W.Rock, W.Near, c.R * .4, W.Skin.Get()); took(2); made.Append(Keep(m, s, c.R * c.R * c.R * .004)); took(3); }
	return made;
}
Result Stone::Split(const Ptr& rock, const Cut& c, TSharedPtr<Late, ESPMode::ThreadSafe> rest) {
	Lap(-1); for (auto& j : JobUs) j = 0;
	const double t0 = FPlatformTime::Seconds(); Result o; const auto W = MakeShared<FWork, ESPMode::ThreadSafe>(rock, c); auto& near = W->Near; const Ptr tool = Solid(c.Mid, c.Face, c.R, 40); const FBite bite = Bite(rock, *tool, near, true); o.Rock = bite.Rock; const Ptr free = bite.Free; if (!free) return o; W->Free = free; Lap(0); if (!OldCut) { FAxisAlignedBox3d box = tool->GetBounds(true); box.Expand(c.R * .42); const auto* kind = rock->Attributes()->GetMaterialID(); TArray<int> old; for (int t : rock->TriangleIndicesItr()) if (kind->GetValue(t) == 0 && box.Intersects(rock->GetTriBounds(t))) old.Add(t); if (old.Num()) { W->Crust = MakeUnique<FDynamicSubmesh3>(&*rock, old, 0, false); W->Skin = MakeUnique<FDynamicMeshAABBTree3>(&W->Crust->GetSubmesh()); } }
	Depth(*o.Rock, *rock, near, c.R * .4, W->Skin.Get()); Lap(1);
	auto keep = [&](Ptr m, const V3& s, double least) { return Keep(m, s, c.R * c.R * c.R * least); };
	if (!OldCut) { W->NearFree = MakeUnique<FDynamicMeshAABBTree3>(&*free); W->InFree = MakeUnique<TFastWindingTree<FDynamicMesh3>>(W->NearFree.Get()); }
	// Leave workers for rendering while the outcome is unknown. Keep fragment order stable.
	auto shape = [](const FWork& w, int k, const Late* pending = nullptr) {
		TArray<TArray<Bit>> made;
		made.SetNum(w.C.Part[k].Num());
		const int lanes = pending ? FMath::Min(2, made.Num()) : made.Num();
		ParallelFor(lanes, [&](int lane) {
			for (int i = lane; i < made.Num(); i += lanes) {
				if (pending && pending->Cancelled.load(std::memory_order_relaxed)) break;
				made[i] = Piece(w, k, i);
			}
		}, EParallelForFlags::Unbalanced);
		TArray<Bit> all;
		for (auto& m : made) all.Append(MoveTemp(m));
		return all;
	};
	o.Bits[0] = shape(*W, 0);
	if (rest) {
		rest->Bits = Quiet([W, rest, shape] {
			return shape(*W, 1, rest->Speculative ? rest.Get() : nullptr);
		}, LowLevelTasks::ETaskPriority::BackgroundNormal);
	} else o.Bits[1] = shape(*W, 1);
	Lap(2); FMeshConnectedComponents cc(&*o.Rock); cc.FindConnectedTriangles(); if (cc.Num() > 1) {  // rock the cut has left hanging on nothing drifts off with the rest
		int big = 0; for (int j = 1; j < cc.Num(); j++) if (cc[j].Indices.Num() > cc[big].Indices.Num()) big = j; TSet<int> gone;
		for (int j = 0; j < cc.Num(); j++) { if (j == big) continue; const TSet<int> mine(cc[j].Indices); auto m = MakeShared<Mesh, ESPMode::ThreadSafe>(*o.Rock); TArray<int> others; for (int t : m->TriangleIndicesItr()) if (!mine.Contains(t)) others.Add(t); for (int t : others) m->RemoveTriangle(t); m->CompactInPlace(); const V3 at = m->VertexCount() ? V3(m->GetVertex(0)) : V3::ZeroVector; auto two = MakeShared<Mesh, ESPMode::ThreadSafe>(*m); o.Bits[0].Append(keep(m, at, .0008)); o.Bits[1].Append(keep(two, at, .0008)); gone.Append(mine); }
		for (int t : gone) o.Rock->RemoveTriangle(t); o.Rock->CompactInPlace(); }
	for (int k = 0; k < 2; k++) o.Bits[k].Sort([](const Bit& a, const Bit& b) { return a.Volume > b.Volume; }); Lap(3); o.Ms = (FPlatformTime::Seconds() - t0) * 1000; return o;
}
Stone::Job Stone::Begin(const Ptr& rock, const Cut& c, bool speculative) { Job j; j.Rest = MakeShared<Late, ESPMode::ThreadSafe>(); j.Rest->Speculative = speculative; j.First = Quiet([rock, c, rest = j.Rest] { auto cut = Split(rock, c, rest);
  if (cut.Rock && cut.Rock->TriangleCount() > 1000)
   cut.Display = MakeShared<Mesh, ESPMode::ThreadSafe>(*cut.Rock);
  return cut; }); return j; }
Result Stone::Job::Get(bool burst) { Result o = First.Get(); if (burst && Rest && Rest->Bits.IsValid()) { o.Bits[1].Append(Rest->Bits.Get()); o.Bits[1].Sort([](const Bit& a, const Bit& b) { return a.Volume > b.Volume; }); } return o; }
#if !UE_BUILD_SHIPPING
#include "Async/ParallelFor.h"
#include "HAL/IConsoleManager.h"
// ob.EdgeTest [cuts]: how much of a freed piece, and of the rock around its hole, is thinner than a hand's breadth. Mode 0 is the old cutter, 1 fitted to the ground, 2 with a blunt lip as well
static FAutoConsoleCommand EdgeTest(TEXT("ob.EdgeTest"), TEXT("Measure thin edges for each way of cutting"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& a) {
	const int cuts = a.Num() > 0 ? FCString::Atoi(*a[0]) : 5; const TCHAR* names[] = {TEXT("rubble_a"), TEXT("monolith"), TEXT("ice"), TEXT("metal"), TEXT("hollow")}; Ptr base[5]; double unit[5]; for (int i = 0; i < 5; i++) { auto* sm = LoadObject<UStaticMesh>(nullptr, *(FString(TEXT("/Game/Meshes/rock_")) + names[i])); if (!sm) return; base[i] = Base(Read(sm)); unit[i] = 1200 / sm->GetBounds().SphereRadius * 1.12; }
	auto thin = [](const Mesh& m, double less, TFunctionRef<bool(const V3&)> in) { const FDynamicMeshAABBTree3 tree(&m); double all = 0, bad = 0; for (int t : m.TriangleIndicesItr()) { const V3 c = m.GetTriCentroid(t), n = m.GetTriNormal(t); if (!in(c)) continue; const double w = m.GetTriArea(t); all += w; double d = 0; int hit = 0; FVector3d bc; IMeshSpatial::FQueryOptions o(less, [t](int k) { return k != t; }); if (tree.FindNearestHitTriangle(FRay3d(c - n * less * .02, -n), d, hit, bc, o)) bad += w; } return all > 0 ? 100 * bad / all : 0.; };
	TArray<FString> say; say.SetNum(15); ParallelFor(15, [&](int job) {
		const int k = job % 5, mode = job / 5; Ptr r = base[k]; FRandomStream q(91 + k); double piece = 0, rock = 0, flat = 0, vol = 0, ms = 0; int n = 0, none = 0, open = 0;
		for (int i = 0; i < cuts; i++) { const FDynamicMeshAABBTree3 tree(&*r); const V3 d = i % 2 ? (V3(1, .2, .1) + q.VRand() * .35).GetSafeNormal() : q.VRand(); const FRay3d ray(d * 7500 / unit[k], -d); const int t = tree.FindNearestHitTriangle(ray); const double R = q.FRandRange(225, 275) / unit[k]; const uint32 seed = q.GetUnsignedInt(); if (t < 0) continue; const V3 at = r->GetTriCentroid(t); V3 N = r->GetTriNormal(t); if ((N | d) < 0) N = d;
			Cut c(at, N * .75 + at.GetSafeNormal() * .5, R, seed); c.Blunt = mode == 2;
			if (mode > 0) Fit(c, [&](const V3& from, const V3& dir, V3& hit) { double far = 0; int w = 0; FVector3d bc; if (!tree.FindNearestHitTriangle(FRay3d(from, dir), far, w, bc)) return false; hit = from + dir * far; return true; });
			const Result o = Split(r, c); ms += o.Ms; if (o.Bits[0].IsEmpty()) { none++; continue; } const Bit& b = o.Bits[0][0]; n++; piece += thin(*b.M, R * .09, [](const V3&) { return true; }); rock += thin(*o.Rock, R * .09, [&](const V3& p) { return V3::DistSquared(p, at) < R * R * 1.7; }); V3 lo(1e18), hi(-1e18); V3 x, y; c.Out.FindBestAxisVectors(x, y); for (int v : b.M->VertexIndicesItr()) { const V3 p = b.M->GetVertex(v); const V3 l(p | x, p | y, p | c.Out); lo = lo.ComponentMin(l); hi = hi.ComponentMax(l); } flat += (hi.Z - lo.Z) / FMath::Max(hi.X - lo.X, hi.Y - lo.Y); vol += b.Volume / (R * R * R); open += !o.Rock->IsClosed() || !b.M->IsClosed(); r = o.Rock; }
		const double z = FMath::Max(1, n); say[job] = FString::Printf(TEXT("EDGETEST %s mode %d: %d cuts, thin %.1f%% of the piece, %.1f%% of the rock beside it, height over width %.2f, volume %.2f, none %d, slits %d, %.0f ms"), names[k], mode, n, piece / z, rock / z, flat / z, vol / z, none, open, ms / z); });
	for (const auto& s : say) UE_LOG(LogTemp, Display, TEXT("%s"), *s); UE_LOG(LogTemp, Display, TEXT("EDGETEST done"));
}));
#endif
#if !UE_BUILD_SHIPPING
#include "HAL/IConsoleManager.h"
// ob.CutTest [chains] [cuts]: every shape, cut again and again from random sides, the way a long shift would. Says what failed and how long it took
static FAutoConsoleCommand CutTest(TEXT("ob.CutTest"), TEXT("Cut every rock shape many times and check each result"), FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& a) {
	const int chains = a.Num() > 0 ? FCString::Atoi(*a[0]) : 2, cuts = a.Num() > 1 ? FCString::Atoi(*a[1]) : 8; auto vol = [](const Mesh& m) { double w = 0; for (int t : m.TriangleIndicesItr()) { FVector3d p, q, r; m.GetTriVertices(t, p, q, r); w += p.Cross(q).Dot(r) / 6; } return FMath::Abs(w); }; auto open = [](const Mesh& m) { int n = 0; for (int e : m.EdgeIndicesItr()) n += m.IsBoundaryEdge(e); return n; };
	TArray<double> All; for (const TCHAR* n : {TEXT("rubble_a"), TEXT("rubble_b"), TEXT("monolith"), TEXT("ice"), TEXT("metal"), TEXT("spinner"), TEXT("hollow")}) { if (a.Num() > 2 && a[2] != n) continue;
		auto* sm = LoadObject<UStaticMesh>(nullptr, *(FString(TEXT("/Game/Meshes/rock_")) + n)); if (!sm) { UE_LOG(LogTemp, Error, TEXT("CUTTEST %s missing"), n); continue; } const Ptr base = Base(Read(sm)); const double unit = 1200 / sm->GetBounds().SphereRadius * 1.12; TArray<double> ms; int empty = 0, born = 0, torn = 0, before = 0, holed = 0, lost = 0, stray = 0, bare = 0, most = 0; FRandomStream q(77);
		bStages = true; for (int i = 0; i < 4; i++) StageMs[i] = StageCpu[i] = 0;
		for (int c = 0; c < chains; c++) { Ptr r = base; before = open(*base); for (int k = 0; k < cuts; k++) {
			const FDynamicMeshAABBTree3 tree(&*r); const V3 d = q.VRand(); const FRay3d ray(d * 5000 / unit * 1.5, -d); const int t = tree.FindNearestHitTriangle(ray); if (t < 0) { lost++; continue; } FVector3d A, B, C; r->GetTriVertices(t, A, B, C); FVector3d N = r->GetTriNormal(t); if (N.Dot(d) < 0) N = d;
			Cut cut((A + B + C) / 3, V3(N) * .75 + V3((A + B + C) / 3).GetSafeNormal() * .5, q.FRandRange(225, 275) / unit, q.GetUnsignedInt()); Fit(cut, [&](const V3& from, const V3& dir, V3& hit) { double far = 0; int w = 0; FVector3d bc; if (!tree.FindNearestHitTriangle(FRay3d(from, dir), far, w, bc)) return false; hit = from + dir * far; return true; }); const Result o = Split(r, cut); ms.Add(o.Ms); const double was = vol(*r), now = vol(*o.Rock); double got[2] = {0, 0}; for (int b = 0; b < 2; b++) for (const auto& x : o.Bits[b]) got[b] += x.Volume; const int gap = open(*o.Rock); int gb = 0; for (const auto& x : o.Bits[0]) gb += open(*x.M);
			FMeshConnectedComponents cc(&*o.Rock); cc.FindConnectedTriangles(); int nb = 0; auto* uv = o.Rock->Attributes()->PrimaryUV(); for (int f : o.Rock->TriangleIndicesItr()) if (o.Rock->Attributes()->GetMaterialID()->GetValue(f) == 1 && uv->IsSetTriangle(f) && uv->GetElement(uv->GetTriangle(f).A).Y < .5f) nb++;
			for (const auto& x : o.Bits[1]) gb += open(*x.M); if (gap > before) { born++; UE_LOG(LogTemp, Display, TEXT("CUTTEST %s cut %d: a new hole in the rock, %d open edges, %d before"), n, k, gap, before); } torn += gb > 0; before = gap; if (!OldCut && gb > 0) for (int b = 0; b < 2; b++) for (const auto& x : o.Bits[b]) if (!x.M->IsClosed()) { FMeshBoundaryLoops L(&*x.M); FString sizes; for (const auto& edge : L.Loops) sizes += FString::Printf(TEXT(" %d"), edge.Vertices.Num()); UE_LOG(LogTemp, Display, TEXT("CUTTEST %s cut %d: torn piece of set %d, %d triangles, loops%s, spans %d, failed %d"), n, k, b, x.M->TriangleCount(), *sizes, L.Spans.Num(), int(L.bFellBackToSpansOnFailure)); }
			if (o.Ms > 900) { double load[3] = {0, 0, 0}; getloadavg(load, 3); UE_LOG(LogTemp, Display, TEXT("CUTTEST slow %s cut %d: %.0f ms | bite %.0f crust %.0f pieces %.0f loose %.0f | work in the pieces, all threads: shape %lld cut %lld snap %lld crust %lld weigh %lld | load %.0f"), n, k, o.Ms, StageOne[0], StageOne[1], StageOne[2], StageOne[3], JobUs[0].load() / 1000, JobUs[1].load() / 1000, JobUs[4].load() / 1000, JobUs[2].load() / 1000, JobUs[3].load() / 1000, load[0]); }
			empty += o.Bits[0].IsEmpty(); holed += gap > 0 || gb > 0; stray += cc.Num() > 1; bare += nb > 0; most = FMath::Max(most, o.Rock->TriangleCount()); if (o.Bits[0].IsEmpty() || gap || gb || cc.Num() > 1 || FMath::Abs(was - now - got[0]) > was * .004) UE_LOG(LogTemp, Display, TEXT("CUTTEST %s chain %d cut %d: %d and %d pieces, open edges %d rock %d piece, %d loose parts, taken %.2f of a full piece, missing %.2f"), n, c, k, o.Bits[0].Num(), o.Bits[1].Num(), gap, gb, cc.Num() - 1, got[0] / (cut.R * cut.R * cut.R), (was - now - got[0]) / (cut.R * cut.R * cut.R)); r = o.Rock; } }
		bStages = false; { const double q1 = FMath::Max(1, ms.Num()); UE_LOG(LogTemp, Display, TEXT("CUTTEST %s stages, wall/cpu ms a cut: bite %.0f/%.0f, crust %.0f/%.0f, pieces %.0f/%.0f, loose %.0f/%.0f"), n, StageMs[0] / q1, StageCpu[0] / q1, StageMs[1] / q1, StageCpu[1] / q1, StageMs[2] / q1, StageCpu[2] / q1, StageMs[3] / q1, StageCpu[3] / q1); }
		All.Append(ms); ms.Sort(); UE_LOG(LogTemp, Display, TEXT("CUTTEST %s: %d cuts, median %.0f ms, worst %.0f ms, up to %d triangles | empty %d, new holes %d, pieces torn %d, open edges %d, stray islands %d, no crust %d, ray missed %d"), n, ms.Num(), ms.Num() ? ms[ms.Num() / 2] : 0., ms.Num() ? ms.Last() : 0., most, empty, born, torn, holed, stray, bare, lost); }
	{ double load[3] = {0, 0, 0}; getloadavg(load, 3); All.Sort(); int slow = 0; for (double m : All) slow += m > 1000; UE_LOG(LogTemp, Display, TEXT("CUTTEST ALL %s: %d cuts, median %.0f ms, 95th %.0f ms, worst %.0f ms, %d over 1 s | load %.0f"), OldCut ? TEXT("old") : TEXT("new"), All.Num(), All.Num() ? All[All.Num() / 2] : 0., All.Num() ? All[All.Num() * 95 / 100] : 0., All.Num() ? All.Last() : 0., slow, load[0]); }
	UE_LOG(LogTemp, Display, TEXT("CUTTEST done"));
}));
#endif
