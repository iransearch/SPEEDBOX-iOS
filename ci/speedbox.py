"""Archive the exact supplied iPhone payload. Secrets enter only the signing step."""
import base64
import datetime as dt
import hashlib
import os
from pathlib import Path
import plistlib
import re
import secrets
import shutil
import stat
import subprocess as sp
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(os.environ.get("RUNNER_TEMP", tempfile.gettempdir())) / "speedbox-build"
PROJECT = WORK / "SPEEDBOX-iPhone-Signing"
ARCHIVE = WORK / "SPEEDBOX.xcarchive"
PBX = Path("SPEEDBOX.xcodeproj/project.pbxproj")
SOURCE_HASH = "9b53c468583d5c12773efdb1be8bdcdef225b4da61bec41c3d0d4a5de25baa34"
# SHA-256 of the two uppercase UDIDs, sorted and separated by a single newline.
DEVICE_SET_HASH = "590aa7436cb74442adbca68b860206ee6fe47e609b644d068b869d6814ed3173"
BASE = "com.speedbox.client"
GROUP = "group." + BASE
TARGETS = {"Runner": ("SB_APP", BASE), "PacketTunnel": ("SB_TUNNEL", BASE + ".tunnel"),
           "SpeedWidgets": ("SB_WIDGETS", BASE + ".widgets")}
