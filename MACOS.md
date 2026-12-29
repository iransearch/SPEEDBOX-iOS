# SPEEDBOX for macOS

Use the macos branch for the B9 Mac Direct package. The 28 original parts are preserved under B9/Mac. The Xcode project contains precompiled binaries for Apple silicon and Intel. The minimum system version is macOS 13. The workflow sets the three targets to 3.2.2 (22) in a temporary project. The compiled Flutter UI can retain its original version label.

## Mac identities

The app uses com.speedbox.client.mac, with the .tunnel and .widgets suffixes for the system extension and widget. The team-prefixed Mac App Group is shared by all three. No iPhone capabilities, profiles or UDID are used. The system extension runs separately, so it includes its own copies of Sparkle, four plugins and their FlutterMacOS dependency. The widget uses the host frameworks.

## Archive

Relevant owner pushes to macos run the archive workflow. It checks the ZIP digest, restores the versioned framework links, archives the Xcode project in Release and verifies both architectures. An unpublished draft contains the unsigned archive for inspection when requested by the workflow. The archive is an intermediate build.

## Private Developer ID disk image

The separate signing workflow is restricted to this private repository, the owner and the macos branch. For another copy of this exact build, rerun the signed job in GitHub Actions. For a future revision, review the source, commit it, then update the source revision in the signing workflow and push that workflow on macos. Only a change to that workflow requests signing.

The signing step alone receives SB_MAC_P12, SB_MAC_PASSWORD, SB_MAC_APP, SB_MAC_TUNNEL and SB_MAC_WIDGETS from repository secrets. All except the password hold base64-encoded binary files. The certificate is imported into a temporary keychain. The workflow signs nested helpers and frameworks first, then the tunnel, widget, host and disk image. It checks the profiles, entitlement values, secure timestamps and signatures, and mounts the final DMG read-only to validate its contents. The image is kept in an unpublished draft release. Keep signing keys, profiles and generated binaries out of Git.

This workflow does not submit software to Apple's notary service. A Developer ID signature alone is insufficient to activate the VPN system extension on a standard Mac. Complete notarization before distribution. No installation or live VPN connection is tested by this job.
