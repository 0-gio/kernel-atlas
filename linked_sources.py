"""Recover kernel symlinks into the same disclosure's Lantiq SDK."""
import hashlib
import posixpath
import libarchive
from extract import git, clean, store_tree


def supplement(record, archive):
    with archive.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != record['sha256']:
            raise ValueError('archive hash mismatch')
    c, = [c for c in record['components'] if c['project'] == 'linux'
          and '/build_dir/linux-ltqcpe' in c['path']]
    prefix = c['path'].split('/build_dir/')[0] + '/target/linux/ltqcpe/files/'
    if git('linux', 'cat-file', 'blob', c['tree'] + ':arch/mips/Kconfig.ifx').endswith(b'/files-2.6.32/arch/mips/Kconfig.ifx'):
        prefix = prefix.rstrip('/') + '-2.6.32/'
    targets = {}
    for entry in git('linux', 'ls-tree', '-rz', c['tree']).split(b'\0'):
        if not entry.startswith(b'120000 '):
            continue
        meta, name = entry.decode().split('\t', 1)
        link = git('linux', 'cat-file', 'blob', meta.split()[2]).decode()
        target = posixpath.normpath(posixpath.join(c['path'], posixpath.dirname(name), link))
        if target == prefix + name:
            targets[target] = name
    files = {}
    with libarchive.file_reader(str(archive)) as entries:
        for entry in entries:
            name = targets.get(clean(entry.pathname))
            if name and entry.isreg and not entry.linkpath:
                mode = '100755' if entry.mode & 0o111 else '100644'
                files[name] = (mode, b''.join(entry.get_blocks(65536)))
    if 'arch/mips/Kconfig.ifx' not in files:
        raise ValueError((prefix, len(targets), len(files)))
    c.update(package=store_tree('linux', files), package_path=prefix,
             linked_files=len(files))
    return c
