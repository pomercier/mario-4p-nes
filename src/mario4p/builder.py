"""Build the production cartridge from the original ROM and ASM sources."""

from hashlib import sha256
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from .paths import SOURCE_ROOT


ORIGINAL_SHA256 = '0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea'


def build_rom(original: Path, output: Path) -> None:
    """Assemble and atomically write a verified ROM image."""
    original = original.resolve()
    output = output.resolve()
    if output == original:
        raise ValueError('Output would replace the original input.')
    if output.suffix.lower() != '.nes':
        raise ValueError('ROM output must use the .nes extension.')
    data = original.read_bytes()
    fingerprint = sha256(data).hexdigest()
    if fingerprint != ORIGINAL_SHA256:
        raise ValueError(f'Unsupported original ROM SHA-256: expected {ORIGINAL_SHA256}, got {fingerprint}')

    assembler = shutil.which('asm6f')
    if assembler is None:
        raise ValueError('Install ASM6f and put it on PATH.')

    # Existing source generators are shared with the local historical tool.
    source_path = str(SOURCE_ROOT)
    if source_path not in sys.path:
        sys.path.insert(0, source_path)
    from original_cartridge import OriginalCartridge

    from .linker import link_rom

    cartridge = OriginalCartridge.parse(data)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.assembly-', dir=output.parent) as directory:
        staged = Path(directory) / output.name
        staged.write_bytes(link_rom(cartridge, staged, assembler))
        staged.replace(output)
