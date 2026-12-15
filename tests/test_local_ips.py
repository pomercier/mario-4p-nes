"""Synthetic IPS round trips; no game data is required."""

import unittest

from tools.create_ips import apply_ips, make_ips


class LocalIpsTests(unittest.TestCase):
    def test_sparse_replacement_and_expansion(self):
        original = b'abcdefgh'
        target = b'aBcdEfgh' + bytes(range(256)) * 300
        patch = make_ips(original, target)
        self.assertEqual(apply_ips(original, patch), target)

    def test_identical_input(self):
        self.assertEqual(make_ips(b'abc', b'abc'), b'PATCHEOF')

    def test_truncated_record_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            apply_ips(b'abc', b'PATCH\x00\x00\x01')

    def test_shrinking_image_rejected(self):
        with self.assertRaisesRegex(ValueError, 'non-shrinking'):
            make_ips(b'abc', b'ab')


if __name__ == '__main__':
    unittest.main()
