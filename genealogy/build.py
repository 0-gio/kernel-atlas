"""Derive a reviewable Linux graph without moving publication refs.

Run 'plan' before committing the recipe. 'build' reads that pinned revision
and creates synthetic commits. Only 'install' creates local branch names.
"""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re

from compare import candidates, code
from families import delta, forest, identities, layers, shared
from inputs import ATLAS, HERE, git, numbers, publications, read, series, write
from links import expanded
from markers import markers
from metrics import measure
from objects import overlay, synthetic
from relations import related
from platforms import scan

DATA = HERE / 'data'
EPOCH = '2.4.17'
MIKROTIK = 'd712422b5255'
TELTONIKA = 'a8bc3c9deb24'
NAMED = {
    'AVM': rb'(?:^|[._/-])(?:avm|fritz)(?:[._/-]|$)',
    'ASUS': rb'(?:^|[._/-])asus(?:[._/-]|$)',
    'TP-Link': rb'(?:^|[._/-])tp[-_]?link(?:[._/-]|$)',
    'Linksys': rb'(?:^|[._/-])linksys(?:[._/-]|$)',
    'Buffalo': rb'(?:^|[._/-])buffalo(?:[._/-]|$)',
}


def slug(label):
    return re.sub('[^a-z0-9]+', '-', label.lower()).strip('-') or 'unknown'


def vendor_names(groups, members):
    return sorted({r['vendor'] for t in members for r in groups[t]})


def signature(members):
    return hashlib.sha256(''.join(sorted(members)).encode()).hexdigest()[:12]


def example(keys):
    if not keys:
        return '', ''
    path, blob = min(keys, key=lambda x: (not x[0].endswith(b'.c'), x[0]))
    return path.decode(), blob.decode()


def edits(diff):
    return {p: (m2, b2) if m2 != b'000000' else None for p, (_, _, m2, b2) in diff.items()}


def partition(changeset, vendors):
    """Carve out large, literal path groups. Do not infer corporate authorship."""
    layout, marked, rest = {}, {}, {}
    pattern = NAMED.get(vendors[0]) if len(vendors) == 1 else None
    for path, entry in changeset.items():
        _, old, mode, new = entry
        if mode == b'000000' or new == old:
            layout[path] = entry
        elif pattern and re.search(pattern, path.lower()):
            marked[path] = entry
        else:
            rest[path] = entry
    if len(layout) < 100:
        rest.update(layout)
        layout.clear()
    if min(sum(code(path) for path in portion) for portion in (rest, marked)) < 20:
        rest.update(marked)
        marked.clear()
    return rest, marked, layout


