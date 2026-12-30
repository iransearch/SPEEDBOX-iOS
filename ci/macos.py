"""Prepare and check the B11 Mac Direct kit. The archive job has no Apple credentials."""
import hashlib
import os
from pathlib import Path
import plistlib
import re
import shutil
import stat
import subprocess as sp
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / 'B11/Mac'
KIT = 'SPEEDBOX-Mac-Direct-Signing'
SOURCE = 'c7e59b426574608c82c949813b235e4cd3ea9a446bdbd12067ba51b2ed42574d'
VERSION, BUILD = '3.2.3', '23'
LABEL = f'SPEEDBOX-{VERSION}-B11-macOS'
TEAM = 'SV4YJ265QX'
ORIGINAL = 'com.speedbox.client'
BASE = ORIGINAL + '.mac'
GROUP = TEAM + '.' + BASE
EXT = Path('Library/SystemExtensions') / (BASE + '.tunnel.systemextension')
TARGETS = {
    'Runner': (Path('.'), BASE, 'SPEEDBOX'),
    'PacketTunnel': (EXT, BASE + '.tunnel', BASE + '.tunnel'),
    'SpeedWidgets': (Path('PlugIns/SpeedWidgets.appex'), BASE + '.widgets', 'SpeedWidgets'),
}
SHARED = {'FlutterMacOS', 'Sparkle', 'path_provider_foundation', 'screen_retriever_macos',
          'url_launcher_macos', 'window_manager'}
ARCHS = ('arm64', 'x86_64')
VPN = 'com.apple.developer.networking.networkextension'
INSTALL = 'com.apple.developer.system-extension.install'
GROUPS = 'com.apple.security.application-groups'
WORK = Path(os.environ.get('RUNNER_TEMP', tempfile.gettempdir())) / 'speedbox-macos'
PROJECT = WORK / KIT
ARCHIVE = WORK / 'SPEEDBOX.xcarchive'
APP = ARCHIVE / 'Products/Applications/SPEEDBOX.app'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return plistlib.loads(path.read_bytes())


def write(path, value):
    path.write_bytes(plistlib.dumps(value))


def run(*cmd, **kw):
    sp.run(cmd, check=True, **kw)


def unpack(folder, work):
    parts = [folder / f'{KIT}-3.2.0-B11.zip.part{i:03}' for i in range(28)]
    require(sorted(folder.glob('*.part*')) == parts, 'Expected exactly 28 numbered B11 parts')
    source = work / 'Mac.zip'
    with source.open('xb') as dest:
        for part in parts:
            require(part.is_file() and not part.is_symlink(), 'Invalid archive part')
            with part.open('rb') as src:
                shutil.copyfileobj(src, dest)
    require(hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE, 'B11 Mac ZIP checksum mismatch')
    with zipfile.ZipFile(source) as z:
        for item in z.infolist():
            name = Path(item.filename)
            require(name.parts[0] == KIT and '..' not in name.parts, 'Unsafe ZIP path')
            if stat.S_ISLNK(item.external_attr >> 16):
                link = Path(z.read(item).decode())
                require(not link.is_absolute() and '..' not in link.parts, 'Unsafe framework link')
    # Preserve the versioned framework links in the original Mac ZIP.
    run('/usr/bin/ditto', '-x', '-k', source, work)
    source.unlink()


def configure(project):
    path = project / 'SPEEDBOX.xcodeproj/project.pbxproj'
    pbx = read(path)
    objects = pbx['objects']
    targets = {obj['name']: obj for obj in objects.values() if obj['isa'] == 'PBXNativeTarget'}
    require(targets.keys() == TARGETS.keys(), 'Unexpected Mac targets')
    for name, target in targets.items():
        (_, bid, exe) = TARGETS[name]
        cfg_id, = objects[target['buildConfigurationList']]['buildConfigurations']
        cfg = objects[cfg_id]['buildSettings']
        info_path = project / cfg['INFOPLIST_FILE']
        info = read(info_path)
        rights = read(project / cfg['CODE_SIGN_ENTITLEMENTS'])
        old_bid = bid.replace(BASE, ORIGINAL, 1)
        old_exe = exe.replace(BASE, ORIGINAL, 1)
        require(info['CFBundleIdentifier'] == cfg['PRODUCT_BUNDLE_IDENTIFIER'] == old_bid and
                info['CFBundleExecutable'] == cfg['EXECUTABLE_NAME'] == old_exe and
                cfg['ENABLE_HARDENED_RUNTIME'] == 'YES' and
                info['CFBundleShortVersionString'] == cfg['MARKETING_VERSION'] == '3.2.0' and
                info['CFBundleVersion'] == cfg['CURRENT_PROJECT_VERSION'] == '20' and
                info['LSMinimumSystemVersion'] == cfg['MACOSX_DEPLOYMENT_TARGET'] == '13.0' and
                info['SBGroup'] == '$(SB_GROUP)' and rights[GROUPS] == ['$(SB_GROUP)'] and
                cfg['SB_GROUP'] == '$(DEVELOPMENT_TEAM).' + ORIGINAL, 'Unexpected settings for ' + name)
        if name != 'SpeedWidgets':
            require(rights[VPN] == ['packet-tunnel-provider-systemextension'], 'Missing Mac VPN capability')
        if name == 'Runner':
            require(rights.get(INSTALL) is True, 'Missing system extension capability')
        if name == 'PacketTunnel':
            # macOS names the system extension and its executable after its identifier.
            binary = project / name / 'Payload/MacOS' / old_exe
            binary.rename(binary.with_name(exe))
            target['productName'] = cfg['PRODUCT_NAME'] = exe
            objects[target['productReference']]['path'] = EXT.name
        cfg.update(CURRENT_PROJECT_VERSION=BUILD, MARKETING_VERSION=VERSION, DEVELOPMENT_TEAM=TEAM,
                   ALWAYS_SEARCH_USER_PATHS='NO', COPY_PHASE_STRIP='NO', EXECUTABLE_NAME=exe,
                   SB_GROUP='$(DEVELOPMENT_TEAM).' + BASE, PRODUCT_BUNDLE_IDENTIFIER=bid)
        info.update(CFBundleVersion=BUILD, CFBundleShortVersionString=VERSION,
                    CFBundleIdentifier=bid, CFBundleExecutable=exe)
        if info.get('CFBundleName') == old_exe:
            info['CFBundleName'] = exe
        write(info_path, info)
    write(path, pbx)

    # The system extension runs separately from the .app. Resolve all five direct
    # @rpath dependencies and their FlutterMacOS dependency inside its own bundle.
    nested = project / 'PacketTunnel/Payload/Frameworks'
    nested.mkdir()
    for name in sorted(SHARED):
        framework = name + '.framework'
        shutil.copytree(project / 'Runner/Frameworks' / framework, nested / framework, symlinks=True)
    print(f'Mac B11 input verified. Packaging {VERSION} ({BUILD}) with self-contained PacketTunnel.', flush=True)


