"""Generate proposed refs and a mapping without changing existing branches."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from preserve import git, PROJECTS

HISTORY = Path('history')


def slug(value):
    return re.sub('[^a-z0-9]+','-',value.lower()).strip('-') or 'unknown'


def commit(p, tree, title, revision, parent=None):
    args = ['-p', parent] if parent else []
    message = f'{title}\n\nSynthetic reconstruction. See the catalogue for evidence.\n\nAtlas-Revision: {revision}\nAtlas-Recipe: lineage.py\n'
    return git(p,'commit-tree',tree,*args,input=message.encode())


def build():
    revision = git('kernel-atlas','rev-parse','HEAD')
    matches = {p:json.loads((HISTORY/(p+'.json')).read_text()) for p in PROJECTS}
    refs = {p:{} for p in PROJECTS}
    roots = {}
    snapshots = {}
    series = {}
    devices = defaultdict(set)
    mapping = []
    layers = json.loads((HISTORY/'openwrt.json').read_text())
    parent = 'ce4d1565392b2dc8ea33032615c934c3dc6a32bb'
    if git('linux','rev-parse',parent+'^{tree}') != layers.pop('base'):
        raise ValueError('Linux 4.14.241 mismatch')
    for stage,tree in layers.items():
        parent = commit('linux',tree,'GL-MT1300 · '+stage,revision,parent)
        refs['linux']['heads/reconstructed/gl-inet/mt1300/'+slug(stage)] = parent
    gl = parent
    for old in csv.DictReader((HISTORY/'archive.csv').open()):
        key=old['association']
        rid,idx,p=key.split('-',2)
        r=json.loads(Path('releases',rid+'.json').read_text())
        c=r['components'][int(idx)]
        if (p,c['tree'],c['commit']) != (c['project'],old['tree'],old['source']):
            raise ValueError(key)
        vendor=slug(r.get('vendor','AVM'))
        label=f"{vendor}/{slug(r['model'])[:100]}/{slug(r['version'])[:60]}/{rid}-{idx}"
        tag='release/'+label
        tree=c['tree']
        candidates=matches[p].get(tree,[])
        if rid=='4825d20bf021' and p=='linux':
            new,kind=gl,'replayed'
        elif len(candidates)==1:
            new,kind=candidates[0],'identical upstream tree'
        elif p=='u-boot' and 'a59e27997637a2395ae2cc7f809127f24119a167' in candidates and c.get('version')=='2010.06':
            new,kind='a59e27997637a2395ae2cc7f809127f24119a167','identical v2010.06 tree'
        else:
            if (p,tree) not in roots:
                roots[p,tree]=commit(p,tree,f'{p} · unresolved source {tree[:12]}',revision)
            new,kind=roots[p,tree],'unresolved'
        package=''
        if old['package']:
            pt=old['package_tree']
            if (p,pt) not in snapshots:
                snapshots[p,pt]=commit(p,pt,f'{p} · package inputs {pt[:12]}',revision)
            package=snapshots[p,pt]
            refs[p]['tags/package/'+label]=package
        applied=''
        if p=='busybox' and package:
            from series import replay
            if (new,package) not in series:
                series[new,package] = replay(new,package,revision)
                refs[p]['heads/reconstructed/avm/'+tree[:12]+'-'+pt[:12]]=series[new,package]
            applied=series[new,package]
        msg=f"{r.get('vendor','AVM')} {r['model']} {r['version']} · {c['path']}\n\n{kind}\nSource-SHA256: {r['sha256']}\nAtlas-Revision: {revision}\nAtlas-Recipe: releases/{rid}.json\nArchived-Commit: {old['source']}\n"
        tagger=git(p,'var','GIT_COMMITTER_IDENT')
        body=f'object {new}\ntype commit\ntag {tag}\ntagger {tagger}\n\n{msg}'
        refs[p]['tags/'+tag]=git(p,'mktag',input=body.encode())
        for model in r.get('models',[r['model']]):
            devices[p,vendor,slug(model)].add(new)
        mapping.append(dict(association=key,old=old['source'],new=new,tree=tree,
                            package=package,applied=applied,tag=tag,evidence=kind))
    for (p,vendor,model),tips in devices.items():
        if len(tips)==1:
            refs[p][f'heads/device/{vendor}/{model}']=next(iter(tips))
    for p,items in refs.items():
        commands=''.join(f'create refs/{name} {oid}\n' for name,oid in items.items())
        git(p,'update-ref','--stdin',input=commands.encode())
        print(p,len(items),'new refs')
    with (HISTORY/'mapping.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=mapping[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(mapping)


if __name__=='__main__':
    build()
