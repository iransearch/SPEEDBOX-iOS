"""Sign a verified B11 archive with a temporary Developer ID keychain on a macOS runner."""
import base64
import datetime as dt
import hashlib
import os
from pathlib import Path
import plistlib
import re
import secrets
import subprocess as sp
import sys
import tempfile
from contextlib import contextmanager

sys.path.insert(0, str(Path(__file__).resolve().parent))
import macos as mac
from macos import require, run

NAMES = {'Runner': 'SB_MAC_APP', 'PacketTunnel': 'SB_MAC_TUNNEL', 'SpeedWidgets': 'SB_MAC_WIDGETS'}
TEAM_ID = 'com.apple.developer.team-identifier'
APP_ID = 'com.apple.application-identifier'
TUNNEL = 'packet-tunnel-provider-systemextension'


def decode(name):
    value = os.environ.pop(name, '')
    require(value, f'Missing {name}')
    return base64.b64decode(value, validate=True)


def profile_rights(data, name, identity):
    team, bid = mac.TEAM, mac.TARGETS[name][1]
    require(data['Platform'] == ['OSX'] and data['TeamIdentifier'] == [team] and
            data.get('ProvisionsAllDevices') and not data.get('ProvisionedDevices') and
            data['ExpirationDate'].replace(tzinfo=dt.timezone.utc) > dt.datetime.now(dt.timezone.utc),
            'Invalid Developer ID profile for ' + name)
    # security find-identity uses the SHA-1 fingerprint as an identity selector.
    require(any(hashlib.sha1(cert).hexdigest().upper() == identity for cert in data['DeveloperCertificates']),
            'Certificate mismatch for ' + name)
    allowed = data['Entitlements']
    require(allowed[TEAM_ID] == team and allowed[APP_ID] == team + '.' + bid and
            not allowed.get('com.apple.security.get-task-allow'), 'Incorrect Mac App ID for ' + name)
    rights = mac.read(mac.PROJECT / name / 'Rights.entitlements')
    require(rights[mac.GROUPS] == ['$(SB_GROUP)'], 'Unexpected group')
    rights[mac.GROUPS] = [mac.GROUP]
    rights[TEAM_ID] = allowed[TEAM_ID]
    rights[APP_ID] = allowed[APP_ID]
    if name != 'SpeedWidgets':
        require(rights[mac.VPN] == [TUNNEL] and TUNNEL in allowed.get(mac.VPN, []), 'VPN permission missing')
    if name == 'Runner':
        require(allowed.get(mac.INSTALL) and rights[mac.INSTALL], 'Missing system extension permission')
    require(not rights.get('get-task-allow') and not rights.get('com.apple.security.get-task-allow'),
            'Debug entitlement is forbidden')
    return rights


@contextmanager
def temporary_keychain(tmp, p12, password):
    kc = tmp / 'mac-signing.keychain-db'
    pin = secrets.token_hex(32)
    previous = [s.strip().strip('"') for s in sp.check_output(
        ['security', 'list-keychains', '-d', 'user'], text=True).splitlines() if s.strip()]
    run('security', 'create-keychain', '-p', pin, kc)
    try:
        run('security', 'set-keychain-settings', '-lut', '1800', kc)
        run('security', 'unlock-keychain', '-p', pin, kc)
        source = tmp / 'identity.p12'
        source.write_bytes(p12)
        run('security', 'import', source, '-k', kc, '-P', password, '-f', 'pkcs12',
            '-T', '/usr/bin/codesign', '-T', '/usr/bin/security', stdout=sp.DEVNULL)
        source.unlink()
        run('security', 'set-key-partition-list', '-S', 'apple-tool:,apple:,codesign:', '-s',
            '-k', pin, kc, stdout=sp.DEVNULL)
        run('security', 'list-keychains', '-d', 'user', '-s', kc, *previous)
        listing = sp.check_output(['security', 'find-identity', '-v', '-p', 'codesigning', kc], text=True)
        identities = re.findall(r'([A-Fa-f0-9]{40})\s+"Developer ID Application:', listing)
        require(len(identities) == 1, 'Expected one valid Developer ID Application identity')
        yield identities[0].upper()
    finally:
        sp.run(['security', 'list-keychains', '-d', 'user', '-s', *previous], check=False)
        sp.run(['security', 'delete-keychain', kc], check=False)