def plan(output):
    inputs, refs = publications(), candidates()
    candidates_by_tree = {r['tree']: r for r in read(output / 'comparisons.csv')}
    if candidates_by_tree.keys() != inputs.keys():
        raise ValueError('Incomplete comparison set')
    versions = {t: r['base'] for t, r in candidates_by_tree.items()}
    forward = {(r['path'].encode(), r['blob'].encode())
               for r in read(output / 'upstream-overlaps.csv')}
    by_version = defaultdict(list)
    for tree, v in versions.items():
        by_version[v].append(tree)
    replayed = json.loads((output / 'replays.json').read_text())
    meta = markers(inputs)
    graph, paths, parts, families = [], {}, {}, []
    for t, v in versions.items():
        parts[t] = identities(delta(refs[v], t), forward)
    platforms = scan(parts, output)
    peers = related(parts, versions, inputs, output)
    state = {}
    for v in sorted(by_version, key=numbers):
        trees = by_version[v]
        root = refs[v]
        root_tree = git('rev-parse', root+'^{tree}').decode().strip()
        print(v, len(trees), 'trees', flush=True)
        for t in trees:
            paths[t] = []
            state[t] = root_tree
        differences = {t: delta(root, t) for t in trees}

        def add(members, kind, tree, title, note, **details):
            if len({tuple(paths[t]) for t in members}) != 1:
                raise ValueError('Different starting points')
            if state[members[0]] == tree:
                return
            key = kind+'-'+signature(members)
            node = dict(key=key, base=v, kind=kind, tree=tree, members=sorted(members),
                        parent=paths[members[0]][-1] if paths[members[0]] else '',
                        title=title, note=note, **details)
            graph.append(node)
            for t in members:
                state[t] = tree
                paths[t].append(key)

        for rec in replayed:
            if rec['version'] != v:
                continue
            members = sorted(rec['matched'])
            for i, stage in enumerate(rec['stages'], 1):
                name = stage['stage']
                note = (f"Replayed from {', '.join(rec['releases'])}. "
                        'The publication residual is kept separately.')
                if name == 'recovered prerequisites':
                    note = 'Six files recovered by reversing the supplied series. The original overlay is unknown.'
                add(members, 'replay'+str(i), stage['tree'], rec['label']+' · '+name,
                    note, series=rec['label'], count=stage['count'])

        subsets = {t: parts[t] for t in trees if differences[t] and not paths[t]}
        for group, parent in layers(forest(subsets)):
            members = group.members
            publishers = vendor_names(inputs, members)
            all_shared = shared(group, differences)
            previous = shared(parent, differences) if parent else {}
            new = {p: entry for p, entry in all_shared.items() if p not in previous}
            fresh = identities(new, forward)
            if len(fresh) < 20:
                raise ValueError('Insufficient exact shared content')
            witnesses = identities(all_shared, forward)
            ex_path, ex_blob = example(fresh)
            common, marked, layout = partition(new, publishers)
            label = ' + '.join(publishers)
            suffix = f'{len(members)} trees on Linux {v}'
            reason = (f'Across this group, {len(fresh)} more source paths agree in mode and content. '
                      'Shared content does not identify an original SDK commit or its author.')
            for kind, subset, desc in [('common', common, 'shared changes'),
                                       ('named', marked, 'publisher-named paths'),
                                       ('layout', layout, 'omissions and file modes')]:
                if subset:
                    stage = overlay(state[members[0]], edits(subset))
                    add(members, kind, stage, f'{label} · {desc} · {suffix}', reason)
            last = paths[members[0]][-1]
            families.append(dict(group=signature(members), base=v, publishers=label,
                members=len(members), within=signature(parent.members) if parent else '',
                node=last, shared_paths=len(all_shared), source_matches=len(group.core),
                exact_source=len(witnesses), additional_source=len(fresh),
                example_path=ex_path, example_blob=ex_blob))

        for t in trees:
            rows = inputs[t]
            rid = rows[0]['association'].split('-')[0]
            if not differences[t]:
                if root_tree != t or v == EPOCH:
                    raise ValueError('Bad direct match '+t)
                continue
            names = vendor_names(inputs, [t])
            label = names[0]+' '+rows[0]['model'][:48] if len(rows) == 1 else (
                ' + '.join(names)+f' · {len(rows)} publications')
            if rid in (MIKROTIK, TELTONIKA):
                copies = expanded(root, t)
                total = sum(bool(x) for x in copies.values())
                if total != (3844 if rid == MIKROTIK else 6032):
                    raise ValueError('Expansion count')
                if rid == MIKROTIK:
                    stage = overlay(root, copies)
                else:
                    # Restore links before representing the final expansion.
                    undo = {p: (a, b) if a != b'000000' else None for p, (a, b, _, _)
                            in differences[t].items() if p in copies}
                    stage = overlay(t, undo)
                    add([t], 'residual', stage, label+' · remaining source and package files',
                        'Includes the shipped series. SDK file attribution remains open.')
                    stage = overlay(stage, copies)
                    if stage != t:
                        raise ValueError('Expansion failed')
                add([t], 'links', stage, label+' · expand symbolic links',
                    f'{total} copies match the corresponding upstream or published targets.', count=total)
            if state[t] == t:
                continue
            if not paths[t]:
                # With only one tip at this base, separate strong, recurring
                # changes or an explicitly named set of platform paths.
                remaining = differences[t].copy()
                peer = peers.get(t)
                overlap = parts[t] & parts[peer] if peer else set()
                if (peer and series(v) == series(versions[peer]) and len(overlap) >= 100
                        and 3*len(overlap) >= len(parts[t])):
                    paths_found = overlap
                    kind, heading = 'recurring', 'changes also present on Linux '+versions[peer]
                    note = f'Identical paths and blobs in {peer}. Direction of inheritance is unknown.'
                elif t in platforms:
                    token, paths_found = platforms[t]
                    kind, heading = 'platform', token+' paths'
                    note = 'Grouped by source path names. This is not a verified SDK release.'
                else:
                    paths_found = set()
                if paths_found:
                    subset = {p: remaining.pop(p) for p, blob in paths_found}
                    add([t], kind, overlay(root, edits(subset)), label+' · '+heading, note,
                        count=len(subset))
                common, marked, layout = partition(remaining, names)
                if (marked or layout) and common:
                    stage = overlay(state[t], edits(common))
                    if stage != t:
                        add([t], 'source', stage, label+' · source changes on Linux '+v,
                            'Comparison against a reference release. No separate SDK parent is established.')
                if marked and layout:
                    add([t], 'publisher', overlay(state[t], edits(marked)), label+' · publisher-named paths',
                        'The path names identify the grouping, not the authors.')
            add([t], 'publication', t, f'{label} · published tree {t[:12]}',
                'Exact catalogue snapshot. Unattributed changes remain in the published delta.')
        if any(state[t] != t for t in trees):
            raise ValueError('Incomplete tips for '+v)
    if len({n['key'] for n in graph}) != len(graph):
        raise ValueError('Duplicate stage key')
    write(output / 'families.csv', families)
    write(output / 'markers.csv', [dict(tree=t, **row) for t, row in meta.items()])
    (output / 'plan.json').write_text(json.dumps(graph, indent=2, ensure_ascii=False)+'\n')
    print(len(graph), 'stages,', len(families), 'common groups')


