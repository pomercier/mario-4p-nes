#!/usr/bin/env python3
"""Check the tracked source tree without running the game or needing its assets."""

import argparse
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


def git(*args, data=None):
    return subprocess.run(('git', *args), cwd=ROOT, input=data, capture_output=True, check=True).stdout


def forbidden(path, data):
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
    for revision in git('rev-list', 'HEAD').decode().splitlines():
        entries.update(tree_entries(revision))
    digests = sorted({digest for _, digest in entries})
    data = git('cat-file', '--batch', data=b'\n'.join(digests) + b'\n')
    offset = 0
    prefixes = {}
    for digest in digests:
        end = data.index(b'\n', offset)
        actual, kind, size = data[offset:end].split()
        if actual != digest or kind != b'blob':
            raise RuntimeError('Unexpected Git object during history scan')
        size = int(size)
        prefixes[digest] = data[end + 1:end + 1 + min(size, 64)]
        offset = end + size + 2
    for path, digest in sorted(entries):
        if reason := forbidden(path, prefixes[digest]):
            errors.append(f'{path} ({digest.decode()[:12]}): {reason}')
    return len(digests)


def check_tree(errors):
    names = [PurePosixPath(name.decode()) for name in git('ls-files', '-z').split(b'\0') if name]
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
    args = parser.parse_args()
    errors = []
    files = check_tree(errors)
    versions = check_history(errors) if args.history else 0
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Checked {files} source-tree files and {versions} historical blobs.')


if __name__ == '__main__':
    main()
