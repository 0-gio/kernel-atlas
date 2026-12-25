"""Exercise an exported Pages directory in Chromium. Requires Playwright for Python."""

import argparse
from contextlib import contextmanager
import csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from xml.etree import ElementTree

from playwright.sync_api import sync_playwright


@contextmanager
def local_site(output):
    """Match the project subdirectory on GitHub Pages. Serve only the built HTML."""
    html = (output / 'index.html').read_bytes()

    class Site(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path not in ('/kernel-atlas/', '/kernel-atlas/index.html'):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(html)))
            self.end_headers()
            self.wfile.write(html)

    with ThreadingHTTPServer(('127.0.0.1', 0), Site) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}/kernel-atlas/'
        finally:
            server.shutdown()
            thread.join()


def sweep(page):
    """Verify that every graph path, including a tree ending at a fork, is accessible."""
    result = page.evaluate("""() => {
        const get = sel => document.querySelector(sel);
        const all = sel => [...document.querySelectorAll(sel)];
        const check = (ok, msg) => { if (!ok) throw Error(msg) };
        const {trees, refs, nodes} = JSON.parse(get('#data').textContent);
        const seen = new Set(), stages = new Set();
        function visit(hash){
            history.replaceState(null, '', '#'+hash);
            dispatchEvent(new HashChangeEvent('hashchange'));
            check(document.documentElement.scrollWidth <= innerWidth, 'Overflow '+hash);
            check(!/NaN|Infinity|undefined/.test(get('#chart')?.innerHTML || ''), 'Bad SVG '+hash);
        }
        for(const base in refs){
            const route = 'skyline?set=all&base='+encodeURIComponent(base);
            const ids = Object.keys(trees).filter(id => trees[id].v === base);
            visit(route);
            const leaves = new Set(all('[data-leaf=true]').map(el => el.dataset.key));
            check(leaves.size===ids.length && ids.every(k=>leaves.has(k)), 'Missing tree at '+base);
            for(const id of ids){
                const el = get('#chart [data-key="'+id+'"]');
                el.dispatchEvent(new MouseEvent('click', {bubbles:true, detail:1}));
                check(get('#inspect .hash-copy')?.dataset.key === trees[id].hash, 'Wrong tip '+id);
                const path = all('.timeline [data-action=stage]').map(el => el.dataset.key);
                check(path.join() === trees[id].path.join(), 'Wrong path '+id);
                seen.add(id);
            }
            visit(route+'&depth=detail&fit=1');
            for(const el of all('#chart [data-block]')){
                const id = el.dataset.key.split('~')[0];
                for(const stage of el.dataset.block.split(',').filter(Boolean)){
                    check(trees[id].path.includes(stage), 'Spurious stage '+stage);
                    stages.add(stage);
                }
            }
        }
        check(seen.size===Object.keys(trees).length, 'Incomplete tree coverage');
        check(stages.size===Object.keys(nodes).length, 'Incomplete stage coverage');
        return [seen.size, stages.size, Object.keys(refs).length];
    }""")
    print(f'Inspected {result[0]} trees and {result[1]} stages on {result[2]} baselines')