def check_binary(binary, frameworks):
    require(binary.is_file() and os.access(binary, os.X_OK), 'Missing executable ' + str(binary))
    if sys.platform != 'darwin':
        return
    found = sp.check_output(['xcrun', 'lipo', '-archs', binary], text=True).split()
    require(set(found) == set(ARCHS), f'Expected both architectures in {binary.name}, found {found}')
    for arch in ARCHS:
        deps = sp.check_output(['xcrun', 'otool', '-arch', arch, '-L', binary], text=True)
        for link in re.findall(r'^\s+@rpath/([^\s]+)', deps, flags=re.MULTILINE):
            require((frameworks / link).is_file(), f'Unresolved {arch} dependency {link} for {binary.name}')


def verify(app):
    base = app / 'Contents'
    require((base / 'Resources/Base.lproj/MainMenu.nib').exists(), 'Missing MainMenu')
    require(list((base / 'Library/SystemExtensions').glob('*.systemextension')) == [base / EXT],
            'Unexpected system extension')
    for name, (rel, bid, exe) in TARGETS.items():
        body = base if name == 'Runner' else base / rel / 'Contents'
        info = read(body / 'Info.plist')
        require(info['CFBundleIdentifier'] == bid and info['CFBundleExecutable'] == exe and
                info['CFBundleVersion'] == BUILD and info['CFBundleShortVersionString'] == VERSION and
                info['SBGroup'] == GROUP and info['LSMinimumSystemVersion'] == '13.0',
                'Unexpected archive metadata for ' + name)
        if name == 'PacketTunnel':
            require(info['NetworkExtension']['NEMachServiceName'] == GROUP + '.tunnel', 'Tunnel group mismatch')
        frameworks = (base if name == 'SpeedWidgets' else body) / 'Frameworks'
        check_binary(body / 'MacOS' / exe, frameworks)
        if name == 'SpeedWidgets':
            continue
        required = SHARED | ({'App'} if name == 'Runner' else set())
        require({f.stem for f in frameworks.glob('*.framework')} == required, 'Wrong frameworks in ' + name)
        for fw in sorted(required):
            framework = frameworks / (fw + '.framework')
            require((framework / 'Versions/Current').is_symlink(), 'Missing framework symlink ' + fw)
            check_binary(framework / fw, frameworks)
    for path in base.rglob('*'):
        if path.is_symlink():
            require(path.resolve(strict=True).is_relative_to(base.resolve()), 'Invalid link ' + str(path))
    print('Verified SPEEDBOX, PacketTunnel, SpeedWidgets and their embedded frameworks.', flush=True)


def archive():
    WORK.mkdir(mode=0o700)
    unpack(PARTS, WORK)
    configure(PROJECT)
    run('xcodebuild', '-quiet', '-project', 'SPEEDBOX.xcodeproj', '-scheme', 'SPEEDBOX',
        '-configuration', 'Release', '-destination', 'generic/platform=macOS',
        '-archivePath', ARCHIVE, '-derivedDataPath', WORK / 'Derived',
        'CODE_SIGNING_ALLOWED=NO', 'CODE_SIGNING_REQUIRED=NO', 'archive', cwd=PROJECT)
    verify(APP)
    print('Universal Mac Release archive verified (arm64 and x86_64).', flush=True)


def package_archive():
    target = ROOT / 'output' / (LABEL + '-unsigned.xcarchive.zip')
    target.parent.mkdir(exist_ok=True)
    run('ditto', '-c', '-k', '--norsrc', '--keepParent', ARCHIVE, target)
    run('unzip', '-tq', target)
    print('Unsigned archive SHA-256:', hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == '__main__':
    require(sys.platform == 'darwin', 'Build with Xcode on macOS')
    os.umask(0o077)
    archive()
    if sys.argv[1:] == ['--archive-zip']:
        package_archive()
