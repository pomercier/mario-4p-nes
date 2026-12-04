"""Builder and release tests that use synthetic data."""

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import shutil
from tempfile import TemporaryDirectory
import unittest

from src.mario4p.builder import build_rom
from src.mario4p.distribution import generate_xdelta
from src.mario4p.image import CartridgeImage, HEADER_SIZE, PRG_BANK_SIZE
from tools.check_repository import RELEASE_PATCH, check_release, forbidden


class BuildIntegrityTests(unittest.TestCase):
    def test_reject_incompatible_original_before_assembly(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'original.nes'
            output = source.with_name('Mario_4P.nes')
            source.write_bytes(b'incompatible')
            with self.assertRaisesRegex(ValueError, 'Unsupported original ROM SHA-256'):
                build_rom(source, output)
            self.assertEqual(source.read_bytes(), b'incompatible')
            self.assertFalse(output.exists())

    def test_refuse_input_as_output(self):
        with self.assertRaisesRegex(ValueError, 'replace the original input'):
            build_rom(Path('original.nes'), Path('original.nes'))

    def test_checked_prg_writes(self):
        image = CartridgeImage(bytearray(HEADER_SIZE + PRG_BANK_SIZE * 8), [(16, 18)])
        image.place_reserved(0, 2, b'AB')
        image.replace_native(0, 0x8001, b'B', b'C')
        self.assertEqual(image.data[16:18], b'AC')
        with self.assertRaisesRegex(ValueError, 'Unexpected instruction'):
            image.replace_native(0, 0x8001, b'B', b'D')
        with self.assertRaisesRegex(ValueError, 'No reserved'):
            image.place_reserved(2, 3, b'D')
        with self.assertRaisesRegex(ValueError, 'preserve its bank'):
            image.replace_native(0, 0x9fff, b'ZZ', b'YY')


@unittest.skipUnless(shutil.which('xdelta3'), 'xdelta3 is required for the patch integration test')
class PatchIntegrityTests(unittest.TestCase):
    def test_release_metadata_and_download(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / 'original.nes'
            rom = root / 'Mario_4P.nes'
            patch = root / RELEASE_PATCH.name
            original.write_bytes(bytes(range(128)) * 8)
            rom.write_bytes(bytes(range(128)) * 7 + b'changed tile' * 72)
            generate_xdelta(original, rom, patch)

            def metadata(path):
                data = path.read_bytes()
                return {'name': path.name, 'size': len(data), 'sha256': sha256(data).hexdigest()}

            manifest = {'original': metadata(original), 'patch': metadata(patch), 'output': metadata(rom)}
            sums = ''.join(f"{entry['sha256']}  {entry['name']}\n" for entry in manifest.values()).encode()
            data = patch.read_bytes()
            check_release(data, json.dumps(manifest).encode(), sums, data)
            with self.assertRaisesRegex(ValueError, 'downloaded release asset'):
                check_release(data, json.dumps(manifest).encode(), sums, b'bad asset')
            with self.assertRaisesRegex(ValueError, 'checksums differ'):
                check_release(data, json.dumps(manifest).encode(), b'wrong checksums')
            with self.assertRaisesRegex(ValueError, 'Invalid VCDIFF'):
                check_release(b'not VCDIFF', json.dumps(manifest).encode(), sums)
            self.assertIsNone(forbidden(RELEASE_PATCH, data))
            self.assertIsNotNone(forbidden(PurePosixPath('old.xdelta'), data))
            self.assertIsNotNone(forbidden(PurePosixPath('docs/hidden'), data))
