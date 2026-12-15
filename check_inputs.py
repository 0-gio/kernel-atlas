"""Cross-check a results export against the release inputs at each CI revision."""
import csv
import hashlib
import json
import subprocess
from pathlib import Path

from plan import inputs


def check():
    inventory = {row['url'] for row in csv.DictReader(Path('archives.csv').open())}
    inventory.update(row['GPL source'] for row in csv.DictReader(
        Path('routers.csv').open(encoding='utf-8-sig')))
    current = {}
    for path in Path('releases').glob('*.json'):
        record = json.loads(path.read_text())
        inventory.remove(record['url'])
        for digest in record['configs'].values():
            if hashlib.sha256(Path('configs', digest).read_bytes()).hexdigest() != digest:
                raise ValueError(f'configuration mismatch in {path}')
        for i, component in enumerate(record['components']):
            task = f"{path.stem}-{i}-{component['project']}"
            current[task] = inputs(record, component)
    links = json.loads(Path('builds.json').read_text())
    if inventory or current.keys() != links.keys():
        raise ValueError('incomplete inventory or task mapping')
    for association, task in links.items():
        if current[association] != current[task]:
            raise ValueError(f'{association} cannot share {task}')
    checked = {}
    for row in csv.DictReader(Path('results.csv').open()):
        task = row['task']
        if not task:
            continue
        revision = row['build_revision']
        if task in checked:
            if checked[task] != revision:
                raise ValueError(f'conflicting revisions for {task}')
            continue
        key, index, project = task.split('-', 2)
        past = json.loads(subprocess.check_output(
            ['git', 'show', f'{revision}:releases/{key}.json']))
        if inputs(past, past['components'][int(index)]) != current[task]:
            raise ValueError(f'inputs changed since {revision} for {task}')
        checked[task] = revision
    if set(links.values()) != checked.keys():
        raise ValueError('missing job revisions')
    print(f'Checked {len(current)} associations and {len(checked)} CI revisions')


if __name__ == '__main__':
    check()
