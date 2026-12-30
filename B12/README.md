# SPEEDBOX 3.2.0 (20) · B12

These two Xcode projects contain precompiled app payloads for signing. The iPhone kit is for Ad Hoc distribution on registered devices. The Mac Direct kit is for Developer ID signing and notarization on Intel and Apple silicon. Both kits require signing before installation.

## Restore both ZIPs on macOS

Run the commands below from the repository root in a fresh checkout. They join the numbered parts in order and verify both archives against the SHA-256 checksums from the build. Use the ZIPs only if both checks print `OK`.

```sh
(
set -eu
cd B12
mkdir restored
cat Mac/SPEEDBOX-Mac-Direct-Signing-3.2.0-B12.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-Mac-Direct-Signing-3.2.0-B12.zip
cat iPhone/SPEEDBOX-iPhone-Signing-3.2.0-B12.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-iPhone-Signing-3.2.0-B12.zip
cd restored
shasum -a 256 -c <<'SHA256'
17cfae8664e86373af9572adae656aec1eb15db8eb3eac7a9a8f2680b76a0894  SPEEDBOX-Mac-Direct-Signing-3.2.0-B12.zip
9b53c468583d5c12773efdb1be8bdcdef225b4da61bec41c3d0d4a5de25baa34  SPEEDBOX-iPhone-Signing-3.2.0-B12.zip
SHA256
)
```

Open the corresponding extracted project in Xcode. Keep Apple signing identities, credentials, provisioning profiles and signed outputs out of this public repository. The earlier kits and signing workflows are unchanged.
