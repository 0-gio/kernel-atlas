"""Verify Git identities, parents and reachability. --deep also checks source contents."""
import argparse
from collections import Counter
import json
from pathlib import Path

from build import DATA, EPOCH
from compare import code, files
from families import delta, identities
from inputs import HERE, LINUX, git, publications, read


def require(ok, context):
    if not ok:
        raise ValueError(context)


def by_key(path, column):
    rows = read(path)
    keyed = {r[column]: r for r in rows}
    require(len(rows) == len(keyed), f'duplicate {column} in {path}')
    return keyed


def verify(output, repo, local_only=False, deep=False):
    recipe = (output / 'recipe.txt').read_text().strip()
    all_inputs, active = publications(True), publications()
    tips = by_key(output / 'trees.csv', 'tree')
    require(active.keys() == tips.keys(), 'input coverage')
    branches = by_key(output / 'refs.csv', 'branch')
    stages = by_key(output / 'stages.csv', 'key')
    plan = json.loads((DATA / 'plan.json').read_text())
    require(list(stages) == [n['key'] for n in plan], 'stage coverage')
    comparisons = by_key(DATA / 'comparisons.csv', 'tree')
    pins = by_key(HERE / 'stable.csv', 'version')
    legacy = by_key(HERE / 'linux24.csv', 'version')
    heads = dict(line.split() for line in git('for-each-ref',
        '--format=%(refname:strip=2) %(objectname)', 'refs/heads/genealogy', repo=repo).decode().splitlines())
    tags = {}
    for line in git('for-each-ref', '--format=%(refname:strip=2) %(objectname) %(*objectname)',
                    'refs/tags', repo=repo).decode().splitlines():
        name, raw, peeled = line.split(' ')
        tags[name] = raw, peeled or raw
    for name, ref in branches.items():
        if not local_only:
            require(heads.get(name) == ref['commit'], 'branch '+name)
    roots = {}
    trees = {}
    for t, rows in all_inputs.items():
        for r in rows:
            require(tags[r['tag']][1] == r['new'], 'publication '+r['tag'])
            trees[r['new']] = t
    for t, tip in tips.items():
        v = tip['base']
        require(v == comparisons[t]['base'], t)
        if v == EPOCH:
            root = branches['genealogy/2.4.17/kernel-org']['commit']
            trees[root] = legacy[v]['tree']
        else:
            root = pins[v]['commit']
            if not local_only:
                require(tags['v'+v] == (pins[v]['tag'], root), 'upstream '+v)
        roots[v] = root
        require(tip['upstream'] == root, 'root '+t)
        require(tip['publication'] == active[t][0]['new'], 'preservation '+t)
        require(int(tip['associations']) == len(active[t]), 'associations '+t)
        require(tip['commit'] == branches[tip['branch']]['commit'], 'tip '+t)
        trees[tip['commit']] = t
    parents = {roots[EPOCH]: ''}
    last = {t: row['upstream'] for t, row in tips.items()}
    depths = Counter()
    for n in plan:
        r = stages[n['key']]
        require(r['tree'] == n['tree'] and r['kind'] == n['kind'], n['key'])
        parent = stages[n['parent']]['commit'] if n['parent'] else roots[n['base']]
        require(r['parent'] == parent, n['key'])
        require(r['commit'] not in parents, 'duplicate commit')
        trees[r['commit']] = n['tree']
        parents[r['commit']] = parent
        for t in n['members']:
            require(tips[t]['base'] == n['base'] and last[t] == parent, n['key']+' '+t)
            depths[t] += 1
            last[t] = r['commit']
    for t, tip in tips.items():
        require(last[t] == tip['commit'] and int(tip['layers']) == depths[t], 'path '+t)
        require((tip['evidence'] == 'exact') == (depths[t] == 0), t)
        require(trees[tip['commit']] == t, 'leaf '+t)
    # Commit-only inspection works with --filter=tree:0. No kernel blobs needed.
    content = git('log', '--no-walk', '--format=%H%x00%T%x00%P%x00%B%x00', '--stdin',
                  data=('\n'.join(trees)+'\n').encode(), repo=repo)
    fields = content.split(b'\0')
    require(len(fields) == 4*len(trees)+1, 'unexpected commit count')
    seen = set()
    for i in range(0, len(fields)-1, 4):
        oid, tree, parent, msg = (s.strip().decode('utf-8','replace') for s in fields[i:i+4])
        seen.add(oid)
        require(trees[oid] == tree, 'tree '+oid)
        if oid in parents:
            require(parents[oid] == parent, 'parent '+oid)
            require('Atlas-Revision: '+recipe in msg.splitlines(), 'revision '+oid)
            require('Atlas-Recipe: genealogy/build.py' in msg.splitlines(), 'recipe '+oid)
    require(seen == trees.keys(), 'missing commits')
    print(len(all_inputs), 'Linux trees and', sum(map(len, all_inputs.values())), 'release tags')
    print(len(tips), 'reconstructions and', sum(map(len, active.values())), 'associations')
    print(len(parents), 'synthetic commits,', len(roots), 'release references')
    if not local_only:
        print(len(branches), 'branches verified')
    print(Counter(r['evidence'] for r in tips.values()))
    if deep:
        require(repo.resolve() == LINUX.resolve(), 'Use the full sibling Linux repository')
        verify_content(comparisons, roots, stages, plan, tips)


