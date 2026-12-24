"""Replay the four distinct series embedded in six unresolved Linux trees."""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from compare import files
from inputs import ATLAS, git, write
from objects import digest, overlay, read_blobs, safe, store

# Relative to the disclosure's target/linux. Do not mix in the VR200 VBG variant.
CASES = [
    (['4f98031d446c', '904ba492dada', 'b31ce43e8ba2'], 'Lantiq TD-W89/9980',
     ['generic-2.6/files', 'ltqcpe/files']),
    (['9b968a5a4612'], 'Lantiq Archer VR200', ['generic-2.6/files', 'ltqcpe/files-2.6.32']),
    (['2f8dfc282d2a'], 'QCA Deco E4R', ['generic/files', 'ar71xx/files']),
    (['a8bc3c9deb24'], 'Teltonika RUTX', []),
]


def overlays(directory, rid, names):
    import libarchive
    path = directory / (rid+'.arc')
    record = json.loads((ATLAS / 'releases' / (rid+'.json')).read_text())
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != record['sha256']:
            raise ValueError('Archive digest mismatch ' + rid)
    result = {name: {} for name in names}
    if not names:
        return result
    with libarchive.file_reader(str(path)) as archive:
        for entry in archive:
            if entry.isdir or '/target/linux/' not in entry.pathname:
                continue
            rel = entry.pathname.split('/target/linux/', 1)[1]
            for key in names:
                if not rel.startswith(key+'/'):
                    continue
                p = safe(os.fsencode(rel[len(key)+1:]))
                if not entry.isreg or entry.linkpath or p in result[key]:
                    raise ValueError(entry.pathname)
                mode = b'100755' if entry.mode & 0o111 else b'100644'
                result[key][p] = mode, b''.join(entry.get_blocks(65536))
    if any(not entries for entries in result.values()):
        raise ValueError(rid)
    return result


def series(tree):
    entries = {p: b for p, m, b in files(tree+':patches')}
    bodies = read_blobs(entries.values())
    patches = []
    for line in bodies[entries[b'series']].splitlines():
        name, *flags = line.split()
        if flags not in ([], [b'-p1']):
            raise ValueError(line)
        blob = entries[safe(name)]
        patches.append((name, blob, bodies[blob]))
    if len({p[0] for p in patches}) != len(patches):
        raise ValueError('Duplicate patch')
    return patches


def targets(body):
    """Paths used by these pinned unified diffs, including /dev/null additions."""
    found = set()
    pairs = re.findall(rb'(?m)^--- ([^ \t\r\n]+)[^\n]*\n\+\+\+ ([^ \t\r\n]+)', body)
    if body and not pairs:
        raise ValueError('Unknown patch format')
    for pair in pairs:
        for path in pair:
            if path != b'/dev/null':
                found.add(safe(path.split(b'/', 1)[1].lstrip(b'/')))
    return found


def populate(root, entries):
    for path, body in entries.items():
        f = root / os.fsdecode(safe(path))
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body)


def contents(root, allowed):
    found = {}
    for f in root.rglob('*'):
        p = os.fsencode(f.relative_to(root))
        if f.is_symlink() or (not f.is_dir() and p not in allowed):
            raise ValueError(p)
        if f.is_file():
            found[p] = f.read_bytes()
    return found


