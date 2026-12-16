# Source history evidence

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

The ASUS trees share the src-ra-5010 path and differ in TCP code, binary objects and build rules. Their similarity supports grouping them for investigation. Neither archive supplies the shared SDK parent. The AVM comparison includes changes in configurations, device trees and kernel code. Firmware sequence alone cannot establish Git ancestry. Keep both pairs unresolved until a base can be demonstrated.

## Reproduction

Use a full checkout named kernel-atlas alongside bare component repositories named linux, busybox, iproute2 and u-boot. Use disposable copies for reconstruction. Run preserve.py with the archive tags fetched and the original release files, builds.json and results.csv. Run match_sources.py with upstream mirrors in ../inputs/{busybox,iproute2,u-boot}.git from mirror/busybox, iproute2/iproute2 and u-boot/u-boot on GitHub. In ../inputs/stable.git fetch gregkh/linux tags v3.10.14, v3.10.108, v4.9.337 and v4.14.241 plus the pinned Google revision from chromium.googlesource.com/chromiumos/third_party/kernel. Upstream mirrors evolve. The committed match lists pin the selected candidates.

Use a clean input directory containing the two verified archives. Run `python3 replay.py INPUT_DIRECTORY ../linux` with libarchive-c installed. Make the upstream objects available to the matching local repositories with Git alternates or fetch. Run lineage.py once against the archived inputs with no existing release, package, reconstructed or device refs. Then run audit_history.py. Synthetic commit timestamps may differ. Compare trees and parent relationships when repeating the reconstruction.

## Cutover and rollback

The active records use exact source and package commits. The old and new IDs are joined by [association](mapping.csv). An empty applied column means no additional BusyBox series was reconstructed for that entry. Build scripts continue to verify the fetched Git trees and any cross-project header blobs. The historical results remain tied to their original build revisions.

Before switching defaults, run audit_history.py in a full checkout with the component repositories alongside it, then check_inputs.py. Compare published refs with the staged refs and exercise the build queue on a review branch. Keep each component's main and packages branches frozen. For rollback, select main as the component default again and revert the catalogue transition on a branch. The tag archive/ingestion/catalogue pins the original records and recipes. Preserve the new tags so links to both versions remain valid.
