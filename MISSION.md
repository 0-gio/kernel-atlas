# Kernel Atlas

## Mission

Kernel Atlas turns vendor-published Linux source releases into a shared, traceable history of how device software differs from upstream and evolves across products. We want maintainers to be able to pick up a device years after its release, understand the changes it depends on, and decide which changes to carry forward when rebasing onto newer software.

**Every import should leave the next maintainer both the source and the means to recover how it got there.**

## Why compare devices?

A manufacturer may publish a single archive containing a kernel, drivers, utilities, a bootloader and build scripts. The archive captures one release. It rarely tells us which changes came from the chipset supplier, which the manufacturer added, or which have since reached upstream.

The [four-router proof of concept](https://github.com/0-gio/kernel-atlas-poc) illustrates two ways to investigate those questions.

- **Hold the SoC constant.** The D-Link DIR-853 A2, Keenetic Giga KN-1010 and Ubiquiti EdgeRouter X use the MediaTek MT7621 with Linux 3.10.14, 4.9.337 and 4.14.54 respectively. How did support for the same Ethernet controller change across those kernels?
- **Hold the upstream release constant.** The Giga and AVM FRITZ!Box 7590 both report Linux 4.9.337 on different chipsets. Comparing each against the same upstream release helps separate changes they share from those found in only one tree.

These comparisons give us leads. Establishing who introduced a change requires further evidence.

## Scope

We start with routers and design the catalogue for any Linux-based device. We prioritize current and historical releases that help explain a shared hardware platform, a change between firmware versions, or a dependency that matters for a rebase.

The [kernel-atlas](https://github.com/0-gio/kernel-atlas) repository holds the catalogue, import recipes, scripts and evidence connecting each release to its components. Four independent Git repositories hold the initial source histories.

| Project | What we want to understand |
| --- | --- |
| [Linux](https://github.com/0-gio/linux) | Kernel changes, drivers, device trees and board configurations |
| [BusyBox](https://github.com/0-gio/busybox) | Changes to embedded utilities and the features vendors enable |
| [iproute2](https://github.com/0-gio/iproute2) | How userspace networking tools interact with vendor kernel interfaces |
| [U-Boot](https://github.com/0-gio/u-boot) | Board initialization and the handoff to Linux, where sources are published |

We catalogue other components as we encounter them. We add a dedicated source history when it helps answer a concrete maintenance question. We preserve license notices and check redistribution terms for each component.

## How we preserve the evidence

1. **Start with the publication.** Record the manufacturer, device and hardware revision, firmware release, platform, source URL and archive checksum. Preserve original inputs where permitted. Record missing or unavailable material explicitly.
2. **Keep the vendor snapshot intact.** Import the published component before applying build fixes, cleanup or rebases. Keep those changes in separate commits. Retain every device and release association even when several releases contain an identical source tree.
3. **Explain the comparison.** Record the declared version, the upstream baseline we chose and the evidence for that choice. Mark reconstructed history as synthetic. A matching version number alone cannot establish the original fork point.
4. **Describe relationships precisely.** An archive can contain both Linux and iproute2. A claim that a particular iproute2 change requires a vendor kernel extension should point to the relevant code, build rule or test. Label inferred relationships and leave unresolved questions open.
5. **Keep the method recoverable.** Commit the recipe, scripts, patches and instructions before publishing an import. Record the full tooling commit in the import's `Atlas-Revision` Git trailer and the recipe path in `Atlas-Recipe`. Preserve referenced revisions. Document required tools and any manual steps so the procedure survives changes to CI.

Our standard for reproducibility is practical. Given the recorded inputs, another contributor should be able to recover the original procedure, rerun it and explain any differences. We use archive checksums and Git tree IDs to verify source contents. Recreating the same timestamp, signature or binary byte for byte is optional.

## How we measure progress

We report source reconstruction, compilation, emulated boot and hardware testing separately. A verified source import remains useful even when its original toolchain is unavailable. A successful build establishes that a particular configuration compiled and linked. Hardware support requires its own tests.

The long-term measure of success is a maintenance decision someone can defend. For a vendor change, can they find the original release, compare related implementations, identify dependent components and determine whether to keep it, adapt it, or use an upstream replacement? Kernel Atlas should make the evidence behind that decision available to the next person who asks.
