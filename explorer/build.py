"""Build one dependency-free, relocatable HTML file from the verified genealogy."""

from base64 import b64encode
from collections import Counter, defaultdict
import argparse
import csv
from itertools import combinations
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
G = ROOT / 'genealogy'
REV = '49c30d584ef7e5a50f53d51bd8497a1fafb875fa'
METRICS = ('added', 'removed', 'code_added', 'code_removed', 'files', 'binary')
TITLES = {
    'common': 'Shared changes',
    'named': 'Publisher paths',
    'publisher': 'Publisher paths',
    'layout': 'Omissions & modes',
    'links': 'Expanded links',
    'publication': 'Publication',
    'source': 'Other source',
    'residual': 'Remaining files',
}
KINDS = {
    'common': 'shared',
    'comparison': 'baseline',
    'exact': 'exact',
    'link expansion': 'packaging',
    'patch series': 'replay',
    'prior upstream identity': 'exact',
    'prior OpenWrt replay': 'replay',
}


def check(cond, message):
    if not cond:
        raise ValueError(message)


def rows(name):
    with (G / name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


def stats(row):
    vals = [int(row[k]) for k in METRICS]
    check(
        min(vals) >= 0 and vals[4] >= vals[5] and vals[0] >= vals[2] and vals[1] >= vals[3],
        'Invalid diff metrics',
    )
    return vals


def pair_stats(row):
    """Store a second line count only when reversing the Git diff changes it."""
    forward = stats(row)
    back = stats({k: row['reverse_' + k] if i < 4 else row[k] for i, k in enumerate(METRICS)})
    for i in (0, 2):
        check(forward[i] - forward[i + 1] == back[i + 1] - back[i], 'Inconsistent reverse delta')
    if back[:4] != [forward[1], forward[0], forward[3], forward[2]]:
        forward.extend(back[:4])
    return forward


def version_key(v):
    parts = tuple(int(n) for n in re.findall(r'\d+', v))
    return parts + ((-1,) if v.startswith('Chromium') else ())


def data():
    assocs = rows('results/associations.csv')
    diff = {(r['parent'], r['commit']): stats(r) for r in rows('results/changes.csv')}
    plans = {r['key']: r for r in read_json(G / 'data/plan.json')}
    replay = {
        t: [r['label'], m, r['targets']]
        for r in read_json(G / 'data/replays.json')
        for t, m in r['matched'].items()
    }
    stages = rows('results/stages.csv')
    legacy = rows(HERE / 'openwrt.csv')
    for r in legacy:
        diff[r['parent'], r['commit']] = stats(r)
        if r['stage'] != 'net':
            stages.append(dict(**r, kind='replay', members='1', key=r['stage']))
    nodes = {}
    for r in stages:
        name = r['key']
        kind = r['kind']
        if name in plans:
            name = plans[name]['title'].split(' · ')[-1]
        label = TITLES.get(kind, name[:1].upper() + name[1:])
        ident = r['commit'][:12]
        check(ident not in nodes, 'Duplicate stage ID')
        nodes[ident] = dict(
            sha=r['commit'],
            parent=r['parent'],
            label=label,
            kind=kind,
            hash=r['tree'],
            m=diff[r['parent'], r['commit']],
            count=int(r['members']),
        )
    refs, trees = {}, {}
    catalogue = {}
    known = set()
    for r in assocs:
        a = r['association']
        check(a not in known, 'Duplicate record ' + a)
        known.add(a)
        rid, i, _ = a.split('-', 2)
        if rid not in catalogue:
            catalogue[rid] = read_json(ROOT / 'releases' / (rid + '.json'))
        rec = catalogue[rid]
        check(rec['components'][int(i)]['tree'] == r['tree'], 'Publication mismatch ' + a)
        row = dict(
            id=a,
            vendor=r['vendor'],
            models=rec.get('models') or [r['model']],
            firmware=r['firmware'],
            source=r['source_path'],
            version=r['declared'],
            tag=r['tag'],
            pub=r['publication'],
        )
        k = r['tree'][:12]
        v = r['base']
        check(refs.setdefault(v, r['upstream']) == r['upstream'], 'Inconsistent reference ' + v)
        if k not in trees:
            c = r['commit']
            path = []
            while c != refs[v]:
                stage = nodes[c[:12]]
                check(c == stage['sha'] and c[:12] not in path, 'Invalid parent chain ' + k)
                path.append(c[:12])
                c = stage['parent']
            check((not path) == (KINDS[r['evidence']] == 'exact'), 'Upstream identity mismatch')
            if path:
                check(nodes[path[0]]['hash'] == r['tree'], 'Final tree mismatch ' + k)
            trees[k] = dict(
                hash=r['tree'],
                tip=r['commit'],
                branch=r['branch'],
                v=v,
                evidence=KINDS[r['evidence']],
                path=path[::-1],
                records=[],
                net=diff[c, r['commit']] if path else [0] * 6,
                peers=[],
                markers={},
            )
            if r['tree'] in replay:
                trees[k]['replay'] = replay[r['tree']]
        tree = trees[k]
        check(
            tree['hash'] == r['tree'] and tree['tip'] == r['commit'] and tree['v'] == v,
            'Tree collision',
        )
        check(
            tree['branch'] == r['branch'] and tree['evidence'] == KINDS[r['evidence']],
            'Inconsistent publication ' + a,
        )
        tree['records'].append(row)
    count = Counter(n for t in trees.values() for n in t['path'])
    check(count == Counter({k: n['count'] for k, n in nodes.items()}), 'Stage coverage')
    for r in rows('data/markers.csv'):
        trees[r['tree'][:12]]['markers'] = {
            k: r[k]
            for k in ('target', 'target_source', 'sdk', 'sdk_source', 'catalogue_chips')
            if r[k]
        }
    for r in rows('data/comparisons.csv'):
        trees[r['tree'][:12]]['score'] = dict(
            matched=int(r['matches'] if r['winner'] == r['base'] else r['declared_matches']),
            total=int(r['source_files']),
            winner=r['winner'],
            second=r['second'],
            margin=int(r['margin']),
        )
    for r in rows('data/families.csv'):
        node = next(n for n in stages if n['key'] == r['node'])
        nodes[node['commit'][:12]]['witness'] = [
            int(r['exact_source']),
            r['example_path'],
            int(r['additional_source']),
        ]
    needed = set()
    by_base = defaultdict(list)
    for key, tree in trees.items():
        by_base[tree['v']].append(key)
    for group in by_base.values():
        needed.update(a + b for a, b in combinations(sorted(group), 2))
    for r in rows('data/related.csv'):
        k, p = r['tree'][:12], r['peer'][:12]
        check(p in trees and p != k, 'Invalid peer')
        needed.add(''.join(sorted([k, p])))
        peer = trees[k]['peers']
        match = next((x for x in peer if x['id'] == p), None)
        if match:
            match['kinds'].append(r['comparison'])
        else:
            peer.append(
                dict(
                    id=p,
                    kinds=[r['comparison']],
                    shared=int(r['shared']),
                    example=r['example_path'],
                )
            )
    measured = {}
    for r in rows(HERE / 'pairs.csv'):
        a, b = r['a'][:12], r['b'][:12]
        check(a < b and trees[a]['hash'] == r['a'] and trees[b]['hash'] == r['b'], 'Unknown pair')
        check(a + b not in measured, 'Duplicate pair')
        measured[a + b] = pair_stats(r)
    check(measured.keys() == needed, 'Run measure.py before rebuilding with new data')
    check(
        (len(assocs), len(trees), len(refs), len(nodes)) == (810, 477, 68, 855),
        'Unexpected catalogue size',
    )
    return dict(
        revision=REV,
        refs={k: refs[k] for k in sorted(refs, key=version_key)},
        nodes=nodes,
        trees=trees,
        pairs=measured,
    )


def build(out):
    check(out.resolve() != HERE, 'Choose a build directory separate from the source template')
    graph = data()
    payload = json.dumps(graph, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    template = (HERE / 'index.html').read_text()
    css = (HERE / 'style.css').read_text()
    licenses = []
    for family in ('geist', 'ibmplexmono', 'newsreader'):
        asset = HERE / 'fonts' / (family + '.woff2')
        css = css.replace(
            'fonts/' + asset.name,
            'data:font/woff2;base64,' + b64encode(asset.read_bytes()).decode(),
        )
        licenses.append((HERE / 'fonts' / (family + '-OFL.txt')).read_text().strip())
    html = (
        template.replace('@@REV@@', REV)
        .replace('/* STYLE */', css)
        .replace('/* APP */', (HERE / 'app.js').read_text())
        .replace('@@LICENSES@@', '\n\n'.join(licenses))
        .replace('@@DATA@@', payload)
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(html, encoding='utf8')
    (out / '.nojekyll').write_text('')
    print(
        f'{len(graph["trees"])} trees, {len(graph["pairs"])} pairs, {len(html.encode()):,} bytes in {out}'
    )


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    build(args.output)
