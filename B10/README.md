# SPEEDBOX 3.2.0 (20) · B10

These are the original private iPhone Ad Hoc and Mac Direct signing kits. Each ZIP is stored as consecutive binary parts. The iPhone archive has 16 parts and the Mac archive has 28. Both require signing before installation.

## Restore both ZIPs on macOS

From the repository root, run the following in Terminal. It writes to a new folder at `B10/restored` and verifies both SHA-256 checksums. Use the ZIPs only if both lines say `OK`.

```sh
(
set -eu
cd B10
mkdir restored
cat Mac/SPEEDBOX-Mac-Direct-Signing-3.2.0-B10.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-Mac-Direct-Signing-3.2.0-B10.zip
cat iPhone/SPEEDBOX-iPhone-Signing-3.2.0-B10.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-iPhone-Signing-3.2.0-B10.zip
cd restored
shasum -a 256 -c <<'SHA256'
8d04a495aa7cfa44ece910120c543ca87620b67424b05260364d2d04bfff1a8f  SPEEDBOX-Mac-Direct-Signing-3.2.0-B10.zip
651b31afcebac7f06a73aafbd6a82b96bc078604aa35491cd64d82d35ba4d8bb  SPEEDBOX-iPhone-Signing-3.2.0-B10.zip
SHA256
)
```

Keep the restored ZIPs, Apple credentials and provisioning profiles out of Git. The B10 folder is separate from the existing build input and B9 folder.
