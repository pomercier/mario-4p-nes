"""Exercise the native tools with synthetic inputs on each supported OS."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.mario4p.assembler import assemble, symbols
from src.mario4p.distribution import generate_xdelta
from src.mario4p.toolchain import require_assembler
from tools.apply_patch import apply_patch


class PlatformToolTests(unittest.TestCase):
    def test_assemble_and_patch_in_unicode_directory(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / 'Québec ゲーム'
            root.mkdir()
            sources = root / 'sources'
            sources.mkdir()
            source = sources / 'source.asm'
            source.write_text('.org $8000\nStart:\n.include "data.asm"\n', encoding='ascii')
            (sources / 'data.asm').write_text('.db $11,$22,$33\n', encoding='ascii')
            code = root / 'result.bin'
            listing = root / 'result.lst'
            assemble(require_assembler(), source, code, listing, cwd=sources)
            self.assertEqual(code.read_bytes(), b'\x11\x22\x33')
            self.assertEqual(symbols(listing)['Start'], 0x8000)

            original = root / 'entrée originale.nes'
            expected = root / 'modifiée.nes'
            patch = root / 'différence.xdelta'
            result = root / 'Mario_4P.nes'
            original.write_bytes(bytes(range(256)) * 1024)
            expected.write_bytes(original.read_bytes()[:4096] + code.read_bytes() * 512)
            generate_xdelta(original, expected, patch)

            def metadata(path):
                data = path.read_bytes()
                return {'size': len(data), 'sha256': sha256(data).hexdigest()}

            manifest = {'original': metadata(original), 'patch': metadata(patch), 'output': metadata(expected)}
            apply_patch(original, patch, result, manifest)
            self.assertEqual(result.read_bytes(), expected.read_bytes())
            with self.assertRaises(FileExistsError):
                apply_patch(original, patch, result, manifest)