VPN = "com.apple.developer.networking.networkextension"
GROUPS = "com.apple.security.application-groups"
VERSION = "3.2.4"
BUILD = "25"
MIN_IOS = "15.0"
FRAMEWORKS = {"App", "Flutter", "mobile_scanner", "path_provider_foundation", "url_launcher_ios"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return plistlib.loads(path.read_bytes())


def write(path, data):
    path.write_bytes(plistlib.dumps(data))


def run(*args, **kw):
    return sp.run(args, check=True, **kw)


def output(*args):
    return sp.check_output(args)


def unpack(inputs, work):
    work.mkdir(parents=True, exist_ok=False)
    archive = work / "input.zip"
    parts = [inputs / f"SPEEDBOX-iPhone-Signing-3.2.0-B12.zip.part{i:03}" for i in range(16)]
    require(sorted(inputs.glob("*.part*")) == parts, "Expected exactly 16 numbered B12 iPhone parts.")
    require(all(p.is_file() and not p.is_symlink() for p in parts), "Invalid iPhone input.")
    with archive.open("wb") as stream:
        for part in parts:
            with part.open("rb") as src:
                shutil.copyfileobj(src, stream)
    require(hashlib.sha256(archive.read_bytes()).hexdigest() == SOURCE_HASH,
            "The supplied SPEEDBOX ZIP does not match the reviewed release.")
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            rel = Path(item.filename)
            require(not rel.is_absolute() and ".." not in rel.parts and
                    not stat.S_ISLNK(item.external_attr >> 16), "Unsafe entry.")
            path = Path(z.extract(item, work))
            if path.is_file() and (item.external_attr >> 16) & 0o111:
                path.chmod(0o755)
    archive.unlink()


def check_iphone_launch(base, info):
    manifest = info.get('UIApplicationSceneManifest', {})
    roles = manifest.get('UISceneConfigurations', {})
    scenes = roles.get('UIWindowSceneSessionRoleApplication', [])
    require(manifest.get('UIApplicationSupportsMultipleScenes') is False and len(scenes) == 1,
            'Missing or invalid iPhone scene manifest')
    scene = scenes[0]
    require(scene.get('UISceneClassName') == 'UIWindowScene'
            and scene.get('UISceneDelegateClassName') == 'FlutterSceneDelegate'
            and scene.get('UISceneStoryboardFile') == 'Main', 'Invalid Flutter scene configuration')
    require((base/'Base.lproj/Main.storyboardc/Info.plist').is_file(), 'Missing Main storyboard')
    require(b'didInitializeImplicitFlutterEngine:' in (base/info['CFBundleExecutable']).read_bytes(),
            'Missing Flutter engine initialization callback')


def check_frameworks(folder):
    require({p.stem for p in folder.glob("*.framework")} == FRAMEWORKS, "Unexpected framework set.")
    for name in FRAMEWORKS:
        framework = folder / (name + ".framework")
        require(os.access(framework / name, os.X_OK), "Missing " + name)
        minimum = read(framework / "Info.plist")["MinimumOSVersion"]
        parts = tuple(map(int, minimum.split(".")))
        require(parts + (0,) * (3 - len(parts)) <= (15, 0, 0), name + " requires iOS " + minimum)


def verify_inputs(project):
    pbx = read(project / PBX)
    found = set()
    for obj in pbx["objects"].values():
        if obj["isa"] != "PBXNativeTarget":
            continue
        name = obj["name"]
        found.add(name)
        _, bid = TARGETS[name]
        cfgs = pbx["objects"][obj["buildConfigurationList"]]["buildConfigurations"]
        require(len(cfgs) == 1, "Unexpected project configuration.")
        cfg = pbx["objects"][cfgs[0]]["buildSettings"]
        info = read(project / cfg["INFOPLIST_FILE"])
        rights = read(project / cfg["CODE_SIGN_ENTITLEMENTS"])
        require(info["CFBundleIdentifier"] == cfg["PRODUCT_BUNDLE_IDENTIFIER"] == bid and
                info["CFBundleShortVersionString"] == cfg["MARKETING_VERSION"] == "3.2.0" and
                info["CFBundleVersion"] == cfg["CURRENT_PROJECT_VERSION"] == "20" and
                info["MinimumOSVersion"] == cfg["IPHONEOS_DEPLOYMENT_TARGET"] == MIN_IOS, "Unexpected version or identifier for " + name)
        require(cfg["SB_GROUP"] == GROUP and rights[GROUPS] == ["$(SB_GROUP)"] and
                info["SBGroup"] == "$(SB_GROUP)", "Unexpected App Group for " + name)
        if name != "SpeedWidgets":
            require("packet-tunnel-provider" in rights[VPN], "Tunnel entitlement missing")
        require(os.access(project / name / "Payload" / name, os.X_OK), "Executable missing for " + name)
    require(found == set(TARGETS), "Wrong Xcode targets.")
    check_iphone_launch(project / "Runner/Payload", read(project / "Runner/Info.plist"))
    check_frameworks(project / "Runner/Frameworks")
    print("Verified B12 input, 3 targets and 5 frameworks for iOS 15.", flush=True)


def set_version(project):
    """Update only the extracted copy. The B12 ZIP and precompiled code remain unchanged."""
    pbx = read(project / PBX)
    updated = set()
    for obj in pbx["objects"].values():
        cfg = obj.get("buildSettings", {})
        bid = cfg.get("PRODUCT_BUNDLE_IDENTIFIER")
        if not bid:
            continue
        path = project / cfg["INFOPLIST_FILE"]
        info = read(path)
        require(info["CFBundleIdentifier"] == bid, "Version target mismatch.")
        cfg.update(MARKETING_VERSION=VERSION, CURRENT_PROJECT_VERSION=BUILD)
        info.update(CFBundleShortVersionString=VERSION, CFBundleVersion=BUILD)
        write(path, info)
        updated.add(bid)
    require(updated == {bid for _, bid in TARGETS.values()}, "Missing target for version update.")
    write(project / PBX, pbx)
    print(f"Packaging SPEEDBOX {VERSION} ({BUILD}) from B12.", flush=True)


def decode_profile(path):
    return plistlib.loads(output("security", "cms", "-D", "-i", path))


def validate_devices(profile, target):
    devices = profile.get("ProvisionedDevices", [])
    require(isinstance(devices, list) and len(devices) == 2 and
            all(isinstance(d, str) and d.isascii() for d in devices),
            "Expected two devices for " + target)
    ids = sorted(d.upper() for d in devices)
    digest = hashlib.sha256("\n".join(ids).encode("ascii")).hexdigest()
    require(ids[0] != ids[1] and digest == DEVICE_SET_HASH,
            "Unexpected device selection for " + target)


def validate_profile(profile, target, team=None):
    bid = TARGETS[target][1]
    teams = profile.get("TeamIdentifier", [])
    require(len(teams) == 1 and re.fullmatch(r"[A-Z0-9]{10}", teams[0]) and
            (team is None or teams[0] == team), "Incorrect signing team for " + target)
    rights = profile["Entitlements"]
    prefix, _, bundle = rights.get("application-identifier", "").partition(".")
    require(prefix in profile["ApplicationIdentifierPrefix"] and bundle == bid,
            "Wrong App ID for " + target + ". Expected " + bid)
    require("iOS" in profile["Platform"] and not profile.get("ProvisionsAllDevices") and
            not rights.get("get-task-allow") and GROUP in rights.get(GROUPS, []),
            "Use an iOS Ad Hoc profile with " + GROUP + " for " + target)
    validate_devices(profile, target)
    if target != "SpeedWidgets":
        require("packet-tunnel-provider" in rights.get(VPN, []), "Enable Network Extensions for " + target)
    now = dt.datetime.now(dt.timezone.utc)
    expiry = profile["ExpirationDate"].replace(tzinfo=dt.timezone.utc)
    require(expiry > now, "Expired profile for " + target)
    require(re.fullmatch(r"[0-9a-fA-F-]{36}", profile["UUID"]), "Invalid profile UUID")
    return teams[0]


def manual_settings(project, profiles, team, cert, export):
    pbx = read(project / PBX)
    by_id = {TARGETS[name][1]: profile["UUID"] for name, profile in profiles.items()}
    require(len(set(by_id.values())) == 3, "Use one distinct profile per target.")
    assigned = set()
    for obj in pbx["objects"].values():
        settings = obj.get("buildSettings", {})
        bid = settings.get("PRODUCT_BUNDLE_IDENTIFIER")
        if bid:
            settings.update(DEVELOPMENT_TEAM=team, CODE_SIGN_STYLE="Manual",
                            CODE_SIGN_IDENTITY="Apple Distribution", PROVISIONING_PROFILE_SPECIFIER=by_id[bid])
            assigned.add(bid)
    require(assigned == set(by_id), "Profile mapping failed.")
    write(project / PBX, pbx)
    opts = read(project / "Export.plist")
    opts.update(teamID=team, method="release-testing", signingStyle="manual",
                provisioningProfiles=by_id, signingCertificate=cert)
    write(export, opts)


def verify_bundle(app):
    check_iphone_launch(app, read(app / "Info.plist"))
    check_frameworks(app / "Frameworks")
    run(sys.executable, "-I", PROJECT / "check_export.py", "--privacy", app)
    launcher = Path("url_launcher_ios.framework/url_launcher_ios_privacy.bundle/PrivacyInfo.xcprivacy")
    require((app / "Frameworks" / launcher).is_file(), "Missing URL launcher privacy manifest.")
    print("B12 scene, storyboard and Flutter engine callback verified.", flush=True)
    for name, (_, bid) in TARGETS.items():
        bundle = app if name == "Runner" else app / "PlugIns" / (name + ".appex")
        info = read(bundle / "Info.plist")
        require(info["CFBundleIdentifier"] == bid and info["SBGroup"] == GROUP and
                info["CFBundleShortVersionString"] == VERSION and info["CFBundleVersion"] == BUILD and
                info["MinimumOSVersion"] == MIN_IOS,
                "Unexpected metadata for " + name)
        exe = bundle / info["CFBundleExecutable"]
        require(os.access(exe, os.X_OK), "Missing executable " + name)
        run("xcrun", "lipo", exe, "-verify_arch", "arm64")
    for name in FRAMEWORKS:
        binary = app / "Frameworks" / (name + ".framework") / name
        run("xcrun", "lipo", binary, "-verify_arch", "arm64")


def archive(signed):
    args = [] if signed else ["CODE_SIGNING_ALLOWED=NO", "CODE_SIGNING_REQUIRED=NO"]
    run("xcodebuild", "-quiet", "-project", "SPEEDBOX.xcodeproj", "-scheme", "SPEEDBOX",
        "-configuration", "Release", "-destination", "generic/platform=iOS",
        "-archivePath", ARCHIVE, "-derivedDataPath", WORK / "Derived", *args, "archive", cwd=PROJECT)
    verify_bundle(ARCHIVE / "Products/Applications/Runner.app")
    print("Archive structure and arm64 binaries verified.", flush=True)


def verify_code(bundle, team):
    run("codesign", "--verify", "--strict", "--deep", bundle)
    details = sp.check_output(["codesign", "-dv", "--verbose=4", bundle], stderr=sp.STDOUT).decode()
    require("TeamIdentifier=" + team in details and "Authority=Apple Distribution:" in details,
            "Unexpected signing identity for " + bundle.name)


def verify_ipa(ipa, team, profiles):
    verify = WORK / "unpacked"
    run("ditto", "-x", "-k", ipa, verify)
    apps = list((verify / "Payload").glob("*.app"))
    require(len(apps) == 1, "Missing or ambiguous app.")
    app = apps[0]
    verify_bundle(app)
    require({p.name for p in (app / "PlugIns").glob("*.appex")} ==
            {"PacketTunnel.appex", "SpeedWidgets.appex"}, "Unexpected extensions.")
    for framework in (app / "Frameworks").glob("*.framework"):
        verify_code(framework, team)
    for name in TARGETS:
        bundle = app if name == "Runner" else app / "PlugIns" / (name + ".appex")
        p = decode_profile(bundle / "embedded.mobileprovision")
        validate_profile(p, name, team)
        require(p["UUID"] == profiles[name]["UUID"], "Export changed profile for " + name)
        verify_code(bundle, team)
        rights = plistlib.loads(output("codesign", "--display", "--entitlements", "-", "--xml", bundle))
        require(GROUP in rights.get(GROUPS, []) and not rights.get("get-task-allow") and
                rights.get("com.apple.developer.team-identifier") == team, "Signed entitlements mismatch.")
        if name != "SpeedWidgets":
            require("packet-tunnel-provider" in rights.get(VPN, []), "Missing signed tunnel capability.")
        require(rights["application-identifier"] == p["Entitlements"]["application-identifier"],
                "Signed application identifier mismatch.")


def result(ipa):
    folder = ROOT / "output"
    folder.mkdir(exist_ok=True)
    target = folder / f"SPEEDBOX-{VERSION}-B12-Build{BUILD}.ipa"
    shutil.copyfile(ipa, target)
    print("Verified signed IPA for exactly two iPhones. SHA-256:", hashlib.sha256(target.read_bytes()).hexdigest())


def binary_secret(name):
    value = os.environ.pop(name, "")
    require(value, "Missing Actions secret " + name)
    try:
        return base64.b64decode("".join(value.split()), validate=True)
    except ValueError:
        raise ValueError("Invalid base64 for " + name) from None


def sign():
    password = os.environ.pop("SB_PASSWORD", "")
    require(password, "Missing Actions secret SB_PASSWORD")
    p12 = binary_secret("SB_P12")
    raw = {name: binary_secret(secret) for name, (secret, _) in TARGETS.items()}
    profile_dir = Path.home() / "Library/Developer/Xcode/UserData/Provisioning Profiles"
    profile_dir.mkdir(parents=True, exist_ok=True)
    profiles = {}
    installed = []
    team = None
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        tmp = Path(tmp)
        p12file = tmp / "identity.p12"
        keychain = tmp / "speedbox.keychain-db"
        options = tmp / "ExportOptions.plist"
        pin = secrets.token_hex(32)
        old = [x.strip().strip('"') for x in output("security", "list-keychains", "-d", "user").decode().splitlines() if x.strip()]
        run("security", "create-keychain", "-p", pin, keychain)
        try:
            run("security", "set-keychain-settings", "-lut", "1800", keychain)
            run("security", "unlock-keychain", "-p", pin, keychain)
            p12file.write_bytes(p12)
            run("security", "import", p12file, "-k", keychain, "-P", password, "-f", "pkcs12",
                "-T", "/usr/bin/codesign", "-T", "/usr/bin/security", stdout=sp.DEVNULL)
            p12file.unlink()
            run("security", "set-key-partition-list", "-S", "apple-tool:,apple:,codesign:",
                "-s", "-k", pin, keychain, stdout=sp.DEVNULL)
            run("security", "list-keychains", "-d", "user", "-s", keychain, *old)
            identities = output("security", "find-identity", "-v", "-p", "codesigning", keychain).decode()
            certs = re.findall(r'([A-Fa-f0-9]{40})\s+"Apple Distribution:', identities)
            require(len(certs) == 1, "Use a P12 containing one valid Apple Distribution certificate and private key.")
            cert = certs[0].upper()
            for name, data in raw.items():
                source = tmp / (name + ".mobileprovision")
                source.write_bytes(data)
                profile = decode_profile(source)
                team = validate_profile(profile, name, team)
                if name == "Runner":
                    for device in profile["ProvisionedDevices"]:
                        for value in {device.upper(), device.lower()}:
                            print("::add-mask::" + value, flush=True)
                # Keychain identity selectors use the certificate's SHA-1 fingerprint.
                require(any(hashlib.sha1(der).hexdigest().upper() == cert
                            for der in profile["DeveloperCertificates"]),
                        "Distribution certificate does not match the " + name + " profile.")
                dest = profile_dir / (profile["UUID"] + ".mobileprovision")
                with dest.open("xb") as f:
                    installed.append(dest)
                    f.write(data)
                profiles[name] = profile
            manual_settings(PROJECT, profiles, team, cert, options)
            archive(True)
            export = WORK / "export"
            run("xcodebuild", "-quiet", "-exportArchive", "-archivePath", ARCHIVE,
                "-exportOptionsPlist", options, "-exportPath", export)
            files = list(export.glob("*.ipa"))
            require(len(files) == 1, "Expected exactly one exported IPA.")
            verify_ipa(files[0], team, profiles)
            result(files[0])
        finally:
            for dest in installed:
                dest.unlink(missing_ok=True)
            sp.run(["security", "list-keychains", "-d", "user", "-s", *old], check=False)
            sp.run(["security", "delete-keychain", keychain], check=False)


def main(mode):
    os.umask(0o077)
    require(sys.platform == "darwin" and os.getenv("GITHUB_ACTIONS") == "true",
            "Run this script on a fresh GitHub-hosted macOS runner.")
    if mode == "prepare":
        unpack(ROOT / "B12/iPhone", WORK)
        verify_inputs(PROJECT)
        run("xcodebuild", "-list", "-project", "SPEEDBOX.xcodeproj", cwd=PROJECT)
        return
    verify_inputs(PROJECT)
    set_version(PROJECT)
    try:
        if mode == "sign":
            sign()
        elif mode == "check":
            archive(False)
            print("Unsigned archive check only. No installable IPA was requested.")
        else:
            raise ValueError("Invalid mode")
    finally:
        shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except sp.CalledProcessError as e:
        # Never include arguments in a failed keychain command.
        sys.exit("Failed command: " + Path(e.cmd[0]).name + " (status " + str(e.returncode) + ")")
    except (ValueError, KeyError, OSError) as e:
        sys.exit(str(e))
