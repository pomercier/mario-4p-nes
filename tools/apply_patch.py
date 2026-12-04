#!/usr/bin/env python3
"""Apply the verified cumulative Mario 4P patch locally."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'docs/release-manifest.json'

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.mario4p.toolchain import require_xdelta


def verify(path: Path, entry: dict, message: str) -> bytes:
    size = entry['size']
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != entry['sha256']:
        raise ValueError(message)
    return data


def apply_patch(original: Path, patch: Path, output: Path, manifest: dict) -> None:
    if output.exists():
        raise FileExistsError(f"{output} already exists.")
    env = os.environ.copy()
    env.pop("XDELTA", None)
    with TemporaryDirectory(dir=output.parent) as directory:
        work = Path(directory)
        local_original = work / 'original.nes'
        local_patch = work / 'patch.xdelta'
        local_original.write_bytes(verify(original, manifest['original'], 'Incompatible original ROM.'))
        local_patch.write_bytes(verify(patch, manifest['patch'], 'Incompatible cumulative patch.'))
        decoder = require_xdelta()
        result = work / 'decoded.nes'
        subprocess.run(
            [decoder, '-d', '-D', '-R', '-s', local_original.name, local_patch.name, result.name],
            cwd=work, check=True, env=env,
        )
        verify(result, manifest['output'], "The output failed its SHA-256 check.")
        if os.name == 'nt':
            result.rename(output)
        else:
            output.hardlink_to(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Verified original NES ROM.")
    parser.add_argument("--patch", type=Path, default=Path("Mario_4P.xdelta"))
    args = parser.parse_args()
    output = Path.cwd() / "Mario_4P.nes"
    try:
        manifest = json.loads(MANIFEST.read_text())
        apply_patch(args.original.resolve(), args.patch.resolve(), output, manifest)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"{manifest['output']['sha256']}  {output.name}")


if __name__ == "__main__":
    main()
