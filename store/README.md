# Clean Split for Mac

## Build

Use a Mac with Xcode, Unreal 5.9 and the local licensed assets described in NOTICE. Run from the repository root.

The Mac cook references the Flyer and Lane meshes. The three files under `Game/Content/Mannequin` provide modelling references and stay outside the cooked package. Keep local originals for reproducible builds.

Run `python3 tools/manifest.py` after editing assets. A change to a file, its origin, tool or licence resets its row to `draft`. Review the source and rendered result, then set the reviewed row to `final` in `art/manifest.csv`. Run `python3 tools/slop_check.py --release` before distribution. The signed store build checks these records before packaging. Owner review and playtesting remain separate steps in the quality bar.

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
- Upload the signed package through Transporter. Check processing and test the build through TestFlight before selecting it for review. The local store_build.sh script stops after packaging.

## GitHub Actions

Run `tools/stage_mac.sh verify` to test the current main branch on a hosted Mac. It generates a small app and nested library, signs both distributions, checks notarization credentials with a read-only history request and inspects the packaged versions. It never stages the game, submits a build or publishes a release.

Cook and test the Shipping app locally with the licensed Unreal content. Commit the version and push to main. Run one command from that clean checkout for each destination you want.

| Command | Result |
| --- | --- |
| `tools/stage_mac.sh dmg` | Developer ID signing, Apple notarization and an unpublished GitHub release containing a DMG |
| `tools/stage_mac.sh testflight` | App Store signing and upload to App Store Connect for TestFlight processing |

Each delivery command checks the local game inputs against the signed app and uploads the tested app to a temporary draft and dispatches Mac release on main. The runner checks the commit, archive checksum, bundle ID, version and sandbox. Anyone with repository write access can see the draft. Only stage a build cleared for distribution. Never publish a draft labelled PRIVATE BUILD INPUT. It is deleted after success. If a job fails, retry it from Actions or delete its input draft before staging again.

The DMG contains Clean Split.app and an Applications shortcut. Publish the vYYYY.M.D.N draft after checking the download. The TestFlight route leaves App Review submission to the account owner. No release job runs on push.

Both routes use ASC_KEY_P8 (raw key), ASC_KEY_ID and ASC_ISSUER_ID. Direct downloads use APPLE_DEVID_P12 and APPLE_DEVID_PASSWORD. TestFlight uses APPLE_CERTS_P12, APPLE_CERTS_PASSWORD and APPLE_MAC_PROFILE. Encode both certificate archives and the profile as base64.

For local checks, `tools/mac_dmg.sh --local` signs the app and disk image without requesting notarization. Keep the resulting -local.dmg out of public releases.

Run `bash tests/check_mac_packages.sh` after building the signed store package and local disk image for the same version. This checks the signatures and bundle versions inside both packages without installing them. The two routes can share one build number. Use a fresh build for another TestFlight upload or a new release tag.
