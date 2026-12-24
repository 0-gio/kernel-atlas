# Reconstructing the Linux comparisons

The input is the Linux subset of [the frozen migration mapping](../history/mapping.csv) at catalogue revision `90dba489b4d3d66812d36ef4f4be9e47cfc2cd55`. Each association also has to match its component in [releases](../releases). The unit of reconstruction is a **Git tree**. Several releases can publish one tree, and one release can publish kernels for different processors.

## Verify the published graph

From the root of this catalogue branch, a commit-only clone is enough to check the 810 release tags, 523 new branch tips and recorded parents and tree IDs. This requires Git and Python 3.11 or later. The deeper checks below also read source files.

```sh
git clone --bare --filter=tree:0 https://github.com/0-gio/linux.git ../linux-check.git
python3 genealogy/check.py genealogy/results --repo ../linux-check.git
```

The branch list contains 470 publication tips, 48 common bases, four patch replays and one kernel.org archive snapshot. The [device guides](README.md#find-a-device) map each model to its source. A branch name ends with a tree ID prefix when it identifies a publication. The [ten individual archive reviews](CASES.md) record additional evidence from outside the source trees.

## Establish the Linux reference

[stable.csv](stable.csv) pins 3,114 release tags and their peeled commit IDs from [gregkh/linux](https://github.com/gregkh/linux). The comparison set includes mainline releases from v2.6.12 through v6.7 and stable patch releases for the series represented in the catalogue at the time of the scan. For the five oldest publications, [linux24.csv](linux24.csv) pins the [kernel.org archives](https://cdn.kernel.org/pub/linux/kernel/v2.4/) from 2.4.15 through 2.4.19. We checked SHA-256 against the kernel.org manifest. The 2.4.17 reference is a synthetic archive snapshot. We do not connect it to an invented historical Git parent.

Read the numeric 2.6 EXTRAVERSION from each Makefile without executing it. Compare **every** outstanding tree with **every** candidate. One vote is one identical relative path and Git blob ID for a C, header, assembly, device tree, Rust or linker script file. Permissions do not affect the ranking. [compare.py](compare.py) lists the exact suffixes and exceptions. It excludes generated headers, duplicate device-tree include directories, exported headers, quilt backups, patches, samples, documentation and tools. It initializes scores from each series root and updates them from the raw intervening Git changes. A missing path earns no vote. Shared absences and the version number earn no votes.

[Comparisons](data/comparisons.csv) include the winner, runner-up, lead in files, strongest result on a different series and chosen base. The top score is a content comparison. A small margin is weak evidence for the precise patch level. A unique score cannot prove the original fork point. A tie would be recorded, with the declaration first if tied. There were no ties. Full tree equality including modes and non-code files permits direct reuse of a real upstream commit.

* Buffalo WBMR-HP-G300H declares 2.6.20 with an mvl31 suffix. Of the differing source paths between 2.6.20 and 2.6.20.21, 404 match the latter and 10 match the former. We use 2.6.20.21 as a comparison only.
* Teltonika RUTX declares 6.6.137. On nine source paths differing between 6.6.137 and 6.6.139, five match the latter, two match the former and two differ from both. The supplied series accounts for the extra matches. Its reverse and forward checks below select 6.6.137.

## Reconstruct recorded operations first

[patches.py](patches.py) reads the six checksum-pinned disclosures in [replays.json](data/replays.json). It uses the published `patches/series` order and patch blobs. [The patch ledger](data/patches.csv) records each file, position, object ID, offset count, maximum fuzz and saved input count. Each Git stage groups an entire overlay directory or patch section. Every remaining change lands in a separate commit. GNU patch operates only on regular files in a disposable directory. No vendor build scripts run.

* The three Lantiq TD-W8970, TD-W8980 and TD-W9980 inputs agree on 108 generic files, 628 platform files and all 167 patch entries. Install the two directories from `target/linux` in that order, then apply the generic and platform sections. Compare all 430 touched paths with each publication. Preserve empty placeholders and symlinks in the tips.
* For the Archer VR200 use `ltqcpe/files-2.6.32`. The paths of the published symlinks distinguish this input from the VBG variant. The 250-entry list contains one empty patch.
* For Deco E4R use `generic/files` then `ar71xx/files`. The series agrees byte for byte with `.pc/applied-patches`. Verify each of 975 quilt backup files immediately before applying its patch. An empty backup can denote an absent file. TP-Link replays permit up to two context lines of fuzz. The publication residual remains explicit even when the series applies cleanly.
* Teltonika supplies the series inside an already prepared tree. Reverse the 551 patches with zero fuzz. On the affected paths, every file present in Linux 6.6.137 is recovered exactly. Keep the six additional prerequisite files as a **reconstructed** layer. Forward application with zero fuzz reproduces the published presence and blob content for all 588 affected paths. The rest of the SDK remains separate.

The replay counts concern targeted paths, including absences, and are independent of mode. A successful replay establishes reproducible operations, with incomplete intermediate provenance where the archive lacks an original overlay. All final trees are checked with modes.

## Reconstruct common changes

For each other tree, take its full, rename-free Git delta against the chosen release. For clustering, keep positive regular source changes only. Exclude empty blobs, modes, symlinks, removals and any path and blob pair found in [another pinned upstream release](data/upstream-overlaps.csv). This last filter reduces the risk of mistaking backports for SDK-specific evidence. The candidate universe is finite and other common code may still be third-party work.

Within a reference release, [families.py](families.py) repeatedly combines the eligible groups with the largest Jaccard similarity between their common source sets. Ties prefer more matches, then lexical tree IDs. An eligible intersection must contain at least 50 paths, 40 distinct blobs, three directories and 10% of the largest member's qualifying changes. **Every** descendant must carry every witness. A nested group must add at least 30 witnesses and 4% of the largest member's qualifying changes. These are reproducible grouping heuristics. Different thresholds may yield different partitions.

Materialize the intersection of complete Git changes for each selected group, including modes and removals. A file with divergent edits stays with its descendants. No hunks are guessed. The [family ledger](data/families.csv) distinguishes source matches from exact source entries with matching modes. It includes an example path and blob. The final stage of each group must equal the full intersection. Each group here adds at least 20 exact source witnesses. When a publication already equals a reconstructed node we reuse it.

The ordering of partitions within a common delta is synthetic. When both portions contain at least 20 source paths, separate paths bearing the sole publisher's literal name. Separate 100 or more combined omissions and permission-only changes. These labels indicate the names or kinds of files. Authors, buildability and chronological dependencies are unknown. Reapply the exact outstanding changes to reach the archived tree. A unique tree without a same-base group stays independent.

[Related publications](data/related.csv) show the best Dice similarity in each available category using the same positive source identities. Require 50 matches and 10% of the larger set. A model name match permits a same-device comparison across bases. The comparison never introduces a Git merge or a historical direction. For otherwise isolated trees, separate recurring files when the strongest peer on another base is in the same series and covers at least 100 paths and a third of this tree's changes. Otherwise, where possible, group 20 or more changed paths matching a platform name in [platforms.py](platforms.py). The [path counts](data/platforms.csv) report five or more occurrences. They can include multiple platforms. [Markers](data/markers.csv) keep configuration and SDK hints distinct from the chips in the hardware catalogue.

For MikroTik and Teltonika, [links.py](links.py) resolves upstream symlinks inside the Git trees without accessing host targets. The expansion stage accounts for 3,844 and 6,032 matching copies respectively. MikroTik has 1,338 remaining file omissions. No independent MikroTik SDK code is inferred from these copies.

## Reproduce

Use a full Git checkout of kernel-atlas with the original release tags in a sibling Linux repository named `linux`. Use disposable clones for reconstruction. Run from kernel-atlas. Install Python 3.11 or later, the package in requirements.txt, Git, curl and GNU patch. The reference run used Git 2.56.1 and GNU patch 2.8.

```sh
mkdir -p ../inputs ../rebuild/archives ../rebuild/data
git init --bare ../inputs/stable.git
python3 - <<'PY' | git -C ../inputs/stable.git fetch --no-tags --stdin https://github.com/gregkh/linux.git
import csv
for r in csv.DictReader(open('genealogy/stable.csv')):
    ref = 'refs/tags/v' + r['version']
    print(ref + ':' + ref)
PY
for n in 15 16 17 18 19
do
    curl -fLSs "https://cdn.kernel.org/pub/linux/kernel/v2.4/linux-2.4.$n.tar.xz" -o "../rebuild/archives/linux-2.4.$n.tar.xz"
done
python3 genealogy/inputs.py --prepare ../rebuild/archives
export GIT_ALTERNATE_OBJECT_DIRECTORIES="$(realpath ../inputs/stable.git/objects):$(realpath ../inputs/linux24.git/objects)"
python3 genealogy/compare.py ../rebuild/data
for id in 4f98031d446c 904ba492dada b31ce43e8ba2 9b968a5a4612 2f8dfc282d2a a8bc3c9deb24
do
    url=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["download"])' "releases/$id.json")
    curl -fLSs "$url" -o "../rebuild/archives/$id.arc"
done
python3 genealogy/patches.py ../rebuild/archives ../rebuild/data
python3 genealogy/build.py plan ../rebuild/data
diff -qr genealogy/data ../rebuild/data
```

Use the [pinned revision](results/recipe.txt) when generating the Git commits. The synthetic author string is deliberately generic. Every synthetic timestamp uses the recipe commit time. Git parents carry dependency order. Unmodified Linux tags retain the original commits and metadata.

```sh
python3 genealogy/test_genealogy.py
python3 genealogy/build.py build ../rebuild/results --revision "$(cat genealogy/results/recipe.txt)"
python3 genealogy/check.py ../rebuild/results --local-only --deep
python3 genealogy/build.py metrics ../rebuild/results
```

`build.py install ../rebuild/results` creates local `genealogy/` branches in one Git transaction, refusing conflicts. No command above pushes refs or changes release tags. Run `check.py` without `--local-only` against a bare Linux clone with the published branches and release tags. Its default mode only requires commits and tags, so a fresh `--filter=tree:0` clone works. The deep check compares source scores and exact intersections in a full sibling repository.

The line counts use Git's Myers algorithm without rename detection, external diff drivers, text conversion or the indent heuristic. Binary files count as files with no textual additions or deletions. The source subset uses the same path predicate as release scoring. Net release comparisons and individual layer changes are separate because additions and deletions on successive edges need not add up to the net diff.

To compare a rebuild with this release, compare `recipe.txt`, `refs.csv`, `stages.csv`, `trees.csv` and `changes.csv` in the two results directories. In a full sibling Linux repository with local branch names, run `python3 genealogy/index.py` to regenerate the association index and guides, then `python3 genealogy/check_index.py` to check their links against the publication records and Git objects.
