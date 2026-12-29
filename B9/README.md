# SPEEDBOX 3.2.0 (20) · B9

These are the original private iPhone Ad Hoc and Mac Direct signing kits. Each ZIP is stored as consecutive binary parts. The iPhone archive has 16 parts and the Mac archive has 28. Both require signing before installation.

## Restore both ZIPs on macOS

From the repository root, run the following in Terminal. It writes to a new folder at `B9/restored` and verifies both SHA-256 checksums. Use the ZIPs only if both lines say `OK`.

```sh
(
set -eu
cd B9
mkdir restored
cat Mac/SPEEDBOX-Mac-Direct-Signing-3.2.0-B9.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-Mac-Direct-Signing-3.2.0-B9.zip
cat iPhone/SPEEDBOX-iPhone-Signing-3.2.0-B9.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-iPhone-Signing-3.2.0-B9.zip
cd restored
shasum -a 256 -c <<'SHA256'
7c792d43befc1c27e6327a4fb57d70fb19897e8127869e65de6a5b11de96b461  SPEEDBOX-Mac-Direct-Signing-3.2.0-B9.zip
1f6df79d186b9df818fc6d8111451dab6cb169fbb9b6474d391fae3a0231c83b  SPEEDBOX-iPhone-Signing-3.2.0-B9.zip
SHA256
)
```

Keep the restored ZIPs, Apple credentials and provisioning profiles out of Git. The B9 folder is separate from the existing B8 build input.
