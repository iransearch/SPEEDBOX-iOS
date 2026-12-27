# SPEEDBOX 3.2.0 for a registered iPhone

This private project uses Xcode 27 on GitHub Actions to package a fixed, precompiled iOS app, build 20. It contains Runner, PacketTunnel, SpeedWidgets and five frameworks. Minimum iOS version is 17.0.

## Archive check

The input is the original ZIP at `input/SPEEDBOX.zip` or consecutive binary slices named `input/SPEEDBOX.zip.part000`, `input/SPEEDBOX.zip.part001` and so on. The SHA-256 digest of the joined ZIP must be `01b7c4ff914380f858c3b55d5cea1e1596f88618c957e896ae37d5321f59feab`. The project and compiled binaries remain inside the ZIP. A push to the default branch changing the input, workflow or build script requests an unsigned Xcode archive check. It requires no Apple credentials and publishes no app.

## Signed build

The private repository's default branch must contain the workflow. Use Actions → SPEEDBOX iPhone → Run workflow with signing enabled, or use the Windows helper. Never store signing inputs in Git. That includes all three Ad Hoc profiles. Use a dedicated private repository with trusted maintainers. Only the signing step gets the following Actions secrets.

| Secret | Content |
| --- | --- |
| SB_P12 | Base64 Apple Distribution PKCS#12, including the private key |
| SB_PASSWORD | Password for this PKCS#12 |
| SB_APP | Base64 Ad Hoc profile for com.speedbox.client |
| SB_TUNNEL | Base64 Ad Hoc profile for com.speedbox.client.tunnel |
| SB_WIDGETS | Base64 Ad Hoc profile for com.speedbox.client.widgets |

Use one certificate and one iPhone in all three profiles. Assign App Group `group.com.speedbox.client` to all three IDs. Enable Network Extensions on the app and the packet tunnel. A device fingerprint is checked against the supplied iPhone. The workflow never registers a device, alters the Apple account, or submits to TestFlight or the App Store.

Only a verified signed IPA is uploaded as a private Actions artifact. It is retained for three days. It contains embedded provisioning profiles, including the registered device identifier. Treat it as private. Remove the five repository secrets when you no longer need builds. A completed signing check does not verify launch, VPN functionality or widget behavior on the iPhone.
