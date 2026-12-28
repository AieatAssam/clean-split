"""Clean Split release versions. The Unreal build counter belongs to UBT."""
import argparse
from datetime import date
from pathlib import Path
import plistlib
import re

CONFIG = Path(__file__).resolve().parents[1] / "Game/Config/DefaultGame.ini"
FIELD = re.compile(r"^ProjectVersion=(.+)$", re.M)


def apple(full):
    if not re.fullmatch(r"20[0-9]{2}(?:\.[1-9][0-9]?){3}", full):
        raise ValueError("expected YYYY.M.D.N with a daily build from 1 to 99")
    y, m, d, n = map(int, full.split("."))
    day = date(y, m, d)
    return full.rsplit(".", 1)[0], f"{day:%y%m%d}{n:02d}"


def choose(last, today, explicit=None):
    prefix = f"{today.year}.{today.month}.{today.day}"
    n = int(last.split(".")[-1]) + 1 if last.startswith(prefix + ".") else 1
    full = explicit or f"{prefix}.{n}"
    _, build = apple(full)
    if last != "0.0.1" and build < apple(last)[1]:
        raise ValueError("build number would go backwards")
    return full


def stamp(info, full):
    data = plistlib.loads(info.read_bytes())
    data["CFBundleShortVersionString"], data["CFBundleVersion"] = apple(full)
    data["CFBundleName"] = data["CFBundleDisplayName"] = "Clean Split"
    info.write_bytes(plistlib.dumps(data, fmt=plistlib.FMT_BINARY))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", nargs="?")
    parser.add_argument("--stamp", type=Path, metavar="Info.plist")
    parser.add_argument("--current", action="store_true")
    args = parser.parse_args()
    config = CONFIG.read_text()
    last, = FIELD.findall(config)
    try:
        if args.stamp or args.current:
            apple(last)
            if args.version and last != args.version:
                raise ValueError("project version changed during packaging")
            if args.stamp:
                stamp(args.stamp, last)
            print(last)
        else:
            full = choose(last, date.today(), args.version)
            CONFIG.write_text(FIELD.sub("ProjectVersion=" + full, config))
            print(full)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
