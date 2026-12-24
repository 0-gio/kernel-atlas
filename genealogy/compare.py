"""Find Linux release comparisons by content. No vendor code is executed."""
import argparse
import re
from array import array
from collections import Counter, defaultdict
from pathlib import Path

from inputs import HERE, STABLE, git, numbers, publications, read, series, write


def code(path):
    return (path.endswith((b'.c', b'.h', b'.S', b'.s', b'.dts', b'.dtsi', b'.rs', b'.lds'))
            and not path.startswith((b'Documentation/', b'include/config/', b'include/generated/',
                                     b'tools/', b'samples/', b'.pc/', b'patches/', b'.svn/',
                                     b'user_headers/', b'scripts/dtc/include-prefixes/'))
            and b'/.svn/' not in path
            and not path.endswith((b'.mod.c', b'/autoconf.h', b'/utsrelease.h')))


def files(oid):
    for entry in git('ls-tree', '-r', '-z', oid).split(b'\0'):
        if entry:
            info, path = entry.split(b'\t', 1)
            mode, kind, blob = info.split()
            if kind != b'blob':
                raise ValueError((oid, kind, path))
            yield path, mode, blob


def changes(before, after):
    """Raw SHA-1 entries. Never pair a deletion with a similar-looking addition."""
    fields = iter(git('diff-tree', '-r', '--raw', '--no-renames', '--no-abbrev', '-z',
                      before, after, '--').split(b'\0'))
    for entry in fields:
        if entry:
            m1, m2, b1, b2, status = entry[1:].split()
            yield next(fields), m1, b1, m2, b2


def candidates():
    result = {}
    for r in read(HERE / 'linux24.csv') + read(HERE / 'stable.csv'):
        result[r['version']] = r.get('commit', r.get('tree'))
    return result


def check_stable():
    """Check the exact tags including their peeled commit IDs."""
    refs = git('for-each-ref', '--format=%(refname:strip=2) %(objectname) %(*objectname)',
               'refs/tags', repo=STABLE)
    found = {}
    for row in refs.decode().splitlines():
        label, tag, commit = row.split(' ')
        found[label] = (tag, commit or tag)
    wrong = [r['version'] for r in read(HERE / 'stable.csv')
             if found.get('v'+r['version']) != (r['tag'], r['commit'])]
    if wrong:
        raise ValueError(f'{len(wrong)} unverified tags including {wrong[:4]}')


def declared(tree, version):
    make = git('cat-file', 'blob', tree+':Makefile')
    match = re.search(rb'^EXTRAVERSION[ \t]*[:?]?=[ \t]*(\.\d+)', make, re.M)
    if version.startswith('2.6.') and match:
        return version + match[1].decode()
    if not version.startswith('2.') and version.endswith('.0'):
        return series(version)
    return version


def index_trees(trees):
    """Bit i means tree i contains this exact path and blob. Modes are scored separately."""
    found, totals = defaultdict(int), []
    for i, tree in enumerate(trees):
        bit, count = 1 << i, 0
        for path, mode, blob in files(tree):
            if code(path):
                found[blob+path] |= bit
                count += 1
        totals.append(count)
        if (i+1) % 50 == 0:
            print('Indexed', i+1, 'trees,', len(found), 'source identities', flush=True)
    return dict(found), totals


def indices(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length()-1
        mask ^= bit


def score(trees, refs):
    """Compute all |source identities in publication ∩ release| exactly.

    Start each series with a full listing. Increment scores for changed identities
    on successive stable releases. Aggregate identical bitsets for speed.
    """
    masks, totals = index_trees(trees)
    scores, sizes = [], []
    previous = None
    upstream = {}
    for v, oid in refs.items():
        adjust = Counter()
        if previous is None or series(previous) != series(v):
            row, size = [0]*len(trees), 0
            for path, mode, blob in files(oid):
                if code(path):
                    upstream.setdefault(blob+path, v)
                    adjust[masks.get(blob+path, 0)] += 1
                    size += 1
        else:
            for path, m1, b1, m2, b2 in changes(refs[previous], oid):
                if code(path) and b1 != b2:
                    if m1 != b'000000':
                        adjust[masks.get(b1+path, 0)] -= 1
                        size -= 1
                    if m2 != b'000000':
                        upstream.setdefault(b2+path, v)
                        adjust[masks.get(b2+path, 0)] += 1
                        size += 1
        for mask, delta in adjust.items():
            if delta:
                for i in indices(mask):
                    row[i] += delta
        if any(n < 0 or n > min(totals[i], size) for i, n in enumerate(row)):
            raise ValueError('Score out of bounds at ' + v)
        scores.append(array('I', row))
        sizes.append(size)
        previous = v
        if len(sizes) % 250 == 0:
            print('Scored', len(sizes), 'releases through', v, flush=True)
    return totals, sizes, scores, upstream


def rank(groups, refs, totals, sizes, scores):
    versions = list(refs)
    rows = []
    for i, (tree, records) in enumerate(groups.items()):
        label = declared(tree, records[0]['version'])
        matches = {v: scores[j][i] for j, v in enumerate(versions)}
        order = sorted(versions, key=lambda v: (-matches[v], v != label, numbers(v)))
        winner, second = order[:2]
        other = next(v for v in order if series(v) != series(winner))
        best = matches[winner]
        rows.append(dict(tree=tree, declared=label, declared_matches=matches[label],
                         winner=winner, matches=best, source_files=totals[i],
                         upstream_files=sizes[versions.index(winner)], second=second,
                         margin=best-matches[second], ties=' '.join(v for v in order[1:]
                         if matches[v] == best), other_series=other,
                         series_margin=best-matches[other]))
    return rows


def reference(row):
    # The Teltonika replay accounts for the near-tie with later stable trees.
    if row['tree'] == 'ab69bd7d5d8abf691bd3bc68dd8326fd4460e100':
        return '6.6.137'
    return row['winner']


def matches_elsewhere(rows, refs, upstream):
    # Avoid treating an unmodified upstream backport as a vendor fingerprint.
    matches = {}
    for row in rows:
        base = refs[reference(row)]
        for path, m1, b1, m2, b2 in changes(base, row['tree']):
            if code(path) and m2 != b'000000' and b1 != b2 and b2+path in upstream:
                matches[path, b2] = upstream[b2+path]
    return [dict(path=path.decode(), blob=blob.decode(), also_in=version)
            for (path, blob), version in sorted(matches.items())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    groups, refs = publications(), candidates()
    check_stable()
    totals, sizes, scores, upstream = score(groups, refs)
    result = rank(groups, refs, totals, sizes, scores)
    for row in result:
        row['base'] = reference(row)
    args.output.mkdir(parents=True, exist_ok=True)
    write(args.output / 'comparisons.csv', result)
    write(args.output / 'upstream-overlaps.csv', matches_elsewhere(result, refs, upstream))


if __name__ == '__main__':
    main()
