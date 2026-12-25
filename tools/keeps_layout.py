"""Where each of the player's one-time answers stands: writes Game/Source/Overburden/Keeps.inl for Keeps.cpp, and checks that nothing overlaps, floats or stands in the way.
python3 tools/keeps_layout.py DIMS.txt [PLAN.svg]     DIMS: one line a mesh, "folder SM_Name x0 y0 z0 x1 y1 z1 ..." in Blender metres.
Metres on the world's axes, turns in degrees. A row and an answer as in Rules/Life.h; answer 0 is either."""
import sys, math, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[1]; DIM = {}
for l in open(sys.argv[1]):
    p = l.split(); DIM[p[1]] = [float(v) for v in p[2:8]]
IT = []; Y, F, P = "/Game/Yard/SM_", "/Game/Film/SM_", "/Game/Yard/Keeps/SM_Kp"
def add(rw, mesh, x, y, z=0, yaw=0, s=1, mat="", deck=True, tint=None, pitch=0, roll=0, with_=(), solid=True, flat=False, foot=None):
    row, _, way = str(rw).partition("."); IT.append(dict(row=int(row), way=int(way or 0), mesh=mesh, x=x, y=y, z=z, yaw=yaw, s=s if isinstance(s, tuple) else (s,)*3, mat=mat, deck=deck, tint=tint or (0, 0, 0, 0), pitch=pitch, roll=roll, ok=set(with_), solid=solid, flat=flat, foot=foot))
def line(rw, a, b, r=.03, mat="/Game/Play/Y_orange"):  # a taut line between two points
    IT.append(dict(row=int(str(rw).split(".")[0]), way=int((str(rw)+".0").split(".")[1]), line=(a, b, r), mat=mat))
