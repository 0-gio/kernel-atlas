# Source history evidence

This page records the migration as it happened. For the subsequent Linux work,
see the [genealogy](../genealogy/README.md) and [association index](../genealogy/results/associations.csv).
The original mapping and parentless source commits are preserved so old builds
still point to the same inputs.

[Archive](archive.csv) records the source commit, package, configuration record and historical CI job for every component at the [frozen catalogue](https://github.com/0-gio/kernel-atlas/tree/archive/ingestion/catalogue). The record column is a Git revision and path. It preserves all configuration digests, including shared profiles, and original tree IDs for omitted generated indexes. The config column names an explicit profile digest when present. The component repositories retain the old histories under the tags `archive/ingestion/main` and, where applicable, `archive/ingestion/packages`.

## How to read the evidence

Each project JSON file maps exact Git tree IDs to commits found in the upstream histories searched. Identical content permits reuse of that commit as a reference snapshot. It does not identify the manufacturer's actual fork point. The three matching U-Boot commits for tree `d95879d5` include the vendor's declared v2010.06, which selects that tag. A missing match leaves the parent unresolved.

The GL-MT1300 [record](../releases/4825d20bf021.json) identifies the kernel.org tarball, vendor SDK and ordered patches. [Intermediate trees](openwrt.json) start at Linux v4.14.241. Both file overlays precede the generic and ramips patch series. Google Wifi matches ChromiumOS chromeos-3.18 commit b4b93b1ca3f929d787ca181406be4464ba588eb0. The TP-Link overlays based on v3.10.108 remain separate because the MediaTek prerequisites are missing. Linked files from Lantiq packages remain separate build inputs too.

BusyBox series are replayed in package order on separate reconstruction branches. Source tags always point to the unpatched input. The original build script still applies the package once. Two legacy patch patterns use the same one-line context tolerance as CI.

## Comparison samples

Run `git diff --no-renames --shortstat A B` in the archived Linux repository. These comparisons describe changes between snapshots, without assuming authorship or direction of inheritance.

| A | B | Files changed | Additions | Deletions |
| --- | --- | ---: | ---: | ---: |
| ASUS RT-AC65U 611d905 | ASUS RT-AC85U 0e8dff6 | 35 | 352 | 108 |
| ASUS RT-AC65U 611d905 | Linksys E5600 74f9db3 | 14229 | 1908179 | 206945 |
| FRITZ!Box 7590 08.25 72996e81a1 | 08.51 942d64bbcb | 215 | 15377 | 7908 |

The ASUS trees share the src-ra-5010 path and differ in TCP code, binary objects and build rules. Their similarity supports grouping them for investigation. Neither archive supplies the shared SDK parent. The AVM comparison includes changes in configurations, device trees and kernel code. Firmware sequence alone cannot establish Git ancestry. The later [ASUS](../genealogy/versions/3.10.14.md) and [AVM](../genealogy/versions/4.9.337.md) comparisons give each pair a synthetic shared base. The historical SDK parents remain unknown.

## Reproduction

Use a full checkout named kernel-atlas alongside bare component repositories named linux, busybox, iproute2 and u-boot. Use disposable copies for reconstruction. Run preserve.py with the archive tags fetched and the original release files, builds.json and results.csv. Run match_sources.py with upstream mirrors in ../inputs/{busybox,iproute2,u-boot}.git from mirror/busybox, iproute2/iproute2 and u-boot/u-boot on GitHub. In ../inputs/stable.git fetch gregkh/linux tags v3.10.14, v3.10.108, v4.9.337 and v4.14.241 plus the pinned Google revision from chromium.googlesource.com/chromiumos/third_party/kernel. Upstream mirrors evolve. The committed match lists pin the selected candidates.

Use a clean input directory containing the two verified archives. Run `python3 replay.py INPUT_DIRECTORY ../linux` with libarchive-c installed. Make the upstream objects available to the matching local repositories with Git alternates or fetch. Run lineage.py once against the archived inputs with no existing release, package, reconstructed or device refs. Then run audit_history.py. Synthetic commit timestamps may differ. Compare trees and parent relationships when repeating the reconstruction.

## Cutover and rollback

The active records use exact source and package commits. The old and new IDs are joined by [association](mapping.csv). An empty applied column means no additional BusyBox series was reconstructed for that entry. Build scripts continue to verify the fetched Git trees and any cross-project header blobs. The historical results remain tied to their original build revisions.

Before switching defaults, run audit_history.py in a full checkout with the component repositories alongside it, then check_inputs.py. Compare published refs with the staged refs and exercise the build queue on a review branch. Keep each component's main and packages branches frozen. For rollback, select main as the component default again and revert the catalogue transition on a branch. The tag archive/ingestion/catalogue pins the original records and recipes. Preserve the new tags so links to both versions remain valid.

## Verification results

Fresh clones can be checked without downloading every kernel blob. Run
`git clone --bare --filter=tree:0` for each GitHub component, naming the
destination after the component without the .git suffix. From the sibling
catalogue checkout run `python3 verify_refs.py`. The check resolves the
archived commits, annotated release tags, package refs and commit tree IDs.
For the full local audit use complete clones and run `python3 audit_history.py`
and `python3 check_inputs.py`.

The migration covers 2,107 associations. Of these, 279 match upstream trees
and one follows the verified OpenWrt replay. The remaining 1,827 have
unresolved parents. The separate BusyBox branches replay ten distinct
source and package combinations. Historical CI evidence stays in results.csv.

| CI run | Migrated inputs | Outcome |
| --- | --- | --- |
| [91](https://github.com/0-gio/kernel-atlas/actions/runs/49793237716) | ASUS BusyBox and U-Boot, Buffalo iproute2 | Both ASUS checks passed. Buffalo reproduced its original IPv6 header redefinition failure. |
| [92](https://github.com/0-gio/kernel-atlas/actions/runs/49793695886) | ASUS iproute2 and AVM BusyBox with its patch series | Both passed. |
| [93](https://github.com/0-gio/kernel-atlas/actions/runs/49794046347) | GL-MT1300 and ASUS 4G-AX56 Linux | Both linked vmlinux. |

GitHub rejected the original iproute2 tag ss-060110 because its tagger line
lacks a date. The [unaltered tag payload](ss-060110.tag) has Git tag object ID
`ef96d319e9f32a2915c956218db45f4b2a5ce3af`. Verify with
`git hash-object -t tag --literally history/ss-060110.tag`. The
[source commit](https://github.com/0-gio/iproute2/commit/97aa798a1c8f3b2e60aa27320e9630940f0b8579)
is available through the publication tags. The malformed upstream tag was
left out of the component's tag namespace.
