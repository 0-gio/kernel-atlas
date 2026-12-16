"""Append supplemental associations without renumbering existing CI tasks."""
from extract import ROOT,git,Path,json,sys,hashlib
from publish import snapshot

def append(file,revision):
    extra=json.loads(file.read_text())
    target=ROOT/'releases'/file.name
    r=json.loads(target.read_text())
    if extra['sha256']!=r['sha256']:raise ValueError(file)
    if 'supplement_revision' in r:return
    for name,digest in extra['configs'].items():
        data=(file.parent/digest).read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:raise ValueError(name)
        (ROOT/'configs'/digest).write_bytes(data)
        r['configs'][name]=digest
    for c in extra['components']:
        if any(c['tree']==old['tree'] and c['path']==old['path'] for old in r['components']):continue
        c['commit']=snapshot(r,c,'imports',c['tree'],revision,c['path'],len(r['components']))
        if 'package' in c:
            path=c['path'].rsplit('!',1)[0].rsplit('/',1)[0]
            c['package_commit']=snapshot(r,c,'packages',c['package'],revision,path,len(r['components']))
        r['components'].append(c)
    r['supplement_revision']=revision
    target.write_text(json.dumps(r,indent=2)+'\n')

if __name__=='__main__':
    revision=git('kernel-atlas','rev-parse','HEAD').decode().strip()
    for arg in sys.argv[1:]:
        append(Path(arg),revision)
