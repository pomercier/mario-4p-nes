"""Create optional xdelta and staged outputs for the build command."""

import os
from pathlib import Path
import shutil
import subprocess

from .builder import build_rom


ROM_NAME = 'Mario_4P.nes'
PATCH_NAME = 'Mario_4P.xdelta'


def generate_xdelta(original: Path, rom: Path, patch: Path) -> None:
    """Encode a cumulative patch and verify an independent decode."""
    executable = shutil.which('xdelta3')
    if executable is None:
        raise ValueError('Install xdelta3 and put it on PATH to generate a patch.')
    env = os.environ.copy()
    env.pop('XDELTA', None)
    decoded = patch.with_suffix('.verified.nes')
    subprocess.run(
        [executable, '-e', '-A', '-D', '-S', 'lzma', '-s', str(original), str(rom), str(patch)],
        check=True, env=env,
    )
    subprocess.run(
        [executable, '-d', '-D', '-R', '-s', str(original), str(patch), str(decoded)],
        check=True, env=env,
    )
    if decoded.read_bytes() != rom.read_bytes():
        raise ValueError('The decoded xdelta differs from the assembled ROM.')
    decoded.unlink()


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
