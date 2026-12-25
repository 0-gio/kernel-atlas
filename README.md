# Kernel Atlas

Read the [mission](MISSION.md) and browse the [AVM inventory](archives.csv) or [router builds by model](ROUTERS.md).
Browse [CI results](RESULTS.md) or download the [source and job index](results.csv).
The [Linux triage](TRIAGE.md) lists fixes, remaining blockers and extra source files used by CI.
Each [release record](releases) links the archive to commits in the component repositories.
An inventory entry identifies a source publication. Versions may be filename hints.
A missing component means the extractor did not identify a full source tree.

## Source histories

Build the [interactive Kernel Atlas explorer](explorer/README.md) to compare
trees on a shared skyline, inspect each reconstructed layer, and follow
the evidence back to its release records and Linux commits.

Browse the [Linux genealogy](genealogy/README.md) by manufacturer, device or
kernel release. It covers all 810 Linux associations and provides comparison
branches for the 470 previously unresolved trees. The [method](genealogy/METHOD.md)
distinguishes identical upstream trees, patch replays, common changes and
comparison baselines. The original publication tags remain the build inputs.

Browse the component indexes for [Linux](https://github.com/0-gio/linux/tree/atlas),
[BusyBox](https://github.com/0-gio/busybox/tree/atlas),
[iproute2](https://github.com/0-gio/iproute2/tree/atlas) and
[U-Boot](https://github.com/0-gio/u-boot/tree/atlas).

Browse the [old and new commits](history/mapping.csv), [evidence](history/README.md)
and [archive manifest](history/archive.csv). Join the two tables by association.
Release tags identify exact source inputs, including unpatched inner tarballs.
Package tags preserve separate inputs. Device branches are provided where a
model maps to one unambiguous source tip. For models with multiple trees,
consult the release records. A successful CI job on the archived commit is
historical evidence for the same inputs. Its original job and recipe links
remain intact. Reconstruction branches keep applied patches separate.

## Verify a publication

Use Git, curl, jq, libarchive and Python 3.11 or later. Start in this repository
and supply a release filename stem. The temporary checkout lives beside four
empty component repositories so verification starts without the published
Git objects. Allow enough space for the archive and extracted components.

    id=a14ded3987e2
    record=releases/$id.json
    work=$(mktemp -d)
    curl -fLSs "$(jq -r .url "$record")" -o "$work/vendor.tar"
    git worktree add --detach "$work/recipe" HEAD
    for project in linux busybox iproute2 u-boot; do git init "$work/$project"; done
    python3 -m venv "$work/env"
    "$work/env/bin/pip" install -r "$work/recipe/requirements.txt"
    "$work/env/bin/python" "$work/recipe/verify.py" "$id" "$work/vendor.tar"

The verifier checks the archive SHA-256, source and package trees, and recorded
configurations. For the historical procedure, use the record's atlas_revision
for extract.py. Run supplement.py with the record, archive and configuration
output directory at supplement_revision when present. The config_revision
field identifies a later configuration lookup. A component's publication_revision
identifies a separate publication step. The archived import commit trailers point back
to the corresponding tools and inventory.

If a generated GNU Global database exceeds the GitHub file limit, the publication
step omits the GTAGS, GRTAGS and GSYMS set. The record retains the complete
source_tree, each omitted blob's ID, mode and byte count, and the published
tree. Repeating the extraction recovers the complete original tree.

An exclamation mark in a path denotes an inner archive. Git retains file contents,
executable bits and symlinks. Archive ordering, owner, timestamps and empty
directories are outside the tree. The first 12 hex digits of SHA-256 over the URL
identify the publication.

For new AVM imports, refresh the inventory with `python3 discover.py > archives.csv`
and commit the tools and inventory first. Use sibling component repositories.
Run `python3 publish.py data/ID.json` with extraction output saved next to its
configuration files. Push the printed release and package tag refs to the
corresponding repositories before publishing the records. The publisher signs
new snapshots. Supply a full `derived_from` commit ID with
`derivation_evidence` when a parent is established. Otherwise the source
starts an independent history. Never use the last import as a fallback.
Preserve the vendor patch series in its separate package tree.

## Build checks

[Actions](https://github.com/0-gio/kernel-atlas/actions/workflows/build.yml) reads
the queue at the triggering revision. Each task names a release, a zero-based
component index and a project. Run `bash build.sh TASK` in a disposable Ubuntu
24.04 environment with the dependencies in the workflow. Vendor makefiles execute
code. Use an isolated environment without credentials.

Linux targets vmlinux with the published configuration when available. Secondary
SDK and toolchain trees can use a supplied generic defconfig. The U-Boot source
bundled with a toolchain gets a QEMU MIPS build. Its presence does not establish
which bootloader the device runs. BusyBox and iproute2 are
native host compilation checks. The build script documents configuration selection
and compatibility adjustments. A linked ELF establishes compilation for those
inputs only. Firmware assembly, boot and device tests are separate questions.

Run `python3 plan.py 4` after adding release records to schedule new inputs
with a concurrency limit of four. [builds.json](builds.json) maps every component
to its CI task. Identical source trees, vendor packages and relevant configuration
sets share one build. The map tracks assignments. Consult the corresponding
workflow run for the result. A new queue triggers a build on push.

For the host builds, some legacy applets require obsolete libc or Linux headers.
The adjustments in build.sh apply only to temporary checkouts. They may change
available applets, omit separate userspace helpers and modules, or adapt build
rules to the compiler. See each job's revision for the exact changes.

Run `python3 report.py` with the GitHub CLI to refresh both reports. This reads
Actions jobs and saves the index and new build diagnostics locally. It does not launch builds.
With full Git history, run `python3 check_inputs.py` to check the inventory,
configuration digests and shared build inputs against the recorded CI revisions.

## Router comparisons

Browse [kernel checks by model](ROUTERS.md) or [all router components and jobs](router-results.csv).
The [router inventory](routers.csv) covers 104 model and revision entries. The
GPL source URL groups them into disclosures. Match distinguishes secondary
chips and related families from the same chip. Hardware data adapted from
TechInfoDepot, WikiDevi and OpenWrt via [DeviceCode](https://github.com/armijnhemel/devicecode-data/blob/138e8afdef93488a430cbf9d62cd0ef84e4e1e7f/LICENSE.md).
The table uses [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Source code retains its own licenses.

For these releases use the record's download field and the SHA-256 from
the record. With the same sibling repositories as above, save the archive
as ID.arc and run `python routers.py ID.arc` to inspect extraction before
publication. A GitHub source mirror is pinned by commit. Shared archives
have one record with all model names. Run verify.py as above to compare
component trees and compilation profiles. The imported source may be an
unpatched package inside
an SDK. A component profile names the supplied architecture config used
for a compilation check or `shipped` for an included .config. Reference
board builds and host utility builds do not verify device firmware.

For the Google Wifi record, fetch commit
`b4b93b1ca3f929d787ca181406be4464ba588eb0` from the ChromiumOS kernel
repository and run `git archive --prefix=linux-3.18/ --format=tar FETCH_HEAD`
into the archive file. This pins the Gale kernel independently of branch movement.

For a record with a base_url, place the named kernel.org archive next to
the vendor archive. Run `python openwrt_source.py /path/to/ID.arc` in a
fresh working directory with GNU tar, patch and cp. The script checks
the upstream hash, adds the generic and ramips overlays, applies patches
in order and merges the MT7621 configuration fragments. verify.py repeats
the procedure. The generated kernel tree includes applied SDK changes.
The merged configuration is a compilation profile, independent of package
selection in a complete OpenWrt firmware build.

When the record has `overlay: true`, use `sdk_overlay.py` instead. These
TP-Link disclosures ship files and patches that refer to MediaTek changes
missing from the kernel.org tarball. The Linux snapshot is the candidate
base. Its package commit holds the separate SDK inputs. CI stops at the
first failed patch so a pristine upstream build cannot count as a router
kernel. The two RouterOS checks share one snapshot across ARM and MIPS.

For Lantiq records with `linked_files`, the kernel snapshot preserves links
into the parent SDK. `linked_sources.py` matches each link against a regular
file at the corresponding path in the same archive. The Linux
package tags preserve these files. CI checks the package tree and replaces the
links inside its temporary checkout. Verification repeats the lookup.
