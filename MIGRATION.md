# Kernel Atlas migration plan

Replace ingestion order with Git history that shows how each source tree was derived. Start with Linux. Keep publication dates, firmware succession, cross-component dependencies and the evidence for each relationship in the [Kernel Atlas catalogue](https://github.com/0-gio/kernel-atlas).

**Preservation rule** — A new parent changes the commit ID. Every migrated release must retain its original published Git tree ID. Keep build fixes in separate commits after the release tag.

## 1. Preserve the existing histories

- [ ] Record the current catalogue revision and archive the component repositories’ source and package branches under permanent refs.
- [ ] Export a manifest linking each release and component to its old commit, tree ID, package inputs, configuration and CI job.

**Check** — From a fresh clone, resolve every recorded source and package commit through the archival refs.

## 2. Establish upstream baselines

- [ ] Import authentic upstream history, including relevant Linux stable releases. Preserve original commits and tags.
- [ ] Identify candidate bases using vendor Git references, archive checksums, patch context and source comparisons. Treat version strings as clues.

**Check** — Each snapshot has a documented baseline with supporting evidence or an explicit unresolved status.

## 3. Analyze shared source

- [ ] Compare related snapshots against upstream and each other at the file, patch and changed-line levels. Check for upstream backports before attributing shared changes to a vendor.
- [ ] Start with OpenWrt patch series to test the method, MediaTek MT7621 devices to compare manufacturers and AVM releases to trace changes over time.

**Check** — Document the evidence and uncertainty for each proposed common ancestor. A shared chipset or directory name alone cannot establish ancestry.

## 4. Reconstruct source layers

- [ ] Preserve original vendor history where available. Otherwise replay supplied overlays and patches in their documented order.
- [ ] Separate chipset SDK, manufacturer platform and device changes where the evidence supports that split. Label inferred commits as synthetic and link their reconstruction recipes.
- [ ] Keep an independent snapshot when the parent is unknown. Record firmware succession and rebases in the catalogue without inventing Git merges.

**Check** — Every reconstructed parent has a documented rationale. Another maintainer can reproduce each reconstructed tree from pinned inputs.

## 5. Publish branches and release tags

- [ ] Stage the new refs alongside the archived histories. Use branches for evolving SDK, platform and device lines, and a separate `reconstructed/` namespace for inferred platforms.
- [ ] Create annotated release tags that identify the publication and component. Allow multiple tags to point to one commit when the source and ancestry coincide.
- [ ] Prefer restoring the original toolchain and dependencies. Put unavoidable minimal fixes on a separate `build/` branch and explain each change.

**Check** — Each release is discoverable by tag, each active line has a branch, and no release tag includes Atlas build fixes.

## 6. Verify every release

- [ ] Publish a permanent mapping from release, component and old commit to new commit, tag and tree ID.
- [ ] Compare each new release tree against the manifest from step 1. Verify package trees, configuration checksums and recorded omissions separately.
- [ ] Retain historical CI results with their original revisions. Rerun representative builds and record any restored, adapted or supplemental inputs.

**Check** — Require complete mapping coverage and zero unexplained differences in build inputs. Any published tree mismatch blocks the transition.

## 7. Transition the catalogue and CI

- [ ] Update release records, import scripts, verification tools, reports and CI to use the verified histories. Pin builds to exact commits.
- [ ] Update repository defaults and navigation. Stop appending imports to the ingestion-order branches.
- [ ] Document how to restore the previous catalogue revision and defaults using the archived refs.

**Check** — Run a fresh import through publication, verification and CI. Confirm that historical release links still resolve and that the new parent follows the documented source lineage.

## 8. Extend the migration to the other components

- [ ] Repeat steps 1–7 for BusyBox, iproute2 and U-Boot using each project’s own upstream history and release conventions.
- [ ] Record dependencies between components in the catalogue, citing the relevant code, build rule or test.

**Check** — All four repositories use source derivation for active history. Every original release association remains traceable, including those with unresolved ancestry.
