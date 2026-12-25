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
#include "Spatial/FastWinding.h"
#include "StaticMeshResources.h"
using namespace UE::Geometry; using V3 = FVector; using namespace Stone;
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
	TArray<FVector3d> p; for (int v : m.VertexIndicesItr()) p.Add(m.GetVertex(v)); FConvexHull3d h; if (p.Num() < 8 || !h.Solve(p.Num(), [&p](int32 i) { return p[i]; })) return 1; const FVector3d o = p[0]; double all = 0, own = 0; for (const FIndex3i& t : h.GetTriangles()) all += (p[t.A] - o).Dot((p[t.B] - o).Cross(p[t.C] - o)); for (int t : m.TriangleIndicesItr()) { FVector3d a, b, c; m.GetTriVertices(t, a, b, c); own += (a - o).Dot((b - o).Cross(c - o)); }
	return FMath::Abs(all) > 1e-12 ? FMath::Abs(own / all) : 1;
}
static void Seal(Mesh& m) {  // slivers the cutter drops on the seam leave slits with three or four sides: a patch takes the look of what lies beside it
	if (m.IsClosed()) return; FMeshBoundaryLoops L(&m); auto* no = m.Attributes()->PrimaryNormals(); auto* uv = m.Attributes()->PrimaryUV(); auto* id = m.Attributes()->GetMaterialID();
	for (const auto& l : L.Loops) {
		const int n = l.Vertices.Num(); if (n < 3 || n > 160) continue; TMap<int, int> N, U; int mat = 1; for (int e : l.Edges) { const int t = m.GetEdgeT(e).A; const FIndex3i v = m.GetTriangle(t); mat = id->GetValue(t); if (!no->IsSetTriangle(t) || !uv->IsSetTriangle(t)) continue; const FIndex3i a = no->GetTriangle(t), b = uv->GetTriangle(t); for (int k = 0; k < 3; k++) { N.Add(v[k], a[k]); U.Add(v[k], b[k]); } }
		const FIndex2i o = m.GetOrientedBoundaryEdgeV(l.Edges[0]); const int at = l.Vertices.Find(o.A); const bool along = at >= 0 && l.Vertices[(at + 1) % n] == o.B;
		for (int k = 1; k + 1 < n; k++) { const int a = l.Vertices[0], b = l.Vertices[along ? k + 1 : k], c = l.Vertices[along ? k : k + 1]; const int t = m.AppendTriangle(a, b, c); if (t < 0) continue; id->SetValue(t, mat); if (N.Contains(a) && N.Contains(b) && N.Contains(c)) { no->SetTriangle(t, FIndex3i(N[a], N[b], N[c])); uv->SetTriangle(t, FIndex3i(U[a], U[b], U[c])); } } }
}
static void Weld(Mesh& m) {
	for (double t : {.02, .2, 1.}) { if (m.IsClosed()) break; FMergeCoincidentMeshEdges w(&m); w.MergeVertexTolerance = t; w.MergeSearchTolerance = t * 2; w.OnlyUniquePairs = false; w.Apply(); } Seal(m);  // hairline gaps left along the cut add up over a shift: close them, a centimetre at most
	m.CompactInPlace(); }
