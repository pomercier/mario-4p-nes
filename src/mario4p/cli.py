"""Build the ROM, cumulative patch, or both for local use."""

import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .distribution import PATCH_NAME, ROM_NAME, build_products


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path, metavar='original.nes', help='Path to the original NES ROM')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--xdelta', action='store_true', help=f'Write only {PATCH_NAME} (requires xdelta3)')
    modes.add_argument('--both', action='store_true', help=f'Write {ROM_NAME} and {PATCH_NAME} (requires xdelta3)')
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=Path.cwd(),
        help='Output directory (default: current directory)',
    )
    parser.epilog = f'With neither mode flag, write only {ROM_NAME}. ASM6f is required in all modes.'
    args = parser.parse_args()
    original = args.original.resolve()
    destination = args.output_dir.resolve()
    names = [] if args.xdelta else [ROM_NAME]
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
                digest = sha256(product.read_bytes()).hexdigest()
                product.replace(destination / name)
                print(f'{digest}  {name}')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Error: {error}\n')
