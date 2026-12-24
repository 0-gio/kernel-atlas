# Ten kernels with an open SDK parent

Each [comparison branch](README.md) ends at the exact tree in the publication. These ten trees have no qualifying shared parent on the same Linux base, full upstream match or ordered patch series explaining the published tree. An SDK label identifies a source package. It gives us a lead for finding an independent copy of the SDK that we could compare against the publication.

## Different kernels in one disclosure

* For the **TP-Link Archer D7 and D7b**, [Linux 2.6.30](versions/2.6.30.md#b941481f57b5) is component 9 of [353355fbd08d](../releases/353355fbd08d.json). The enclosing `GPL_ArcherSeries/board955x/dsl_remote/version.make` specifies Broadcom version 4, release 12, extra version 08. This ties **4.12.08** to the DSL source. The same disclosure has a separate [2.6.31 board tree](versions/2.6.31.md#55b74d167c0c) and two Linux archives under the toolchain directory. Those components do not supply a Broadcom base.
* The **TP-Link Archer C58HP** copy of [Linux 3.4](versions/3.4.md#f60b5377fc2c) comes from `qca/src/linux` in [ILQ_1_2_Post-CS_0_0_036_1](../releases/8287f65606b6.json). In that SDK, `target/linux/ipq806x/Makefile` selects the external tree and version 3.4.0. The external-tree path in `include/kernel-defaults.mk` skips the normal patch step. The saved SDK `.config` instead selects **ar71xx** with an empty external tree. Its target Makefile specifies **3.3.8**. The import establishes that 3.4 was supplied. It does not establish that a shipping C58HP used 3.4.
* For the **AVM FRITZ!Box 7520 B**, component 4 of [348febcc7341](../releases/348febcc7341.json) contains [Linux 3.18.20](versions/3.18.20.md#e154115d5352) under `sources/realtek_sdk/linux-3.18.x`. Its [sdk_ver](https://github.com/0-gio/linux/blob/6e9319ce08b9e796388ce9536284a22562035a11/sdk_ver) reads **2.4.1-p13**. Component 3 is a separate [4.4.271 tree](versions/4.4.271.md#e7d55ae19357). The two components need separate comparisons.

## Evidence for a particular Linux release

* The **AVM FRITZ!Box 5690 Pro** [3.18.24](versions/3.18.24.md#1187b35ef514) tree names the rtl9601 target and [Luna SDK V3.3.0](https://github.com/0-gio/linux/blob/0d693116f53e66a2b54434c090e32384686685ca/luna_sdk_ver). The source score leads 3.18.23 by one file. A separate archive in [d9f0a213aae0](../releases/d9f0a213aae0.json), `sources/linux-headers-3.18.24/linux-3.18.24.tar.xz`, matches [upstream 3.18.24](https://github.com/0-gio/linux/commit/b12403044336e7d567f309eb443aa9acf76380af) on **all 48,000 entries**, including modes and symlinks. This independently confirms which upstream source was bundled for headers. The vendor kernel still differs.
* The **Buffalo WBMR-HP-G300H** [2.6.20.21 comparison](versions/2.6.20.21.md#d880b4e81e9a) preserves [6c8b9ae8f9e6](../releases/6c8b9ae8f9e6.json). Its Makefile says 2.6.20 with the suffix `mvl31`. Among source paths differing between 2.6.20 and 2.6.20.21, 404 agree with 2.6.20.21 and ten agree with 2.6.20. Backports could also produce this pattern.
* For the **Buffalo WZR-300HP, WZR-HP-G300NH2 and WZR-HP-G302H**, the [2.6.15](versions/2.6.15.md#e7f30da9c40f) kernel in [284448fa5a92](../releases/284448fa5a92.json) identifies [LSDK-7.3.0.387](https://github.com/0-gio/linux/blob/ae425051eb44bf9f51a1ecd31c9579907c382b0c/ath_version.mk). All three labels refer to this one kernel. A second independent LSDK source would help separate its changes from Buffalo's.

## Recurring code on another Linux release

The two **AVM FRITZ!Box 6591 Cable** archives for firmware 07.04 both contain `GPL/GPL-kernel.tar.gz!linux`. The `.kernelvariables` files distinguish the targets. We can isolate recurring changes across versions without making either target a Git parent of the other.

| Publication | Target | Linux | Other source | Identical changed source paths |
| --- | --- | --- | --- | ---: |
| [735640325c4b](../releases/735640325c4b.json) | armp7 | [3.12.14](versions/3.12.14.md#79fb8d728746) | [3.12.74](versions/3.12.74.md#ad129487ab5e) | 498 |
| [390359dcab92](../releases/390359dcab92.json) | atomp7 | [3.12.59](versions/3.12.59.md#a965ef5e80eb) | [3.12.74](versions/3.12.74.md#14db85f034d4) | 931 |

## MediaTek sources and build inputs

* For the **ASUS RT-AX1800S**, the nested archive in [f53149402788](../releases/f53149402788.json) is named for RT-AX57M. [Linux 5.4.246](versions/5.4.246.md#7f260c84fab5) sits under `src-mtk-MT798X` and carries [MT7981](https://github.com/0-gio/linux/blob/06571f021b443bd3487a77297936ebdeb3a9cd6a/config_base_7981) and [MT7986](https://github.com/0-gio/linux/blob/06571f021b443bd3487a77297936ebdeb3a9cd6a/config_base_7986) configurations. The catalogue lists MT7621AT. We retain the publication association and leave the actual target open.
* The **Linksys E7350 v1** [4.4.177](versions/4.4.177.md#e2e3a5232c83) input in [ea88de7595dd](../releases/ea88de7595dd.json) is already modified inside `dl/linux-4.4.177.tar.xz`. It shares 2,721 changed source paths with the [ASUS 4G-AX56](versions/4.4.198.md#f338bf859556) on 4.4.198. Their comparison retains the different upstream versions.

### What happens after the Linksys publication

The top-level SDK configuration selects `ramips/mt7621` and `DEVICE_mt7621-rfb-ax-nand`. The default preparation rule in `include/kernel-defaults.mk` unpacks the tarball **before** calling `Kernel/Patch`. Following `include/quilt.mk`, we copied 112 generic files and 52 ramips files, then applied 114 generic and 50 ramips patches in bytewise filename order. The scope is the top-level target directories. Alternate autobuild profiles and embedded Git metadata are excluded.

All **164 patches** applied. Fifteen used one or two lines of context fuzz. The [patch ledger](results/linksys-patches.csv) gives each digest, offset count and maximum fuzz. The [stage fingerprints](results/archive-checks.json) cover 424 paths in the union of overlay and patch targets. They hash each present path in bytewise order, a NUL, its lowercase content SHA-256 and a newline. Modes are excluded here. The publication itself is checked with modes.

The comparison branch stops at the published kernel. The optional local replay ends after the platform patches, before any later Wi-Fi preparation or compilation. Two additional overlay files carry restrictive notices. This repository records hashes and the procedure, leaving those files in the original disclosure.

## Repeat the archive checks

We re-extracted these ten disclosures and the six [patch replay inputs](data/replays.json) with [verify.py](../verify.py). All 70 component entries across those sixteen archives passed, including their Linux trees. This check is separate from the Git tree checks for all 810 Linux associations.

Use the checkout and tools in the [method](METHOD.md). Place each original archive under `../rebuild/archives/<id>.arc` using the download or source URL in its release record. From the catalogue root, verify an archive and check the four archives used by [archive_checks.py](archive_checks.py).

```sh
python3 verify.py ea88de7595dd ../rebuild/archives/ea88de7595dd.arc
# The next command needs 353355fbd08d, 8287f65606b6, d9f0a213aae0 and ea88de7595dd.
python3 genealogy/archive_checks.py ../rebuild/archives ../rebuild/supplement
diff genealogy/results/archive-checks.json ../rebuild/supplement/archive-checks.json
diff genealogy/results/linksys-patches.csv ../rebuild/supplement/linksys-patches.csv
```

The script reads the pinned files and runs GNU patch in a temporary directory. It runs no vendor build scripts and creates no Git refs.
