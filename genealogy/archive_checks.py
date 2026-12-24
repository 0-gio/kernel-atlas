"""Check evidence outside the preserved kernel directories, without running vendor code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

import libarchive

from check import require
from compare import candidates, files
from inputs import ATLAS, write
from objects import digest, read_blobs, safe
from patches import apply, contents, populate, targets


def sha(body):
    return hashlib.sha256(body).hexdigest()


def members(directory, rid, names, prefixes=()):
    """Select regular files by exact archive path. Never unpack a nested .git directory."""
    path = directory / (rid + '.arc')
    record = json.loads((ATLAS / 'releases' / (rid + '.json')).read_text())
    with path.open('rb') as stream:
        require(hashlib.file_digest(stream, 'sha256').hexdigest() == record['sha256'], rid)
    result = {}
    with libarchive.file_reader(str(path)) as stream:
        for entry in stream:
            p = entry.pathname.removeprefix('./').rstrip('/')
            if entry.isdir or (p not in names and not p.startswith(prefixes)):
                continue
            if '.git' in p.split('/'):
                continue
            safe(os.fsencode(p))
            require(entry.isreg and not entry.linkpath and p not in result, p)
            result[p] = b''.join(entry.get_blocks(65536))
    require(set(names) <= result.keys(), rid + ' missing evidence')
    return result


def tplink(directory):
    root = 'model_qca_qca9561/sdk/ILQ_1_2_Post-CS_0_0_036_1/'
    config = root + '.config'
    ar71 = root + 'target/linux/ar71xx/Makefile'
    ipq = root + 'target/linux/ipq806x/Makefile'
    rules = root + 'include/kernel-defaults.mk'
    dsl = 'GPL_ArcherSeries/board955x/dsl_remote/version.make'
    data = members(directory, '353355fbd08d', [dsl])
    data.update(members(directory, '8287f65606b6', [config, ar71, ipq, rules]))
    for p, lines in {
        dsl: [b'BRCM_VERSION=4', b'BRCM_RELEASE=12', b'BRCM_EXTRAVERSION=08'],
        config: [b'CONFIG_TARGET_ar71xx=y', b'CONFIG_EXTERNAL_KERNEL_TREE=""'],
        ar71: [b'LINUX_VERSION:=3.3.8'],
        ipq: [b'LINUX_VERSION:=3.4.0', b'CONFIG_EXTERNAL_KERNEL_TREE=$(TOPDIR)/qca/src/linux'],
    }.items():
        require(set(lines) <= set(data[p].splitlines()), p)
    return {k: sha(v) for k, v in data.items()}


def headers(directory):
    name = 'sources/linux-headers-3.18.24/linux-3.18.24.tar.xz'
    body = members(directory, 'd9f0a213aae0', [name])[name]
    upstream = candidates()['3.18.24']
    source = {p: (mode, blob) for p, mode, blob in files(upstream)}
    count = len(source)
    with libarchive.memory_reader(body) as stream:
        for entry in stream:
            if entry.isdir:
                continue
            prefix, path = os.fsencode(entry.pathname).split(b'/', 1)
            require(prefix == b'linux-3.18.24', prefix)
            if entry.issym:
                mode, data = b'120000', os.fsencode(entry.linkpath)
            else:
                require(entry.isreg and not entry.linkpath, path)
                mode = b'100755' if entry.mode & 0o111 else b'100644'
                data = b''.join(entry.get_blocks(65536))
            require(source.pop(path, None) == (mode, digest(data)), path)
    require(not source, 'incomplete header archive')
    return dict(archive=name, sha256=sha(body), identical_to=upstream, entries=count)


def fingerprints(state):
    """One digest of sorted path, NUL, hex SHA-256, LF records. Ignore modes."""
    h = hashlib.sha256()
    for p, b in sorted(state.items()):
        h.update(p + b'\0' + sha(b).encode() + b'\n')
    return dict(present=len(state), sha256=h.hexdigest())


def linksys(directory, output):
    rid = 'ea88de7595dd'
    root = 'E7350_v1.0.00.024_GPL/'
    filesets = [root + 'target/linux/' + target + '/files/' for target in ('generic', 'ramips')]
    series = [p.removesuffix('files/') + 'patches-4.4/' for p in filesets]
    inputs = [root + p for p in ('.config', 'include/quilt.mk', 'include/kernel-version.mk',
              'include/kernel-defaults.mk', 'scripts/patch-kernel.sh', 'target/linux/ramips/Makefile')]
    data = members(directory, rid, inputs, tuple(filesets + series))
    config = data[root + '.config'].splitlines()
    for key in (b'CONFIG_TARGET_ramips_mt7621=y', b'CONFIG_EXTERNAL_KERNEL_TREE=""',
                b'CONFIG_KERNEL_GIT_CLONE_URI=""', b'CONFIG_TARGET_PROFILE="DEVICE_mt7621-rfb-ax-nand"'):
        require(key in config, key)
    require(b'LINUX_VERSION-4.4 = .177' in data[root + 'include/kernel-version.mk'].splitlines(), rid)
    overlays = [{safe(os.fsencode(p[len(k):])): data[p] for p in data if p.startswith(k)}
                for k in filesets]
    order = [sorted(p for p in data if p.startswith(k)) for k in series]
    require([len(s) for s in overlays + order] == [112, 52, 114, 50], rid)
    paths = set().union(*overlays, *(targets(data[p]) for section in order for p in section))
    record = json.loads((ATLAS / 'releases' / (rid + '.json')).read_text())
    tree = record['components'][3]['tree']
    selected = {p: (m, b) for p, m, b in files(tree) if p in paths}
    require(all(m in (b'100644', b'100755') for m, _ in selected.values()), 'nonregular input')
    blobs = read_blobs([b for _, b in selected.values()])
    entries = {p: blobs[b] for p, (_, b) in selected.items()}
    states = {'publication': fingerprints(entries)}
    for name, overlay in zip(filesets, overlays, strict=True):
        entries.update(overlay)
        states[name] = fingerprints(entries)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        populate(base, entries)
        for name, section in zip(series, order, strict=True):
            for p in section:
                fuzz, offsets = apply(base, data[p], 2)
                rows.append(dict(position=len(rows)+1, patch=p[len(root):], sha256=sha(data[p]),
                                 max_fuzz=fuzz, offsets=offsets))
            states[name] = fingerprints(contents(base, paths))
    write(output / 'linksys-patches.csv', rows)
    return dict(tree=tree, rules={p: sha(data[p]) for p in inputs}, paths=len(paths),
                stages=states, patches=len(rows), with_fuzz=sum(r['max_fuzz'] > 0 for r in rows))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archives', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = dict(tp_link=tplink(args.archives), fritzbox_5690_pro=headers(args.archives),
                   e7350=linksys(args.archives, args.output))
    (args.output / 'archive-checks.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
