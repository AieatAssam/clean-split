"""Preflight the Mac profile and the final staged app before productbuild."""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import plistlib
import re
import sys

if __package__:
    from .mac_version import apple
else:
    from mac_version import apple

BUNDLE = "net.aieat.cleansplit"
TEAM = "com.apple.developer.team-identifier"
APP_ID = "com.apple.application-identifier"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def match(profile, identities):
    team = profile["TeamIdentifier"][0]
    ent = profile["Entitlements"]
    require("OSX" in profile["Platform"], "Expected a macOS profile")
    require(not profile.get("ProvisionedDevices") and not profile.get("ProvisionsAllDevices")
            and not ent.get("com.apple.security.get-task-allow"), "Expected a Mac App Store profile")
    require(profile["ExpirationDate"] > datetime.now(timezone.utc).replace(tzinfo=None), "Expired profile")
    require(ent[TEAM] == team and ent[APP_ID] == profile["ApplicationIdentifierPrefix"][0] + "." + BUNDLE,
            "Wrong profile team or bundle ID")
    fingerprints = {hashlib.sha1(cert).hexdigest().upper() for cert in profile["DeveloperCertificates"]}

    def signer(kind):
        for line in identities.splitlines():
            key = re.search(r'([A-F0-9]{40}) "' + re.escape(kind) + r': ', line)
            if key and f"({team})" in line and (kind != "Apple Distribution" or key[1] in fingerprints):
                return key[1]
        raise ValueError("Missing matching " + kind + " identity")

    return signer("Apple Distribution"), signer("3rd Party Mac Developer Installer")


def main(tmp, version=None):
    profile = tmp / "profile.plist"
    if profile.exists():
        data = plistlib.loads(profile.read_bytes())
        ids = match(data, (tmp / "identities").read_text())
        if not version:
            print(*ids)
            return
    info = plistlib.loads((tmp / "Clean Split.app/Contents/Info.plist").read_bytes())
    require(info["CFBundleIdentifier"] == BUNDLE, "Wrong bundle identifier")
    require((info["CFBundleShortVersionString"], info["CFBundleVersion"]) == apple(version),
            "Rebuild the app with the current version")
    ent = plistlib.loads((tmp / "sandbox.plist").read_bytes())
    require(ent == {"com.apple.security.app-sandbox": True}, "Review unexpected app entitlements")
    if profile.exists():
        for key in (APP_ID, TEAM):
            ent[key] = data["Entitlements"][key]
        (tmp / "store.plist").write_bytes(plistlib.dumps(ent))


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), *sys.argv[2:])
    except (ValueError, KeyError, IndexError) as error:
        sys.exit(f"Mac preflight failed: {error}")