# ---- the quay beside the pad: found things and the shelf, facing the lens that swings past on the north side
SHELF = (2.1, 8.1, 17.1, 24.1, 32.1, 38.1, 52.1, 53.1, 58.1); RX, RY = -81, 15.0
IT.append(dict(any=SHELF, mesh=P+"Rack", x=RX, y=RY, z=0, yaw=0, s=(1, 1, 1), mat="", deck=True, tint=(0, 0, 0, 0), pitch=0, roll=0, ok=set(), solid=True, flat=False))
def stone(rw, u, up, r, yaw, mat, ab, sx=1): z = (1.05 if up else .55); add(rw, Y+"OreLump"+ab, RX+u, RY+(-.27 if up else .13), z+r*.67, yaw, (r/.62*sx, r/.62, r/.62), mat, False, solid=False)
K = "/Game/Yard/Keeps/M_KpStone_"
stone(2.1, -2.2, 0, .25, 40, K+"green", "A"); stone(8.1, -1.25, 0, .21, 20, K+"pair", "B"); stone(8.1, -.72, 0, .21, 160, K+"pair", "B", -1); stone(17.1, .55, 0, .25, 100, K+"striped", "A"); stone(24.1, 1.9, 0, .23, 200, K+"bubble", "B")
stone(32.1, -2.25, 1, .24, 80, K+"frost", "B"); stone(38.1, -1.1, 1, .22, 300, K+"red", "B"); stone(52.1, .05, 1, .24, 250, K+"warm", "A"); stone(53.1, 1.15, 1, .22, 130, K+"black", "B"); stone(58.1, 2.3, 1, .21, 10, K+"glow", "B")
add(21.1, P+"BoardNames", -82.55, 12.75); add(51.1, P+"BoardChart", -79.4, 12.75)
add(7, Y+"DkRail", -83.75, 18.4, 0, 90); add(7.1, Y+"Wheel", -83.92, 18.4, 1.02, 0, 1, "", False, solid=False)
add(54.1, P+"Anchor", -80.7, 18.2, 0, 14); add(4.1, Y+"Valve", -83.2, 22.0, 0, 0); add(65.1, Y+"Valve", -81.0, 22.0, 0, 0)
add(76, P+"Clock", -82.6, 24.6); add(144, P+"Clock", -80.1, 24.6); add(22.1, Y+"DkReel", -80.9, 27.3); add(61.1, Y+"DkReel", -80.9, 29.6)
add(25.1, P+"Sign", -83.1, 26.4); add(57.1, P+"Chair", -83.2, 31.9, 0, 78); add(64.2, Y+"Cart", -79.4, 31.8, 0, 200); add(3.1, Y+"WorkLamp", -78.9, 20.4, 0, 180)
for rw, y in ((12.1, 32.4), (68.2, 36.6), (135.1, 40.6)): add(rw, Y+"DkBin", -75, y, 0, 90)
add(28.1, Y+"DkPost", -76.6, 45.4, 0, 0); add(134.1, Y+"DkPost", -82.4, 42.4, 0, 0); add(122.1, Y+"DkPost", -82.4, 38.6, 0, 0); add(148.2, Y+"DkPost", -86.4, 20.6, 0, 180); add(48.1, Y+"Console", -73.3, 7.4, 0, 180)
add(149.1, Y+"Wall", -87.0, 34.6); add(134.2, Y+"WkTools", -94.5, 47.2)
add(131.1, Y+"DkRail", -80.2, 5.05, .15, deck=False); add(131.1, Y+"DkRail", -80.2, -5.05, .15, deck=False)
add(131.2, F+"Link", -94, 0, 0, 75, deck=False, solid=False); [add(131.2, Y+"Deck", x, 21, flat=True, solid=False) for x in (-87, -93)]
for a in (188, 214, 240): add(148.1, Y+"WorkLamp", -94+13.1*math.cos(math.radians(a)), 13.1*math.sin(math.radians(a)), 0, a+180, deck=False)
for a in (160, 199, 238, 277): add(156.1, F+"Rail6", -94+14.15*math.cos(math.radians(a)), 14.15*math.sin(math.radians(a)), 0, a+90, deck=False)
# ---- the row across the pad: the yard's own names and colours, read from the ship
for rw, m, x in ((67.1, "Board3", -101), (67.2, "BoardName", -101), (74.1, "BoardOther", -104.6)): add(rw, P+m, x, -25.4)
add(69.1, P+"FlagTheirs", -108.6, -25.4); add(78.1, P+"FlagOurs", -111.4, -25.4); add(110.1, Y+"Wall", -103.5, -28.5); add(137.2, Y+"WkLoadArm", -119, -27, 0, 146, foot=2.2)
# ---- the south-west corner: masts, dishes, the outer arm
add(18.1, Y+"Net", -83.0, -33.2); [add(160.2, F+"Mast", -80.0, y, 1.2, 180) for y in (-27.6, -33.2, -38.8)]
for rw, x, y, a in ((34.1, -82.4, -44, 196), (68.1, -79.2, -44.2, 164), (101.1, -82.2, -46.75, 20), (126.1, -75, -45, 188)): add(rw, P+"Dish", x, y, 0, a)
add(126.2, Y+"HomeMast", -75, -45.4); add(129.2, Y+"WkLoadArm", -88.6, -45.2, foot=2.2)
add(145.1, P+"FlagOurs", -75, -39, 28.3, 0, 1, "", False); add(145.2, F+"Mast", -75, -39, 28.9, 180, .5, "", False)
# ---- by the airlock: suits, the garden
add(15, P+"SuitRail", -17.1, 52.6, 0, 90); add(64, P+"SuitRail", -17.1, 52.6, 0, 90, with_=("SM_KpSuitRail",))
add(15.1, Y+"Suit", -17.13, 52.14, 1.66, 90, 1, "", False, solid=False); add(64.1, Y+"Suit", -17.13, 53.06, 1.66, 90, 1, "", False, solid=False)
add(5.1, Y+"GoodsCase", -16.8, 60.6, 0, 3); add(70.2, Y+"GoodsCase", -16.7, 62.5, 0, -4); add(87.2, Y+"GoodsCase", -18.6, 60.6, 0, 2)
add(66.1, P+"PlanterBeans", -21, 54.4); add(66.2, P+"PlanterChillies", -21, 54.4); add(130.1, P+"PlanterChillies", -25, 54.4); add(130.2, P+"PlanterFlowers", -25, 54.4); add(105.1, P+"PlanterFlowers", -29, 54.4); add(75.2, P+"PlanterBeans", -33, 54.4, 0, 180); add(82.2, P+"PlanterLemon", -21, 57.0)
for i, m in enumerate(("Beans", "Flowers", "Chillies", "Chillies", "Beans", "Flowers")): add(151.2, P+"Planter"+m, -33+(i % 3)*3.6, 59.6+(i//3)*2.7, 0, 180*(i % 2))
add(23.1, P+"Sledge", -32.6, 50.2, 0, 12); add(42.1, P+"Trolley", -29.4, 50.2, 0, -20); add(36.1, P+"Door", -25.6, 50.4, 0, 180); add(44.1, Y+"Cart", -20.2, 59.6, 0, 70); add(31.1, Y+"Drone", -20.6, 63.0, .68, 25); add(149.2, Y+"Wall", -23.6, 66.7)
add(140.1, F+"Mast", -17.2, 49.6, 1.2, 180); [add(140.2, Y+"WorkLamp", x, 48.7, 0, 270) for x in (-13, -5, 5, 13)]; [add(99.1, Y+"WorkLamp", x, 51.0, 0, 270) for x in (-9, -2.8, 2.8, 9)]
add(157.1, "/Game/Meshes/boulder_a", 0, 50.6, .55, 40, -1.15, "/Game/Play/M_rock_big_play", solid=False); [line(157.1, (dx*1.45, 50.6+dy*1.25, .01), (dx*.25, 50.6+dy*.2, .95), .014) for dx in (-1, 1) for dy in (-1, 1)]; add(157.2, P+"BoardList", 0, 50.6, 0, 180); add(147, Y+"DkHatch", 11.0, 51.4)
add(132.1, P+"Window", -6.5, 53.18, 2.55, 180, 1, "", False, solid=False); add(132.2, P+"Window", 6.0, 53.18, 2.55, 180, 1, "", False, solid=False)
for rw, y in ((73.2, 54.6), (101.2, 57.0)): add(rw, Y+"WkCrate", 16, y, .63, 8)
add(20.1, Y+"GoodsDrum", 15.9, 59.4); add(153.2, Y+"Watch", 16.3, 63.7)
add(113.1, F+"Rail6", -9, 65.6); add(113.1, F+"Rail6", 17.7, 54, 0, -90); add(113.2, Y+"Net", -8, 65.0, 0, 90)
# ---- behind the hab
add(158, Y+"Deck", 3, 69, flat=True, solid=False); add(158, Y+"Deck", 3, 75, flat=True, solid=False); add(158, Y+"Deck", 3, 81, flat=True, solid=False)
[add(158.2, Y+"Deck", 9, y, flat=True, solid=False) for y in (69, 75, 81)]; [add(158.1, F+"Rail6", x, y, 0, 90 if x < 3 else -90, (1.12, 1, 1.35), solid=False) for x in (.25, 5.75) for y in (71.6,)]; add(158, Y+"WorkLamp", 1.2, 82.6, 0, 270)
add(83.1, Y+"WkHut", -18, 72.6); add(119.1, Y+"Silo", 18, 72.4); add(153.1, Y+"Hab", 1, 89.6); add(142.1, Y+"Hangar", 27, 57); add(142.2, Y+"WkHut", 28.6, 61.4, 0, 90); add(139.2, Y+"Retort", 45, 66)
add(100.2, Y+"Hangar", 63, 57); add(97.2, Y+"Smelter", 63, 73); add(86.2, Y+"Silo", 45, 79.4); add(160.1, Y+"HomeMast", 57, 81); add(71.2, Y+"WkWinch", 63.6, 58.8); add(137.1, Y+"WkWinch", 63.6, 75)
add(121, Y+"Hangar", -63, 57); add(106.2, Y+"WkBlock3", -63, 70, .3); add(95.1, F+"Mast", -37.2, 49.4, 1.2, 180); add(35.1, Y+"WkCube", -52, 57.9, 1.48, 9)
for rw, y in ((11.1, 62.2), (79.1, 65.0), (93.2, 67.8)): add(rw, Y+"DkPipes", -51, y)
add(65.2, Y+"GoodsRack", -43.4, 62.4); add(91.1, Y+"GoodsRack", -43.4, 66.6); [add(65.2, Y+"GoodsDrum", -46+i*1.7, 62.4, .3) for i in range(3)]; [add(91.1, Y+"GoodsCase", -45.8+i*1.7, 66.6, .3) for i in range(3)]
for m in (0,):
    for it in IT:
        if it.get("row") in (65, 91) and it.get("way") and "Goods" in it.get("mesh", ""): it["ok"] |= {"SM_GoodsRack", "SM_GoodsDrum", "SM_GoodsCase"}
add(74.2, F+"Stores", -44.4, 71.6); add(89.2, F+"Stores", -44.2, 77.0); add(27.1, Y+"DkBags", -36.6, 62.0); add(82.1, Y+"DkBags", -36.6, 65.0); add(45.1, Y+"WkStack", -35.5, 69.2); add(79.2, F+"Cradle", -34.8, 77.6)
for i, rw in enumerate((60.1, 69.2, 78.2, 85.2)): add(rw, Y+"WkCrate", -52.6+(i % 2)*2.1, 71.2+(i//2)*1.9, .63, (4, -7, 2, 9)[i])
for i, rw in enumerate((84.2, 90.2, 95.2)): add(rw, Y+"GoodsDrum", -53.2+i*1.7, 75.6)
add(80.2, Y+"Decoy", -51, 80.4, -.15)
# ---- tied up off the south side
for rw, x, y, z, a, r in ((63, -42, -80, -3, 82, 3), (73.1, -16, -86, -7, 97, -4), (77, 9, -79, -1.5, 88, 2), (81.2, 33, -88, -8, 79, 5), (103.2, 57, -81, -4, 95, -3), (129.1, 84, -90, -9, 104, 2), (162.1, 109, -83, -3, 84, -5)):
    add(rw, F+"Prospector", x, y, z, a, 1, "", False, roll=r); line(rw, (x-2, -48.1, -.4), (x-1.2, y+13.2, z+.6)); line(rw, (x+3, -48.1, -.4), (x+1.6, y+13.2, z+.6))
add(88, Y+"WkBarge", 4, -128, -14, 4, 1, "", False); add(162.2, Y+"WkBarge", 74, -134, -20, -7, 1, "", False)
add(75.1, F+"Hauler", 196, -58, 12, 86, 1, "", False); add(99.2, F+"Hauler", 214, 62, -16, 97, 1, "", False); add(102.2, F+"Hauler", 296, 4, 34, 80, 1, "", False); add(151.1, F+"Berth", 112, 6, -9, 90, 1, "", False)
add(72, Y+"WkBeacon", -168, -46, 8, 30, 1, "", False); add(85.1, Y+"WkBeacon", -196, -18, 18, 70, 1, "", False)
for rw, x, y, z, a in ((16.1, -128, 40, 2, 20), (37.1, -134, -44, -7, 130), (80.1, -150, 6, 22, 60), (100.1, -58, -118, 9, 10), (93.1, 128, 96, 12, 80), (106.1, 166, -112, -24, 40), (111.2, -30, -150, 18, 100), (110.2, -52, 128, 10, 150)): add(rw, F+"Buoy", x, y, z, a, 1, "", False, pitch=(a % 7)-3, roll=(a % 5)-2)
for rw, x, y, z, r in ((93.1, 146, 108, 6, 9), (106.1, 186, -128, -32, 14), (111.2, -42, -168, 10, 11)): add(rw, "/Game/Meshes/boulder_a", x, y, z, x*3 % 360, -r, "/Game/Play/M_rock_big_play", False)
add(97.1, F+"Outyard", 940, 380, 70, 200, 1, "", False); add(109.1, F+"Outyard", 520, 960, -60, 250, 1, "", False); add(109.2, F+"Outyard", 520, 960, -60, 250, 1, "", False); add(49.1, Y+"Wreck", -8, 134, -9, 35, 1, "", False, pitch=9, roll=-14); add(59.1, Y+"Decoy", 48, 118, -3, 20, 1, "", False, pitch=5)
# ==== decking: every thing that stands on the deck gets the cells under it, and a way back to the deck that is there
MAIN = {(x, y) for x in range(-69, 72, 6) for y in range(-45, 48, 6)}; HAVE = MAIN | {(x, y) for x in range(-15, 18, 6) for y in (51, 57, 63)} | {(s*x, y) for s in (-1, 1) for x in (39, 45, 51) for y in (51, 57)} | {(-75, y) for y in range(-9, 30, 6)} | {(-75, -39)} | {(-81, y) for y in (-27, -33, -39)}
def corners(i, pad=0):
    d = DIM.get(i["mesh"].split("/")[-1]) or [-1, -1, -1, 1, 1, 1]; sx, sy, sz = i["s"]
    if sx < 0 and sy < 0: sx = sy = sz = -sx
    x0, x1, y0, y1 = d[0]*sx-pad, d[3]*sx+pad, -d[4]*sy-pad, -d[1]*sy+pad; c, s = math.cos(math.radians(i["yaw"])), math.sin(math.radians(i["yaw"])); return [(i["x"]+x*c-y*s, i["y"]+x*s+y*c) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], (i["z"]+d[2]*sz, i["z"]+d[5]*sz)
square = lambda x, y, r=3: [(x-r, y-r), (x+r, y-r), (x+r, y+r), (x-r, y+r)]
def apart(A, B):
    for P_ in (A, B):
        for k in range(4):
            (x0, y0), (x1, y1) = P_[k], P_[(k+1) % 4]; nx, ny = y1-y0, x0-x1; a = [x*nx+y*ny for x, y in A]; b = [x*nx+y*ny for x, y in B]
            if max(a) <= min(b)+1e-6 or max(b) <= min(a)+1e-6: return True
    return False
snap = lambda v: 6*round((v-3)/6)+3; CELL = {}
def own(c, i): CELL.setdefault(c, set()).update(i.get("any") and {(int(v), 1) for v in i["any"]} or {(i["row"], i["way"])})
for i in IT:
    if "line" in i or not i["deck"]: continue
    if i["flat"]: own((i["x"], i["y"]), i); continue
    C = square(i["x"], i["y"], i["foot"]) if i.get("foot") else corners(i, -.05)[0]; xs, ys = [p[0] for p in C], [p[1] for p in C]; need = [(x, y) for x in range(snap(min(xs)), snap(max(xs))+1, 6) for y in range(snap(min(ys)), snap(max(ys))+1, 6) if not apart(square(x, y), C)]
    for c in need:
        while c not in HAVE:
            own(c, i); n = min(HAVE, key=lambda h: (abs(h[0]-c[0])+abs(h[1]-c[1]), abs(h[0]-c[0]))); c = (c[0]+6*((n[0] > c[0])-(n[0] < c[0])), c[1]) if n[0] != c[0] else (c[0], c[1]+6*((n[1] > c[1])-(n[1] < c[1])))
IT = [i for i in IT if not i.get("flat")]; bad = 0
# ==== checks
def both(a, b):  # can these two be there in one game?
    if a.get("any") or b.get("any"): return True
    return not (a["row"] == b["row"] and a["way"] and b["way"] and a["way"] != b["way"]) and not {(a["row"], a["way"]), (b["row"], b["way"])} in ({(66, 1), (82, 9)},)
S = [i for i in IT if "line" not in i and i["solid"]]; base = lambda i: i["mesh"].split("/")[-1]
for n, a in enumerate(S):
    if base(a) not in DIM and "boulder" not in base(a): print("NO SIZE", base(a)); bad += 1
    A, za = corners(a)
    for b in S[n+1:]:
        B, zb = corners(b)
        if both(a, b) and not apart(A, B) and za[0] < zb[1]-.02 and zb[0] < za[1]-.02 and base(b) not in a["ok"] and base(a) not in b["ok"]: print("OVERLAP", a.get("row", "rack"), a.get("way", ""), base(a), "/", b.get("row", "rack"), b.get("way", ""), base(b)); bad += 1
THERE = [("grid", -72, -48, 72, 48, -1, 30), ("hab", -15.05, 53.2, 12.93, 62.9, 0, 14), ("racks", -76.85, 11, -73.15, 28, 0, 2), ("their stones", -77.4, 6, -76.2, 12.4, 0, 1), ("their cases", -77.8, 28.1, -71.9, 29.8, 0, 3), ("loader", -76.5, -10.5, -73.5, -7.5, 0, 9), ("desk", -78.2, -4.5, -77.2, -3.5, 0, 2), ("barge", -85.2, -21.5, -81.4, -13, -1, 2), ("mast", -76.1, -40.1, -73.9, -37.9, 0, 28), ("lamp", -72.2, 20, -71.4, 21, 0, 3), ("cargo", -49, 50.5, -45, 54.5, 0, 3), ("cargo", 45, 50.5, 49, 54.5, 0, 3), ("cargo", -45, 55, -41, 59, 0, 3), ("cargo", 41, 55.6, 45, 59.6, 0, 3), ("cargo", -37, 51.8, -33.9, 55.8, 0, 3) if 0 else ("cargo", -36.0, 52.8, -34.5, 54.8, 0, 3), ("cargo", 54, 52.8, 54.2, 55.6, 0, 3), ("way in", -79.5, -4.5, -72, 4.5, 0, 3)]
for n, x0, y0, x1, y1, z0, z1 in THERE:
    for a in S:
        A, za = corners(a)
        if not apart(A, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) and za[0] < z1-.02 and z0 < za[1]-.02: print("IN THE WAY", n, a.get("row", "rack"), a.get("way", ""), base(a)); bad += 1
for c in CELL:
    if math.dist((max(c[0]-3, min(-94, c[0]+3)), max(c[1]-3, min(0, c[1]+3))), (-94, 0)) < 14.9: print("DECK UNDER THE PAD", c, CELL[c]); bad += 1
for a in S:
    A, za = corners(a)
    for x, y in A:  # the biggest boat: 41 m along 125 degrees, 10 m each side. Low things beside the pad are under it
        u, v = (x+94)*-.574+y*.819, (x+94)*.819+y*.574
        if -25.5 < u < 26 and abs(v) < 10.5 and za[1] > 1.3: print("UNDER THE AUK", a.get("row"), base(a), round(u, 1), round(v, 1)); bad += 1; break
print(len(IT), "things,", len(CELL), "cells,", bad, "to look at")
# ==== out
M = sorted({i["mesh"] for i in IT if "mesh" in i}); f3 = lambda v: f"{v:g}" if v == int(v) else f"{v:.3f}".rstrip("0"); o = ["// Written by tools/keeps_layout.py: change it there. Metres on the world's axes, degrees. {row, answer (0: either), mesh, material or nothing, x, y, z, pitch, yaw, roll, scale (all three below 0: a radius in metres)}"]
o.append("static const FThing Things[] = {")
for i in IT:
    if "line" in i:
        a, b, r = i["line"]; o.append(f'\t{{{i["row"]}, {i["way"]}, TEXT("line"), TEXT("{i["mat"]}"), '+", ".join(f3(v) for v in (*a, *b, r))+", 0, 0},"); continue
    for rw in ([(int(v), 1) for v in i["any"]] if i.get("any") else [(i["row"], i["way"])]): o.append(f'\t{{{rw[0]}, {rw[1]}, TEXT("{i["mesh"]}"), {"TEXT(%s%s%s)" % (chr(34), i["mat"], chr(34)) if i["mat"] else "nullptr"}, '+", ".join(f3(v) for v in (i["x"], i["y"], i["z"], i["pitch"], i["yaw"], i["roll"], *i["s"]))+"},")
o.append("};\nstruct FCell { short X, Y; short Row; char Way; };\nstatic const FCell Cells[] = {"); o += ["\t"+" ".join(f"{{{c[0]}, {c[1]}, {r}, {w}}}," for r, w in sorted(CELL[c])) for c in sorted(CELL)]; o.append("};\n// Deck that is there before any answer, except the middle\nstruct FBase { short X, Y; };\nstatic const FBase Base[] = {"); o.append("\t"+" ".join(f"{{{x}, {y}}}," for x, y in sorted(HAVE-{(x, y) for x, y in MAIN if abs(x) < 69 and abs(y) < 45}))); o.append("};"); fit = json.loads((ROOT/"art/blender/keeps_fit.json").read_text()); o.append("// Parts on the ships: boat, row, answer, part, place in metres, turn, size. From art/blender/keeps_fit.py\nstatic const FFit Fits[] = {")
for b, name in enumerate(("Wren", "Heron", "Auk", "Tern", "Pelican")):
    for row, way, part, (x, y, z), (qx, qy, qz, qw), k in fit.get(name, []): o.append(f'\t{{{b}, {row}, {way}, TEXT("{part}"), '+", ".join(f"{v:.5g}" for v in (x, -y, z, -qx, qy, -qz, qw, k))+"},")  # the game's Y runs the other way, so turns about X and Z change sign
o.append("};"); (ROOT/"Game/Source/Overburden/Keeps.inl").write_text("\n".join(o)+"\n")
if len(sys.argv) > 2:
    q = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-130 -100 230 200" width="1840" height="1600"><rect x="-130" y="-100" width="230" height="200" fill="#fff"/>']
    for x, y in HAVE: q.append(f'<rect x="{x-3}" y="{-y-3}" width="6" height="6" fill="#ddd" stroke="#bbb" stroke-width=".1"/>')
    for x, y in CELL: q.append(f'<rect x="{x-3}" y="{-y-3}" width="6" height="6" fill="#cfe3f5" stroke="#8ab" stroke-width=".1"/>')
    q.append('<circle cx="-94" cy="0" r="15" fill="none" stroke="#c60" stroke-width=".3"/>'); [q.append(f'<rect x="{x0}" y="{-y1}" width="{x1-x0}" height="{y1-y0}" fill="#999" opacity=".6"/>') for n, x0, y0, x1, y1, _, _ in THERE if n != "grid"]
    for a in S: C = corners(a)[0]; q.append(f'<polygon points="{" ".join(f"{x:.2f},{-y:.2f}" for x, y in C)}" fill="{"#e88" if a.get("way") == 2 else "#8c8" if a.get("way") == 1 else "#88c"}" opacity=".7"/><text x="{C[0][0]:.1f}" y="{-C[0][1]:.1f}" font-size="1.3">{a.get("row", "rack")}</text>')
    pathlib.Path(sys.argv[2]).write_text("\n".join(q)+"</svg>")
