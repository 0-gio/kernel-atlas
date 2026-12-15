"""Create signed local component commits and link them in release records."""
from extract import ROOT, PROJECTS, git, inventory, Path, json, hashlib, sys

def publication_tree(component):
    """Retain the original tree ID if a generated GNU Global database exceeds GitHub's limit."""
    tree=component['tree']
    if component['project']!='linux': return tree
    names=('GTAGS','GRTAGS','GSYMS')
    omitted={}
    for line in git('linux','ls-tree','-l',tree,*names).decode().splitlines():
        mode,kind,oid,size,name=line.split()
        if kind=='blob':
            omitted[name]=dict(blob=oid,bytes=int(size),mode=mode)
    if not any(item['bytes']>100*1024**2 for item in omitted.values()):return tree
    component['source_tree']=tree
    component['omitted_indexes']=omitted
    lines=git('linux','ls-tree','-z',tree).split(b'\0')
    keep=[line for line in lines if line and line.split(b'\t',1)[1] not in (b'GTAGS',b'GRTAGS',b'GSYMS')]
    component['tree']=git('linux','mktree','-z',input=b'\0'.join(keep)+b'\0').decode().strip()
    return component['tree']

def snapshot(row, c, branch, tree, revision, path):
    project=c['project']
    if project not in PROJECTS or git(project,'ls-tree',tree,'.github/workflows'):
        raise ValueError(path)
    ref='refs/heads/'+branch
    old=git(project,'for-each-ref','--format=%(objectname)',ref).decode().strip()
    vendor=row.get('vendor','AVM')
    recipe='routers.csv' if 'vendor' in row else 'archives.csv'
    msg=(f"{vendor} {row['model']} {row['version']} · {project} {branch}\n\n"
         "Synthetic snapshot. Parent records import order only.\n\n"
         f"Source-URL: {row['url']}\nSource-SHA256: {row['sha256']}\nSource-Path: {path}\n"
         f"Atlas-Revision: {revision}\nAtlas-Recipe: {recipe}\n")
    if c.get('overlay'):
        msg+=f"Base-URL: {row['base_url']}\nBase-SHA256: {row['base_sha256']}\n"
    if 'source_tree' in c:
        msg+=f"Original-Tree: {c['source_tree']}\nExcluded-Indexes: {', '.join(c['omitted_indexes'])}\n"
    args=['-p',old] if old else []
    commit=git(project,'commit-tree','-S',tree,*args,input=msg.encode()).decode().strip()
    git(project,'update-ref',ref,commit,old)
    return commit

def publish(file,revision):
    r=json.loads(file.read_text())
    k=file.stem
    row=inventory()[k]
    assert all(r[n]==v for n,v in row.items() if n!='bytes' or v)
    target=ROOT/'releases'/file.name
    if target.exists(): raise ValueError('already recorded '+k)
    target.parent.mkdir(exist_ok=True)
    (ROOT/'configs').mkdir(exist_ok=True)
    if 'vendor' in row:
        from router_profiles import profiles
        profiles(r)
    r.pop('candidates',None)
    r['atlas_revision']=revision
    for digest in r['configs'].values():
        data=(file.parent/digest).read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest
        (ROOT/'configs'/digest).write_bytes(data)
    commits={}
    for c in r['components']:
        identity=(c['project'],c['path'],c['tree'])
        if identity not in commits:
            commits[identity]=snapshot(r,c,'imports',publication_tree(c),revision,c['path'])
        c['commit']=commits[identity]
        if 'package' in c:
            path=c.get('package_path') or c['path'].rsplit('!',1)[0].rsplit('/',1)[0]
            c['package_commit']=snapshot(r,c,'packages',c['package'],revision,path)
    target.write_text(json.dumps(r,indent=2)+'\n')
    print(k,r['model'],r['version'],flush=True)

if __name__=='__main__':
    revision=git('kernel-atlas','rev-parse','HEAD').decode().strip()
    for arg in sys.argv[1:]:
        publish(Path(arg),revision)
