"""Plan one CI task for each distinct set of compilation inputs."""
import json, sys, re, subprocess
from pathlib import Path

def inputs(record,component):
    project=component['project']
    pattern={'linux':r'linux[.]config$|kernel/.+[.]config$|kernel_build/Config[.]Fritz|kernel_.*_build/Config[.]','busybox':'busybox.config'}.get(project)
    configs={v for k,v in record['configs'].items() if pattern and re.search(pattern,k,re.I)}
    if project=='iproute2' and component.get('cake_header'):
        configs.add(component['cake_header']['blob'])
    if project=='iproute2' and component.get('nss_header'):
        configs.add(component['nss_header']['blob'])
    if component.get('config'):configs.add(component['config'])
    return project,component['tree'],component.get('package'),tuple(sorted(configs)),component.get('profile')

def connect_headers(record):
    # q_cake.c includes this interface from AVM's kernel, when present.
    path='net/avm_pa/include/uapi/avm/avm_pa/pkt_sched_cake.h'
    kernels=[c for c in record['components'] if c['project']=='linux']
    if len(kernels)>1:
        kernels=[c for c in kernels if c['path']=='sources/kernel/linux']
    if len(kernels)!=1: return
    linux=kernels[0]
    for c in record['components']:
        if c['project']!='iproute2': continue
        def read(repo,*args):
            return subprocess.check_output(['git','-C','../'+repo,*args])
        if read('iproute2','ls-tree',c['tree'],'tc/q_nss.c'):
            sched='include/uapi/linux/pkt_sched.h'
            entry=read('linux','ls-tree',linux['tree'],sched)
            if entry and b'NSSWRED' in read('linux','show',linux['tree']+':'+sched):
                c['nss_header']=dict(commit=linux['commit'],path=sched,blob=entry.split()[2].decode())
        if not read('iproute2','ls-tree',c['tree'],'tc/q_cake.c'): continue
        if b'avm/avm_pa/pkt_sched_cake.h' not in read('iproute2','show',c['tree']+':tc/q_cake.c'): continue
        entry=read('linux','ls-tree',linux['tree'],path)
        if entry:
            c['cake_header']=dict(commit=linux['commit'],path=path,blob=entry.split()[2].decode())

def plan(parallel):
    path=Path('builds.json')
    links=json.loads(path.read_text()) if path.exists() else {}
    seen={}
    tasks=[]
    for f in sorted(Path('releases').glob('*.json')):
        record=json.loads(f.read_text())
        connect_headers(record)
        f.write_text(json.dumps(record,indent=2)+'\n')
        for i,c in enumerate(record['components']):
            task=f"{f.stem}-{i}-{c['project']}"
            key=inputs(record,c)
            tasks.append((key,task))
            if task in links:
                seen[key]=links[task]
    queue=[]
    for key,task in tasks:
        if key not in seen:
            seen[key]=task
            queue.append(task)
        links[task]=seen[key]
    if len(queue)>256 or not 1<=parallel<=20: raise ValueError('invalid batch')
    path.write_text(json.dumps(links,indent=2,sort_keys=True)+'\n')
    if queue:
        Path('queue.json').write_text(json.dumps(dict(parallel=parallel,tasks=queue),indent=2)+'\n')
    print(len(links),'associations,',len(queue),'new tasks')

if __name__=='__main__':
    plan(int(sys.argv[1]))
