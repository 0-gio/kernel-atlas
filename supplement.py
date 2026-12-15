"""Look for early compiler archives, flat iproute2 tarballs and board configs."""
from extract import clean, scan, git, inventory, store_tree, libarchive
import os,json,hashlib,sys,re
from pathlib import Path
from collections import defaultdict

def read_flat(data,path,found):
    with libarchive.memory_reader(data) as inner:
        for part in inner:
            name=clean(part.pathname)
            if not name or '..' in name.split('/') or '.git' in name.lower().split('/'):continue
            if part.issym: mode,content='120000',os.fsencode(part.linkpath)
            elif part.isreg and not part.islnk:
                mode='100755' if part.mode & 0o100 else '100644'
                content=b''.join(part.get_blocks())
            elif part.isdir: continue
            else: raise ValueError('unsupported member '+name)
            found['iproute2',path+'!.'][name]=mode,content

def supplement(record, archive, out):
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=record['sha256']:
            raise ValueError('checksum mismatch')
    found=defaultdict(dict)
    configs={}
    hints=set()
    extra=dict(sha256=record['sha256'],components=[],configs={})
    with libarchive.file_reader(str(archive)) as tar:
        for entry in tar:
            if not entry.isreg: continue
            path=clean(entry.pathname)
            leaf=path.split('/')[-1].lower()
            if re.fullmatch(r'kernel-src-\d+.tar.gz',leaf):
                with libarchive.memory_reader(b''.join(entry.get_blocks(65536))) as kernel:
                    for part in kernel:
                        name=clean(part.pathname)
                        if part.isreg and re.fullmatch(r'kernel_(.+)_build/Config[.]\1',name):
                            configs[path+'!'+name]=b''.join(part.get_blocks())
                continue
            if re.fullmatch(r'(?:GPL/|fritzbox_opensrc/)?(?:base/)?kernel_(.+)_build/Config[.]\1',path):
                configs[path]=b''.join(entry.get_blocks())
            if leaf not in ('gcc.tar.gz','gcc.tar.bz2','gpl-iproute2.tar.gz','iproute2.tar.gz'):
                continue
            data=b''.join(entry.get_blocks(65536))
            if 'iproute' in leaf:
                read_flat(data,path,found)
            else:
                scan(libarchive.memory_reader(data),path+'!',found,configs,hints)
    for (project,path),files in sorted(found.items()):
        if project not in ('iproute2','busybox','u-boot'): continue
        if 'Makefile' not in files and not (project=='iproute2' and 'Makefile.iproute' in files): continue
        if project=='iproute2' and 'ip/ip.c' not in files:continue
        if project=='busybox' and 'include/busybox.h' not in files:continue
        if project=='u-boot' and 'common/main.c' not in files:continue
        c=dict(project=project,path=path,tree=store_tree(project,files))
        versions=re.findall(rb'^(?:VERSION|PATCHLEVEL|SUBLEVEL)\s*[:?]?=\s*(\d+)',(files.get('Makefile') or files['Makefile.iproute'])[1],re.M)
        if versions:c['version']=b'.'.join(versions[:3]).decode()
        pkg=found.get((project,path.rsplit('!',1)[0].rsplit('/',1)[0]))
        if pkg and 'series' in pkg:
            c['package']=store_tree(project,pkg)
            c['series']=pkg['series'][1].decode('latin1').splitlines()
        extra['components'].append(c)
    for name,data in configs.items():
        h=hashlib.sha256(data).hexdigest()
        extra['configs'][name]=h
        (out/h).write_bytes(data)
    return extra

if __name__=='__main__':
    r=json.loads(Path(sys.argv[1]).read_text())
    out=Path(sys.argv[3])
    out.mkdir(exist_ok=True,parents=True)
    print(json.dumps(supplement(r,Path(sys.argv[2]),out),indent=2))
