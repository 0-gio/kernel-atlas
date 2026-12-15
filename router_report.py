"""Join the hardware inventory to release snapshots and CI evidence."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def generate():
    with open('routers.csv', encoding='utf-8-sig') as source:
        inventory = list(csv.DictReader(source))
    with open('results.csv') as source:
        results = {(r['id'], r['source_path'], r['task']): r for r in csv.DictReader(source)}
    builds = json.loads(Path('builds.json').read_text())
    tasks = defaultdict(dict)
    profiles = defaultdict(dict)
    counts = Counter()
    releases = set()
    rows = []
    summary = []
    for row in inventory:
        key = hashlib.sha256(row['GPL source'].encode()).hexdigest()[:12]
        releases.add(key)
        record = json.loads(Path('releases', key + '.json').read_text())
        model, chip, vendor = (row[k] for k in ('Model and revision', 'Chip', 'Manufacturer'))
        if model not in record['models'] or chip not in record['chips'] or vendor != record['vendor']:
            raise ValueError((model, key))
        kernels = []
        seen = set()
        for i, component in enumerate(record['components']):
            if 'platform' in component and chip not in component['platform'].split(' / '):
                continue
            project = component['project']
            task = builds[f'{key}-{i}-{project}']
            evidence = results[key, component['path'], task]
            if evidence['tree'] != component['tree']:
                raise ValueError((model, task))
            status = evidence['result']
            tasks[project][task] = status
            profile = component.get('profile', 'host')
            if project == 'linux':
                profiles[profile][task] = status
            rows.append(dict(manufacturer=vendor, model=model, chip=chip, match=row['Match'],
                             profile=profile, note=component.get('note', ''),
                             **{k: v for k, v in evidence.items() if k != 'model'}))
            if project == 'linux' and task not in seen:
                seen.add(task)
                label = component['version'] + ' ' + profile
                kernels.append(f"[{label}]({evidence['snapshot']}) · [{status}]({evidence['job']})")
        if not kernels:
            raise ValueError('missing Linux association for ' + model)
        states = {tasks['linux'][t] for t in seen}
        counts['all' if states == {'success'} else 'some' if 'success' in states else 'none'] += 1
        issue = record.get('issue', '')
        if issue:
            kernels.append(issue)
        summary.append(f"| {chip} | {vendor} [{model}](releases/{key}.json) | " + '<br>'.join(kernels) + ' |')
    with open('router-results.csv', 'w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with open('ROUTERS.md', 'w') as out:
        def line(s=''):
            print(s, file=out)
        line('# Router source builds')
        line()
        line(f"{len(inventory)} hardware entries from {len(set(r['Manufacturer'] for r in inventory))} manufacturers "
             f"share {len(releases)} disclosures. See the [hardware evidence](routers.csv) and "
             "[component results](router-results.csv) for the full model, source path, profile and CI job.")
        line()
        line('| Project | Distinct checks | Passed | Failed | Other |')
        line('| --- | ---: | ---: | ---: | ---: |')
        for project in ('linux', 'busybox', 'iproute2', 'u-boot'):
            checks = tasks[project]
            n = Counter(checks.values())
            other = len(checks) - n['success'] - n['failure']
            line(f"| {project} | {len(checks)} | {n['success']} | {n['failure']} | {other} |")
        line()
        line(f"All associated Linux checks passed for {counts['all']} entries. "
             f"{counts['some']} have a mix of results and {counts['none']} have no passing Linux check.")
        line()
        line('A Linux pass means CI linked vmlinux. A disclosure can include multiple kernels, '
             'including generic toolchain sources. A reference build such as Malta, qcom_defconfig or multi_v7 '
             'only establishes that the selected tree builds with that profile. '
             'These results establish neither firmware contents nor bootability.')
        line()
        line('The shipped profile starts from the included .config. config_base uses an SDK template, '
             'rutx uses the Teltonika ARM configuration and mt7621 uses OpenWrt fragments. '
             'See [build.sh](build.sh) at each recorded revision for adjustments. '
             'BusyBox and iproute2 use host checks. U-Boot may use a reference board.')
        line()
        line('## Interpreting gaps')
        line()
        line('- The [RouterOS mirror](releases/d712422b5255.json) has no .S files under arch/arm or arch/mips. '
             'Both builds need assembly sources. The hardware mapping uses a shared OS release.')
        line('- The [Deco X73-DSL archive](releases/fef168640615.json) ends in zeroes. Its recovered files are incomplete.')
        line('- The ER605 and FR205 patches expect changes missing from the upstream 3.10.108 base. '
             'Their checks stop when patch application fails.')
        line('- The ASUS DSL-AC87VG and DSL-AC88U kernels require a Broadcom driver directory '
             'outside the imported kernel root. The RT-AX1800S archive targets a different chipset.')
        line('- The EA6350 v4 shipped profile omits the unavailable WLAN driver in CI. '
             'The RT-AX89X and other SDK templates may also require additional configuration options.')
        line('- Several U-Boot releases lack the selected reference CPU directory, device tree headers '
             'or board-specific definitions. See the [diagnostics](RESULTS.md#checks-requiring-follow-up).')
        line()
        line('## Linux by starting configuration')
        line()
        line('| Profile | Distinct checks | Passed | Failed | Other |')
        line('| --- | ---: | ---: | ---: | ---: |')
        for profile, checks in sorted(profiles.items()):
            n = Counter(checks.values())
            other = len(checks) - n['success'] - n['failure']
            line(f"| `{profile}` | {len(checks)} | {n['success']} | {n['failure']} | {other} |")
        line()
        line('## Linux by hardware entry')
        line()
        line('Model links open release records. Kernel links open source snapshots. Status links open CI jobs. '
             'Shared jobs appear once per hardware entry.')
        line()
        line('| Chip | Model | Linux version, starting profile and job |')
        line('| --- | --- | --- |')
        for item in summary:
            line(item)
        line()
        line('Hardware data and attribution are described in [Router comparisons](README.md#router-comparisons).')


if __name__ == '__main__':
    generate()
