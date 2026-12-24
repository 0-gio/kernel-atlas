"""Build the version and device guides from immutable records and measured Git diffs."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from urllib.parse import quote

from build import DATA, EPOCH, slug
from check import by_key
from inputs import HERE, git, numbers, publications, read, write
from metrics import measure

LINUX_URL = 'https://github.com/0-gio/linux'
ATLAS_URL = 'https://github.com/0-gio/kernel-atlas'
KINDS = {'common': 'Shared changes', 'comparison': 'Comparison only', 'exact': 'Upstream identity',
         'patch series': 'Patch replay + residual', 'link expansion': 'Packaging'}
LAYERS = {'common': 'Common files', 'named': 'Publisher paths', 'layout': 'Omissions and modes',
          'platform': 'Platform paths', 'source': 'Other source', 'publisher': 'Publisher paths',
          'links': 'Expanded links', 'residual': 'Other files', 'recurring': 'Recurring code',
          'publication': 'Publication'}


def text(value):
    return str(value).replace('|', '&#124;').replace('[', '&#91;').replace(']', '&#93;').replace('\n', ' ')


def link(label, url):
    return f'[{text(label)}]({url})'


def commit(oid, label=None):
    return link(label or oid[:10], LINUX_URL+'/commit/'+oid)


def browse(branch, label):
    return link(label, LINUX_URL+'/tree/'+branch)


def diff(older, newer, label):
    return link(label, LINUX_URL+'/compare/'+older+'..'+newer)


def signed(stats, prefix=''):
    return f"+{int(stats[prefix+'added']):,} / −{int(stats[prefix+'removed']):,}"


def save(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines).rstrip()+'\n')


def association_index(results, groups, tips):
    rows = []
    for tree, records in groups.items():
        for r in records:
            row = tips.get(tree)
            if row:
                version, base, final = row['base'], row['upstream'], row['commit']
                evidence, branch = row['evidence'], row['branch']
            elif r['evidence'] == 'replayed':
                version, base, final = '4.14.241', 'ce4d1565392b2dc8ea33032615c934c3dc6a32bb', r['new']
                evidence, branch = 'prior OpenWrt replay', 'reconstructed/gl-inet/mt1300/ramips-patches'
            else:
                version = 'ChromiumOS 3.18' if r['vendor'] == 'Google' else r['version']
                base = final = r['new']
                evidence, branch = 'prior upstream identity', ''
            rows.append(dict(association=r['association'], vendor=r['vendor'], model=r['model'],
                firmware=r['firmware'], source_path=r['path'], declared=r['version'], base=version,
                evidence=evidence, tree=tree, archived=r['old'], publication=r['new'],
                tag=r['tag'], upstream=base, commit=final, branch=branch))
    rows.sort(key=lambda r: r['association'])
    write(results / 'associations.csv', rows)
    return rows


def devices(rows, groups, tips):
    entries = defaultdict(list)
    lookup = {r['association']: r for r in rows}
    for t, records in groups.items():
        for record in records:
            for model in sorted(set(record['models'])):
                entries[record['vendor']].append((model, lookup[record['association']]))
    for vendor, labels in entries.items():
        lines = [f'# {vendor} kernel publications', '', '[All Linux families](../README.md)', '',
            'Follow the Linux reference to see the layers for that tree. The publication link opens the original catalogue record. Rows are sorted by model and firmware label. Several models can share one release.', '',
            '| Device | Firmware | Linux reference | Source tree | Evidence | Publication |',
            '| --- | --- | --- | --- | --- | --- |']
        for model, row in sorted(labels, key=lambda p: (p[0].casefold(), p[1]['firmware'], p[1]['association'])):
            t, v, a = row['tree'], row['base'], row['association']
            rid, i, _ = a.split('-')
            reference = link(v, f'../versions/{v}.md#{t[:12]}') if t in tips else commit(row['upstream'], v)
            source = browse(row['branch'], t[:12]) if row['branch'] else commit(row['commit'], t[:12])
            evidence = KINDS.get(row['evidence'], row['evidence'])
            record = link(rid+' · '+i, f'../../releases/{rid}.json')
            lines.append(f"| {text(model)} | {text(row['firmware'])} | {reference} | {source} | {evidence} | {record} |")
        save(HERE / 'devices' / (slug(vendor)+'.md'), lines)
    return entries


def render(results):
    tips = by_key(results / 'trees.csv', 'tree')
    groups = publications(True)
    rows = association_index(results, groups, tips)
    entries = devices(rows, groups, tips)
    stats = {(r['parent'], r['commit']): r for r in read(results / 'changes.csv')}
    stages = by_key(results / 'stages.csv', 'key')
    plan = json.loads((DATA / 'plan.json').read_text())
    node = {n['key']: n for n in plan}
    by_tree, by_base, related, paths = (defaultdict(list) for _ in range(4))
    for n in plan:
        for tree in n['members']:
            by_tree[tree].append(n['key'])
    for t, tip in tips.items():
        by_base[tip['base']].append(t)
    for line in read(DATA / 'related.csv'):
        related[line['tree']].append(line)
    for p in read(DATA / 'platforms.csv'):
        paths[p['tree']].append(p)
    scores = by_key(DATA / 'comparisons.csv', 'tree')
    markers = by_key(DATA / 'markers.csv', 'tree')
    families = read(DATA / 'families.csv')
    cases = {t: r for r in json.loads((DATA / 'replays.json').read_text()) for t in r['matched']}
    versions = []
    for v in sorted(by_base, key=numbers):
        trees = sorted(by_base[v], key=lambda t: (groups[t][0]['vendor'], groups[t][0]['model'],
                                                  groups[t][0]['firmware'], t))
        base = tips[trees[0]]['upstream']
        family = [x for x in families if x['base'] == v]
        vendors = sorted({r['vendor'] for t in trees for r in groups[t]})
        versions.append(f"| {link(v, 'versions/'+v+'.md')} | {len(trees)} | "
                        f"{sum(len(groups[t]) for t in trees)} | {len(family)} | {', '.join(vendors)} |")
        ref = 'the kernel.org archive snapshot' if v == EPOCH else 'Linux v'+v
        lines = [f'# Linux {v}', '', '[All families](../README.md) · [How the layers were derived](../METHOD.md)', '',
                 f"The reference is {ref} at {commit(base)}. This page covers {len(trees)} "
                 f"{'tree' if len(trees)==1 else 'trees'} from the outstanding set. "
                 'Select a tree to inspect its layers. Net changes include packaging. Source line counts use the narrower filter in the method.', '',
                 '| Tree | Example release | Evidence | Net lines + / − | Source lines + / − |',
                 '| --- | --- | --- | ---: | ---: |']
        for t in trees:
            row, sample = tips[t], groups[t][0]
            label = f"{sample['vendor']} {sample['models'][0]} {sample['firmware']}"
            changes = stats[base, row['commit']]
            lines.append(f"| {link(t[:12], '#'+t[:12])} | {text(label)} | {KINDS[row['evidence']]} | "
                         f"{signed(changes)} | {signed(changes, 'code_')} |")
        if family:
            lines += ['', '## Shared changes', '',
                'Each group commit contains exactly the Git changes shared by all of its members, relative to this Linux release. Source counts exclude known upstream overlaps and require matching modes. Smaller groups can add changes to a broader one.', '',
                '| Group | Within | Publishers | Trees | Shared source paths | Example |',
                '| --- | --- | --- | ---: | ---: | --- |']
            for f in family:
                oid = stages[f['node']]['commit']
                path = f['example_path']
                ex = link(path, f'{LINUX_URL}/blob/{oid}/'+quote(path))
                lines.append(f"| {commit(oid, f['group'][:8])} | {f['within'][:8] or 'Linux'} | "
                             f"{f['publishers']} | {f['members']} | {int(f['exact_source']):,} | {ex} |")
        for t in trees:
            row, score, marker = tips[t], scores[t], markers[t]
            oid = row['commit']
            st = stats[base, oid]
            links = [browse(row['branch'], 'Browse source'), commit(oid), commit(row['publication'], 'Preserved input')]
            if oid != base:
                links.append(diff(base, oid, 'Net diff'))
            lines += ['', '### '+t[:12], '', ' · '.join(links), '']
            pub = []
            for r in groups[t]:
                rid, index, _ = r['association'].split('-')
                name = f"{r['vendor']} {r['model']} · {r['firmware']} · component {index}"
                pub.append(link(name, f'../../releases/{rid}.json'))
            lines += [' · '.join(pub), '']
            if row['evidence'] == 'exact':
                lines += ['The complete tree matches the upstream commit, including modes and non-code files.', '']
            else:
                match = score['declared_matches'] if v != score['winner'] else score['matches']
                lines += [f"The reference matches {int(match):,} of {int(score['source_files']):,} published source paths. "
                          f"The best score was Linux {score['winner']}, ahead of {score['second']} by "
                          f"{score['margin']} {'file' if score['margin']=='1' else 'files'}. "
                          f"The full delta changes {int(st['files']):,} paths including {int(st['binary']):,} binary entries.", '']
                if v != score['winner']:
                    lines += ['The checked patch series selects the declared base over the slightly closer release.', '']
                elif v != score['declared']:
                    lines += [f"The source declares {score['declared']}. The comparison uses the stronger content match. Historical parentage remains open.", '']
                elif int(score['margin']) < 5:
                    lines += ['The margin is narrow. Treat the patch level as a comparison reference.', '']
            if row['evidence'] == 'comparison':
                lines += ['[Archive evidence and limits on the SDK attribution](../CASES.md)', '']
            hints = []
            for name, where, label in [('target','target_source','Configuration or source'),
                                       ('sdk','sdk_source','SDK marker')]:
                if not marker[name]:
                    continue
                src = marker[where]
                url = (f"../../releases/{src.split('-')[0]}.json" if src.endswith('-linux')
                       else f"{LINUX_URL}/blob/{oid}/"+quote(src))
                hints.append(label+' '+link(marker[name], url))
            if marker['catalogue_chips']:
                hints.append('Catalogue chips '+text(marker['catalogue_chips']))
            if hints:
                lines += [' · '.join(hints), '']
            if paths[t]:
                hints = []
                for hint in paths[t][:3]:
                    url = f"{LINUX_URL}/blob/{oid}/"+quote(hint['example_path'])
                    hints.append(link(hint['token_family']+' ('+hint['paths']+')', url))
                lines += ['Changed source paths by name include '+' · '.join(hints)+'. These are navigation hints.', '']
            if t in cases:
                case = cases[t]
                lines += [f"The {case['label']} replay matches {case['matched'][t]} of {case['targets']} affected paths. "
                          'See the [patch ledger](../data/patches.csv) for order and context tolerances.', '']
            if by_tree[t]:
                lines += ['| Ordered layer | Trees | Files | Lines + / − | Source + / − |',
                          '| --- | ---: | ---: | ---: | ---: |']
                for key in by_tree[t]:
                    stage = stages[key]
                    n = node[key]
                    layer = LAYERS.get(n['kind'], n['title'].split(' · ')[-1])
                    if n['kind'] in ('recurring', 'platform'):
                        layer = n['title'].split(' · ')[-1]
                    step = stats[stage['parent'], stage['commit']]
                    lines.append(f"| {commit(stage['commit'], layer)} | {len(n['members'])} | "
                                 f"{int(step['files']):,} | {signed(step)} | {signed(step, 'code_')} |")
                lines.append('')
            if related[t]:
                seen = set()
                peers = []
                for q in related[t]:
                    peer, u = q['peer'], q['peer_base']
                    if peer in seen:
                        continue
                    seen.add(peer)
                    sample = groups[peer][0]
                    caption = f"{sample['vendor']} {sample['models'][0]} · {u} · {peer[:7]}"
                    details = link(caption, f"{u}.md#{peer[:12]}")
                    compare = diff(oid, tips[peer]['commit'], 'compare')
                    peers.append(f"* {details} ({int(q['shared']):,} shared source paths, {compare})")
                lines += ['Related trees by source overlap', '', *peers, '']
        save(HERE / 'versions' / (v+'.md'), lines)
    return versions, entries, tips, families


def guide(results):
    versions, publishers, tips, families = render(results)
    counts = Counter(r['evidence'] for r in tips.values())
    links = [link(f"{v} ({len({m for m, row in entries})})", 'devices/'+slug(v)+'.md')
             for v, entries in sorted(publishers.items())]
    recipe = (results / 'recipe.txt').read_text().strip()
    root_groups = [r for r in families if not r['within']]
    multi = [r for r in root_groups if ' + ' in r['publishers']]
    stages = by_key(results / 'stages.csv', 'key')
    lines = ['# Linux genealogy', '',
        '**477 distinct Linux trees across 810 publication records.** The [device guides](#find-a-device) include every record. The [version guides](#linux-references) explain the 470 trees whose parents were unresolved in the migration. The six earlier upstream identities and the GL-MT1300 replay remain in the [original evidence](../history/README.md).', '',
        'The 523 new branches in [0-gio/linux](https://github.com/0-gio/linux/branches/all?query=genealogy) comprise 470 publication tips, 48 common bases, four patch replays and one Linux 2.4.17 snapshot. Each publication tip has the same Git tree as its release tag. Existing tags, device branches, CI inputs and defaults are unchanged.', '',
        '## Find a device', '', ' · '.join(links), '',
        'The counts are distinct model labels. A publication can contain more than one kernel. Use its component number to tell them apart.', '',
        '## What was reconstructed', '',
        '| Evidence | Trees | Associations | How to read the branch |',
        '| --- | ---: | ---: | --- |']
    descriptions = {
        'exact': 'The full tree matches a Linux release. The tip is that upstream commit.',
        'patch series': 'The recorded overlays or recovered prerequisites and ordered patches are separate from the final publication differences.',
        'common': 'A synthetic parent contains only exact Git changes shared by its descendants. The original authors remain unknown.',
        'link expansion': 'MikroTik 5.6.3 expands upstream links and omits files. All 3,844 copied files have matching upstream targets.',
        'comparison': 'No same-base family is established. The branch isolates observed differences, with repeated code or named paths separated where supported.'}
    for kind, description in descriptions.items():
        n = sum(int(r['associations']) for r in tips.values() if r['evidence'] == kind)
        lines.append(f"| {KINDS[kind]} | {counts[kind]} | {n} | {description} |")
    lines += ['', f"The {len(root_groups)} top-level groups include {len(multi)} that span manufacturers. Nested groups bring the total to {len(families)}. Only full upstream identities are reported as exact matches. Historical vendor fork points are unproven. We added no build fixes and did not compile the intermediate trees.", '',
        'The [ten individual archive reviews](CASES.md) explain the open SDK parents. They include a 48,000-entry match for the Linux source bundled with the FRITZ!Box 5690 Pro headers and a separate replay of the 164 Linksys E7350 patches applied after the published kernel.', '',
        '## Start with a comparison', '']
    examples = [('cc6b055f9253', '4666e9fbdf67', 'ASUS RT-AC65U and RT-AC85U'),
                ('749fcfe14539', '05454e43964a', 'FRITZ!Box 7590 firmware 08.25 and 08.51')]
    for x, y, title in examples:
        a, b = [next(t for t in tips if t.startswith(k)) for k in [x, y]]
        ap, bp = tips[a]['commit'], tips[b]['commit']
        common = git('merge-base', ap, bp).decode().strip()
        change = measure(ap, bp)
        lines += [f"* **{title}** on {link('Linux '+tips[a]['base'], 'versions/'+tips[a]['base']+'.md')}. "
                  f"Inspect the {commit(common, 'shared ancestor')} or {diff(ap, bp, 'compare the tips')} "
                  f"({change['files']:,} files, {signed(change)} lines)."]
    lines += [
        '* **TP-Link Lantiq** on [2.6.32.32](versions/2.6.32.32.md). Three disclosures contain the same 108 generic and 628 platform files and the same 167 patch entries. The shared replay agrees on 403 of 430 affected paths. The remaining changes include the different treatment of links.',
        '* **Teltonika RUTX** on [6.6.137](versions/6.6.137.md). Reversing 551 supplied patches accounts for the apparent preference for 6.6.139. A forward replay, including six recovered prerequisite files, matches all 588 affected paths.',
        '* **Linksys E7350 and ASUS** on [4.4.177](versions/4.4.177.md) and [4.4.198](versions/4.4.198.md). Their strong overlap is recorded across two upstream references without a speculative merge.', '',
        '## Groups spanning manufacturers', '',
        '| Linux | Publishers | Trees | Exact source paths | Common commit |',
        '| --- | --- | ---: | ---: | --- |']
    for f in multi:
        v = f['base']
        lines.append(f"| {link(v, 'versions/'+v+'.md')} | {f['publishers']} | {f['members']} | "
                     f"{int(f['exact_source']):,} | {commit(stages[f['node']]['commit'])} |")
    lines += ['', '## Verify or reuse the data', '',
        f"The [method](METHOD.md) and [pinned recipe]({ATLAS_URL}/tree/{recipe}/genealogy) describe all selection rules and exceptions. The [comparisons](data/comparisons.csv) retain runner-up margins. Nine top scores lead by fewer than five files. In particular, [Buffalo 2.6.20.21](versions/2.6.20.21.md) is a comparison choice despite its 2.6.20 declaration.", '',
        '* Join [all 810 associations](results/associations.csv) to the [470 tree results](results/trees.csv) by tree ID. Use the association column to join the [original migration mapping](../history/mapping.csv). Its unresolved labels record the evidence available at migration time.',
        '* Follow [each stage and its parent](results/stages.csv), the [branch list](results/refs.csv) and [measured line counts](results/changes.csv). Join line counts by both parent and commit. Use the release-to-tip row for net change. A sum over all stages can double-count later edits.',
        '* Inspect [shared families](data/families.csv), [other close trees](data/related.csv), [SDK and target evidence](data/markers.csv), [platform paths](data/platforms.csv), [patch details](data/patches.csv) and [replay stages](data/replays.json). A path token can occur in a multi-platform kernel even when a device uses another chip.', '',
        'GitHub may truncate large diffs. In a local Linux clone, compare the two ASUS snapshots directly with the following commands.', '',
        '```sh', 'git fetch origin tag v3.10.14 genealogy/3.10.14/asus/rt-ac65u-cc6b055f9253 genealogy/3.10.14/asus/rt-ac85u-4666e9fbdf67',
        'git diff --no-renames --shortstat 797d23286eb5 db384dcbcd97',
        'git log --graph --oneline --boundary 797d23286eb5 db384dcbcd97 --not v3.10.14', '```', '',
        '## Linux references', '',
        'Select a release for its shared groups, individual branches and net changes. The upstream baseline and the reference declared inside the archive can differ.', '',
        '| Linux | Trees | Associations | Groups | Publishers |', '| --- | ---: | ---: | ---: | --- |', *versions]
    save(HERE / 'README.md', lines)


if __name__ == '__main__':
    guide(HERE / 'results')
