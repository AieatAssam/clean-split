"""Summarise wall-clock stalls recorded by the Unreal pilot, including setup.

Usage: python3 tools/campaign_stalls.py "$TMPDIR/overburden/hands-keys-1280x720-0.log"
"""
from collections import defaultdict
from pathlib import Path
import re
import sys


PAUSE = re.compile(
    r"OREPAUSE (\d+) ms: frame (\d+), game (\d+) render (\d+) gpu (\d+), "
    r".*?mode (\d+) .*?veil ([\d.]+) film (\d+), loaded(.*)"
)
JOB = re.compile(r"OREPLAY \d+ s  beat (-?\d+) job (\d+)")


def report(path):
    by_scene = defaultdict(list)
    job = "startup"
    summary = "No pilot completion recorded"
    with path.open(errors="replace") as log:
        for line in log:
            if "commandline=" in line and "-benchmark" in line:
                print("Fixed step. Use the wall-clock pauses only.")
            if match := JOB.search(line):
                job = "tutorial" if int(match[1]) >= 0 else f"job {match[2]}"
            if "OREPLAY " in line and "done," in line:
                summary = line.split("OREPLAY ")[-1].strip()
            if not (match := PAUSE.search(line)):
                continue
            ms, frame, game, render, gpu, mode = map(int, match.groups()[:6])
            if frame < 60:
                scene = "startup"
            elif float(match[7]) > 0:
                scene = "fade"
            elif int(match[8]):
                scene = "film"
            else:
                scene = "dock" if mode == 0 else "flight"
            by_scene[scene].append((ms, frame, job, game, render, gpu, match[9].strip()))

    print(summary)
    for key, rows in by_scene.items():
        print(f"{key:8} {len(rows):4} over 50 ms, {sum(r[0] >= 100 for r in rows):3} at least 100 ms")
        for ms, frame, where, game, render, gpu, assets in sorted(rows, reverse=True)[:3]:
            print(f"  frame {frame:6}  {ms:4} ms  {where:9}  game {game} render {render} gpu {gpu}  {assets[:90]}")


if __name__ == "__main__":
    report(Path(sys.argv[1]))
