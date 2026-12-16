"""Verify migration tags, trees and ancillary inputs before updating the catalogue."""
from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
from preserve import git, BASE, PROJECTS


def rows(name):
    with open('history/'+name+'.csv') as stream:
        data=list(csv.DictReader(stream))
    index={r['association']:r for r in data}
    if len(index)!=len(data): raise ValueError('duplicate '+name)
    return index


def inspect():
    archive=rows('archive')
    mapping=rows('mapping')
    if archive.keys()!=mapping.keys(): raise ValueError('coverage')
    lookups={p:{} for p in PROJECTS}
    for key,row in mapping.items():
        old=archive[key]
        rid,i,p=key.split('-',2)
        if (row['old'],row['tree'])!=(old['source'],old['tree']):
            raise ValueError(key)
        lookup=lookups[p]
        tag='refs/tags/'+row['tag']
        lookup[tag+'^{commit}']=row['new']
        lookup[row['new']+'^{tree}']=old['tree']
        if old['package']:
            lookup[row['package']+'^{tree}']=old['package_tree']
            lookup[tag.replace('tags/release/','tags/package/')+'^{commit}']=row['package']
        if row['evidence']=='unresolved':
            lookup[row['new']+'^1']='missing'
        if row['applied']:
            subprocess.run(['git','-C','../'+p,'merge-base','--is-ancestor',
                            row['new'],row['applied']],check=True)
    for p,lookup in lookups.items():
        output=git(p,'cat-file','--batch-check=%(objectname)',input=('\n'.join(lookup)+'\n').encode())
        for line,(name,expected) in zip(output.splitlines(),lookup.items(),strict=True):
            if line.split()[-1]!=expected:
                raise ValueError((p,name,line,expected))
    for file in Path('releases').glob('*.json'):
        if not any(k.startswith(file.stem+'-') for k in archive): continue
        old=json.loads(subprocess.check_output(['git','show',BASE+':'+str(file)]))
        current=json.loads(file.read_text())
        for i,c in enumerate(old['components']):
            key=f"{file.stem}-{i}-{c['project']}"
            new=mapping[key]
            if current['components'][i]['commit']==new['new']:
                c['commit']=new['new']
                if new['package']: c['package_commit']=new['package']
                for field in ('cake_header','nss_header'):
                    if field in c:
                        sha=c[field]['commit']
                        c[field]['commit']=next(x['new'] for x in mapping.values()
                                               if x['old']==sha)
        if current!=old: raise ValueError(file)
    print(len(mapping),Counter(r['evidence'] for r in mapping.values()))


if __name__=='__main__': inspect()
