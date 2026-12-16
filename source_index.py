"""Generate standalone navigation for a component's proposed atlas branch."""
import csv
from collections import defaultdict
from pathlib import Path
import json
from preserve import git, PROJECTS


def index(p):
    rows = defaultdict(list)
    for row in csv.DictReader(open('history/mapping.csv')):
        rid,i,project=row['association'].split('-',2)
        if project!=p: continue
        r=json.loads(Path('releases',rid+'.json').read_text())
        c=r['components'][int(i)]
        vendor=r.get('vendor','AVM')
        name=r['model'].replace('|','&#124;')
        source='https://github.com/0-gio/'+p+'/tree/'
        record='https://github.com/0-gio/kernel-atlas/blob/'+git_revision+'/releases/'+rid+'.json'
        package=f"[inputs]({source}{row['package']})" if row['package'] else ''
        applied=f"[applied]({source}{row['applied']})" if row['applied'] else ''
        rows[vendor].append(f"| {name} | [{r['version']}]({record}) | [{c.get('version') or 'source'} · {i}]({source}{row['tag']}) | {row['evidence']} | {package} {applied} |")
    lines=[f'# Kernel Atlas · {p}', '',
           'Choose a publication to see its evidence or a component to browse the tagged source.',
           'The component number identifies a source within the publication. A shared archive can cover multiple models.',
           'An unresolved snapshot has no established parent. The original import order is preserved under archive/ingestion tags.',
           '',f'[Source history and verification](https://github.com/0-gio/kernel-atlas/tree/{git_revision}/history)','']
    for vendor,entries in sorted(rows.items()):
        lines.extend(['## '+vendor,'','| Model | Publication | Component | Evidence | Package |',
                      '| --- | --- | --- | --- | --- |',*sorted(entries),''])
    data='\n'.join(lines).encode()
    blob=git(p,'hash-object','-w','--stdin',input=data)
    tree=git(p,'mktree',input=f'100644 blob {blob}\tREADME.md\n'.encode())
    oid=git(p,'commit-tree',tree,'-m','Index tagged publications and source evidence')
    git(p,'update-ref','refs/heads/atlas',oid,'0'*40)
    print(p,oid,len(data))


if __name__=='__main__':
    git_revision=git('kernel-atlas','rev-parse','HEAD')
    for p in PROJECTS:index(p)
