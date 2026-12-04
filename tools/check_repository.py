#!/usr/bin/env python3
"""Check the tracked source tree without running the game or needing its assets."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
GAME_SUFFIXES = {'.nes', '.unif', '.unf', '.fds', '.chr', '.bin', '.ram', '.sav',
                 '.fm2', '.fcm', '.ips', '.bps', '.ups', '.xdelta', '.lst'}
ARCHIVE_SUFFIXES = {'.zip', '.7z', '.tar', '.gz', '.xz', '.bz2', '.rar'}
BINARY_MARKERS = (b'NES\x1a', b'UNIF', b'FDS\x1a', b'BPS1', b'UPS1', b'PATCH', b'\xd6\xc3\xc4')
LINK = re.compile(r'\]\(([^)]+)\)')
RELEASE_PATCH = PurePosixPath('docs/Mario_4P.xdelta')
RELEASE_MANIFEST = PurePosixPath('docs/release-manifest.json')
RELEASE_CHECKSUMS = PurePosixPath('SHA256SUMS.txt')
RELEASE_FILES = (RELEASE_PATCH, RELEASE_MANIFEST, RELEASE_CHECKSUMS)


def vcdiff_target_size(patch):
    """Check the release container and read its declared output length."""
    if len(patch) < 8 or patch[:4] != b'\xd6\xc3\xc4\x00':
        raise ValueError('Invalid VCDIFF header')
    if patch[4] not in (0, 1):
        raise ValueError('Unsupported release VCDIFF header flags')
    offset = 5 + patch[4]  # The secondary compressor ID is one byte.

    def varint(limit):
        nonlocal offset
        value = 0
        for _ in range(5):
            if offset >= limit:
                break
            digit = patch[offset]
            offset += 1
            value = (value << 7) | (digit & 0x7f)
            if digit < 0x80:
                return value
        raise ValueError('Invalid VCDIFF window length')

    total = 0
    while offset < len(patch):
        indicator = patch[offset]
        offset += 1
        if indicator & ~0x07 or indicator & 3 == 3:
            raise ValueError('Unsupported VCDIFF window indicator')
        if indicator & 3:
            varint(len(patch))
            varint(len(patch))
        delta_length = varint(len(patch))
        end = offset + delta_length
        if end > len(patch) or delta_length < 5:
            raise ValueError('Truncated VCDIFF window')
        total += varint(end)
        offset = end
    return total


def check_release(patch, manifest, checksums, release_asset=None):
    """Validate the single distribution artifact against its release metadata."""
    target_size = vcdiff_target_size(patch)
    try:
        manifest = json.loads(manifest)
        descriptor = manifest['patch']
        digest = hashlib.sha256(patch).hexdigest()
        expected_checksums = []
        for key, name in (
            ('original', 'original.nes'), ('patch', RELEASE_PATCH.name), ('output', 'Mario_4P.nes')
        ):
            entry = manifest[key]
            if (entry['name'] != name or type(entry['size']) is not int or entry['size'] <= 0
                    or not re.fullmatch('[a-f0-9]{64}', entry['sha256'])):
                raise ValueError(f'Invalid release descriptor for {name}')
            expected_checksums.append(f"{entry['sha256']}  {name}")
    except (KeyError, TypeError, UnicodeDecodeError) as error:
        raise ValueError('Invalid release manifest') from error
    if descriptor['size'] != len(patch) or descriptor['sha256'] != digest:
        raise ValueError('Hosted patch differs from the release manifest')
    if manifest['output']['size'] != target_size:
        raise ValueError('VCDIFF output size differs from the release manifest')
    if checksums.decode('utf-8').splitlines() != expected_checksums:
        raise ValueError('Release checksums differ from the release manifest')
    if release_asset is not None and patch != release_asset:
        raise ValueError('Hosted patch differs from the downloaded release asset')


def git(*args, data=None):
    return subprocess.run(('git', *args), cwd=ROOT, input=data, capture_output=True, check=True).stdout


def forbidden(path, data):
    if path == RELEASE_PATCH:
        return None  # The tree and history paths must verify its companion files.
    if path.suffix.lower() in GAME_SUFFIXES | ARCHIVE_SUFFIXES:
        return 'game artifact or archive extension'
    if path.name == '.env' or path.name.startswith('.env.'):
        return 'environment configuration'
    if data.startswith(BINARY_MARKERS):
        return 'game binary or patch signature'
    if data.startswith(b'version https://git-lfs.github.com/spec/v1\n'):
        return 'Git LFS pointer'
    return None


def tree_entries(revision):
    for entry in git('ls-tree', '-rz', revision).split(b'\0'):
        if entry:
            attributes, name = entry.split(b'\t', 1)
            _, kind, digest = attributes.split()
            if kind == b'blob':
                yield PurePosixPath(name.decode()), digest


def check_history(errors):
    entries = set()
    releases = set()
    for revision in git('rev-list', 'HEAD').decode().splitlines():
        tree = dict(tree_entries(revision))
        entries.update(tree.items())
        if RELEASE_PATCH in tree:
            if all(path in tree for path in RELEASE_FILES):
                releases.add(tuple(tree[path] for path in RELEASE_FILES))
            else:
                errors.append(f'{revision[:12]}: release patch requires its manifest and checksums')
    digests = sorted({digest for _, digest in entries})
    data = git('cat-file', '--batch', data=b'\n'.join(digests) + b'\n')
    offset = 0
    prefixes = {}
    release_digests = {digest for group in releases for digest in group}
    release_blobs = {}
    for digest in digests:
        end = data.index(b'\n', offset)
        actual, kind, size = data[offset:end].split()
        if actual != digest or kind != b'blob':
            raise RuntimeError('Unexpected Git object during history scan')
        size = int(size)
        prefixes[digest] = data[end + 1:end + 1 + min(size, 64)]
        if digest in release_digests:
            release_blobs[digest] = data[end + 1:end + 1 + size]
        offset = end + size + 2
    for path, digest in sorted(entries):
        if reason := forbidden(path, prefixes[digest]):
            errors.append(f'{path} ({digest.decode()[:12]}): {reason}')
    for group in sorted(releases):
        try:
            check_release(*(release_blobs[digest] for digest in group))
        except ValueError as error:
            errors.append(f'{RELEASE_PATCH} ({group[0].decode()[:12]}): {error}')
    return len(digests)


def check_tree(errors, release_asset=None):
    names = [PurePosixPath(name.decode()) for name in git('ls-files', '-z').split(b'\0') if name]
    if RELEASE_PATCH in names:
        try:
            if any(path not in names for path in RELEASE_FILES):
                raise ValueError('Release patch requires a tracked manifest and checksums')
            blobs = [(ROOT / path).read_bytes() for path in RELEASE_FILES]
            check_release(*blobs, release_asset=release_asset)
        except (OSError, ValueError) as error:
            errors.append(f'{RELEASE_PATCH}: {error}')
    elif release_asset is not None:
        errors.append(f'{RELEASE_PATCH}: no hosted release patch to compare')
    for path in names:
        local = ROOT / path
        data = local.read_bytes()
        if reason := forbidden(path, data):
            errors.append(f'{path}: {reason}')
        try:
            if path.suffix == '.py':
                compile(data, str(path), 'exec')
            elif path.suffix == '.json':
                json.loads(data)
            elif path.suffix == '.md':
                for link in LINK.findall(data.decode()):
                    url = urlsplit(link.strip().removeprefix('<').removesuffix('>'))
                    if url.scheme or url.netloc or not url.path:
                        continue
                    target = (local.parent / unquote(url.path)).resolve()
                    if not target.is_relative_to(ROOT) or not target.exists():
                        errors.append(f'{path}: broken local link {link}')
        except (SyntaxError, ValueError) as exc:
            errors.append(f'{path}: {exc}')
    return len(names)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', action='store_true', help='also check blobs reachable from HEAD')
    parser.add_argument('--release-asset', type=Path, help='compare a downloaded release asset byte for byte')
    args = parser.parse_args()
    errors = []
    files = check_tree(errors, args.release_asset.read_bytes() if args.release_asset else None)
    versions = check_history(errors) if args.history else 0
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Checked {files} source-tree files and {versions} historical blobs.')


if __name__ == '__main__':
    main()
