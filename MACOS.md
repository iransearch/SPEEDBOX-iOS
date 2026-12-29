# SPEEDBOX for macOS

This branch builds the Mac Direct package from B9/Mac in the private repository. It preserves the original 28 parts. The project already contains compiled binaries for Apple silicon and Intel. Xcode packages the three targets for macOS 13 or later. Each target is set to 3.2.2 (22) in a temporary project. A built-in Flutter label can still show the original version.

The Mac workflow runs on relevant owner pushes to the macos branch. It checks the ZIP digest, restores the versioned framework links, embeds the system extension's dependencies, and verifies both architectures. The widget can use the host's frameworks. The system extension needs its own copies of Sparkle, four plugins and FlutterMacOS. The original host executable and extension binaries are unchanged during packaging.

The workflow stores the unsigned .xcarchive ZIP in an unpublished draft. This is a build intermediate. The VPN needs a Developer ID Application signature, the Mac provisioning profiles and notarization for direct distribution. The iPhone certificate and UDID are not used. Keep all private signing material outside Git.