def apply(root, body, fuzz, reverse=False):
    # Files in the temporary directory are regular files. Never follow SDK links.
    args = ['patch', '--force', '--strip=1', '--fuzz='+str(fuzz),
            '--no-backup-if-mismatch', '--reject-file=-']
    if reverse:
        args.append('--reverse')
    proc = subprocess.run(args, cwd=root, env=dict(os.environ, LC_ALL='C'),
                          input=body, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if proc.returncode:
        raise ValueError(proc.stdout[:500])
    relaxed = [int(n) for n in re.findall(rb'with fuzz (\d+)', proc.stdout)]
    return max(relaxed, default=0), proc.stdout.count(b'offset ')


def recover(tree, base, order, paths):
    """Teltonika ships no separate overlay directory. Reverse only touched paths."""
    published = {p: b for p, m, b in files(tree) if p in paths}
    original = {p: b for p, m, b in files(base) if p in paths}
    blobs = read_blobs(published.values())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        populate(root, {p: blobs[b] for p, b in published.items()})
        for _, _, body in reversed(order):
            apply(root, body, 0, reverse=True)
        recovered = contents(root, paths)
    if any(p not in recovered or digest(recovered[p]) != b for p, b in original.items()):
        raise ValueError('Teltonika reverse replay disagrees with the base')
    extra = {p: (b'100644', data) for p, data in recovered.items() if p not in original}
    if len(extra) != 6:
        raise ValueError('Unexpected prerequisite set')
    return {'recovered prerequisites': extra}


def quilt_backups(tree):
    if git('rev-parse', tree+':.pc/applied-patches') != git('rev-parse', tree+':patches/series'):
        raise ValueError('Deco patch order mismatch')
    backups = defaultdict(dict)
    for p, _, blob in files(tree+':.pc'):
        if b'/' in p and not p.endswith(b'/.timestamp'):
            family, name, path = p.split(b'/', 2)
            backups[family+b'/'+name][safe(path)] = blob
    return backups


def replay(version, base, trees, label, inputs, evidence):
    tree = trees[0]
    order = series(tree)
    if any(series(other) != order for other in trees[1:]):
        raise ValueError('Patch series differ')
    paths = set.union(*(targets(body) for _, _, body in order))
    recovered = not inputs
    if recovered:
        inputs = recover(tree, base, order, paths)
    stages = []
    current = base
    for name, entries in inputs.items():
        current = overlay(current, {p: (m, store(data)) for p, (m, data) in entries.items()})
        stages.append(dict(stage=name, tree=current, count=len(entries)))
    backup = quilt_backups(tree) if label == 'QCA Deco E4R' else {}
    tracked = {p: (m, b) for p, m, b in files(current) if p in paths}
    blobs = read_blobs(b for m, b in tracked.values())
    if any(m == b'120000' for m, _ in tracked.values()):
        raise ValueError('Link among patch inputs')
    checks = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        populate(root, {p: blobs[b] for p, (m, b) in tracked.items()})
        count = 0
        for i, (name, blob, body) in enumerate(order):
            family = name.split(b'/')[0].decode() if b'/' in name else 'ordered'
            for path, want in backup.get(name, {}).items():
                file = root / os.fsdecode(path)
                # Quilt saves an empty file for a path that did not exist.
                if digest(file.read_bytes() if file.exists() else b'') != want:
                    raise ValueError(('Quilt preimage mismatch', name, path))
                checks += 1
            fuzz, offsets = apply(root, body, 0 if recovered else 2)
            evidence.append(dict(series=label, position=i+1, patch=name.decode(), blob=blob.decode(),
                                 max_fuzz=fuzz, offsets=offsets, empty=int(not body),
                                 preimages=len(backup.get(name, {}))))
            count += 1
            if i+1 < len(order) and order[i+1][0].startswith(family.encode()+b'/'):
                continue
            if family == 'ordered' and i+1 < len(order):
                continue
            after = contents(root, paths)
            edits = {p: None for p in tracked.keys() - after.keys()}
            for path, data in after.items():
                mode, old = tracked.get(path, (b'100644', None))
                if digest(data) != old:
                    edits[path] = mode, store(data)
            current = overlay(current, edits)
            tracked = {p: entry for p, entry in {**tracked, **edits}.items() if entry}
            stages.append(dict(stage=family+' patches', tree=current, count=count))
            count = 0
    if checks != sum(map(len, backup.values())):
        raise ValueError('Unchecked saved files')
    matches = {}
    for tip in trees:
        pub = {p: b for p, m, b in files(tip) if p in paths}
        hits = sum(pub.get(p) == tracked.get(p, (None, None))[1] for p in paths)
        matches[tip] = hits
        if recovered and hits != len(paths):
            raise ValueError('Teltonika forward replay mismatch')
    return dict(label=label, version=version, targets=len(paths), matched=matches,
                checked_preimages=checks, stages=stages)


def run(directory, groups, bases, refs, output):
    results, evidence = [], []
    for releases, label, names in CASES:
        trees = []
        inputs = None
        for rid in releases:
            tree, = [t for t, rows in groups.items()
                     if any(r['association'].startswith(rid+'-') for r in rows) and
                     git('ls-tree', t, 'patches/series').strip()]
            trees.append(tree)
            data = overlays(directory, rid, names)
            if inputs is not None and inputs != data:
                raise ValueError('Shared overlay mismatch ' + rid)
            inputs = data
        version, = {bases[t] for t in trees}
        result = replay(version, refs[version], trees, label, inputs, evidence)
        result['releases'] = releases
        results.append(result)
        print(label, result['targets'], list(result['matched'].values()), flush=True)
    write(output / 'patches.csv', evidence)
    (output / 'replays.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    import argparse
    from compare import candidates
    from inputs import publications, read
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    run(args.archives, publications(), {r['tree']: r['base'] for r in
        read(args.output / 'comparisons.csv')}, candidates(), args.output)
