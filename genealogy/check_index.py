"""Check all device, release, stage, comparison and file links without a web crawler."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from urllib.parse import unquote

from check import by_key, require
from index import LINUX_URL
from inputs import HERE, LINUX, git, publications, read


def check_archives(results, rows, tips):
    """Keep the archive notes and supplementary patch ledger tied to the right snapshots."""
    review = (HERE / 'CASES.md').read_text()
    for t, r in tips.items():
        if r['evidence'] == 'comparison':
            require(f"versions/{r['base']}.md#{t[:12]}" in review, t)
    checks = json.loads((results / 'archive-checks.json').read_text())
    linksys = checks['e7350']
    require(linksys['tree'] == rows['ea88de7595dd-3-linux']['tree'], 'E7350 input')
    avm = rows['d9f0a213aae0-1-linux']
    require(checks['fritzbox_5690_pro']['identical_to'] == avm['upstream'], 'header base')
    patches = read(results / 'linksys-patches.csv')
    require(len(patches) == linksys['patches'] == 164, 'E7350 patch count')
    require(sum(int(r['max_fuzz']) > 0 for r in patches) == linksys['with_fuzz'], 'patch fuzz')
    paths = [r['patch'] for r in patches]
    require(paths == sorted(set(paths)), 'E7350 patch order')
    for i, row in enumerate(patches, 1):
        require(int(row['position']) == i and re.fullmatch('[0-9a-f]{64}', row['sha256']), row)


def check(repo):
    results = HERE / 'results'
    all_rows = publications(True)
    rows = by_key(results / 'associations.csv', 'association')
    stages = by_key(results / 'stages.csv', 'key')
    tips = by_key(results / 'trees.csv', 'tree')
    refs = by_key(results / 'refs.csv', 'branch')
    check_archives(results, rows, tips)
    heads = dict(line.split() for line in git('for-each-ref',
        '--format=%(refname:strip=2) %(objectname)', 'refs/heads', repo=repo).decode().splitlines())
    for name, ref in refs.items():
        require(heads.get(name) == ref['commit'], name)
    pairs = [(r['parent'], r['commit']) for r in stages.values()]
    pairs += [(r['upstream'], r['commit']) for r in tips.values()]
    changes = read(results / 'changes.csv')
    require(len(set(pairs)) == len(changes), 'unexpected metric count')
    require(set(pairs) == {(r['parent'], r['commit']) for r in changes}, 'missing metric')
    require({r['association'] for records in all_rows.values() for r in records} == rows.keys(), 'missing association')
    for t, records in all_rows.items():
        for r in records:
            row = rows[r['association']]
            require((row['tree'],row['publication'],row['tag']) == (t,r['new'],r['tag']), r['tag'])
            require(row['commit'] == (tips[t]['commit'] if t in tips else r['new']), r['association'])
            if row['branch']:
                require(heads.get(row['branch']) == row['commit'], row['branch'])
    for t, row in tips.items():
        require(refs[row['branch']]['commit'] == row['commit'], t)
    links = Counter()
    pages = [HERE/'README.md', HERE/'METHOD.md', HERE/'CASES.md',
             *HERE.glob('versions/*.md'), *HERE.glob('devices/*.md')]
    anchors = {p: set(re.findall(r'^### ([0-9a-f]{12})$', p.read_text(), re.M)) for p in pages}
    require({a for aa in anchors.values() for a in aa} == {t[:12] for t in tips}, 'missing anchors')
    anchors[HERE/'README.md'].update(['find-a-device','linux-references'])
    objects = set()
    for page in pages:
        for url in re.findall(r'\]\(([^)]+)\)',page.read_text()):
            if url.startswith(LINUX_URL+'/'):
                verb, path = url[len(LINUX_URL)+1:].split('/',1)
                links[verb] += 1
                if verb == 'commit':
                    objects.add(path)
                elif verb == 'tree':
                    objects.add('refs/heads/'+path)
                elif verb == 'blob':
                    sha, name = path.split('/',1)
                    objects.add(sha+':'+unquote(name))
                elif verb == 'compare':
                    objects.update(path.split('..'))
                else:
                    require(verb == 'branches',url)
            elif not url.startswith('https://'):
                name, _, anchor = url.partition('#')
                dest = (page.parent / unquote(name)).resolve() if name else page
                require(dest.exists(),url)
                if anchor:
                    require(anchor in anchors[dest],(page.name,url))
                links['local'] += 1
    names = sorted(objects)
    status = git('cat-file','--batch-check=%(objecttype)',repo=repo,
                 data=''.join(n+'\n' for n in names).encode()).splitlines()
    for name, result in zip(names, status, strict=True):
        require(result == (b'blob' if ':' in name else b'commit'), (name,result))
    print(len(pages),'pages,',len(rows),'associations,',len(changes),'diffs,',len(names),'Git lookups')
    print(dict(links))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=LINUX)
    check(parser.parse_args().repo)
