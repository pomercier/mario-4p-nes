#!/usr/bin/env python3
"""Apply the verified cumulative Mario 4P V70 patch locally."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


ORIGINAL_SHA256 = "0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea"
PATCH_SHA256 = "08c512ef8d7a1f3a04e93142c90d0e156c4e1b004a671eeab46f97ac00b74bd8"
OUTPUT_SHA256 = "93d390a353e0f72a3226ee3e6febbdadcd7ce5e27d70ded3f7af69d920df31dd"


def verify(path: Path, size: int, expected: str, message: str) -> None:
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(message)


def apply_patch(original: Path, patch: Path, output: Path) -> None:
    if output.exists():
        raise FileExistsError(f"{output} already exists.")
    verify(original, 40976, ORIGINAL_SHA256, "Incompatible original ROM.")
    verify(patch, 36342, PATCH_SHA256, "Incompatible patch. Use the cumulative V70 xdelta.")

    decoder = shutil.which("xdelta3")
    if decoder is None:
        raise FileNotFoundError("Install xdelta3 and put it on your PATH.")
    env = os.environ.copy()
    env.pop("XDELTA", None)
    with TemporaryDirectory(dir=output.parent) as directory:
        result = Path(directory) / output.name
        subprocess.run(
            [decoder, "-d", "-D", "-R", "-s", str(original), str(patch), str(result)],
            check=True,
            env=env,
        )
        verify(result, 327696, OUTPUT_SHA256, "The output failed its SHA-256 check.")
        output.hardlink_to(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="Verified original NES ROM.")
    parser.add_argument("--patch", type=Path, default=Path("Mario_4P.xdelta"))
    args = parser.parse_args()
    output = Path.cwd() / "Mario_4P.nes"
    try:
        apply_patch(args.original.resolve(), args.patch.resolve(), output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"{OUTPUT_SHA256}  {output.name}")


if __name__ == "__main__":
    main()
