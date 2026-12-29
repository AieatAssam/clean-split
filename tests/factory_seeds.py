"""Run every unassisted factory seed even if an earlier one stalls."""
import csv
from pathlib import Path
import re
import subprocess
import sys

jobs = [8, 12, 13, 14, 16, 17, 20]
runner = Path(sys.argv[1]).resolve()
rows = csv.writer(sys.stdout)
rows.writerow(["seed", "status", "hours", "trips", *(f"job_{j}" for j in jobs)])
failed = []
for seed in range(1, 101):
    run = subprocess.run([runner, "factory", str(seed)], capture_output=True, text=True)
    points = re.findall(r"^job (\d+) +([\d.]+) h +(\d+) trips \(\+(\d+)\)", run.stdout, re.M)
    valid = run.returncode == 0 and [int(p[0]) for p in points] == jobs
    if not valid:
        failed.append(seed)
        print(f"Seed {seed} failed\n{run.stdout}{run.stderr}", file=sys.stderr)
    time, trips = points[-1][1:3] if points else ("", "")
    rows.writerow([seed, "pass" if valid else "fail", time, trips, *(p[3] for p in points)])
print(f"{100 - len(failed)}/100 passed", file=sys.stderr)
sys.exit(bool(failed))
