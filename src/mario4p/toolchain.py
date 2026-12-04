"""Locate build tools and prepare missing dependencies on demand."""

from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
from platform import machine
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile


ASM6F_SOURCE = Path(__file__).with_name('vendor') / 'asm6f' / 'asm6f.c'
ASM6F_VERSION = '1.6_f03'
ASM6F_WINDOWS_ARCHIVE = 'asm6f_v03_20250127.zip'
ASM6F_WINDOWS_SHA256 = '97564b6cb158a20b1aeaac1f185ddf76313c0626e94920e09faf6511c5d90739'
XDELTA_VERSION = '3.2.2'
XDELTA_ASSETS = {
    'macos-arm64': '27dcf763beb075ed28061ef136613f4bc6ea3999cb424f23a7d59f18ca2d7c8b',
    'macos-x86_64': 'e217f4d0f92357ee890f9d8b5571f7eb836a86ff87e8834bed0b9d9b38630f86',
    'windows-arm64': '877bd98df8aa6665038029e5839fe4d768f029f5eff0f4a1671dac409fc0ce7d',
    'windows-x86': '42429a6719795bb486e91d8928d5bbdba2cead8b2bc8515f812d3cf2f7b3dd55',
    'windows-x86_64': 'd48f7651d86b78fdca397057b46601f89131f37219675df736db70af44ec3379',
}
LINUX_PACKAGES = (
    ('pacman', ('-S', '--needed'), ('gcc',), 'xdelta3'),
    ('apt-get', ('install',), ('build-essential',), 'xdelta3'),
    ('dnf', ('install',), ('gcc', 'glibc-devel'), 'xdelta'),
)


def install_tool(tool: str) -> None:
    if sys.platform.startswith('linux'):
        for manager, flags, compiler_packages, xdelta_package in LINUX_PACKAGES:
            executable = shutil.which(manager)
            if executable:
                packages = compiler_packages if tool == 'cc' else (xdelta_package,)
                command = [executable, *flags, *packages]
                if os.geteuid() != 0:
                    sudo = shutil.which('sudo')
                    if sudo is None:
                        raise ValueError(f'Install {tool} as root with: {manager} {" ".join((*flags, *packages))}')
                    command.insert(0, sudo)
                print(f'Installing {tool} with {manager}…', file=sys.stderr, flush=True)
                subprocess.run(command, check=True)
                return
    raise ValueError(f'Install {tool} and put it on PATH.')


def cache_tool(name: str, version: str) -> Path:
    home = Path.home()
    defaults = {'win32': os.environ.get('LOCALAPPDATA') or home / 'AppData/Local',
                'darwin': home / 'Library/Caches'}
    cache = Path(os.environ.get('XDG_CACHE_HOME') or defaults.get(sys.platform, home / '.cache'))
    return cache.expanduser().resolve() / 'mario-4p' / f'{sys.platform}-{machine()}' / version / name


def download_tool(url: str, checksum: str, member: str, target: Path) -> str:
    if target.is_file():
        return str(target)
    print(f'Downloading {target.name}…', file=sys.stderr, flush=True)
    try:
        with urlopen(url, timeout=30) as response:
            payload = response.read(2 * 1024 * 1024 + 1)
    except OSError as error:
        raise ValueError(f'Could not download {target.name}. Check your connection and retry: {error}') from error
    if sha256(payload).hexdigest() != checksum:
        raise ValueError(f'Downloaded {target.name} archive failed its SHA-256 check.')
    stream = BytesIO(payload)
    if url.endswith('.zip'):
        with ZipFile(stream) as archive:
            executable = archive.read(member)
    else:
        with tarfile.open(fileobj=stream, mode='r:gz') as archive:
            with archive.extractfile(member) as extracted:
                executable = extracted.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as work:
        staged = Path(work) / target.name
        staged.write_bytes(executable)
        staged.chmod(0o755)
        publish_tool(staged, target)
    return str(target)


def publish_tool(staged: Path, target: Path) -> None:
    try:
        staged.replace(target)
    except PermissionError:
        # Windows can lock an executable another build is already using.
        if not target.is_file():
            raise


def require_xdelta() -> str:
    executable = shutil.which('xdelta3')
    if executable is None and sys.platform in ('win32', 'darwin'):
        windows = sys.platform == 'win32'
        system = 'windows' if windows else 'macos'
        architecture = machine().lower()
        architecture = {'amd64': 'x86_64', 'i386': 'x86', 'i686': 'x86'}.get(architecture, architecture)
        asset = f'{system}-{architecture}'
        if checksum := XDELTA_ASSETS.get(asset):
            directory = f'xdelta3-{XDELTA_VERSION}-{asset}'
            extension = 'zip' if windows else 'tar.gz'
            name = 'xdelta3.exe' if windows else 'xdelta3'
            url = f'https://github.com/jmacd/xdelta/releases/download/v{XDELTA_VERSION}/{directory}.{extension}'
            return download_tool(url, checksum, f'{directory}/{name}', cache_tool(name, f'xdelta-{XDELTA_VERSION}'))
    if executable is None:
        install_tool('xdelta3')
        executable = shutil.which('xdelta3')
    if executable is None:
        raise ValueError('xdelta3 was installed but was not found on PATH.')
    return executable


def find_compiler() -> str | None:
    return shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')


def require_assembler() -> str:
    if executable := shutil.which('asm6f'):
        return executable

    if sys.platform == 'win32':
        member = 'asm6f_64.exe' if machine().lower() in ('amd64', 'x86_64') else 'asm6f_32.exe'
        url = f'https://github.com/freem/asm6f/releases/download/v{ASM6F_VERSION}/{ASM6F_WINDOWS_ARCHIVE}'
        return download_tool(url, ASM6F_WINDOWS_SHA256, member, cache_tool('asm6f.exe', f'asm6f-{ASM6F_VERSION}'))

    target = cache_tool('asm6f', f'asm6f-{ASM6F_VERSION}')
    if shutil.which(str(target)):
        return str(target)

    compiler = find_compiler()
    if sys.platform == 'darwin' and (compiler is None or Path(compiler).parent == Path('/usr/bin')):
        # /usr/bin/cc can be present as a launcher even without Apple's tools.
        developer = subprocess.run(['/usr/bin/xcode-select', '-p'], capture_output=True)
        if developer.returncode:
            subprocess.run(['/usr/bin/xcode-select', '--install'], check=False)
            raise ValueError('Finish installing Apple Command Line Tools, then run this command again.')

    if compiler is None:
        install_tool('cc')
        compiler = find_compiler()
    if compiler is None:
        raise ValueError('The C compiler was installed but was not found on PATH.')

    target.parent.mkdir(parents=True, exist_ok=True)
    print(f'Preparing ASM6f {ASM6F_VERSION}…', file=sys.stderr, flush=True)
    with TemporaryDirectory(dir=target.parent) as work:
        staged = Path(work) / target.name
        subprocess.run([compiler, '-O2', str(ASM6F_SOURCE), '-o', str(staged)], check=True)
        publish_tool(staged, target)
    return str(target)