def verify_content(scores, roots, stages, plan, tips):
    """Cross-check incremental scores directly and compare the whole family intersection."""
    known = {(r['path'].encode(), r['blob'].encode()) for r in read(DATA / 'upstream-overlaps.csv')}
    families = by_key(DATA / 'families.csv', 'node')
    parts = {}
    for v, root in roots.items():
        total = sum(code(p) for p, _, _ in files(root))
        deltas = {}
        for t, row in scores.items():
            if row['base'] != v:
                continue
            diff = deltas[t] = delta(root, t)
            parts[t] = identities(diff, known)
            matches, size = total, total
            for p, (oldmode, a, newmode, b) in diff.items():
                if code(p):
                    if oldmode != b'000000' and a != b:
                        matches -= 1
                    size += int(oldmode == b'000000') - int(newmode == b'000000')
            field = 'matches' if v == row['winner'] else 'declared_matches'
            require(matches == int(row[field]) and size == int(row['source_files']), 'score '+t)
            if field == 'matches':
                require(total == int(row['upstream_files']), 'upstream count '+t)
            require((not diff) == (tips[t]['evidence'] == 'exact'), 'exact '+t)
        for n in plan:
            key = n['key']
            if n['base'] != v or key not in families:
                continue
            members = n['members']
            common = set(deltas[members[0]].items())
            for t in members[1:]:
                common.intersection_update(deltas[t].items())
            calculated = delta(root, stages[key]['commit'])
            require(calculated == dict(common), 'intersection '+key)
            row = families[key]
            require(len(identities(calculated, known)) == int(row['exact_source']), 'witnesses '+key)
            require(len(common) == int(row['shared_paths']), 'paths '+key)
            require(len(members) == int(row['members']), 'members '+key)
    pairs = read(DATA / 'related.csv')
    for row in pairs:
        intersection = parts[row['tree']] & parts[row['peer']]
        require(len(intersection) == int(row['shared']), 'overlap '+row['tree'])
        sample = (row['example_path'].encode(), row['example_blob'].encode())
        require(sample in intersection, 'sample '+row['tree'])
    print(len(scores), 'direct score checks,', len(families), 'exact intersections,',
          len(pairs), 'overlap checks')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--repo', type=Path, default=LINUX)
    parser.add_argument('--local-only', action='store_true', help='before creating branches and release tags')
    parser.add_argument('--deep', action='store_true')
    args = parser.parse_args()
    verify(args.output, args.repo, args.local_only, args.deep)
