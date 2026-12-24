"""Identify content copied through upstream symbolic links without following host paths."""
import posixpath

from compare import files
from objects import read_blobs, safe


def expanded(base, tip):
    before = {p: (m, b) for p, m, b in files(base)}
    after = {p: (m, b) for p, m, b in files(tip)}
    links = {p: b for p, (m, b) in before.items() if m == b'120000'}
    targets = read_blobs(links.values())

    def resolve(path, seen):
        components = path.split(b'/')
        for i in range(1, len(components)+1):
            key = b'/'.join(components[:i])
            if key in links:
                if key in seen:
                    raise ValueError('Symlink cycle')
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(key),
                    targets[links[key]], *components[i:]))
                return resolve(safe(dest), seen | {key})
        return path

    edits = {}
    for p, entry in after.items():
        if before.get(p) == entry:
            continue
        src = resolve(p, set())
        if src != p and entry in (before.get(src), after.get(src)):
            edits[p] = entry
    for p in links:
        if p not in after and any(key.startswith(p+b'/') for key in edits):
            edits[p] = None
    return edits
