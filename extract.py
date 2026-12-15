"""Read AVM GPL archives as data, without executing vendor build scripts."""
import csv, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
from collections import defaultdict
import libarchive

ROOT = Path(__file__).resolve().parent
PROJECTS = ('linux', 'busybox', 'iproute2', 'u-boot')
def key(row):
    return hashlib.sha256(row['url'].encode()).hexdigest()[:12]

def inventory():
    with (ROOT/'archives.csv').open() as f:
        rows = {key(row):row for row in csv.DictReader(f)}
    if (ROOT/'routers.csv').exists():
        from routers import inventory as routers
        extra = routers()
        if rows.keys() & extra.keys(): raise ValueError('duplicate disclosure')
        rows.update(extra)
    return rows

def git(project,*args,**kw):
    return subprocess.check_output(['git','-C',ROOT.parent/project,*args],**kw)

# Select outer component directories only. A Linux source tree may itself
# contain paths such as arch/avr32/boot/u-boot.
component = re.compile(r'^(?P<path>(?:[^/]+/){0,6}?(?P<name>linux|busybox|iproute2?|u-?boot)(?:[._-]?(?:v?\d|avm|git|source|src)[^/]*)?)/(?P<rel>.+)$',re.I)
packed = re.compile(r'\.(?:tar(?:\.(?:gz|bz2|xz|lzma|zst))?|tgz|tbz2?)$',re.I)
container = re.compile(r'^(?:kernel|linux(?!-headers)|busybox|iproute|u-?boot|base[-_]|gpl|source|filesystem|target.tools)',re.I)

def clean(name):
    name=os.fsdecode(name)
    return '/'.join(part for part in name.split('/') if part not in ('','.'))

router_component = re.compile(r'^(?P<path>(?:[^/]+/){0,18}?(?P<name>linux|busybox|iproute2?|u-?boot)(?:[._-]?(?:v?\d|git|source|src|kernel|mtk|qca|ralink|vendor)[^/]*)?)/(?P<rel>.+)$',re.I)
router_packed = re.compile(r'\.(?:tar(?:\.(?:gz|bz2|xz|lzma|zst|bzip2))?|tgz|tbz2?|txz|zip|rar|7z)$',re.I)

def scan(reader, origin, groups, configs, hints, depth=0, router=False):
    if depth>4:
        raise ValueError('excessive archive nesting')
    with reader as archive:
        for entry in archive:
            if entry.isdir: continue
            path=clean(entry.pathname)
            if '..' in path.split('/') or '.git' in path.lower().split('/'): continue
            leaf=path.rsplit('/',1)[-1]
            m=(router_component if router else component).match(path)
            if router and path.startswith('assets/kernel-src/'):
                m={'path':'assets/kernel-src','name':'linux','rel':path[len('assets/kernel-src/'):]}
            if router and any(x in path.split('/') for x in ('.svn','.hg','__MACOSX')): continue
            if m and ('linux-headers' in m['path'].lower() or '/toolchain/' in '/'+m['path'].lower()): continue
            if router and path=='assets/kernel_defconfig' and entry.isreg:
                configs[path]=b''.join(entry.get_blocks(65536))
                continue
            if m and m['name'].lower()=='linux' and not router and not re.search(r'(^|/)(kernel|kernel_build|sources?|linux[^/]*)(/|$)',m['path'],re.I): continue
            if not m and path.count('/')<=3 and re.search(r'kernel|busybox|iproute|u-?boot|linux',leaf,re.I):
                hints.add(origin+path)
            nested=packed.search(leaf) and container.search(leaf) and path.count('/')<=4 and 'linux-headers' not in path.lower()
            if router:
                nested=router_packed.search(leaf) and (container.search(leaf) or entry.size>12000000 and not re.search(r'toolchain|gcc-|binutils|cross.compil|glibc|linux-headers',leaf,re.I))
                if nested: hints.add(origin+path)
            config=not m and re.search(r'kernel_build/Config[.]Fritz[^/]*$|linux\.config|busybox.config|\.config\.(?:kernel|linux|busybox)|(?:kernel|busybox).*/\.config$',path,re.I)
            if not (m or nested or config): continue
            if entry.issym:
                mode='120000'; data=os.fsencode(entry.linkpath)
            elif entry.islnk:
                mode='link'; data=clean(entry.linkpath)
            elif entry.isreg:
                mode='100755' if entry.mode & 0o100 else '100644'
                data=b''.join(entry.get_blocks(65536))
            else: continue
            if not router and config and mode.startswith('100') and len(data)<2000000:
                configs[origin+path]=data
            if nested and mode.startswith('100') and data and (not m or '/' not in m['rel']):
                # One AVM publication contains a truncated, unrelated library.
                if path=='GPL/GPL-avmacllib.tar.gz' and hashlib.sha256(data).hexdigest()=='9c9d986597f03e470e2790d8b81c8f1f183a58f214214ff2b07d786d381a8354':
                    continue
                try:
                    scan(libarchive.memory_reader(data),origin+path+'!',groups,configs,hints,depth+1,router)
                except libarchive.exception.ArchiveError as error:
                    if not router: raise
                    for k in list(groups):
                        if k[1].startswith(origin+path+'!'): del groups[k]
                    hints.add('Unreadable: '+origin+path+' '+str(error))
            if m:
                name=m['name'].lower()
                project={'iproute':'iproute2','uboot':'u-boot'}.get(name,name)
                groups[project,origin+m['path']][m['rel']]=(mode,data)