def branch(version, rows, tree):
    vendors = {r['vendor'] for r in rows}
    if len(vendors) > 1:
        return f'genealogy/{version}/multi-publisher/{tree[:12]}'
    vendor = slug(rows[0]['vendor'])
    models = sorted({model for r in rows for model in r['models']})
    label = slug(models[0])[:54]
    if len(models) > 1:
        label += '-and-'+str(len(models)-1)
    return f'genealogy/{version}/{vendor}/{label}-{tree[:12]}'


def atlas_revision(revision):
    actual = git('rev-parse', revision+'^{commit}', repo=ATLAS).decode().strip()
    tracked = git('ls-tree', '-r', '--name-only', actual, '--', 'genealogy', repo=ATLAS)
    for name in tracked.decode().splitlines():
        if name.startswith('genealogy/data/') or name.endswith('.py'):
            if (ATLAS / name).read_bytes() != git('show', actual+':'+name, repo=ATLAS):
                raise ValueError('Checkout differs from recipe '+name)
    if b'genealogy/data/plan.json\n' not in tracked:
        raise ValueError('Commit the plan before building')
    return actual


def build(output, revision):
    revision = atlas_revision(revision)
    timestamp = int(git('show', '-s', '--format=%ct', revision, repo=ATLAS))
    groups = publications()
    refs = candidates()
    graph = json.loads((DATA / 'plan.json').read_text())
    scores = {r['tree']: r for r in read(DATA / 'comparisons.csv')}
    families = {f['node']: f for f in read(DATA / 'families.csv')}
    cases = json.loads((DATA / 'replays.json').read_text())
    replays = {t: case for case in cases for t in case['matched']}
    old = next(r for r in read(HERE / 'linux24.csv') if r['version'] == EPOCH)
    archive = synthetic(old['tree'], '', 'Linux 2.4.17 · kernel.org archive',
        'Source archive imported as a reference snapshot. No historical Git parent is asserted.',
        revision, timestamp, ('Source-URL: https://cdn.kernel.org/pub/linux/kernel/v2.4/linux-2.4.17.tar.xz',
                              'Source-SHA256: '+old['sha256']))
    roots = {**refs, EPOCH: archive}
    output.mkdir(parents=True, exist_ok=True)
    heads = {}
    nodes, last, stages = {}, {}, []
    def head(name, oid, kind):
        if name in heads or not name.startswith('genealogy/'):
            raise ValueError(name)
        heads[name] = dict(branch=name, commit=oid, kind=kind)
    head('genealogy/2.4.17/kernel-org', archive, 'archive')
    for node in graph:
        v, members = node['base'], node['members']
        parent = nodes[node['parent']] if node['parent'] else roots[v]
        trailers = ['Atlas-Layer: '+node['key'], 'Atlas-Base: Linux '+v]
        if len(members) == 1:
            trailers += ['Atlas-Publication: '+groups[members[0]][0]['new']]
        else:
            trailers += ['Atlas-Members: '+str(len(members))]
        oid = synthetic(node['tree'], parent, node['title'], node['note'],
                        revision, timestamp, trailers)
        nodes[node['key']] = oid
        stages.append(dict(key=node['key'], base=v, commit=oid, parent=parent,
                           tree=node['tree'], kind=node['kind'], members=len(members)))
        for t in members:
            last[t] = oid
        family = families.get(node['key'])
        if family and not family['within']:
            handle = slug(family['publishers'])+'-'+family['group']
            head(f'genealogy/{v}/common/{handle}', oid, 'common')
        if node['kind'].startswith('replay'):
            case = replays[members[0]]
            if node['tree'] == case['stages'][-1]['tree']:
                head(f"genealogy/{v}/replay/{slug(case['label'])}", oid, 'replay')
    results = []
    for t, rows in groups.items():
        v = scores[t]['base']
        ref = branch(v, rows, t)
        tip = last.get(t, roots[v])
        labels = [n['key'] for n in graph if t in n['members']]
        family = next((families[k]['group'] for k in reversed(labels) if k in families), '')
        kind = ('exact' if not labels else 'patch series' if t in replays else
                'common' if family else 'link expansion' if rows[0]['association'].startswith(MIKROTIK)
                else 'comparison')
        head(ref, tip, 'publication')
        results.append(dict(tree=t, publication=rows[0]['new'], base=v,
            upstream=roots[v], commit=tip, branch=ref, evidence=kind,
            family=family, associations=len(rows), layers=len(labels)))
    write(output / 'stages.csv', stages)
    write(output / 'trees.csv', results)
    write(output / 'refs.csv', [heads[k] for k in sorted(heads)])
    (output / 'recipe.txt').write_text(revision+'\n')
    print(len(stages), 'synthetic stages,', len(results), 'publication trees,', len(heads), 'refs')


