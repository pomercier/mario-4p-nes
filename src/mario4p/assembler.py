"""Run ASM6f and read its labels for interbank linking."""

from pathlib import Path
import re
import subprocess


LABEL = re.compile(r'^([0-9A-Fa-f]{5})\s+(@?[A-Za-z][A-Za-z0-9_]*):')


def assemble(executable: str, source: Path, output: Path,
             listing: Path | None = None, *, cwd: Path | None = None) -> None:
    command = [executable, '-q', str(source), str(output)]
    if listing is not None:
        command.append(str(listing))
    subprocess.run(command, cwd=cwd, check=True)


def symbols(listing: Path) -> dict[str, int]:
    return {
        label[2]: int(label[1], 16) & 0xFFFF
        for line in listing.read_text().splitlines()
        if (label := LABEL.match(line))
    }
