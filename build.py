#!/usr/bin/env python3
"""Build Mario 4P from a verified original cartridge."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROM_NAME = 'Mario_4P.nes'
PATCH_NAME = 'Mario_4P.xdelta'


def build_products(original: Path, work: Path, *, with_patch: bool) -> tuple[Path, Path | None]:
    """Assemble the ROM, then optionally encode and verify a cumulative delta."""
    try:
        from tools.build_rom import main as build_rom
    except ModuleNotFoundError as error:
        if error.name not in {'tools', 'tools.build_rom'}:
            raise
        raise ValueError('The complete engine source package is required. See the repository README.') from error

    output = work / ROM_NAME
    if with_patch:
        decoder = shutil.which('xdelta3')
        if not decoder:
            raise ValueError('Install xdelta3 and put it on PATH to generate a patch.')
        snapshot = work / 'original.nes'
        shutil.copyfile(original, snapshot)
        original = snapshot

    build_rom([
        f'--base={original}',
        '--output', str(output),
        '--rom-only',
        '--require-autonomous',
        '--hide-development-marker',
        '--v69',
        '--falling-platform-context',
        '--inert-pipe-floor',
        '--late-shot-slot',
        '--modular-firebar-span',
        '--balance-extra-owner',
        '--balance-early-physics',
        '--balance-shared-loads',
        '--unroll-physical-score-exchange',
        '--fast-enemy-contact-miss',
        '--direct-projectile-draw-tail',
        '--direct-physical-score-award',
        '--direct-physical-coin-digits',
        '--defer-column-priority',
    ], publish_rom_only=True, report=False)

    if not with_patch:
        return output, None

    patch = work / PATCH_NAME
    decoded = work / 'decoded.nes'
    env = os.environ.copy()
    env.pop('XDELTA', None)
    subprocess.run(
        [decoder, '-e', '-A', '-D', '-S', 'lzma', '-s', str(original), str(output), str(patch)],
        check=True, env=env,
    )
    subprocess.run(
        [decoder, '-d', '-D', '-R', '-s', str(original), str(patch), str(decoded)],
        check=True, env=env,
    )
    if decoded.read_bytes() != output.read_bytes():
        raise ValueError('The decoded xdelta differs from the assembled ROM.')
    decoded.unlink()
    return output, patch


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path, metavar='original.nes', help='Path to the original NES ROM')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--xdelta', action='store_true', help=f'Write only {PATCH_NAME} (requires xdelta3)')
    modes.add_argument('--both', action='store_true', help=f'Write {ROM_NAME} and {PATCH_NAME} (requires xdelta3)')
    parser.add_argument('--output-dir', type=Path, default=Path.cwd(), help='Output directory (default: current directory)')
    parser.epilog = f'With neither mode flag, write only {ROM_NAME}. ASM6f is required in all modes.'
    args = parser.parse_args()
    original = args.original.resolve()
    destination = args.output_dir.resolve()
    names = [ROM_NAME] if not args.xdelta else []
    if args.xdelta or args.both:
        names.append(PATCH_NAME)
    for name in names:
        target = destination / name
        if target.resolve() == original:
            parser.error(f'Output would replace the original input: {target}')
        if target.is_dir():
            parser.error(f'Output names an existing directory: {target}')
    try:
        destination.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='.mario-4p-', dir=destination) as directory:
            work = Path(directory)
            build_products(original, work, with_patch=args.xdelta or args.both)
            for name in names:
                product = work / name
                digest = hashlib.sha256(product.read_bytes()).hexdigest()
                product.replace(destination / name)
                print(f'{digest}  {name}')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
