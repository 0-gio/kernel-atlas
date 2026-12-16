"""Verify component refs from fresh bare clones, including tree-filtered clones."""
import json
from pathlib import Path
import sys
from audit_history import rows
from preserve import git, PROJECTS


def verify(project):
    mapping=rows('mapping')
    archive=rows('archive')
    tips=json.loads(Path('history/archive.json').read_text())['tips']
    tags=dict(line.split(' ',1) for line in git(project,'for-each-ref',
        '--format=%(refname:strip=2) %(objectname)%(*objectname)','refs/tags').splitlines())
    archived={}
    for key,tip in tips.items():
        p,branch=key.split('/')
        if p!=project: continue
        tag='archive/ingestion/'+branch
        if tags[tag]!=tip: raise ValueError(tag)
        archived[branch]=dict(line.split() for line in
            git(p,'log','--format=%H %T','refs/tags/'+tag).splitlines())
    checks={}
    count=0
    for key,r in mapping.items():
        if key.split('-',2)[2]!=project: continue
        old=archive[key]
        if archived['main'][old['source']]!=old['tree'] or r['old']!=old['source']:
            raise ValueError(key)
        tag=r['tag']
        if len(tags[tag])!=80 or tags[tag][40:]!=r['new']:
            raise ValueError(tag)
        checks[r['new']]=old['tree']
        if old['package']:
            if archived['packages'][old['package']]!=old['package_tree']:
                raise ValueError(key)
            if tags[tag.replace('release/','package/',1)]!=r['package']:
                raise ValueError(key)
            checks[r['package']]=old['package_tree']
        count+=1
    trees=dict(line.split() for line in git(project,'log','--no-walk','--format=%H %T',
        '--stdin',input=('\n'.join(checks)+'\n').encode()).splitlines())
    if trees!=checks: raise ValueError(project)
    print(project,count,'associations verified')


if __name__=='__main__':
    for p in sys.argv[1:] or PROJECTS: verify(p)
