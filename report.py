"""Generate a release index from recorded Actions jobs (newest run wins)."""
from pathlib import Path
import collections,csv,json,sys,subprocess

def jobs():
    def api(path,field):
        payload=subprocess.check_output(['gh','api','--paginate','--slurp',
             'repos/0-gio/kernel-atlas/actions/'+path])
        return [v for page in json.loads(payload) for v in page[field]]
    results={}
    for run in api('workflows/build.yml/runs?per_page=100','workflow_runs'):
        for j in api(f"runs/{run['id']}/jobs?per_page=100",'jobs'):
            if j['name']=='plan': continue
            results.setdefault(j['name'],dict(run=run['id'],sha=run['head_sha'],url=j['html_url'],
                job=j['id'],status=j['conclusion'] or j['status']))
    return results

if __name__=='__main__':
    status=json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else jobs()
    index=json.loads(Path('builds.json').read_text())
    evidence=json.loads(Path('diagnostics.json').read_text())
    if len(sys.argv)==1:
        for task in set(index.values()):
            job=status.get(task,{})
            key=str(job.get('job'))
            if job.get('status')!='failure' or key in evidence:
                continue
            annotations=json.loads(subprocess.check_output([
                'gh','api',f'repos/0-gio/kernel-atlas/check-runs/{key}/annotations']))
            for note in annotations:
                if note['title']=='Build diagnostic':
                    evidence[key]=note['message']
                    break
        Path('diagnostics.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    records=[]
    for f in Path('releases').glob('*.json'):
        r=json.loads(f.read_text())
        records.append(((r['vendor']+' ' if 'vendor' in r else '')+r['model'],r['version'],f.stem,r))
    records.sort()
    grouped=collections.defaultdict(dict)
    rows=[]
    for model,version,k,r in records:
        for i,c in enumerate(r['components']):
            project=c['project']
            task=index[f'{k}-{i}-{project}']
            job=status.get(task,{})
            result=job.get('status','pending')
            grouped[project][task]=result
            rows.append([model,version,k,project,c.get('version',''),c['path'],
               'https://github.com/0-gio/'+project+'/tree/'+c['commit'],c['tree'],
               task,result,job.get('url',''),job.get('sha',''),r['url'],r.get('issue',''),
               evidence.get(str(job.get('job')), '')])
        if not r['components']:
            rows.append([model,version,k]+['']*6+['unavailable','','',r['url'],r.get('issue',''),''])
    with open('results.csv','w') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['model','release','id','component','source_version','source_path','snapshot','tree',
            'task','result','job','build_revision','publication','issue','diagnostic'])
        writer.writerows(rows)
    with open('RESULTS.md','w') as out:
        def line(s=''):print(s,file=out)
        line('# Component compilation results')
        line()
        line(f'{len(records)} publications and {len(index)} source associations. '
             'The [full index](results.csv) links each snapshot to its CI job and build revision.')
        line()
        line('| Project | Associations | Distinct checks | Passed | Failed | Other |')
        line('| --- | ---: | ---: | ---: | ---: | ---: |')
        for project,tasks in sorted(grouped.items()):
            n=collections.Counter(tasks.values())
            count=sum(row[3]==project for row in rows)
            line(f"| {project} | {count} | {len(tasks)} | {n['success']} | {n['failure']} | {len(tasks)-n['success']-n['failure']} |")
        line()
        checks=collections.defaultdict(list)
        for row in rows:
            if row[3]:checks[row[2]].append(row[9])
        passed=sum(all(x=='success' for x in states) for states in checks.values())
        line(f'{passed} of {len(checks)} publications with sources passed every associated check. '
             'A publication can include secondary SDK or toolchain sources.')
        line()
        line('Identical inputs share a job. Each result refers to the latest recorded attempt for that task. '
             'See [build.sh](build.sh) at the recorded revision for configuration changes. '
             'Linux checks link vmlinux. Utility checks use the host compiler. '
             'A generic SDK or toolchain configuration only tests that source. '
             'These checks do not establish firmware contents, bootability or hardware support.')
        line()
        line('The CI script can omit standalone userspace programs from a kernel build, '
             'adapt compiler flags or disable obsolete host applets. '
             'The linked source snapshots preserve the vendor files before CI adjustments.')
        line()
        line('See the [Linux triage](TRIAGE.md) for known gaps, including the '
             '[additional inputs for early kernels](TRIAGE.md#additional-build-inputs).')
        line()
        line('## Publication issues')
        for model,version,k,r in records:
            if 'issue' in r:line(f"- [{model} {version}](releases/{k}.json) — {r['issue']}")
        line()
        line('## Checks requiring follow-up')
        line()
        line('Diagnostics are selected log excerpts with temporary paths shortened. '
             'A diagnostic identifies an observed failure and may be one of several errors. '
             'The [saved excerpts](diagnostics.json) are keyed by GitHub job ID.')
        line()
        seen=set()
        for row in rows:
            model,version,k,project,_,_,_,_,task,result,url,*_=row
            if result in ('success','unavailable') or task in seen:continue
            seen.add(task)
            line(f'- [{model} {version}](releases/{k}.json) · {project} · [{result}]({url}) · {task}')
            if row[-1]:
                line(f'  - `` {row[-1]} ``')
    from router_report import generate
    generate()
