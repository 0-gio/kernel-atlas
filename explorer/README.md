# Kernel Atlas explorer

Explore **477 Linux source trees** from **644 releases** across 11 vendors and 68 reference baselines. The catalogue records 810 associations because a release can contain several kernels. The explorer is a static page. All data, fonts and interaction code travel in one HTML file. Choose **Save offline** in the footer to download it from a hosted copy. Opening a source or evidence link takes you to GitHub.

## Build and run

Use Python 3.11 or later from the kernel-atlas repository root.

```sh
python3 explorer/build.py ../kernel-atlas-site
python3 -m http.server 8000 --bind 127.0.0.1 --directory ../kernel-atlas-site
```

Open [the local explorer](http://127.0.0.1:8000/) or open the generated `index.html` directly in a modern browser. The file in `explorer/` is the source template. The generated page works offline and requires no token, CDN, API or running server.

## Explore

- **Skyline** starts with four pairs that share reconstructed stages. Select the name of a Linux release or a bar in the baseline index to expand it. The index measures distinct source trees. On narrow screens, use the arrows to move between releases.
- **Follow a spine** up from its dot on the Linux ruler. Click a shared block to inspect its contributing stages, file example and dependent trees. Click a device to see the full sequence of commits, related sources and publications. A tree can end at a shared stage or match a reference exactly.
- **Build a custom skyline** with the bookmark buttons in the inspector or catalogue. Choose **Show pinned** to bring the selected trees together. One pin isolates a path, two pins give you a comparison pair, and larger sets keep their real forks. The URL retains the selection, including a model or firmware attached to a reused tree.
- **Configure block height** from the Source lines menu. Try all text, file count, linear height or equal steps. Show each stage to inspect the order of changes within a block. On crowded baselines, use **Fit all** to show every branch and **Labels** to switch back to a scrollable view.
- **Search** with `/` by device, model alias, firmware, version, SDK marker or Git ID. Try `7590 08.25`, `RUTX50` or `3.14.43`. Filters combine vendor, series, SDK marker, evidence and text. Use `?` for the reading guide.
- **Compare** gives a direct A-to-B diff where measured, each tree’s change from its own reference, and the paths before and after their last shared stage. Swap direction, choose either side independently or send the pair to the skyline.
- **Share** the current view using the link button. A file or private preview link works only for someone who can open that file or preview. The fragment after `#` can also be appended to another copy of the same build.
- **Export SVG** captures the displayed skyline, including branches outside the horizontal viewport. **Export CSV** includes all matching release records across catalogue pages. On the pinned skyline and comparison page, the export follows the chosen trees. The initial featured view exports all 810 records.

### Example views

Append any of these fragments to the page URL.

| Fragment | What to look for |
| --- | --- |
| `#skyline?set=all&base=4.4.60&fit=1` | 32 trees sharing one baseline |
| `#skyline?set=replay&depth=detail&scale=steps` | Order of overlays and patches |
| `#skyline?sdk=BRCM+5.04.02p1` | Publications carrying a particular SDK marker |
| `#compare?ay=cc6b055f9253&by=4666e9fbdf67` | Two ASUS trees differing in 35 files |
| `#compare?ay=749fcfe14539&by=05454e43964a` | FRITZ!Box 7590 firmware 08.25 and 08.51 |
| `#catalogue?filter=3.14.43` | Three distinct trees on Linux 3.14.43 |

## How to interpret the graph

The horizontal ruler orders versions from older to newer with equal spacing. Consecutive releases need not be direct Git parents. ChromiumOS has a separate reference. Vertical edges follow the exact parents in the [reconstruction](../genealogy/METHOD.md). Paths are grouped only while they have the same visible descendants.

A shared stage records common Git content. The original author, SDK origin and historical date may be unknown. **Related** lists overlaps based on identical changed source paths, including across baselines. Those overlaps do not create parent edges. SDK and target markers link to their supporting files or release records. Hardware catalogue labels are separate evidence.

Source LOC is additions plus deletions, using the [same source-file filter](../genealogy/compare.py) as the genealogy. The all-text metric includes packaging and generated files. File counts include binary and mode changes. Each block sums the work across its stages, so a repeatedly changed file can count more than once. The tree inspector measures the single direct diff from its reference. Square root scaling imposes a small minimum height for selection. Linear scaling can give a stage zero visible height. The inspector retains all stages at every scale.

The data comes from [the pinned genealogy](https://github.com/0-gio/kernel-atlas/tree/49c30d584ef7e5a50f53d51bd8497a1fafb875fa/genealogy), the release records and the [original OpenWrt replay](../history/openwrt.json). The build checks record coverage, parent chains, stage counts, tip trees and pair coverage. The 855 downstream stages include four measured OpenWrt stages from the earlier reconstruction.

The page includes **4,468 direct comparisons** in both directions. These cover all 3,810 same-baseline pairs plus 658 cross-baseline pairs linked by [recorded source overlaps](../genealogy/data/related.csv). Git can align repeated lines differently in reverse. Both directions are measured with [the project’s Git diff settings](../genealogy/metrics.py). Other pairs retain their baselines and paths without an estimated direct diff. GitHub may limit large file comparisons.

## Verify or refresh the snapshot

The data tests use the standard library. The optional browser checks use Python Playwright and Chromium, serve only the built page on loopback under `/kernel-atlas/`, and check that it makes no external requests.

```sh
python3 explorer/test_data.py
python3 explorer/browser_check.py ../kernel-atlas-site --sweep
```

Use `--chromium /path/to/chromium` with a system browser. Use `--widths 1440 1024 820 390 320` to run the full range of viewport tests.

The normal build uses the committed [pair measurements](pairs.csv) and [OpenWrt measurements](openwrt.csv). To regenerate them, use a full sibling Linux repository named `linux` with all listed commits and blobs. This reads Git objects and can take substantial time. It never checks out or executes vendor code.

```sh
python3 genealogy/check.py genealogy/results --repo ../linux
python3 explorer/measure.py --jobs 3
python3 explorer/build.py ../kernel-atlas-site
python3 explorer/test_data.py
```

Use `--resume` for an interrupted measurement of the same snapshot and metric settings. Review the pinned revision, coverage checks, sample trees and tests when changing snapshots.

## GitHub Pages

Serve the two generated files, `index.html` and `.nojekyll`, from the root of a dedicated `gh-pages` branch. Keep the source on the development branch. This leaves the catalogue, Linux branches and kernel CI queue unchanged.

For a prepared local Pages branch, review `git ls-tree gh-pages` before publishing. Pushing the branch can make the site public. Once publication is authorized, push `gh-pages` and select **Settings → Pages → Deploy from a branch → gh-pages → /(root)** if GitHub has not already selected it. The expected project URL is `https://0-gio.github.io/kernel-atlas/`. The GitHub identity configuring this setting needs permission to administer Pages.

To refresh an existing Pages branch from a clean checkout, create a worktree once and rebuild into it.

```sh
git worktree add ../kernel-atlas-pages gh-pages
python3 explorer/build.py ../kernel-atlas-pages
python3 explorer/browser_check.py ../kernel-atlas-pages
git -C ../kernel-atlas-pages add -- index.html .nojekyll
git -C ../kernel-atlas-pages commit -m "Refresh the Kernel Atlas explorer"
```

Review the generated commit before pushing it. The site uses fragment routes, so deep links work under a project subdirectory without a custom 404 page.

## Fonts

The Latin WOFF2 subsets of [Geist](fonts/geist-OFL.txt), [IBM Plex Mono](fonts/ibmplexmono-OFL.txt) and [Newsreader](fonts/newsreader-OFL.txt) come from Fontsource and are distributed under the SIL Open Font License 1.1. Their license texts are included in the generated HTML and exported SVG.
