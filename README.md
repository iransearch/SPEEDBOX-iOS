# SPEEDBOX 3.2.1 B8 for a registered iPhone

This private project uses Xcode 27 on GitHub Actions to package a fixed, precompiled iOS app. The original B8 package is 3.2.0 (20). The workflow sets the version to 3.2.1 (21) for the app and both extensions in the extracted Xcode project. The compiled Flutter UI can still display its own version label. It contains Runner, PacketTunnel, SpeedWidgets and four frameworks. Minimum iOS version is 15.0.

## Archive check

The input is the original ZIP at `input/SPEEDBOX.zip` or consecutive binary slices named `input/SPEEDBOX.zip.part000`, `input/SPEEDBOX.zip.part001` and so on. The SHA-256 digest of the joined ZIP must be `c79a00f690605c2813310049b62ee6791cc4e26f651c0e19842afa845de5bd17`. The project and compiled binaries remain inside the ZIP. A push to the default branch changing the input, workflow or build script requests an unsigned Xcode archive check. It requires no Apple credentials and publishes no app.

## Signed build

The private repository's default branch must contain the workflow. For B8 use Actions → SPEEDBOX private IPA → Run workflow on main as the owner. It signs the reviewed B8 revision and saves SPEEDBOX-3.2.1-B8.ipa to an unpublished private draft release. Keep it private. The CI checks the Flutter scene manifest, Main storyboard and engine initialization callback before archiving and after export. Never store signing inputs in Git. That includes all three Ad Hoc profiles. Use a dedicated private repository with trusted maintainers. Only the signing step gets the following Actions secrets.

| Secret | Content |
| --- | --- |
| SB_P12 | Base64 Apple Distribution PKCS#12, including the private key |
| SB_PASSWORD | Password for this PKCS#12 |
| SB_APP | Base64 Ad Hoc profile for com.speedbox.client |
| SB_TUNNEL | Base64 Ad Hoc profile for com.speedbox.client.tunnel |
| SB_WIDGETS | Base64 Ad Hoc profile for com.speedbox.client.widgets |

Use one certificate and one iPhone in all three profiles. Assign App Group `group.com.speedbox.client` to all three IDs. Enable Network Extensions on the app and the packet tunnel. A device fingerprint is checked against the supplied iPhone. The workflow never registers a device, alters the Apple account, or submits to TestFlight or the App Store.

The separate SPEEDBOX iPhone workflow uses Actions artifact storage when manually signed, with a retention period of three days. Draft releases persist independently. The IPA contains embedded provisioning profiles, including the registered device identifier. Treat it as private. Remove the five repository secrets when you no longer need builds. A completed signing check does not verify launch, VPN functionality or widget behavior on the iPhone.
