"""Export the pre-migration manifest, checking each archived history."""
import csv
import hashlib
import json
import subprocess
from pathlib import Path

BASE = 'b7a0babfa605e52360d2d1fc092a91691419202f'
PROJECTS = ('linux', 'busybox', 'iproute2', 'u-boot')


def git(project, *args, **kwargs):
    return subprocess.check_output(['git', '-C', '../'+project, *args], **kwargs).decode().strip()


def export():
    tips = {}
    objects = {}
    for p in PROJECTS:
        for branch in ['main', 'packages'] if p in ('linux', 'busybox') else ['main']:
            tag = 'refs/tags/archive/ingestion/'+branch
            tip = git(p, 'rev-parse', tag)
            tips[p+'/'+branch] = tip
            objects[p, branch] = dict(line.split() for line in
                git(p, 'log', '--format=%H %T', tip).splitlines())
    jobs = {row['task']: row for row in csv.DictReader(Path('results.csv').open())}
    links = json.loads(Path('builds.json').read_text())
    rows = []
    for path in sorted(Path('releases').glob('*.json')):
        r = json.loads(path.read_text())
        for digest in r['configs'].values():
            if hashlib.sha256(Path('configs', digest).read_bytes()).hexdigest() != digest:
                raise ValueError(path)
        for i, c in enumerate(r['components']):
            p = c['project']
            key = f'{path.stem}-{i}-{p}'
            if objects[p, 'main'].get(c['commit']) != c['tree']:
                raise ValueError(key)
            if 'package' in c and objects[p, 'packages'].get(c['package_commit']) != c['package']:
                raise ValueError(key)
            job = jobs[links[key]]
            rows.append(dict(association=key, source=c['commit'], tree=c['tree'],
                package=c.get('package_commit',''), package_tree=c.get('package',''),
                record=f'{BASE}:{path}', config=c.get('config',''), task=links[key],
                job=job['job'], revision=job['build_revision']))
    if {r['association'] for r in rows} != links.keys():
        raise ValueError('incomplete manifest')
    Path('history/archive.json').write_text(json.dumps(dict(catalogue=BASE, tips=tips), indent=2)+'\n')
    with open('history/archive.csv','w') as stream:
        writer=csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), 'verified source associations')


if __name__ == '__main__':
    if git('kernel-atlas', 'diff', '--name-only', BASE, '--', 'results.csv','releases','builds.json'):
        raise ValueError('run against the archived inputs')
    export()
