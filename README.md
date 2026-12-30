# SPEEDBOX 3.2.3 B11 for a registered iPhone

This private project uses Xcode 27 on GitHub Actions to package a fixed, precompiled iOS app. The original B11 package is 3.2.0 (20). The workflow sets the version to 3.2.3 (23) for the app and both extensions in the extracted Xcode project. The compiled Flutter UI can still display its own version label. It contains Runner, PacketTunnel, SpeedWidgets and five frameworks. Minimum iOS version is 15.0.

## Archive check

The iPhone jobs use the 16 original parts directly from `B11/iPhone/`. The joined SHA-256 must equal `cd3dcb54f01064cbb98a83657edae67723cb564c1e95584c86c4c991e262dcdb`. The historical `input/` folder is inactive. The Mac build has a separate branch and kit. Relevant source changes trigger an unsigned archive check.

## Signed build

The private repository's default branch must contain the workflow. For B11 use Actions → SPEEDBOX private IPA → Run workflow on main as the owner. It signs the reviewed B11 revision and saves SPEEDBOX-3.2.3-B11.ipa to an unpublished private draft release. Only the owner can start signing on main. To sign a new revision, review and commit the kit and build script first. Pin that commit in the signing workflow and update its push guard to match the preceding commit. Keep the IPA private. CI verifies the Flutter scene, Main storyboard, engine initialization callback and frameworks. It runs the B11 privacy manifest checks on the archive and on the exported app. Never store signing inputs in Git. That includes all three Ad Hoc profiles. Use a dedicated private repository with trusted maintainers. Only the signing step gets the following Actions secrets.

| Secret | Content |
| --- | --- |
| SB_P12 | Base64 Apple Distribution PKCS#12, including the private key |
| SB_PASSWORD | Password for this PKCS#12 |
| SB_APP | Base64 Ad Hoc profile for com.speedbox.client |
| SB_TUNNEL | Base64 Ad Hoc profile for com.speedbox.client.tunnel |
| SB_WIDGETS | Base64 Ad Hoc profile for com.speedbox.client.widgets |

Use one certificate and one iPhone in all three profiles. Assign App Group `group.com.speedbox.client` to all three IDs. Enable Network Extensions on the app and the packet tunnel. A device fingerprint is checked against the supplied iPhone. The workflow never registers a device, alters the Apple account, or submits to TestFlight or the App Store.

Manual signing in the SPEEDBOX iPhone workflow uses the same pinned private IPA workflow and GitHub Releases storage. The IPA contains embedded provisioning profiles, including the registered device identifier. Treat it as private. Remove the five repository secrets when you no longer need builds. A completed signing check does not verify launch, VPN functionality or widget behavior on the iPhone.
