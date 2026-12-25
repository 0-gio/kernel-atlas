"""Measure the earlier OpenWrt replay and direct comparisons in a full Linux clone.

Run this only when the frozen genealogy changes. The site build uses the committed
CSV files and needs no kernel checkout. No source trees are modified.
"""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
G = HERE.parent / 'genealogy'
sys.path.insert(0, str(G))
from inputs import git, read, write  # noqa: E402
from metrics import measure  # noqa: E402


def gl_inet(a):
    """Verify each original replay commit and reuse its exact tree."""
    history = json.loads((HERE.parent / 'history/openwrt.json').read_text())
    stages = []
    commit = a['commit']
    for name, tree in reversed(list(history.items())[1:]):
        got, parent = git('show', '-s', '--format=%T %P', commit).decode().split()
        if got != tree:
            raise ValueError(name)
        stages.append(
            dict(stage=name, parent=parent, commit=commit, tree=tree, **measure(parent, commit))
        )
        commit = parent
    if (
        commit != a['upstream']
        or git('rev-parse', commit + '^{tree}').decode().strip() != history['base']
    ):
        raise ValueError('OpenWrt upstream')
    stages.reverse()
    stages.append(
        dict(
            stage='net',
            parent=commit,
            commit=a['commit'],
            tree=a['tree'],
            **measure(commit, a['commit']),
        )
    )
    write(HERE / 'openwrt.csv', stages)


def pairs(rows):
    bases = defaultdict(set)
    for r in rows:
        bases[r['base']].add(r['tree'])
    same = {p for trees in bases.values() for p in combinations(sorted(trees), 2)}
    linked = {tuple(sorted((r['tree'], r['peer']))) for r in read(G / 'data/related.csv')}
    return sorted(same) + sorted(linked - same)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument(
        '--resume', action='store_true', help='Reuse pairs from the previous partial run'
    )
    args = parser.parse_args()
    rows = read(G / 'results/associations.csv')
    gl_inet(next(r for r in rows if r['evidence'] == 'prior OpenWrt replay'))
    ids = {r['tree']: r['commit'] for r in rows}
    wanted = pairs(rows)
    path = HERE / 'pairs.csv'
    checkpoint = HERE / 'pairs.partial.csv'
    cache = {}
    if args.resume:
        for previous in (path, checkpoint):
            if previous.exists():
                cache.update({(r['a'], r['b']): r for r in read(previous)})

    def compare(p):
        a, b = p
        row = cache.get(p) or dict(a=a, b=b, **measure(ids[a], ids[b]))
        # Git's Myers heuristic can align repeated lines differently when the
        # arguments are swapped. Measure both orders, even for the same files.
        if 'reverse_added' not in row:
            back = measure(ids[b], ids[a])
            if any(back[k] != int(row[k]) for k in ('files', 'binary')):
                raise ValueError(f'File counts changed in reverse for {a} and {b}')
            for key in ('added', 'removed', 'code_added', 'code_removed'):
                row['reverse_' + key] = back[key]
        return row

    out = []
    try:
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for row in pool.map(compare, wanted):
                out.append(row)
                if len(out) % 200 == 0:
                    print(len(out), 'of', len(wanted), flush=True)
                    write(checkpoint, out)
    finally:
        if out:
            write(checkpoint, out)
    os.replace(checkpoint, path)
    print('Measured', len(out), 'pairs')


if __name__ == '__main__':
    main()