static Ptr Do(const Mesh& a, const Mesh& b, FMeshBoolean::EBooleanOp op) { auto r = MakeShared<Mesh, ESPMode::ThreadSafe>(); FMeshBoolean q(&a, &b, &*r, op); q.bPutResultInInputSpace = true; q.Compute(); Weld(*r); return r; }
// Cuts only the patch of rock round the tool and puts the rest back untouched: a cut costs what the cut is worth, not what the whole rock is. Inside and outside are still asked of the whole rock.
struct FBite { Ptr Rock, Free; };
static FBite Bite(const Ptr& rock, const Mesh& tool, FDynamicMeshAABBTree3& near, bool free) {
	FAxisAlignedBox3d box = tool.GetBounds(true); box.Expand(box.MaxDim() * .02); auto patch = MakeShared<Mesh, ESPMode::ThreadSafe>(*rock); auto rest = MakeShared<Mesh, ESPMode::ThreadSafe>(*rock); TArray<int> in, out; for (int t : rock->TriangleIndicesItr()) (box.Intersects(rock->GetTriBounds(t)) ? in : out).Add(t);
	FBite o; if (in.IsEmpty()) { o.Rock = rest; return o; } for (int t : out) patch->RemoveTriangle(t); for (int t : in) rest->RemoveTriangle(t); patch->CompactInPlace(); rest->CompactInPlace();
	FAxisAlignedBox3d both = patch->GetBounds(true); both.Contain(tool.GetBounds(true)); const double k = FMath::Clamp(both.MaxDim(), .01, 1e6); const FVector3d mid = both.Center();  /* FMeshBoolean asks in its own unit space */ TFastWindingTree<FDynamicMesh3> whole(&near);
	const FMeshBoolean::FCustomInsideMeshTest inRock([&whole, k, mid](const FVector3d& p, const FMeshBoolean::FCustomInsideTestContext&) { return whole.IsInside(p * k + mid, .5); }, false), inTool([](const FVector3d& p, const FMeshBoolean::FCustomInsideTestContext& c) { return c.OptionalWindingTree->IsInside(p, .5); }, true);
	auto run = [&](FMeshBoolean::EBooleanOp op) { auto r = MakeShared<Mesh, ESPMode::ThreadSafe>(); FMeshBoolean q(&*patch, &tool, &*r, op); q.bPutResultInInputSpace = true; q.ComputeWithCustomInside(inRock, inTool); return r; };
	o.Rock = run(FMeshBoolean::EBooleanOp::Difference); { FMeshIndexMappings maps; FDynamicMeshEditor e(&*o.Rock); e.AppendMesh(&*rest, maps); } Weld(*o.Rock); if (free) { o.Free = run(FMeshBoolean::EBooleanOp::Intersect); Weld(*o.Free); } return o;
}
// A wedge of stone cannot end in a point: the thin rim crumbles off as it breaks. Fresh faces that lie close under the old surface are pushed out into a rounded lip. What sticks out was inside the rock, so nothing shows until the piece has risen.
static void Round(Mesh& m, const FDynamicMeshAABBTree3& near, double lip) {
	auto* uv = m.Attributes()->PrimaryUV(); auto* no = m.Attributes()->PrimaryNormals(); const auto* id = m.Attributes()->GetMaterialID(); auto fresh = [&](int t) { return id->GetValue(t) == 1 && (!uv->IsSetTriangle(t) || uv->GetElement(uv->GetTriangle(t).A).Y < .5f); };
	TArray<V3> way; way.Init(V3::ZeroVector, m.MaxVertexID()); TBitArray<> fixed(false, m.MaxVertexID()); for (int t : m.TriangleIndicesItr()) { const FIndex3i v = m.GetTriangle(t); if (fresh(t)) { const V3 n = m.GetTriNormal(t) * m.GetTriArea(t); for (int k = 0; k < 3; k++) way[v[k]] += n; } else for (int k = 0; k < 3; k++) fixed[v[k]] = true; }
	TArray<V3> to; to.SetNum(m.MaxVertexID()); for (int v : m.VertexIndicesItr()) { const V3 p = m.GetVertex(v); to[v] = p; if (fixed[v] || way[v].IsNearlyZero(1e-12)) continue; double q = 0; if (near.FindNearestTriangle(p, q, IMeshSpatial::FQueryOptions(lip)) < 0) continue; const double d = FMath::Sqrt(q) / lip; to[v] = p + way[v].GetSafeNormal() * lip * FMath::Min(.45, FMath::Sqrt(FMath::Max(0., 1 - FMath::Square(1 - d))) - d); }
	for (int v : m.VertexIndicesItr()) m.SetVertex(v, to[v]);
	TArray<V3> sum; sum.Init(V3::ZeroVector, no->MaxElementID()); TBitArray<> old(false, no->MaxElementID()); for (int t : m.TriangleIndicesItr()) if (no->IsSetTriangle(t)) { const FIndex3i e = no->GetTriangle(t); const bool f = fresh(t); const V3 n = m.GetTriNormal(t) * m.GetTriArea(t); for (int k = 0; k < 3; k++) if (f) sum[e[k]] += n; else old[e[k]] = true; } for (int e : no->ElementIndicesItr()) if (!old[e] && !sum[e].IsNearlyZero(1e-12)) no->SetElement(e, FVector3f(sum[e].GetSafeNormal()));
}
// How deep each point of a fresh face lies under the old skin. The material draws the burnt crust from it. Faces of earlier cuts already carry theirs.
static void Depth(Mesh& m, const Mesh& was, const FDynamicMeshAABBTree3& near, double far) {
	auto* uv = m.Attributes()->PrimaryUV(); const auto* id = m.Attributes()->GetMaterialID(); const auto* skin = was.Attributes()->GetMaterialID(); IMeshSpatial::FQueryOptions o(far, [skin](int t) { return skin->GetValue(t) == 0; }); TArray<float> d; d.Init(-1, m.MaxVertexID());
	for (int t : m.TriangleIndicesItr()) { if (id->GetValue(t) != 1 || !uv->IsSetTriangle(t)) continue; const FIndex3i e = uv->GetTriangle(t), v = m.GetTriangle(t); if (uv->GetElement(e.A).Y > .5f) continue; for (int k = 0; k < 3; k++) { if (d[v[k]] < 0) { double q = 0; d[v[k]] = near.FindNearestTriangle(m.GetVertex(v[k]), q, o) < 0 ? far : FMath::Sqrt(q); } } uv->SetTriangle(t, FIndex3i(uv->AppendElement(FVector2f(d[v.A], 1)), uv->AppendElement(FVector2f(d[v.B], 1)), uv->AppendElement(FVector2f(d[v.C], 1)))); }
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
static double StageMs[4], StageCpu[4]; static bool bStages = false;  /* only the test turns this on */
static void Lap(int i) { static double w = 0; static clock_t k = 0; if (!bStages) return; const double n = FPlatformTime::Seconds(); const clock_t m = clock(); if (i >= 0) { StageMs[i] += (n - w) * 1000; StageCpu[i] += double(m - k) * 1000 / CLOCKS_PER_SEC; } w = n; k = m; }
Result Stone::Split(const Ptr& rock, const Cut& c) {
	Lap(-1);
	const double t0 = FPlatformTime::Seconds(); Result o; const Ptr tool = Solid(c.Mid, c.Face, c.R, 40); FDynamicMeshAABBTree3 near(&*rock); const FBite bite = Bite(rock, *tool, near, true); o.Rock = bite.Rock; const Ptr free = bite.Free; if (!free) return o; Lap(0); Depth(*o.Rock, *rock, near, c.R * .4); Lap(1);
	auto keep = [&](Ptr m, const V3& s, double least) { TArray<Bit> out; Bit b; b.M = m; if (b.M->TriangleCount() < 12) return out; V3 mid = V3::ZeroVector; double w = 0; for (int t : b.M->TriangleIndicesItr()) { FVector3d p, q, r; b.M->GetTriVertices(t, p, q, r); const double a = ((p - s).Cross(q - s)).Dot(r - s) / 6; w += a; mid += (p + q + r + s) / 4 * a; } if (FMath::Abs(w) < c.R * c.R * c.R * least) return out; b.Mid = mid / w; b.Volume = FMath::Abs(w);
		for (int v : b.M->VertexIndicesItr()) { const V3 p = b.M->GetVertex(v) - b.Mid; b.M->SetVertex(v, p); b.Size = FMath::Max(b.Size, p.Size()); } for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) for (int z = -1; z < 2; z++) if (x || y || z) { const V3 d = V3(x, y, z); double best = -1e18; V3 h; for (int v : b.M->VertexIndicesItr()) { const V3 p = b.M->GetVertex(v); if ((p | d) > best) { best = p | d; h = p; } } b.Hull.AddUnique(h); } out.Add(MoveTemp(b)); return out; };
	const int first = c.Part[0].Num(); TArray<TArray<Bit>> made; made.SetNum(first + c.Part[1].Num());  /* no piece needs another, so they are all shaped at once */
	ParallelFor(made.Num(), [&](int job) { const int k = job < first ? 0 : 1, i = k ? job - first : job;
		const V3 s = c.Part[k][i]; TArray<FVector4> f; for (int j = 0; j < c.Part[k].Num(); j++) if (j != i) { const V3 d = c.Part[k][j] - s; f.Add(FVector4(d.GetSafeNormal(), d.Size() / 2)); } for (const V3& a : {V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)}) { f.Add(FVector4(a, c.R * 3)); f.Add(FVector4(-a, c.R * 3)); }
		TArray<Ptr> got; got.Add(Do(*free, *Solid(s, f, c.R, k ? 20 : 26), FMeshBoolean::EBooleanOp::Intersect));
		if (c.Blunt && !k) for (int g = 0; g < got.Num() && got.Num() < 4; g++) { const Ptr whole = got[g]; if (whole->TriangleCount() < 60 || Solidity(*whole) > .56) continue;  /* a hook snaps where it bends */
			V3 mid = V3::ZeroVector, x, y; double w = 0; for (int t : whole->TriangleIndicesItr()) { const double q = whole->GetTriArea(t); mid += whole->GetTriCentroid(t) * q; w += q; } mid /= FMath::Max(w, 1e-9); c.Out.FindBestAxisVectors(x, y); V3 way = x; double wide = 0; for (int e = 0; e < 8; e++) { const V3 a = x * FMath::Cos(e * PI / 8) + y * FMath::Sin(e * PI / 8); double lo = 1e18, hi = -1e18; for (int v : whole->VertexIndicesItr()) { const double q = whole->GetVertex(v) | a; lo = FMath::Min(lo, q); hi = FMath::Max(hi, q); } if (hi - lo > wide) { wide = hi - lo; way = a; } }
			TArray<FVector4> half; half.Add(FVector4(way, c.R * .02)); for (const V3& a : {V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)}) { half.Add(FVector4(a, c.R * 3)); half.Add(FVector4(-a, c.R * 3)); } const Ptr blade = Solid(mid, half, c.R, 26); Ptr a = Do(*whole, *blade, FMeshBoolean::EBooleanOp::Intersect), b = Do(*whole, *blade, FMeshBoolean::EBooleanOp::Difference); if (a->TriangleCount() < 12 || b->TriangleCount() < 12) continue; got[g] = a; got.Add(b); }
		for (const Ptr& m : got) { if (c.Blunt) Round(*m, near, c.R * .17); Depth(*m, *rock, near, c.R * .4); made[job].Append(keep(m, s, .004)); } }, EParallelForFlags::Unbalanced);
	for (int job = 0; job < made.Num(); job++) o.Bits[job < first ? 0 : 1].Append(MoveTemp(made[job]));
	Lap(2); FMeshConnectedComponents cc(&*o.Rock); cc.FindConnectedTriangles(); if (cc.Num() > 1) {  // rock the cut has left hanging on nothing drifts off with the rest
		int big = 0; for (int j = 1; j < cc.Num(); j++) if (cc[j].Indices.Num() > cc[big].Indices.Num()) big = j; TSet<int> gone;
		for (int j = 0; j < cc.Num(); j++) { if (j == big) continue; const TSet<int> mine(cc[j].Indices); auto m = MakeShared<Mesh, ESPMode::ThreadSafe>(*o.Rock); TArray<int> rest; for (int t : m->TriangleIndicesItr()) if (!mine.Contains(t)) rest.Add(t); for (int t : rest) m->RemoveTriangle(t); m->CompactInPlace(); const V3 at = m->VertexCount() ? V3(m->GetVertex(0)) : V3::ZeroVector; auto two = MakeShared<Mesh, ESPMode::ThreadSafe>(*m); o.Bits[0].Append(keep(m, at, .0008)); o.Bits[1].Append(keep(two, at, .0008)); gone.Append(mine); }
		for (int t : gone) o.Rock->RemoveTriangle(t); o.Rock->CompactInPlace(); }
	for (int k = 0; k < 2; k++) o.Bits[k].Sort([](const Bit& a, const Bit& b) { return a.Volume > b.Volume; }); Lap(3); o.Ms = (FPlatformTime::Seconds() - t0) * 1000; return o;
}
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
	for (const TCHAR* n : {TEXT("rubble_a"), TEXT("rubble_b"), TEXT("monolith"), TEXT("ice"), TEXT("metal"), TEXT("spinner"), TEXT("hollow")}) {
		auto* sm = LoadObject<UStaticMesh>(nullptr, *(FString(TEXT("/Game/Meshes/rock_")) + n)); if (!sm) { UE_LOG(LogTemp, Error, TEXT("CUTTEST %s missing"), n); continue; } const Ptr base = Base(Read(sm)); const double unit = 1200 / sm->GetBounds().SphereRadius * 1.12; TArray<double> ms; int empty = 0, holed = 0, lost = 0, stray = 0, bare = 0, most = 0; FRandomStream q(77);
		bStages = true; for (int i = 0; i < 4; i++) StageMs[i] = StageCpu[i] = 0;
		for (int c = 0; c < chains; c++) { Ptr r = base; for (int k = 0; k < cuts; k++) {
			const FDynamicMeshAABBTree3 tree(&*r); const V3 d = q.VRand(); const FRay3d ray(d * 5000 / unit * 1.5, -d); const int t = tree.FindNearestHitTriangle(ray); if (t < 0) { lost++; continue; } FVector3d A, B, C; r->GetTriVertices(t, A, B, C); FVector3d N = r->GetTriNormal(t); if (N.Dot(d) < 0) N = d;
			Cut cut((A + B + C) / 3, V3(N) * .75 + V3((A + B + C) / 3).GetSafeNormal() * .5, q.FRandRange(225, 275) / unit, q.GetUnsignedInt()); Fit(cut, [&](const V3& from, const V3& dir, V3& hit) { double far = 0; int w = 0; FVector3d bc; if (!tree.FindNearestHitTriangle(FRay3d(from, dir), far, w, bc)) return false; hit = from + dir * far; return true; }); const Result o = Split(r, cut); ms.Add(o.Ms); const double was = vol(*r), now = vol(*o.Rock); double got[2] = {0, 0}; for (int b = 0; b < 2; b++) for (const auto& x : o.Bits[b]) got[b] += x.Volume; const int gap = open(*o.Rock); int gb = 0; for (const auto& x : o.Bits[0]) gb += open(*x.M);
			FMeshConnectedComponents cc(&*o.Rock); cc.FindConnectedTriangles(); int nb = 0; auto* uv = o.Rock->Attributes()->PrimaryUV(); for (int f : o.Rock->TriangleIndicesItr()) if (o.Rock->Attributes()->GetMaterialID()->GetValue(f) == 1 && uv->IsSetTriangle(f) && uv->GetElement(uv->GetTriangle(f).A).Y < .5f) nb++;
			empty += o.Bits[0].IsEmpty(); holed += gap > 0 || gb > 0; stray += cc.Num() > 1; bare += nb > 0; most = FMath::Max(most, o.Rock->TriangleCount()); if (o.Bits[0].IsEmpty() || gap || gb || cc.Num() > 1 || FMath::Abs(was - now - got[0]) > was * .004) UE_LOG(LogTemp, Display, TEXT("CUTTEST %s chain %d cut %d: %d and %d pieces, open edges %d rock %d piece, %d loose parts, taken %.2f of a full piece, missing %.2f"), n, c, k, o.Bits[0].Num(), o.Bits[1].Num(), gap, gb, cc.Num() - 1, got[0] / (cut.R * cut.R * cut.R), (was - now - got[0]) / (cut.R * cut.R * cut.R)); r = o.Rock; } }
		bStages = false; { const double q1 = FMath::Max(1, ms.Num()); UE_LOG(LogTemp, Display, TEXT("CUTTEST %s stages, wall/cpu ms a cut: bite %.0f/%.0f, crust %.0f/%.0f, pieces %.0f/%.0f, loose %.0f/%.0f"), n, StageMs[0] / q1, StageCpu[0] / q1, StageMs[1] / q1, StageCpu[1] / q1, StageMs[2] / q1, StageCpu[2] / q1, StageMs[3] / q1, StageCpu[3] / q1); }
		ms.Sort(); UE_LOG(LogTemp, Display, TEXT("CUTTEST %s: %d cuts, median %.0f ms, worst %.0f ms, up to %d triangles | empty %d, open edges %d, stray islands %d, no crust %d, ray missed %d"), n, ms.Num(), ms.Num() ? ms[ms.Num() / 2] : 0., ms.Num() ? ms.Last() : 0., most, empty, holed, stray, bare, lost); }
	UE_LOG(LogTemp, Display, TEXT("CUTTEST done"));
}));
#endif
