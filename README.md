# SPEEDBOX 3.2.6 B14 for two registered iPhones

B14 contains the precompiled iOS app, tunnel and widget. GitHub Actions packages and signs the supplied binaries with Xcode. The original B14 package is 3.2.0 (20). The workflow sets the version to 3.2.6 (27) for the app and both extensions in the extracted Xcode project. The compiled Flutter UI can still display its own version label. It contains Runner, PacketTunnel, SpeedWidgets and five frameworks. Minimum iOS version is 15.0.

## Archive check

The iPhone jobs use the 16 original parts directly from `B14/iPhone/`. The joined SHA-256 must equal `ca753fd8de795206ecd1d923c4ba909ce506da0442a07dc680592810fde9a744`. The historical `input/` folder is inactive. The Mac build has a separate branch and kit. In a private repository, relevant source changes trigger an unsigned archive check.

## Signed build

The B14 release is an unpublished GitHub draft named for SPEEDBOX 3.2.6 (27). Its IPA contains profiles tied to two devices. Never publish it, attach it to a public Actions artifact or put its download URL or device data in public logs.

For B14 build 27, the public workflow accepts only the original owner push from the reviewed revision on main. Checkout uses the pinned commit, signing output is suppressed, and the runner checks the draft file name, size and digest. Manual signing and reruns on a public repository are disabled. Future public signing requires separate authorization.

In a private repository, the owner can sign the pinned revision from Actions → SPEEDBOX private IPA on main. For a new kit, review the project and scripts first, commit them and pin that revision in the signing workflow. Keep credentials and provisioning profiles out of Git. Only the signing step gets the following Actions secrets.

| Secret | Content |
| --- | --- |
| SB_P12 | Base64 Apple Distribution PKCS#12, including the private key |
| SB_PASSWORD | Password for this PKCS#12 |
| SB_APP_B12_DUAL | Base64 Ad Hoc profile for com.speedbox.client |
| SB_TUNNEL_B12_DUAL | Base64 Ad Hoc profile for com.speedbox.client.tunnel |
| SB_WIDGETS_B12_DUAL | Base64 Ad Hoc profile for com.speedbox.client.widgets |

Use one certificate and two iPhones in all three profiles. Assign App Group `group.com.speedbox.client` to all three IDs. Enable Network Extensions on the app and the packet tunnel. The runner checks a digest of the two device identifiers before signing and again in all three profiles embedded in the exported IPA. The same three profiles signed builds 25 and 26. Earlier releases remain unchanged. The workflow never registers a device, alters the Apple account, or submits to TestFlight or the App Store.

The workflow checks the launch scene, privacy manifests, frameworks, signatures, extensions and all three embedded Ad Hoc profiles. A completed signing check does not verify launch, VPN functionality or widget behavior on the iPhone.
