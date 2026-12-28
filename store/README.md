# Clean Split for Mac

## Build

Use a Mac with Xcode, Unreal 5.9 and the local licensed content described in NOTICE. Check that Game/Content/Mannequin and Game/Content/Film/SM_Flyer.uasset are present before cooking. Run from the repository root.

```sh
tools/store_build.sh mac --preview
tools/bump_version.sh --current
```

Each pack advances ProjectVersion in Game/Config/DefaultGame.ini. The first build of the local day is YYYY.M.D.1. The counter stops at 99. For example, 2026.12.28.2 gives Mac version 2026.12.28 and build 26122802. Unreal manages its own package counter. To reproduce a build, pass the full version as the last argument. Check the last uploaded build before choosing a number on another branch or machine.

Test Build/Mac/Clean Split.app. The preview installer in Build/store is unsigned. Keep the app and its matching checkout together until signing.

## Sign the tested build

Install Apple Distribution and 3rd Party Mac Developer Installer identities with private keys in the login keychain. Download a Mac App Store distribution profile for `net.aieat.cleansplit` issued against that distribution certificate. Keep it outside the repository.

```sh
REUSE_BUILD=1 tools/store_build.sh mac ~/Downloads/cleansplit_mac.provisionprofile
```

Omit REUSE_BUILD to cook a new version. Signing happens on a copy. Only the signed clean-split-YYYY.M.D.N.pkg goes to Apple. Verify the installer signature in the build output. Commit the version and tag the tested revision vYYYY.M.D.N.

## Submission checklist

- Use the macOS record for Clean Split, English (UK), bundle ID above. Suggested SKU for a new record is clean-split-mac.
- Review [listing copy](mac-store/listing.md) and [screenshots](mac-store/screenshots). The images come from the keyboard campaign and yard replay at RES=2560x1600 with the game HUD visible.
- Publish [support](SUPPORT.md) and [privacy](PRIVACY.md) at publicly reachable URLs. Check both and the issue tracker while signed out.
- Verify content rights, age rating, privacy answers, export compliance, pricing and availability with the account owner.
- Upload the signed package through Transporter. Check processing and test the build through TestFlight before selecting it for review. These scripts never upload or submit.
