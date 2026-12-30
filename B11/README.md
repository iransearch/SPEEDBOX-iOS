# SPEEDBOX 3.2.0 (20) · B11

These are the original private iPhone Ad Hoc and Mac Direct signing kits. Each ZIP is stored as consecutive binary parts. The iPhone archive has 16 parts and the Mac archive has 28. Both require signing before installation.

## Restore both ZIPs on macOS

From the repository root, run the following in Terminal. It writes to a new folder at `B11/restored` and verifies both SHA-256 checksums. Use the ZIPs only if both lines say `OK`.

```sh
(
set -eu
cd B11
mkdir restored
cat Mac/SPEEDBOX-Mac-Direct-Signing-3.2.0-B11.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-Mac-Direct-Signing-3.2.0-B11.zip
cat iPhone/SPEEDBOX-iPhone-Signing-3.2.0-B11.zip.part[0-9][0-9][0-9] > restored/SPEEDBOX-iPhone-Signing-3.2.0-B11.zip
cd restored
shasum -a 256 -c <<'SHA256'
c7e59b426574608c82c949813b235e4cd3ea9a446bdbd12067ba51b2ed42574d  SPEEDBOX-Mac-Direct-Signing-3.2.0-B11.zip
cd3dcb54f01064cbb98a83657edae67723cb564c1e95584c86c4c991e262dcdb  SPEEDBOX-iPhone-Signing-3.2.0-B11.zip
SHA256
)
```

Keep the restored ZIPs, Apple credentials and provisioning profiles out of Git. The B11 folder is separate from the existing build input and earlier packages.
