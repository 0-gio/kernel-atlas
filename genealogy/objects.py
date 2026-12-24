"""Small, deterministic Git plumbing helpers. All publication refs are read-only."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from inputs import LINUX, git


def read_blobs(names):
    """One process for many object IDs or tree:path lookups. Return None for missing names."""
    result = {}
    with subprocess.Popen(['git', '-C', LINUX, '--no-replace-objects', 'cat-file', '--batch'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        with proc.stdin as stream:
            for name in sorted(set(names)):
                if b'\n' in name:
                    raise ValueError(name)
                stream.write(name + b'\n')
                stream.flush()
                header = proc.stdout.readline()
                if header.endswith(b' missing\n'):
                    result[name] = None
                    continue
                _, kind, size = header.split()
                if kind != b'blob':
                    raise ValueError((name, kind))
                result[name] = proc.stdout.read(int(size))
                if proc.stdout.read(1) != b'\n':
                    raise ValueError(name)
    if proc.returncode:
        raise RuntimeError('git cat-file failed')
    return result


def digest(body):
    return hashlib.sha1(b'blob %d\0' % len(body) + body).hexdigest().encode()


def store(body):
    return git('hash-object', '-w', '--stdin', data=body).strip()


def safe(path):
    if not path or b'\0' in path or b'\n' in path or any(
            p.lower() in (b'', b'.', b'..', b'.git') for p in path.split(b'/')):
        raise ValueError(path)
    return path


def overlay(before, edits):
    """Apply exact entries in an isolated index. A None entry deletes a file."""
    if not edits:
        return git('rev-parse', before+'^{tree}').decode().strip()
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / 'index'))
        def index(*args, data=None):
            return subprocess.check_output(['git', '-C', LINUX, '--no-replace-objects', *args],
                                           input=data, env=env)
        index('read-tree', before)
        entries = []
        for path, entry in sorted(edits.items(), key=lambda p: (p[1] is not None, p[0])):
            mode, oid = entry or (b'0', b'0'*40)
            entries.append(mode + b' ' + oid + b'\t' + safe(path) + b'\0')
        index('update-index', '-z', '--index-info', data=b''.join(entries))
        return index('write-tree').decode().strip()


def synthetic(tree, parent, title, note, revision, timestamp, trailers=()):
    ident = f'Kernel Atlas <reconstruction@kernel-atlas.invalid> {timestamp} +0000'
    lines = [f'tree {tree}']
    if parent:
        lines.append(f'parent {parent}')
    lines += [f'author {ident}', f'committer {ident}', '', title, '',
              'Synthetic reconstruction by Kernel Atlas.', note, '',
              f'Atlas-Revision: {revision}', 'Atlas-Recipe: genealogy/build.py', *trailers, '']
    return git('hash-object', '-w', '-t', 'commit', '--stdin',
               data='\n'.join(lines).encode()).decode().strip()
