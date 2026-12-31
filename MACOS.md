# SPEEDBOX for macOS

Use the macos branch for the B14 Mac Direct package. The 29 original parts are preserved under B14/Mac. The Xcode project contains precompiled binaries for Apple silicon and Intel. The minimum system version is macOS 13. The workflow sets the three targets to 3.2.6 (27) in a temporary project. The compiled Flutter UI can retain its original version label.

## Mac identities

The app uses com.speedbox.client.mac, with the .tunnel and .widgets suffixes for the system extension and widget. The team-prefixed Mac App Group is shared by all three. No iPhone capabilities, profiles or UDID are used. The system extension runs separately, so it includes its own copies of Sparkle, four plugins and their FlutterMacOS dependency. The widget uses the host frameworks.

## Archive

In a private repository, relevant owner pushes to macos run the archive workflow. It checks the ZIP digest, restores the versioned framework links, archives the Xcode project in Release and verifies both architectures. An unpublished draft contains the unsigned archive for inspection when requested by the workflow. The archive is an intermediate build.

## Private Developer ID disk image

For B14 build 27 on this public repository, only the original owner push from the reviewed revision on macos may sign. The job checks out that exact commit, withholds signing output from public logs and verifies that the uploaded draft is inaccessible anonymously. Do not publish the drafts. Future signing in a public repository requires separate authorization.

The signing step alone receives SB_MAC_P12, SB_MAC_PASSWORD, SB_MAC_APP, SB_MAC_TUNNEL and SB_MAC_WIDGETS from repository secrets. All except the password hold base64-encoded binary files. The certificate is imported into a temporary keychain. The workflow signs nested helpers and frameworks first, then the tunnel, widget, host and disk image. It checks the profiles, entitlement values, secure timestamps and signatures, and mounts the final DMG read-only to validate its contents. The image is kept in an unpublished draft release. Keep signing keys, profiles and generated binaries out of Git.

B14 is signed only. No notarization was requested for this release. The signing workflow produces the input for a separate notarization job. With authorization for that submission, pin the signed GitHub asset ID, SHA-256 and previous commit in the notary workflow. Submit the image once, require Apple acceptance, staple the ticket and verify Gatekeeper on the image and mounted app. Save the verified DMG in a private draft and deliver its direct download link. Revoke the temporary app-specific password and remove the temporary secrets after processing. Signing alone does not enable the VPN system extension on a standard Mac. Installation and a live VPN connection require a real Mac.
