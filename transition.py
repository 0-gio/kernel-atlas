"""Switch the frozen catalogue to the audited commits. Keep CI jobs pinned."""
import json
from pathlib import Path
import subprocess
from audit_history import inspect, rows


def switch():
    inspect()
    mapping=rows('mapping')
    by_commit={r['old']:r['new'] for r in mapping.values()}
    for path in Path('releases').glob('*.json'):
        record=json.loads(path.read_text())
        for i,c in enumerate(record['components']):
            row=mapping[f"{path.stem}-{i}-{c['project']}"]
            if row['old']!=c['commit']: raise ValueError(path)
            c['commit']=row['new']
            if 'package' in c: c['package_commit']=row['package']
            for field in ('cake_header','nss_header'):
                if field in c:
                    c[field]['commit']=by_commit[c[field]['commit']]
        path.write_text(json.dumps(record,indent=2)+'\n')
    for name in ('results.csv','RESULTS.md','TRIAGE.md'):
        path=Path(name)
        data=path.read_text()
        for old,new in by_commit.items():
            data=data.replace('/tree/'+old,'/tree/'+new)
        path.write_text(data)
    subprocess.run(['python3','router_report.py'],check=True)
    subprocess.run(['python3','check_inputs.py'],check=True)
    inspect()


if __name__=='__main__': switch()
