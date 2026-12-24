"""Read preserved Linux publications and pin the comparison set. Python 3.11+."""
import csv
import hashlib
import json
import re
import subprocess
import tarfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATLAS = HERE.parent
LINUX = ATLAS.parent / 'linux'
STABLE = ATLAS.parent / 'inputs/stable.git'
OLD = ATLAS.parent / 'inputs/linux24.git'


def git(*args, repo=LINUX, data=None):
    return subprocess.check_output(['git', '-C', repo, '--no-replace-objects', *args],
                                   input=data)


def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def publications(include_resolved=False):
    groups = defaultdict(list)
    for row in read(ATLAS / 'history/mapping.csv'):
        rid, index, project = row['association'].split('-', 2)
        if project != 'linux' or (not include_resolved and row['evidence'] != 'unresolved'):
            continue
        r = json.loads((ATLAS / 'releases' / (rid + '.json')).read_text())
        c = r['components'][int(index)]
        if (c['project'], c['commit'], c['tree']) != ('linux', row['new'], row['tree']):
            raise ValueError(row['association'])
        groups[c['tree']].append(dict(**row, vendor=r.get('vendor', 'AVM'),
            model=r['model'], models=r.get('models', [r['model']]), chips=r.get('chips', []),
            firmware=r['version'], version=c['version'], path=c['path']))
    for tree, rows in groups.items():
        if len({(r['version'], r['new'], r['evidence']) for r in rows}) != 1:
            raise ValueError('Conflicting inputs ' + tree)
    return dict(sorted(groups.items()))


def numbers(version):
    return tuple(map(int, version.split('.')))


def series(version):
    parts = version.split('.')
    return '.'.join(parts[:3 if parts[:2] == ['2', '6'] else 2])


def pin(refs):
    """Use a saved git ls-remote --tags of gregkh/linux. Retain annotated and peeled IDs."""
    tags = {}
    for row in refs.read_text().splitlines():
        oid, name = row.split()
        if re.fullmatch(r'refs/tags/v[0-9]+(?:\.[0-9]+){1,3}(?:\^\{\})?', name):
            tags[name[11:]] = oid
    lines = {series(rows[0]['version']) for rows in publications(True).values()}
    selected = [v for v in tags if not v.endswith('^{}') and
                (series(v) in lines or (series(v) == v and (2, 6, 12) <= numbers(v) <= (6, 7)))]
    write(HERE / 'stable.csv', [
        dict(version=v, tag=tags[v], commit=tags.get(v+'^{}', tags[v]))
        for v in sorted(selected, key=numbers)])


def old_release(path, checksum):
    """Hash the archive in isolation. No checkout, patch execution or vendor builds."""
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != checksum:
            raise ValueError('Wrong kernel.org SHA-256 for ' + path.name)
    if not OLD.exists():
        subprocess.run(['git', 'init', '--bare', '-q', OLD], check=True)
    # Separate internal fast-import refs only in linux24.git. The public history
    # uses the resulting trees, never these temporary transport commits.
    branch = 'refs/heads/input/' + path.name.removesuffix('.tar.xz')
    if git('for-each-ref', '--format=%(refname)', branch, repo=OLD).strip():
        return git('rev-parse', branch+'^{tree}', repo=OLD).decode().strip()
    proc = subprocess.Popen(['git', '-C', OLD, 'fast-import', '--quiet'], stdin=subprocess.PIPE)
    with proc.stdin as out, tarfile.open(path, 'r|xz') as archive:
        out.write(f'commit {branch}\ncommitter Input <input@example.invalid> 1 +0000\ndata 0\n'.encode())
        seen = set()
        for item in archive:
            if item.isdir():
                continue
            name = item.name.split('/', 1)[1].encode()
            if (not (item.isfile() or item.issym()) or name in seen or
                    any(p in (b'', b'.', b'..', b'.git') for p in name.split(b'/')) or
                    name.startswith(b'"') or b'\n' in name):
                raise ValueError(item.name)
            seen.add(name)
            mode = b'120000' if item.issym() else b'100755' if item.mode & 0o100 else b'100644'
            body = item.linkname.encode() if item.issym() else archive.extractfile(item).read()
            out.write(b'M ' + mode + b' inline ' + name + b'\ndata %d\n' % len(body) + body + b'\n')
        out.write(b'\ndone\n')
    if proc.wait():
        raise RuntimeError(path.name)
    return git('rev-parse', branch+'^{tree}', repo=OLD).decode().strip()


def prepare(directory):
    rows = read(HERE / 'linux24.csv')
    for r in rows:
        tree = old_release(directory / ('linux-' + r['version'] + '.tar.xz'), r['sha256'])
        if r['tree'] != tree:
            raise ValueError((r['version'], tree, r['tree']))
        print(r['version'], tree)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pin', type=Path, help='refresh candidate list from a new ls-remote file')
    parser.add_argument('--prepare', type=Path, help='directory with Linux 2.4 tarballs')
    args = parser.parse_args()
    if args.pin:
        pin(args.pin)
    if args.prepare:
        prepare(args.prepare)
