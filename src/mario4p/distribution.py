"""Create optional xdelta and staged outputs for the build command."""

import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from .builder import build_rom
from .toolchain import require_xdelta


ROM_NAME = 'Mario_4P.nes'
PATCH_NAME = 'Mario_4P.xdelta'


def generate_xdelta(original: Path, rom: Path, patch: Path) -> None:
    """Encode a cumulative patch and verify an independent decode."""
    if patch.exists():
        raise FileExistsError(f'{patch} already exists.')
    executable = require_xdelta()
    env = os.environ.copy()
    env.pop('XDELTA', None)
    with TemporaryDirectory(dir=patch.parent) as directory:
        work = Path(directory)
        shutil.copyfile(original, work / 'original.nes')
        shutil.copyfile(rom, work / 'target.nes')
        subprocess.run(
            [executable, '-e', '-A', '-D', '-S', 'lzma', '-s', 'original.nes', 'target.nes', 'patch.xdelta'],
            cwd=work, check=True, env=env,
        )
        subprocess.run(
            [executable, '-d', '-D', '-R', '-s', 'original.nes', 'patch.xdelta', 'decoded.nes'],
            cwd=work, check=True, env=env,
        )
        if (work / 'decoded.nes').read_bytes() != (work / 'target.nes').read_bytes():
            raise ValueError('The decoded xdelta differs from the assembled ROM.')
        (work / 'patch.xdelta').replace(patch)


def build_products(original: Path, work: Path, *, with_patch: bool) -> tuple[Path, Path | None]:
    rom = work / ROM_NAME
    if not with_patch:
        build_rom(original, rom)
        return rom, None
    snapshot = work / 'original.nes'
    shutil.copyfile(original, snapshot)
    build_rom(snapshot, rom)
    patch = work / PATCH_NAME
    generate_xdelta(snapshot, rom, patch)
    return rom, patch
