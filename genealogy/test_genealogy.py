"""Regression tests for provenance decisions. No kernel objects needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from compare import code, declared, rank, reference, score
from families import forest, identities, layers, shared
from objects import safe
from patches import apply, targets
from build import branch

ZERO = b'0'*40
READ = b'100644'


def set_of(start, length):
    return frozenset((f'drivers/p{i%4}/file{i}.c'.encode(), f'{i:040x}'.encode())
                     for i in range(start, start+length))


class Evidence(unittest.TestCase):
    def test_raw_version_is_incomplete(self):
        with patch('compare.git', return_value=b'EXTRAVERSION = .41\nNAME = test\n'):
            self.assertEqual(declared('tree', '2.6.32'), '2.6.32.41')
        with patch('compare.git', return_value=b'EXTRAVERSION =\nNAME = test\n'):
            self.assertEqual(declared('tree', '3.4.0'), '3.4')

    def test_incremental_scores_follow_edits_deletions_and_reverts(self):
        a, b, c, d = [bytes([i])*40 for i in range(1, 5)]
        sets = {'r1': {b'a.c': a, b'b.h': b}, 'r2': {b'a.c': c, b'f.S': d},
                'r3': {b'a.c': a, b'b.h': b}, 'r4': {b'f.S': d},
                'p': {b'a.c': a, b'f.S': d}, 'q': {b'a.c': c, b'b.h': b}}
        refs = dict(zip(('3.4', '3.4.1', '3.4.2', '3.5'), ('r1', 'r2', 'r3', 'r4')))
        def listing(t):
            return [(p, READ, blob) for p, blob in sets[t].items()]
        def delta(x, y):
            for p in sets[x].keys() | sets[y].keys():
                yield (p, READ if p in sets[x] else b'000000', sets[x].get(p, ZERO),
                       READ if p in sets[y] else b'000000', sets[y].get(p, ZERO))
        with patch('compare.files', listing), patch('compare.changes', delta):
            totals, sizes, rows, seen = score(['p', 'q'], refs)
        self.assertEqual(totals, [2, 2])
        self.assertEqual(sizes, [2, 2, 2, 1])
        for i, r in enumerate(refs.values()):
            expected = [len(set(sets[t].items()) & set(sets[r].items())) for t in ('p', 'q')]
            self.assertEqual(list(rows[i]), expected)
        self.assertEqual(seen[a+b'a.c'], '3.4')
        with patch('compare.declared', return_value='3.4.1'):
            r, = rank({'p': [{'version': '3.4.1'}]}, refs, totals, sizes, rows)
            self.assertEqual(r['winner'], '3.4.1')
            self.assertEqual(r['margin'], 0)
            self.assertIn('3.4.2', r['ties'])

    def test_copies_and_packaging_do_not_create_groups(self):
        for p in (b'.pc/a/new.c', b'patches/new.c', b'scripts/dtc/include-prefixes/a.dts',
                  b'include/generated/example.h', b'kernel/test.mod.c', b'user_headers/test.h'):
            self.assertFalse(code(p))
        a = b'1'*40
        delta = {b'link.c': (READ, ZERO, b'120000', a),
                 b'gone.c': (READ, a, b'000000', ZERO),
                 b'bits.c': (READ, a, b'100755', a),
                 b'backport.c': (READ, ZERO, READ, a)}
        self.assertFalse(identities(delta, {(b'backport.c', a)}))
        self.assertFalse(list(layers(forest({'x': frozenset(), 'y': frozenset()}))))

    def test_only_unanimous_exact_changes_are_materialized(self):
        common = set_of(1, 100)
        parts = {'y': common | set_of(200, 4), 'x': common | set_of(300, 6), 'z': set_of(400, 100)}
        (group, parent), = layers(forest(parts))
        self.assertEqual(group.members, ('x', 'y'))
        self.assertIsNone(parent)
        self.assertEqual(group.core, common)
        self.assertEqual(forest(dict(reversed(list(parts.items())))), forest(parts))
        self.assertEqual(shared(group, {'x': {'a': 1, 'b': 2}, 'y': {'a': 1, 'b': 3}}), {'a': 1})

    def test_no_chain_from_pairwise_similarity(self):
        left, right = set_of(1, 100), set_of(200, 100)
        roots = forest({'a': left, 'b': left | right, 'c': right})
        self.assertEqual(len(roots), 2)
        self.assertEqual(max(len(g.members) for g in roots), 2)

    def test_real_patch_beats_nearest_stable_label(self):
        row = dict(tree='ab69bd7d5d8abf691bd3bc68dd8326fd4460e100', winner='6.6.139')
        self.assertEqual(reference(row), '6.6.137')
        self.assertEqual(reference(dict(tree='other', winner='6.6.139')), '6.6.139')

    def test_regular_paths_and_roundtrip(self):
        body = b'--- a/a.c\n+++ b/a.c\n@@ -1 +1 @@\n-before\n+after\n'
        self.assertEqual(targets(body), {b'a.c'})
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'a.c'
            p.write_bytes(b'before\n')
            self.assertEqual(apply(tmp, body, 0), (0, 0))
            self.assertEqual(p.read_bytes(), b'after\n')
            apply(tmp, body, 0, reverse=True)
            self.assertEqual(p.read_bytes(), b'before\n')
        for p in (b'../outside', b'/outside', b'dir/.git/index', b'abc\ndef'):
            with self.assertRaises(ValueError):
                safe(p)

    def test_multi_publisher_ref(self):
        self.assertEqual(branch('4.9', [{'vendor': 'One'}, {'vendor': 'Two'}], 'a'*40),
                         'genealogy/4.9/multi-publisher/'+'a'*12)


if __name__ == '__main__':
    unittest.main()
