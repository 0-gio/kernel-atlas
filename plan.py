"""Plan one CI task for each distinct set of compilation inputs."""
import json, sys, re
from pathlib import Path

def inputs(record,component):
    project=component['project']
    pattern={'linux':r'linux[.]config$|kernel/.+[.]config$','busybox':'busybox.config'}.get(project)
    configs={v for k,v in record['configs'].items() if pattern and re.search(pattern,k,re.I)}
    return project,component['tree'],component.get('package'),tuple(sorted(configs))

def plan(parallel):
    path=Path('builds.json')
    links=json.loads(path.read_text()) if path.exists() else {}
    seen={}
    tasks=[]
    for f in sorted(Path('releases').glob('*.json')):
        record=json.loads(f.read_text())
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
