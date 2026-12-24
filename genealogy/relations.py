"""Non-directional comparisons between publications. No merges are inferred."""
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations

from inputs import write


def related(parts, versions, publications, output):
    # Repeated identifiers are counted exactly once per path. Only positive
    # changes absent from all pinned Linux releases enter parts.
    buckets = defaultdict(list)
    for i, keys in enumerate(parts.values()):
        for key in keys:
            buckets[key].append(i)
    names = list(parts)
    matrix = [[0]*len(names) for name in names]
    # Many paths have the same set of users. Aggregate those sets first.
    for members, count in Counter(map(tuple, buckets.values())).items():
        for i, j in combinations(members, 2):
            matrix[i][j] += count
            matrix[j][i] += count
    sizes = list(map(len, parts.values()))
    devices = [{(r['vendor'], m) for r in publications[t] for m in r['models']} for t in names]
    rows = []
    for i, t in enumerate(names):
        selected = {}
        v = versions[t]
        for j, peer in enumerate(names):
            if i == j:
                continue
            u = versions[peer]
            overlap = matrix[i][j]
            if overlap < 50 or 10*overlap < max(sizes[i], sizes[j]):
                continue
            rank = (-Fraction(2*overlap, sizes[i]+sizes[j]), -overlap, peer)
            kinds = ['same base' if u == v else 'other base']
            if u != v and devices[i] & devices[j]:
                kinds.append('same device, other base')
            if {x[0] for x in devices[i]}.isdisjoint({x[0] for x in devices[j]}):
                kinds.append('other publisher')
            for kind in kinds:
                if kind not in selected or rank < selected[kind]:
                    selected[kind] = rank
        for kind, (_, negative, peer) in sorted(selected.items()):
            common = parts[t] & parts[peer]
            if len(common) != -negative:
                raise ValueError((t, peer))
            rows.append(dict(tree=t, base=v, comparison=kind, peer=peer,
                peer_base=versions[peer], shared=len(common), source_paths=sizes[i],
                peer_paths=len(parts[peer]), example_path=min(common)[0].decode(),
                example_blob=min(common)[1].decode()))
    write(output / 'related.csv', rows)
    return {r['tree']: r['peer'] for r in rows if r['comparison'] == 'other base'}
