"""Snapshot, attribution and portability checks. No Git repository or browser required."""

from collections import Counter, defaultdict
from contextlib import redirect_stdout
from html.parser import HTMLParser
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import G, REV, build, data, pair_stats, rows


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ('src', 'srcset') or (name == 'href' and tag != 'a'):
                self.references.append(value)


class ExplorerData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = data()
        cls.trees = cls.graph['trees']
        cls.nodes = cls.graph['nodes']

    def test_release_coverage(self):
        original = {r['association']: r for r in rows('results/associations.csv')}
        self.assertEqual(810, len(original))
        self.assertEqual(644, len({key.split('-')[0] for key in original}))
        self.assertEqual(477, len(self.trees))
        self.assertEqual(68, len(self.graph['refs']))
        self.assertEqual(855, len(self.nodes))
        seen = set()
        for tree in self.trees.values():
            for record in tree['records']:
                key = record['id']
                self.assertNotIn(key, seen)
                seen.add(key)
                row = original[key]
                self.assertEqual(
                    (row['tree'], row['base'], row['commit'], row['tag'], row['branch']),
                    (tree['hash'], tree['v'], tree['tip'], record['tag'], tree['branch']),
                )
        self.assertEqual(seen, original.keys())

    def test_parent_paths(self):
        counts = Counter()
        for key, tree in self.trees.items():
            self.assertEqual(tree['hash'][:12], key)
            current = self.graph['refs'][tree['v']]
            for stage in tree['path']:
                info = self.nodes[stage]
                self.assertEqual(info['parent'], current)
                counts[stage] += 1
                current = info['sha']
            self.assertEqual(current, tree['tip'])
            if tree['path']:
                self.assertEqual(self.nodes[tree['path'][-1]]['hash'], tree['hash'])
            else:
                self.assertEqual(tree['net'], [0] * 6)
                self.assertEqual(tree['evidence'], 'exact')
        self.assertEqual(counts, {key: node['count'] for key, node in self.nodes.items()})
        self.assertEqual(189, sum('witness' in n for n in self.nodes.values()))
        self.assertEqual(4, len(self.trees['d4da8dd53985']['path']))
        self.assertEqual(
            Counter(t['evidence'] for t in self.trees.values()),
            dict(shared=442, exact=17, baseline=10, replay=7, packaging=1),
        )

    def test_evidence(self):
        versions = {}
        for key, tree in self.trees.items():
            if 'score' in tree:
                if tree['v'] not in versions:
                    versions[tree['v']] = (G / 'versions' / (tree['v'] + '.md')).read_text()
                self.assertIn('### ' + key, versions[tree['v']])
        markers = [t['markers'] for t in self.trees.values() if t['markers'].get('sdk')]
        self.assertEqual(len(markers), 88)
        self.assertEqual(len({m['sdk'] for m in markers}), 25)
        self.assertTrue(all(m['sdk_source'] for m in markers))
        self.assertEqual(
            {r['vendor'] for r in self.trees['7ec81a3b326f']['records']}, {'AVM', 'TP-Link'}
        )

    def test_direct_comparisons(self):
        bases = defaultdict(list)
        linked = set()
        for key, tree in self.trees.items():
            bases[tree['v']].append(key)
            for peer in tree['peers']:
                linked.add(''.join(sorted([key, peer['id']])))
        same = {a + b for group in bases.values() for a, b in combinations(sorted(group), 2)}
        self.assertEqual((len(same), len(linked - same)), (3810, 658))
        pairs = self.graph['pairs']
        self.assertEqual(same | linked, pairs.keys())
        self.assertEqual(pairs['4666e9fbdf67cc6b055f9253'], [108, 352, 103, 330, 35, 3])
        # FRITZ!Box 7590 has an order-sensitive diff. Reverse numbers cannot be
        # obtained simply by exchanging additions and removals.
        self.assertEqual(
            pairs['05454e43964a749fcfe14539'],
            [7904, 15373, 7630, 15082, 215, 0, 15377, 7908, 15086, 7634],
        )
        self.assertNotIn('13fb405f0d0eab69bd7d5d8a', pairs)

    def test_reject_bad_metrics(self):
        row = dict(
            added=20,
            removed=5,
            code_added=15,
            code_removed=4,
            files=3,
            binary=0,
            reverse_added=5,
            reverse_removed=20,
            reverse_code_added=4,
            reverse_code_removed=15,
        )
        self.assertEqual([20, 5, 15, 4, 3, 0], pair_stats(row))
        with self.assertRaises(ValueError):
            pair_stats(dict(row, reverse_added=7))
        with self.assertRaises(ValueError):
            pair_stats(dict(row, binary=4))

    def test_portable_export(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            site = Path(temp) / 'kernel-atlas'
            build(site)
            self.assertEqual({f.name for f in site.iterdir()}, {'index.html', '.nojekyll'})
            path = site / 'index.html'
            html = path.read_text(encoding='utf-8')
            build(site)
            self.assertEqual(html, path.read_text(encoding='utf-8'))
        self.assertNotIn('@@', html)
        self.assertNotIn('/* APP */', html)
        self.assertNotIn('/* STYLE */', html)
        self.assertIn(REV, html)
        self.assertEqual(html.count('data:font/woff2;base64,'), 3)
        parser = Resources()
        parser.feed(html)
        self.assertTrue(all(ref.startswith('data:') for ref in parser.references))
        raw = html.split('id="data">', 1)[1].split('</script>', 1)[0]
        self.assertEqual(json.loads(raw), self.graph)


if __name__ == '__main__':
    unittest.main()