def sign(path, identity, rights=None, runtime=True):
    args = ['codesign', '--force', '--sign', identity, '--timestamp']
    if runtime:
        args += ['--options', 'runtime']
    if rights:
        args += ['--generate-entitlement-der', '--entitlements', rights]
    run(*args, path)
    info = sp.check_output(['codesign', '-dv', '--verbose=4', path], stderr=sp.STDOUT, text=True)
    require('Authority=Developer ID Application:' in info and 'TeamIdentifier=' + mac.TEAM in info
            and 'Timestamp=' in info and (not runtime or 'runtime' in info),
            'Missing expected signature or trusted timestamp on ' + path.name)


def sign_frameworks(folder, identity):
    sparkle = folder / 'Sparkle.framework/Versions/B'
    for tool in ('Autoupdate', 'Updater.app', 'XPCServices/Downloader.xpc', 'XPCServices/Installer.xpc'):
        sign(sparkle / tool, identity)
    for framework in sorted(folder.glob('*.framework')):
        sign(framework, identity)
        run('codesign', '--verify', '--strict', '--deep', '--all-architectures', framework)


def sign_app(app, identity, profiles, tmp):
    base = app / 'Contents'
    sign_frameworks(base / 'Frameworks', identity)
    sign_frameworks(base / mac.EXT / 'Contents/Frameworks', identity)
    for name in ('PacketTunnel', 'SpeedWidgets', 'Runner'):
        bundle = app if name == 'Runner' else base / mac.TARGETS[name][0]
        profile = bundle / 'Contents/embedded.provisionprofile'
        profile.write_bytes(profiles[name])
        data = plistlib.loads(sp.check_output(['security', 'cms', '-D', '-i', profile]))
        rights = profile_rights(data, name, identity)
        config = tmp / (name + '.entitlements')
        mac.write(config, rights)
        sign(bundle, identity, config)
        for arch in mac.ARCHS:
            signed = plistlib.loads(sp.check_output(
                ['codesign', '--display', '--architecture', arch, '--entitlements', '-', '--xml', bundle]))
            require(signed == rights, 'Signed entitlements differ on ' + name + ' ' + arch)
        run('codesign', '--verify', '--strict', '--all-architectures', '--deep', bundle)
        print(f'{name} signed and verified on both architectures.', flush=True)
    mac.verify(app)
    run(sys.executable, '-I', mac.PROJECT / 'check_export.py', app, mac.TEAM, '')


def disk_image(staging, identity, tmp):
    (staging / 'Applications').symlink_to('/Applications')
    target = mac.ROOT / 'output' / (mac.LABEL + '.dmg')
    target.parent.mkdir(exist_ok=True)
    run('hdiutil', 'create', '-volname', 'SPEEDBOX', '-srcfolder', staging, '-format', 'UDZO',
        '-fs', 'HFS+', target)
    sign(target, identity, runtime=False)
    run('codesign', '--verify', '--strict', target)
    run('hdiutil', 'verify', target)
    mount = tmp / 'mounted'
    mount.mkdir()
    run('hdiutil', 'attach', '-readonly', '-nobrowse', '-noautoopen', '-mountpoint', mount, target)
    try:
        app = mount / 'SPEEDBOX.app'
        require(os.readlink(mount / 'Applications') == '/Applications', 'Invalid Applications shortcut')
        mac.verify(app)
        run('codesign', '--verify', '--deep', '--strict', '--all-architectures', app)
        run(sys.executable, '-I', mac.PROJECT / 'check_export.py', app, mac.TEAM, '')
    finally:
        run('hdiutil', 'detach', mount)
    print('Verified signed Developer ID DMG (not notarized). SHA-256:', hashlib.sha256(target.read_bytes()).hexdigest())


def main():
    require(sys.platform == 'darwin' and os.getenv('GITHUB_ACTIONS') == 'true', 'Use a fresh macOS runner')
    os.umask(0o077)
    password = os.environ.pop('SB_MAC_PASSWORD', '')
    require(password, 'Missing P12 password')
    p12 = decode('SB_MAC_P12')
    profiles = {name: decode(secret) for name, secret in NAMES.items()}
    with tempfile.TemporaryDirectory(dir=mac.WORK) as d:
        tmp = Path(d)
        staging = tmp / 'Install'
        staging.mkdir()
        app = staging / 'SPEEDBOX.app'
        run('ditto', '--norsrc', mac.APP, app)
        mac.verify(app)
        with temporary_keychain(tmp, p12, password) as identity:
            sign_app(app, identity, profiles, tmp)
            disk_image(staging, identity, tmp)


if __name__ == '__main__':
    try:
        main()
    except sp.CalledProcessError as e:
        sys.exit(f'{Path(e.cmd[0]).name} failed with status {e.returncode}')
    except (ValueError, KeyError, OSError) as e:
        sys.exit(str(e))
