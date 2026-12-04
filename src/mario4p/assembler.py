"""Run ASM6f and read its labels for interbank linking."""

from pathlib import Path
import re
from shutil import copyfile
import subprocess
from tempfile import TemporaryDirectory


LABEL = re.compile(r'^([0-9A-Fa-f]{5})\s+(@?[A-Za-z][A-Za-z0-9_]*):')


def assemble(executable: str, source: Path, output: Path,
             listing: Path | None = None, *, cwd: Path | None = None) -> None:
    # ASM6f's Windows binary takes narrow strings. Pass only ASCII filenames
    # and let Python open paths in the user's checkout and output directories.
    with TemporaryDirectory(dir=output.parent) as directory:
        work = Path(directory)
        if cwd is not None:
            for include in cwd.glob('*.asm'):
                copyfile(include, work / include.name)
        copyfile(source, work / 'input.asm')
        command = [executable, '-q', 'input.asm', 'output.bin']
        if listing is not None:
            command.append('output.lst')
        subprocess.run(command, cwd=work, check=True)
        (work / 'output.bin').replace(output)
        if listing is not None:
            (work / 'output.lst').replace(listing)


def symbols(listing: Path) -> dict[str, int]:
    return {
        label[2]: int(label[1], 16) & 0xFFFF
        for line in listing.read_text().splitlines()
        if (label := LABEL.match(line))
    }
