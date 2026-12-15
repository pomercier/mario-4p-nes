#!/usr/bin/env python3
"""Create an original-to-release IPS locally, using verified input files."""

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def verify(path: Path, descriptor: dict) -> bytes:
    data = path.read_bytes()
    if len(data) != descriptor['size'] or hashlib.sha256(data).hexdigest() != descriptor['sha256']:
        raise ValueError(f'{path}: does not match the release checksum')
    return data


def make_ips(original: bytes, target: bytes) -> bytes:
    """Encode differing contiguous bytes in standard IPS literal records."""
    if len(target) < len(original) or len(target) >= 0x454F46:
        raise ValueError('This encoder supports non-shrinking images below the IPS EOF offset.')
    patch = bytearray(b'PATCH')
    offset = 0
    while offset < len(target):
        if offset < len(original) and original[offset] == target[offset]:
            offset += 1
            continue
        first = offset
        while offset < len(target) and offset - first < 0xFFFF:
            if offset < len(original) and original[offset] == target[offset]:
                break
            offset += 1
        patch.extend(first.to_bytes(3, 'big'))
        patch.extend((offset - first).to_bytes(2, 'big'))
        patch.extend(target[first:offset])
    patch.extend(b'EOF')
    return bytes(patch)


def apply_ips(original: bytes, patch: bytes) -> bytes:
    """Decode the literal records produced above for a round-trip check."""
    if len(patch) < 8 or patch[:5] != b'PATCH':
        raise ValueError('Invalid IPS header.')
    output = bytearray(original)
    cursor = 5
    while patch[cursor:cursor + 3] != b'EOF':
        if cursor + 5 > len(patch):
            raise ValueError('Truncated IPS record.')
        offset = int.from_bytes(patch[cursor:cursor + 3], 'big')
        count = int.from_bytes(patch[cursor + 3:cursor + 5], 'big')
        cursor += 5
        if not count or cursor + count > len(patch):
            raise ValueError('Invalid literal IPS record.')
        end = offset + count
        if end > len(output):
            output.extend(bytes(end - len(output)))
        output[offset:end] = patch[cursor:cursor + count]
        cursor += count
    if cursor + 3 != len(patch):
        raise ValueError('Unexpected IPS trailing bytes.')
    return bytes(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('patched', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--manifest', type=Path, default=ROOT / 'docs/release-manifest.json')
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
        original = verify(args.original, manifest['original'])
        target = verify(args.patched, manifest['output'])
        patch = make_ips(original, target)
        if apply_ips(original, patch) != target:
            raise ValueError('IPS round trip failed.')
        with args.destination.open('xb') as handle:
            handle.write(patch)
        print(f'{hashlib.sha256(patch).hexdigest()}  {args.destination}')
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