def metrics(output, jobs):
    stages = read(output / 'stages.csv')
    trees = read(output / 'trees.csv')
    pairs = [(r['parent'], r['commit']) for r in stages]
    pairs += [(r['upstream'], r['commit']) for r in trees]
    ordered = list(dict.fromkeys(pairs))
    by_pair = {}
    with ThreadPoolExecutor(jobs) as pool:
        def stat(pair):
            return measure(*pair)
        for i, (pair, result) in enumerate(zip(ordered, pool.map(stat, ordered)), 1):
            by_pair[pair] = result
            if i % 100 == 0:
                print(i, 'of', len(ordered), 'diffs', flush=True)
    write(output / 'changes.csv', [dict(parent=a, commit=b, **by_pair[a, b]) for a, b in ordered])


def install(output):
    """Create only the reviewed, namespaced local heads. Existing refs must agree."""
    existing = dict(line.split() for line in git('for-each-ref', '--format=%(refname) %(objectname)',
                    'refs/heads/genealogy').decode().splitlines())
    commands = []
    for row in read(output / 'refs.csv'):
        ref = 'refs/heads/'+row['branch']
        if not ref.startswith('refs/heads/genealogy/') or not re.fullmatch('[0-9a-f]{40}', row['commit']):
            raise ValueError(ref)
        git('check-ref-format', ref)
        if ref in existing:
            if existing[ref] != row['commit']:
                raise ValueError('Refusing to replace '+ref)
        else:
            commands.append('create '+ref+' '+row['commit']+'\n')
    if commands:
        git('update-ref', '--stdin', data=''.join(commands).encode())
    print('Created', len(commands), 'local heads')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('plan', 'build', 'metrics', 'install'))
    parser.add_argument('directory', type=Path)
    parser.add_argument('--revision', default='HEAD')
    parser.add_argument('--jobs', default=2, type=int)
    args = parser.parse_args()
    if args.command == 'plan':
        plan(args.directory)
    elif args.command == 'build':
        build(args.directory, args.revision)
    elif args.command == 'metrics':
        metrics(args.directory, args.jobs)
    else:
        install(args.directory)
