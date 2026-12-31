# SPEEDBOX 3.2.0 (20) · B14

These two Xcode projects contain precompiled app payloads for signing. The iPhone kit is for Ad Hoc distribution on registered devices. The Mac Direct kit is for Developer ID signing and notarization on Intel and Apple silicon. Both kits require signing before installation.

## Restore both ZIPs on macOS

Run the commands below from the repository root in a fresh checkout. They join the numbered parts in order and verify both archives against the SHA-256 checksums from the build. Use the ZIPs only if both checks print `OK`.

```sh
(
set -eu
cd B14
mkdir restored
cat Mac/SPEEDBOX-Mac-Direct-Signing-3.2.0-B14.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-Mac-Direct-Signing-3.2.0-B14.zip
cat iPhone/SPEEDBOX-iPhone-Signing-3.2.0-B14.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-iPhone-Signing-3.2.0-B14.zip
cd restored
shasum -a 256 -c <<'SHA256'
f7de65ef9b361f6e23ab75947963bbe8d99157a573c992bb8df61ed995bffbb4  SPEEDBOX-Mac-Direct-Signing-3.2.0-B14.zip
ca753fd8de795206ecd1d923c4ba909ce506da0442a07dc680592810fde9a744  SPEEDBOX-iPhone-Signing-3.2.0-B14.zip
SHA256
)
```

Open the corresponding extracted project in Xcode. Keep Apple signing identities, credentials, provisioning profiles and signed outputs out of this public repository. The earlier kits and signing workflows are unchanged.