def check_page(browser, url, width, exhaustive=False):
    context = browser.new_context(
        viewport={'width': width, 'height': 900 if width > 500 else 750},
        has_touch=width < 500,
        reduced_motion='reduce',
    )
    page = context.new_page()
    errors, external = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on(
        'request',
        lambda r: external.append(r.url)
        if urlsplit(r.url).scheme in ('http', 'https') and not r.url.startswith(url)
        else None,
    )
    page.set_default_timeout(5000)

    def go(route=''):
        page.goto(url + route)
        page.evaluate('document.fonts.ready')
        page.wait_for_function('document.getElementById("workspace").childElementCount > 0')

    def click(name, key=None, scope=''):
        selector = f'{scope} [data-action="{name}"]'
        if key is not None:
            selector += f'[data-key="{key}"]'
        item = page.locator(selector + ':visible').first
        if width < 500:
            item.tap()
        else:
            item.click()

    def text(selector):
        return page.locator(selector).first.text_content()

    def csv_rows():
        with page.expect_download() as export:
            click('download')
        with export.value.path().open(encoding='utf-8', newline='') as stream:
            return list(csv.DictReader(stream))

    def fits():
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), page.url
        assert not errors, errors[:2]

    go()
    assert '477' in text('#meta') and '68' in text('#meta')
    assert 'Deco M5' in text('.identity h2')
    with page.expect_download() as saved:
        page.locator('#offline').click()
    assert saved.value.suggested_filename == 'kernel-atlas.html'
    offline = browser.new_context(offline=True)
    copy = offline.new_page()
    copy.set_content(saved.value.path().read_text(encoding='utf-8'))
    assert copy.locator('#chart [data-leaf=true]').count() > 0
    assert copy.locator('#offline').is_hidden()
    assert '477' in copy.locator('#meta').text_content()
    offline.close()
    with page.expect_download() as export:
        click('svg')
    chart = ElementTree.parse(export.value.path()).getroot()
    assert chart.tag.endswith('}svg')
    assert 'Deco M5' in chart.find('{*}desc').text
    assert len(chart.findall('.//{*}script')) == 0
    assert len(chart.findall('.//{*}title')) >= 5
    click('tab', 'related')
    assert 'Orbi' in text('#inspect')
    click('tab', 'records')
    assert 'GPL_M5' in text('#inspect')
    click('tab', 'path')
    click('stage')
    assert page.locator('.timeline .picked').count() == 1
    click('members')
    assert page.locator('#dialog .option').count() == 2
    page.keyboard.press('Escape')
    page.locator('#chart [data-leaf=false]').first.click()
    assert 'Layer inspector' in text('#inspect')
    click('back-tree')
    click('metric')
    click('set-depth', 'detail')
    click('metric')
    click('set-scale', 'linear')
    click('metric')
    click('set-metric', 'files')
    assert 'Files changed' in text('.controlbar')
    fits()

    click('home')
    click('pin')
    click('search')
    page.fill('#query', 'RUTX50')
    page.keyboard.press('Enter')
    assert 'RUTX50' in text('.identity h2')
    click('pin')
    click('collection', 'pins', '#chips')
    assert 'RUTX50' in text('.identity h2')
    pinned = page.url
    assert 'pins=' in pinned
    page.reload()
    assert 'RUTX50' in text('.identity h2')
    assert len({r['tree'] for r in csv_rows()}) == 2
    click('compare')
    assert 'RUTX50' in text('.compare-side h2') and 'Deco M5' in text('.after-fork')
    assert 'Offline counts' in text('.difference')
    click('swap')
    assert 'RUTX50' in text('.compare-side:last-child h2')
    click('duo')
    assert 'RUTX50' in text('#chart')
    click('clear-pins')
    assert 'pins=' not in page.url
    fits()

    go('#skyline?sdk=BRCM+5.04.02p1')
    assert '7 source trees' in text('#meta')
    assert page.locator('.hint a[href$="brcm_sdk/version.make"]').count() == 1
    click('clear')
    click('filters')
    page.select_option('select[name="sdk"]', '7.3.5.3mr')
    page.locator('#apply').click()
    assert '28 source trees' in text('#meta')
    fits()
    go('#catalogue?filter=4.4')
    assert all(r['baseline'].startswith('4.4.') for r in csv_rows())
    go('#catalogue?filter=3.14.43')
    assert '3 source trees' in text('#meta')

    go('#compare?ay=749fcfe14539&by=05454e43964a')
    assert page.locator('.diffnums b').all_text_contents() == [
        '215',
        '+15,086',
        '−7,634',
        '+15,377',
        '−7,908',
    ]
    assert 'independently' in text('.difference')
    click('swap')
    assert page.locator('.diffnums b').all_text_contents() == [
        '215',
        '+7,630',
        '−15,082',
        '+7,904',
        '−15,373',
    ]
    fits()

    go('#compare?ay=cc6b055f9253&by=4666e9fbdf67')
    assert page.locator('.diffnums b').all_text_contents() == [
        '35',
        '+330',
        '−103',
        '+352',
        '−108',
    ]
    click('swap')
    assert page.locator('.diffnums b').all_text_contents() == [
        '35',
        '+103',
        '−330',
        '+108',
        '−352',
    ]
    page.go_back()
    assert '+352' in text('.difference')
    click('choose', 'by')
    page.fill('#query', 'RUTX50')
    page.keyboard.press('Enter')
    assert 'RUTX50' in text('.compare-side:last-child h2')
    click('open-tree', scope='.compare-side:last-child')
    assert 'RUTX50' in text('.identity h2')
    fits()

    go('#skyline')
    click('view', 'catalogue')
    assert len(csv_rows()) == 810
    click('page', '1')
    assert '25' in text('.catalogue-bar')
    if width > 800:
        click('sort', 'size')
        sizes = page.locator('td.size-td').all_text_contents()
        totals = [int(s.replace(',', '')) for s in sizes]
        assert totals == sorted(totals, reverse=True)
    click('filters')
    page.select_option('select[name="vendor"]', 'TP-Link')
    page.locator('#apply').click()
    assert {r['vendor'] for r in csv_rows()} == {'TP-Link'}
    click('pin', scope='.results-table')
    click('collection', 'pins', '#chips')
    assert 'TP-Link' in text('.identity')
    click('clear-pins')
    fits()

    page.keyboard.press('/')
    page.fill('#query', '7590 08.25')
    page.keyboard.press('Enter')
    assert '7590' in text('.identity h2') and '08.25' in text('.device')
    click('evidence')
    assert 'Reference' in text('#dialog')
    page.keyboard.press('Escape')
    page.keyboard.press('?')
    assert 'Reading the skyline' in text('#dialog')
    click('dismiss')
    click('baseline', '4.4.60', scope='.strip')
    click('fit')
    assert (
        len(
            set(
                page.locator('#chart [data-leaf=true]').evaluate_all(
                    'els => els.map(el=>el.dataset.key)'
                )
            )
        )
        == 32
    )
    fits()

    go('#skyline?set=all&base=ChromiumOS+3.18')
    assert 'Upstream match' in text('#chart')
    go('#compare?ay=ab69bd7d5d8a')
    assert page.locator('.compare-side.blank').count() == 1
    assert page.evaluate(
        "document.querySelector('.compare-cards').scrollWidth<=document.querySelector('.compare-cards').clientWidth"
    )
    go('#skyline?filter=zznonexistent')
    assert 'No matching trees' in text('#workspace')
    click('clear')
    go('#skyline?set=pins&pins=bogus&sel=bad&node=missing')
    assert page.locator('#chart').count() == 1
    fits()
    if exhaustive:
        sweep(page)
    assert not errors, errors[:3]
    assert not external, external[:3]
    print(f'{width}px passed, no external requests')
    context.close()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    cli.add_argument('--chromium', help='Path to an installed Chromium executable')
    cli.add_argument('--widths', nargs='+', type=int, default=[1440, 390, 320])
    cli.add_argument('--sweep', action='store_true', help='Select every tree at every width')
    args = cli.parse_args()
    with local_site(args.output) as site, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        for width in args.widths:
            check_page(browser, site, width, args.sweep)
        browser.close()
