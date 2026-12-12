"""Stage a local Mario 4P patch, its checksums, and the matching Web files."""

import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

# Direct script execution starts with tools/ on sys.path.
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.mario4p.distribution import PATCH_NAME, build_products


def fingerprint(path: Path, name: str | None = None) -> dict:
    data = path.read_bytes()
    return {
        'name': name or path.name,
        'size': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path, metavar='original.nes')
    parser.add_argument('destination', type=Path, help='New local staging directory')
    parser.add_argument('--version', help='Release tag, e.g. v1.1.1')
    args = parser.parse_args()
    if args.version and not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', args.version):
        parser.error('Version must be a tag such as v1.1.1')
    destination = args.destination.resolve()
    if destination.exists():
        parser.error(f'Staging directory already exists: {destination}')
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='.mario-4p-release-', dir=destination.parent) as directory:
            work = Path(directory)
            input_rom = work / 'input.nes'
            shutil.copyfile(args.original, input_rom)
            rom, patch = build_products(input_rom, work, with_patch=True)
            if patch is None:
                raise ValueError('Patch generation did not produce a release artifact.')
            manifest = {
                'original': fingerprint(input_rom, 'original.nes'),
                'patch': fingerprint(patch),
                'output': fingerprint(rom),
            }
            if args.version:
                manifest['version'] = args.version
            staged = work / 'staged'
            web = staged / 'docs'
            web.mkdir(parents=True)
            shutil.copyfile(patch, web / PATCH_NAME)
            patch.replace(staged / PATCH_NAME)
            if fingerprint(web / PATCH_NAME) != manifest['patch']:
                raise ValueError('The Web and release xdelta files differ.')
            (web / 'release-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
            (staged / 'SHA256SUMS.txt').write_text(
                ''.join(f"{item['sha256']}  {item['name']}\n" for item in (manifest[key] for key in ('original', 'patch', 'output'))),
                encoding='utf-8',
            )
            staged.rename(destination)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Error: {error}\n')
    print(destination)


if __name__ == '__main__':
    main()
