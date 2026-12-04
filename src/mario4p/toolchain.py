"""Locate build tools and prepare missing dependencies on demand."""

import os
from pathlib import Path
from platform import machine
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ASM6F_SOURCE = Path(__file__).with_name('vendor') / 'asm6f' / 'asm6f.c'
ASM6F_VERSION = '1.6_f03'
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
    if sys.platform == 'darwin':
        if tool == 'cc':
            raise ValueError('Run xcode-select --install to install Apple Command Line Tools, then retry.')
        if brew := shutil.which('brew'):
            subprocess.run([brew, 'install', 'xdelta'], check=True)
            return
    raise ValueError(f'Install {tool} and put it on PATH.')


def require_xdelta() -> str:
    executable = shutil.which('xdelta3')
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

    cache = Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache').expanduser().resolve()
    directory = cache / 'mario-4p' / f'{sys.platform}-{machine()}' / ASM6F_VERSION
    name = 'asm6f.exe' if sys.platform == 'win32' else 'asm6f'
    target = directory / name
    if shutil.which(str(target)):
        return str(target)

    compiler = find_compiler()
    if compiler is None:
        install_tool('cc')
        compiler = find_compiler()
    if compiler is None:
        raise ValueError('The C compiler was installed but was not found on PATH.')

    directory.mkdir(parents=True, exist_ok=True)
    print(f'Preparing ASM6f {ASM6F_VERSION}…', file=sys.stderr, flush=True)
    with TemporaryDirectory(dir=directory) as work:
        staged = Path(work) / name
        subprocess.run([compiler, '-O2', str(ASM6F_SOURCE), '-o', str(staged)], check=True)
        staged.replace(target)
    return str(target)
