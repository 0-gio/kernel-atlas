"""Infer a conservative hierarchy from exact shared downstream content."""
from dataclasses import dataclass
from fractions import Fraction

from compare import changes, code

# A file that also occurs upstream can never be a witness for our clustering.
# Ignore empty files, symlinks and generated outputs even if an SDK ships them.
EMPTY = b'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391'


def identities(delta, upstream):
    return frozenset((p, blob) for p, (_, old, mode, blob) in delta.items() if blob != old and
                     mode in (b'100644', b'100755') and blob != EMPTY and code(p)
                     and (p, blob) not in upstream)


def delta(before, after):
    return {p: (m1, b1, m2, b2) for p, m1, b1, m2, b2 in changes(before, after)}


@dataclass
class Group:
    members: tuple
    core: frozenset
    children: tuple = ()
    largest: int = 0


def combine(left, right):
    common = left.core & right.core
    largest = max(left.largest, right.largest)
    if len(common) < 50 or 10*len(common) < largest:
        return None
    if len({b for p, b in common}) < 40 or len({p.rpartition(b'/')[0] for p, b in common}) < 3:
        return None
    children = tuple(sorted([left, right], key=lambda item: item.members))
    members = tuple(sorted(left.members+right.members))
    return Group(members, common, children, largest)


def forest(parts):
    """Greedy agglomeration. Scores use the intersection across *all* descendants."""
    pool = {t: Group((t,), keys, (), len(keys)) for t, keys in sorted(parts.items())}
    queue = {}
    def offer(a, b):
        x, y = sorted((a, b))
        left, right = pool[x], pool[y]
        joint = combine(left, right)
        if joint:
            union = len(left.core)+len(right.core)-len(joint.core)
            queue[x, y] = (-Fraction(len(joint.core), union), -len(joint.core), x, y, joint)
    for a in list(pool):
        for b in list(pool):
            if a < b:
                offer(a, b)
    while queue:
        _, _, x, y, joint = min(queue.values(), key=lambda item: item[:4])
        del pool[x], pool[y]
        queue = {pair: item for pair, item in queue.items() if x not in pair and y not in pair}
        pool[x] = joint
        for name in pool:
            if name != x:
                offer(name, x)
    return sorted(pool.values(), key=lambda g: g.members)


def layers(roots):
    """Flatten incidental splits. Require 30 more witnesses and 4% of the largest set."""
    def visit(node, parent):
        if not node.children:
            return
        inherited = parent.core if parent else frozenset()
        if len(node.core - inherited) >= max(30, (node.largest+24)//25):
            yield node, parent
            parent = node
        for child in node.children:
            yield from visit(child, parent)
    for root in roots:
        yield from visit(root, None)


def shared(node, differences):
    """Use only identical path, mode and blob entries. No speculative file merging."""
    seed, *others = sorted(node.members, key=lambda t: len(differences[t]))
    return {p: entry for p, entry in differences[seed].items()
            if all(differences[t].get(p) == entry for t in others)}
