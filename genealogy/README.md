# Linux genealogy

**477 distinct Linux trees across 810 publication records.** The [device guides](#find-a-device) include every record. The [version guides](#linux-references) explain the 470 trees whose parents were unresolved in the migration. The six earlier upstream identities and the GL-MT1300 replay remain in the [original evidence](../history/README.md).

The 523 new branches in [0-gio/linux](https://github.com/0-gio/linux/branches/all?query=genealogy) comprise 470 publication tips, 48 common bases, four patch replays and one Linux 2.4.17 snapshot. Each publication tip has the same Git tree as its release tag. Existing tags, device branches, CI inputs and defaults are unchanged.

## Find a device

[ASUS (24)](devices/asus.md) · [AVM (116)](devices/avm.md) · [Buffalo (9)](devices/buffalo.md) · [GL.iNet (1)](devices/gl-inet.md) · [Google (1)](devices/google.md) · [Linksys (17)](devices/linksys.md) · [MikroTik (8)](devices/mikrotik.md) · [NETGEAR (3)](devices/netgear.md) · [TP-Link (32)](devices/tp-link.md) · [Teltonika (8)](devices/teltonika.md) · [Zyxel (1)](devices/zyxel.md)

The counts are distinct model labels. A publication can contain more than one kernel. Use its component number to tell them apart.

## What was reconstructed

| Evidence | Trees | Associations | How to read the branch |
| --- | ---: | ---: | --- |
| Upstream identity | 11 | 66 | The full tree matches a Linux release. The tip is that upstream commit. |
| Patch replay + residual | 6 | 7 | The recorded overlays or recovered prerequisites and ordered patches are separate from the final publication differences. |
| Shared changes | 442 | 639 | A synthetic parent contains only exact Git changes shared by its descendants. The original authors remain unknown. |
| Packaging | 1 | 2 | MikroTik 5.6.3 expands upstream links and omits files. All 3,844 copied files have matching upstream targets. |
| Comparison only | 10 | 10 | No same-base family is established. The branch isolates observed differences, with repeated code or named paths separated where supported. |

The 48 top-level groups include 7 that span manufacturers. Nested groups bring the total to 189. Only full upstream identities are reported as exact matches. Historical vendor fork points are unproven. We added no build fixes and did not compile the intermediate trees.

The [ten individual archive reviews](CASES.md) explain the open SDK parents. They include a 48,000-entry match for the Linux source bundled with the FRITZ!Box 5690 Pro headers and a separate replay of the 164 Linksys E7350 patches applied after the published kernel.

## Start with a comparison

* **ASUS RT-AC65U and RT-AC85U** on [Linux 3.10.14](versions/3.10.14.md). Inspect the [shared ancestor](https://github.com/0-gio/linux/commit/d769642c6244b2836b29313fcdade03cb33655a4) or [compare the tips](https://github.com/0-gio/linux/compare/797d23286eb53dc70333037215fb808d5e760e53..db384dcbcd9760316e16a937ac6af5aa01b4fce3) (35 files, +352 / −108 lines).
* **FRITZ!Box 7590 firmware 08.25 and 08.51** on [Linux 4.9.337](versions/4.9.337.md). Inspect the [shared ancestor](https://github.com/0-gio/linux/commit/e32dd3ee261c2db7a11e876eee36ba9ddb82f5a1) or [compare the tips](https://github.com/0-gio/linux/compare/298b20ccd8e91beb6601c69a5a8217a71a75951a..75ee5e3e7cbd9a58985cd662567f3a59b0973f8b) (215 files, +15,377 / −7,908 lines).
* **TP-Link Lantiq** on [2.6.32.32](versions/2.6.32.32.md). Three disclosures contain the same 108 generic and 628 platform files and the same 167 patch entries. The shared replay agrees on 403 of 430 affected paths. The remaining changes include the different treatment of links.
* **Teltonika RUTX** on [6.6.137](versions/6.6.137.md). Reversing 551 supplied patches accounts for the apparent preference for 6.6.139. A forward replay, including six recovered prerequisite files, matches all 588 affected paths.
* **Linksys E7350 and ASUS** on [4.4.177](versions/4.4.177.md) and [4.4.198](versions/4.4.198.md). Their strong overlap is recorded across two upstream references without a speculative merge.

## Groups spanning manufacturers

| Linux | Publishers | Trees | Exact source paths | Common commit |
| --- | --- | ---: | ---: | --- |
| [2.6.31](versions/2.6.31.md) | Buffalo + TP-Link | 7 | 158 | [a757b3473d](https://github.com/0-gio/linux/commit/a757b3473daba5c6fff195c36da6fe7674998d2e) |
| [2.6.36](versions/2.6.36.md) | ASUS + Buffalo + Linksys | 4 | 161 | [80aad66a5b](https://github.com/0-gio/linux/commit/80aad66a5b10057b46a6ab3b6734307670074589) |
| [3.4.11](versions/3.4.11.md) | ASUS + AVM | 4 | 1,256 | [a9d552f312](https://github.com/0-gio/linux/commit/a9d552f3122a16a32ef79a22856c5f6e5867f08b) |
| [3.10.108](versions/3.10.108.md) | Linksys + TP-Link | 4 | 409 | [997581ce0f](https://github.com/0-gio/linux/commit/997581ce0f42ea5a7f8d62b240d61984d53dd717) |
| [3.14.43](versions/3.14.43.md) | NETGEAR + TP-Link | 2 | 864 | [644a521fc2](https://github.com/0-gio/linux/commit/644a521fc2fe1676c6d7b6bee1b09121fa454b04) |
| [3.14.77](versions/3.14.77.md) | ASUS + Buffalo + TP-Link | 5 | 808 | [8added3b15](https://github.com/0-gio/linux/commit/8added3b15fefa4a59a1262fd70a3195de5038b3) |
| [4.4.60](versions/4.4.60.md) | ASUS + AVM + Buffalo + TP-Link | 31 | 419 | [6421788561](https://github.com/0-gio/linux/commit/6421788561fe97f535ce025757cf9f3c80374c4d) |

## Verify or reuse the data

The [method](METHOD.md) and [pinned recipe](https://github.com/0-gio/kernel-atlas/tree/3186f56ac82946014f2da86b48f206af5573d3fe/genealogy) describe all selection rules and exceptions. The [comparisons](data/comparisons.csv) retain runner-up margins. Nine top scores lead by fewer than five files. In particular, [Buffalo 2.6.20.21](versions/2.6.20.21.md) is a comparison choice despite its 2.6.20 declaration.

* Join [all 810 associations](results/associations.csv) to the [470 tree results](results/trees.csv) by tree ID. Use the association column to join the [original migration mapping](../history/mapping.csv). Its unresolved labels record the evidence available at migration time.
* Follow [each stage and its parent](results/stages.csv), the [branch list](results/refs.csv) and [measured line counts](results/changes.csv). Join line counts by both parent and commit. Use the release-to-tip row for net change. A sum over all stages can double-count later edits.
* Inspect [shared families](data/families.csv), [other close trees](data/related.csv), [SDK and target evidence](data/markers.csv), [platform paths](data/platforms.csv), [patch details](data/patches.csv) and [replay stages](data/replays.json). A path token can occur in a multi-platform kernel even when a device uses another chip.

GitHub may truncate large diffs. In a local Linux clone, compare the two ASUS snapshots directly with the following commands.

```sh
git fetch origin tag v3.10.14 genealogy/3.10.14/asus/rt-ac65u-cc6b055f9253 genealogy/3.10.14/asus/rt-ac85u-4666e9fbdf67
git diff --no-renames --shortstat 797d23286eb5 db384dcbcd97
git log --graph --oneline --boundary 797d23286eb5 db384dcbcd97 --not v3.10.14
```

## Linux references

Select a release for its shared groups, individual branches and net changes. The upstream baseline and the reference declared inside the archive can differ.

| Linux | Trees | Associations | Groups | Publishers |
| --- | ---: | ---: | ---: | --- |
| [2.4.17](versions/2.4.17.md) | 5 | 5 | 2 | AVM |
| [2.6.13.1](versions/2.6.13.1.md) | 14 | 16 | 9 | AVM |
| [2.6.15](versions/2.6.15.md) | 1 | 1 | 0 | Buffalo |
| [2.6.19.2](versions/2.6.19.2.md) | 7 | 12 | 4 | AVM |
| [2.6.20.21](versions/2.6.20.21.md) | 1 | 1 | 0 | Buffalo |
| [2.6.28.10](versions/2.6.28.10.md) | 27 | 33 | 15 | AVM |
| [2.6.30](versions/2.6.30.md) | 1 | 1 | 0 | TP-Link |
| [2.6.30.5](versions/2.6.30.5.md) | 1 | 33 | 0 | AVM, TP-Link |
| [2.6.31](versions/2.6.31.md) | 7 | 8 | 3 | Buffalo, TP-Link |
| [2.6.32.9](versions/2.6.32.9.md) | 1 | 10 | 0 | AVM |
| [2.6.32.21](versions/2.6.32.21.md) | 2 | 5 | 1 | AVM |
| [2.6.32.32](versions/2.6.32.32.md) | 4 | 6 | 0 | TP-Link |
| [2.6.32.41](versions/2.6.32.41.md) | 28 | 48 | 11 | AVM |
| [2.6.32.42](versions/2.6.32.42.md) | 2 | 4 | 0 | TP-Link |
| [2.6.32.60](versions/2.6.32.60.md) | 15 | 17 | 3 | AVM |
| [2.6.32.61](versions/2.6.32.61.md) | 22 | 22 | 10 | AVM |
| [2.6.36](versions/2.6.36.md) | 4 | 4 | 2 | ASUS, Buffalo, Linksys |
| [2.6.39.3](versions/2.6.39.3.md) | 18 | 18 | 7 | AVM |
| [2.6.39.4](versions/2.6.39.4.md) | 13 | 17 | 8 | AVM |
| [3.3.8](versions/3.3.8.md) | 4 | 9 | 1 | TP-Link, Zyxel |
| [3.4](versions/3.4.md) | 1 | 1 | 0 | TP-Link |
| [3.4.11](versions/3.4.11.md) | 5 | 8 | 3 | ASUS, AVM |
| [3.10.14](versions/3.10.14.md) | 7 | 8 | 2 | ASUS |
| [3.10.73](versions/3.10.73.md) | 28 | 28 | 9 | AVM |
| [3.10.104](versions/3.10.104.md) | 2 | 2 | 1 | AVM |
| [3.10.107](versions/3.10.107.md) | 19 | 27 | 7 | AVM |
| [3.10.108](versions/3.10.108.md) | 4 | 5 | 2 | Linksys, TP-Link |
| [3.12.14](versions/3.12.14.md) | 1 | 1 | 0 | AVM |
| [3.12.59](versions/3.12.59.md) | 1 | 1 | 0 | AVM |
| [3.12.74](versions/3.12.74.md) | 4 | 4 | 3 | AVM |
| [3.14.43](versions/3.14.43.md) | 3 | 3 | 1 | Linksys, NETGEAR, TP-Link |
| [3.14.77](versions/3.14.77.md) | 6 | 17 | 3 | ASUS, Buffalo, Linksys, NETGEAR, TP-Link |
| [3.18.20](versions/3.18.20.md) | 1 | 1 | 0 | AVM |
| [3.18.24](versions/3.18.24.md) | 1 | 1 | 0 | AVM |
| [4.1.38](versions/4.1.38.md) | 4 | 5 | 2 | AVM |
| [4.4.60](versions/4.4.60.md) | 32 | 38 | 16 | ASUS, AVM, Buffalo, Linksys, TP-Link |
| [4.4.177](versions/4.4.177.md) | 1 | 1 | 0 | Linksys |
| [4.4.198](versions/4.4.198.md) | 4 | 4 | 1 | ASUS |
| [4.4.271](versions/4.4.271.md) | 30 | 51 | 8 | AVM |
| [4.9.175](versions/4.9.175.md) | 2 | 2 | 1 | AVM |
| [4.9.198](versions/4.9.198.md) | 2 | 4 | 1 | AVM |
| [4.9.199](versions/4.9.199.md) | 10 | 11 | 3 | AVM |
| [4.9.218](versions/4.9.218.md) | 2 | 4 | 1 | AVM |
| [4.9.231](versions/4.9.231.md) | 2 | 2 | 1 | AVM |
| [4.9.250](versions/4.9.250.md) | 7 | 10 | 3 | AVM |
| [4.9.276](versions/4.9.276.md) | 6 | 12 | 3 | AVM |
| [4.9.279](versions/4.9.279.md) | 10 | 16 | 7 | AVM |
| [4.9.325](versions/4.9.325.md) | 6 | 17 | 3 | AVM |
| [4.9.337](versions/4.9.337.md) | 9 | 17 | 5 | AVM |
| [4.19.183](versions/4.19.183.md) | 7 | 9 | 5 | AVM |
| [4.19.294](versions/4.19.294.md) | 2 | 2 | 1 | AVM |
| [5.4.164](versions/5.4.164.md) | 1 | 1 | 0 | Linksys |
| [5.4.213](versions/5.4.213.md) | 28 | 60 | 6 | AVM |
| [5.4.246](versions/5.4.246.md) | 1 | 1 | 0 | ASUS |
| [5.4.293](versions/5.4.293.md) | 2 | 2 | 1 | AVM |
| [5.4.302](versions/5.4.302.md) | 2 | 2 | 1 | AVM |
| [5.6.3](versions/5.6.3.md) | 1 | 2 | 0 | MikroTik |
| [5.10.264](versions/5.10.264.md) | 2 | 4 | 1 | AVM |
| [5.15.111](versions/5.15.111.md) | 6 | 6 | 4 | AVM |
| [5.15.153](versions/5.15.153.md) | 8 | 29 | 3 | AVM |
| [5.15.176](versions/5.15.176.md) | 2 | 2 | 1 | AVM |
| [5.15.179](versions/5.15.179.md) | 18 | 24 | 3 | AVM |
| [5.15.215](versions/5.15.215.md) | 2 | 8 | 1 | AVM |
| [6.6.137](versions/6.6.137.md) | 1 | 1 | 0 | Teltonika |