known={}
def store_tree(project,files):
    # Feed blobs through Git plumbing. No filesystem checkout, filters or hooks.
    if project not in known:
        known[project]=set(git(project,'cat-file','--batch-all-objects','--batch-check=%(objectname)','--unordered').splitlines())
    seen=known[project]
    added=set()
    index=[]
    with subprocess.Popen(['git','-C',ROOT.parent/project,'fast-import','--quiet','--done'],stdin=subprocess.PIPE) as stream:
        for name,(mode,data) in sorted(files.items()):
            if mode=='link': raise ValueError('unresolved hardlink '+name)
            size=str(len(data)).encode()
            oid=hashlib.sha1(b'blob '+size+b'\0'+data).hexdigest().encode()
            if oid not in seen and oid not in added:
                stream.stdin.write(b'blob\ndata '+size+b'\n')
                stream.stdin.write(data)
                stream.stdin.write(b'\n')
                added.add(oid)
            index.append(mode.encode()+b' '+oid+b'\t'+os.fsencode(name)+b'\0')
        stream.stdin.write(b'done\n')
        stream.stdin.close()
        if stream.wait(): raise RuntimeError('blob import failed')
    seen.update(added)
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=tmp+'/index')
        git(project,'update-index','-z','--index-info',input=b''.join(index),env=env)
        return git(project,'write-tree',env=env).decode().strip()

def extract(row,archive,output):
    assert archive.stat().st_size==int(row['bytes'])
    with archive.open('rb') as f:
        sha=hashlib.file_digest(f,'sha256').hexdigest()
    groups=defaultdict(dict); configs={}; hints=set()
    result=dict(row,sha256=sha,components=[],configs={})
    if sha=='d53a1a4137318236931b6e852fa78fcc21315ee01493fe8b3a5c6b4605fdc811':
        result['issue']='Skipped truncated GPL/GPL-avmacllib.tar.gz. Separate kernel and utility archives are readable.'
    if not archive.stat().st_size:
        result['issue']='Empty file on the vendor server'
        return result
    try:
        scan(libarchive.file_reader(str(archive)),'',groups,configs,hints,router='vendor' in row)
    except libarchive.exception.ArchiveError as error:
        # Verified by listing this exact tar. The last, incomplete entry is
        # host-sources/binutils-2.42/binutils-2.42.tar.xz after sources and conf.
        if sha=='3d8b0712680cfb3ba35846e4f2e7b8d77f2b747bb412b0e1c72be8a07b7b9fb1' and 'Damaged tar archive' in str(error):
            result['issue']='Incomplete X73-DSL publication. All bytes after offset 24408064 are zero. Only complete entries before the damaged tar header were recovered.'
        elif sha!='a585c0466b1c657e3a47d413b0502109e39e7d2152aa93d052b70c8a54e94784' or 'Truncated input' not in str(error):
            raise
        else: result['issue']='Truncated archive in host binutils. Selected components precede the damage.'
    output.mkdir(exist_ok=True,parents=True)
    for path,data in sorted(configs.items()):
        h=hashlib.sha256(data).hexdigest()
        result['configs'][path]=h
        (output/h).write_bytes(data)
    if 'vendor' in row:
        # Some SDKs put the source tree beneath another linux/ directory.
        for (project,path),files in list(groups.items()):
            if project!='linux' or 'init/main.c' in files: continue
            for marker in list(files):
                if not marker.endswith('/init/main.c'): continue
                prefix=marker[:-len('init/main.c')]
                if prefix+'Makefile' not in files: continue
                groups[project,path+'/'+prefix[:-1]]={
                    k[len(prefix):]:v for k,v in files.items() if k.startswith(prefix)}
    for (project,path),files in sorted(groups.items()):
        if 'Makefile' not in files: continue
        if project=='linux' and 'init/main.c' not in files: continue
        if project=='busybox' and not any(k in files for k in ('libbb/Makefile','libbb/Kbuild','busybox.c','include/busybox.h','applets/busybox.c')): continue
        if project=='iproute2' and 'ip/ip.c' not in files: continue
        if project=='u-boot' and 'common/main.c' not in files: continue
        for n,(mode,data) in list(files.items()):
            if mode=='link':
                files[n]=files[data.removeprefix(path.split('!')[-1]+'/')]
        tree=store_tree(project,files)
        info=dict(project=project,path=path,tree=tree)
        mk=files['Makefile'][1].decode('latin1')
        v=re.findall(r'^(?:VERSION|PATCHLEVEL|SUBLEVEL)\s*[:?]?=\s*(\d+)',mk,re.M)
        if v: info['version']='.'.join(v[:3])
        if '!' in path:
            outer=path.rsplit('!',1)[0].rsplit('/',1)[0]
            pkg=groups.get((project,outer))
            if pkg and 'series' in pkg:
                info['package']=store_tree(project,pkg)
                info['series']=pkg['series'][1].decode('latin1').splitlines()
        result['components'].append(info)
    result['candidates']=sorted(hints)[:80]
    return result

if __name__=='__main__':
    row=inventory()[sys.argv[1]]
    print(json.dumps(extract(row,Path(sys.argv[2]),Path(sys.argv[3])),indent=2))
