# SPEEDBOX 3.2.0 (20) · B13

These two Xcode projects contain precompiled app payloads for signing. The iPhone kit is for Ad Hoc distribution on registered devices. The Mac Direct kit is for Developer ID signing and notarization on Intel and Apple silicon. Both kits require signing before installation.

## Restore both ZIPs on macOS

Run the commands below from the repository root in a fresh checkout. They join the numbered parts in order and verify both archives against the SHA-256 checksums from the build. Use the ZIPs only if both checks print `OK`.

```sh
(
set -eu
cd B13
mkdir restored
cat Mac/SPEEDBOX-Mac-Direct-Signing-3.2.0-B13.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-Mac-Direct-Signing-3.2.0-B13.zip
cat iPhone/SPEEDBOX-iPhone-Signing-3.2.0-B13.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-iPhone-Signing-3.2.0-B13.zip
cd restored
shasum -a 256 -c <<'SHA256'
e559c58fceb64c50f59a4bedc8e9af59b07cc840178655abbc0225342aac7468  SPEEDBOX-Mac-Direct-Signing-3.2.0-B13.zip
6faf85ef5fc3f4cd15c20b249d7a65dc372c7390e569e92942b5e0c10b4d86f3  SPEEDBOX-iPhone-Signing-3.2.0-B13.zip
SHA256
)
```

Open the corresponding extracted project in Xcode. Keep Apple signing identities, credentials, provisioning profiles and signed outputs out of this public repository. The earlier kits and signing workflows are unchanged.
