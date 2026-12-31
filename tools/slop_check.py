"""Automatic part of docs/05-quality-bar.md.
python3 tools/slop_check.py [--release] [--content DIR] [--text PATH ...] [--texture FILE ...]"""
import argparse, csv, hashlib, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
CPP_EXT = {".cpp", ".h", ".inl"}
TEXT_EXT = CPP_EXT | {".md", ".js", ".html", ".csv", ".json", ".txt", ".po", ".ini"}
NAMES = r"\b(elara|voss|aris thorne|elias vance|whispering woods|eldora|erebus|meridian|okoro|castellane|harrow|lindqvist|aramis|varga)\b"
STOCK = [r"\bdelv\w+", r"\btapestry", r"\btestament to", r"\bstands as\b", r"\bserves as\b", r"\bpivotal", r"\bvibrant", r"\bindelible",
         r"\bunderscor\w+", r"\bshowcas\w+", r"\bbreathtaking", r"\bseamless(ly)? blend", r"\bever-evolving", r"\bwhispers? of\b", r"\bechoes of\b",
         r"\bnot (just|only|merely)\b[^.]{0,60}\bbut\b", r"\bisn.t just\b", r"\bmore than (just )?an? \w+[.,]", r"\blet that sink in"]
CLUSTER = 3
def texts(paths):
    for p in map(pathlib.Path, paths):
        for f in ([p] if p.is_file() else sorted(p.rglob("*"))):
            if f.is_file() and f.suffix in TEXT_EXT: yield f
# Ignore comments and implementation names. Rule tables use plain literals,
# while Slate and story scenes use TEXT("..."). Keep the source line number.
CPP_TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"((?:\\.|[^"\\])*)"', re.S)
FILLER = re.compile(r"\b(?:it is worth noting that|as you can see|needless to say|in order to|at the end of the day|in the world of|the fact of the matter is)\b", re.I)

def source_lines(f):
    text = f.read_text(errors="ignore")
    if f.suffix not in CPP_EXT:
        yield from enumerate(text.splitlines(), 1)
        return
    line, pos = 1, 0
    for token in CPP_TOKEN.finditer(text):
        line += text.count("\n", pos, token.start())
        pos = token.start()
        if token[1]:
            yield line, token[1]

def check_text(paths):
    bad = []
    for f in texts(paths):
        hits = []
        for i, line in source_lines(f):
            if f.suffix in CPP_EXT and (m := FILLER.search(line)):
                bad.append(f"{f}:{i} check filler '{m[0]}'")
            for m in re.finditer(NAMES, line, re.I): bad.append(f"{f}:{i} stock name '{m[0]}'")
            hits += [f"{i} '{m[0]}'" for r in STOCK for m in re.finditer(r, line, re.I)]
        if len(hits) >= CLUSTER: bad.append(f"{f} cluster of stock phrases: {', '.join(hits)}")
    return bad
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def check_content(content, release, manifest=ROOT/"art/manifest.csv"):
    if not content.is_dir(): return ["Missing release content"] if release else []
    with manifest.open(newline="") as source:
        rows = list(csv.DictReader(source))
    man = {r["path"]: r for r in rows}
    if len(man) != len(rows): return ["Duplicate asset paths in art/manifest.csv"]
    if release and not man: return ["Empty release manifest"]
    concept = {sha(p) for d in ("concepts", "rejected") for p in (ROOT/"art"/d).glob("*") if p.is_file()}
    bad = []
    for f in sorted(p for p in content.rglob("*") if p.is_file() and not p.name.startswith(".")):
        k = f.relative_to(content).as_posix(); r = man.pop(k, None)
        if "StarterContent" in k: bad.append(f"{k} Starter Content")
        digest = sha(f)
        if digest in concept: bad.append(f"{k} is a raw concept image")
        if not r: bad.append(f"{k} missing from art/manifest.csv"); continue
        if not all(r[c] for c in ("source", "tool", "licence", "status")): bad.append(f"{k} incomplete manifest row")
        if re.search(r"art/(concepts|rejected)/", r["source"]) and r["status"] == "final": bad.append(f"{k} is final but its source is an unrebuilt concept image")
        if release and digest != r.get("sha256"): bad.append(f"{k} changed since asset review")
        if release and r["status"] != "final": bad.append(f"{k} is '{r['status']}', not final")
    if release:
        bad.extend(f"{k} missing from Content" for k in sorted(man))
    return bad
def check_texture(f, n=256):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"scale={n}:{n}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    px = lambda x, y: raw[y*n+x]
    mean = lambda v: sum(v)/len(v)
    bad = []
    for axis, g in (("left-right", px), ("top-bottom", lambda x, y: px(y, x))):
        seam = mean([abs(g(n-1, y)-g(0, y)) for y in range(n)])
        inner = [mean([abs(g(x, y)-g(x+1, y)) for y in range(n)]) for x in range(0, n-1, 3)]
        if seam > 1.15*max(inner): bad.append(f"{f} {axis} seam {seam:.1f}, worst inside {max(inner):.1f}")
    q = n//4; cells = [mean([px(x, y) for y in range(j*q, (j+1)*q) for x in range(i*q, (i+1)*q)]) for i in range(4) for j in range(4)]
    spread = (max(cells)-min(cells))/max(mean(cells), 1)
    if spread > .25: bad.append(f"{f} uneven brightness {spread:.0%}, may hold baked light")
    return bad
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--release", action="store_true"); a.add_argument("--content", type=pathlib.Path, default=ROOT/"Game/Content")
    a.add_argument("--text", nargs="*"); a.add_argument("--texture", nargs="*", default=[]); o = a.parse_args()
    t = o.text if o.text is not None else [str(ROOT/p) for p in ("README.md", "docs/01-game-design.md", "docs/02-progression-endgame.md", "docs/03-art-tech-roadmap.md", "docs/06-yard-and-loops.md", "Game/Source/Overburden", "bible/index.html", "bible/data.js", "bible/mocks.js")]
    bad = check_text(t) + check_content(o.content, o.release)
    for f in o.texture: bad += check_texture(f)
    print("\n".join(bad) or "pass"); print("content folder:", "checked" if o.content.is_dir() else "none yet, nothing to check"); sys.exit(bool(bad))
