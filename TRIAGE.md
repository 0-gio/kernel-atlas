# AVM Linux build triage

**40 of the [60 previously failing checks](https://github.com/0-gio/kernel-atlas/blob/3400fd1a23d860f22a0d76b68b88e3d68fc62a23/RESULTS.md) now link.**
Of these, 23 used source files from their own publication and 17 also used
[additional AVM files](#additional-build-inputs). The other 20 still fail.
CI retried 48 checks. The other 12 retain their earlier failures because the missing inputs or toolchain were unchanged. Multiple releases can share a job.

## What changed

The fixes run in the temporary CI checkout. They restore headers and
Makefiles that pointed into AVM build directories, follow the vendor event
generator, and handle compiler differences in older ARM and MIPS code.
Earlier 4040 and 6690 jobs also benefited from rerunning the newer build
recipe. The source repositories and release records are unchanged.

Where the wrapper expects an external startup script, the build uses the
empty button list from `init_avm` and the PHY lists produced by
`init_cpmac` with no startup data. Those checks cannot validate board
button or Ethernet assignments. The Linux target is `vmlinux`. A successful
link says nothing about separate modules, boot or hardware functionality.

## Remaining failures

Each check appears once under its current blocker. The [results](RESULTS.md)
link to the individual jobs and [diagnostics](diagnostics.json) retain the
observed errors. An earlier error can hide other problems.

| Checks | Blocker | What would help |
| ---: | --- | --- |
| 5 | Linux 2.6.19 enables `CONFIG_UR8_DSL=y` but [the DSL Makefile](https://github.com/0-gio/linux/blob/b989cfe5fce6ab586c23109f5dc8d32ab704aec0/drivers/dsl/Makefile.26) contains only comments. | Recover the driver and its build rules. Disabling DSL would change the target. |
| 4 | The 7581 and 7582 kernels include `../../bcmdrivers/Kconfig.autogen`. | Locate the matching Broadcom SDK configuration or its generator. |
| 3 | The Realtek assembler paths use `mtlxc0`. | Use a compatible RLX toolchain and verify the selected CPU. |
| 3 | The 7390, 7520 B and DVB-C trees reference absent Fusiv, AIPC or ANTFS Kconfig files. | Recover the missing source directories for those releases. |
| 2 | The 3270 v3 and 7240 05.05 builds need `cpmac_product_conf.c`. | Recover the [generator inputs](https://github.com/0-gio/linux/blob/b5baa7743875f4f11ec175455b514b0dafc265a8/drivers/net/avm_cpmac/init_cpmac.pl), including `Generate/shell/read_config.pm` and board data. |
| 2 | The 7581 3.4.11 configuration requires `BCM_SCHED_RT_PERIOD`. | Find the release-specific scheduler settings. The chip ID alone cannot supply them. |
| 1 | The 7320 04.86 ATM driver references `ifx_mei_atm_showtime_check`. | Identify the matching MEI implementation and link configuration. |

## Additional build inputs

CI used additional files from two AVM releases in the checks below. All 17 checks linked successfully.
[build.sh](build.sh) pins each donor commit and verifies every downloaded
file against its Git blob ID. A successful link cannot establish that the
replacement matches the binary shipped by AVM.

- **Decoder.** All 14 Linux 2.6.13 checks and FRITZ!Box 04.06 reference
  a missing `fs/squashfs/lzma_decode.a`. CI compiled
  [LzmaDecode.c](https://github.com/0-gio/linux/blob/b5baa7743875f4f11ec175455b514b0dafc265a8/fs/squashfs/LzmaDecode.c)
  from the [3270 v3 05.05 release](releases/1ab6a3b7220e.json). All these
  trees use the same `include/linux/LzmaDecode.h` blob as the donor.
- **Kbuild include.** FRITZ!Box 04.40 also used [scripts/Makefile.lib](https://github.com/0-gio/linux/blob/cd8bece2b97aeba6083b1ca16e40483cf64687e6/scripts/Makefile.lib)
  from 04.49. The top-level Makefile and every other file in `scripts/`
  match across those two releases, including Git modes.
- **Shift helpers.** FRITZ!Box 03.87, 04.01 and 04.06 use the portable C
  implementations of `ashldi3`, `ashrdi3`, `lshrdi3` and their `gcclib.h`
  header from [04.49](https://github.com/0-gio/linux/tree/acca5e88c929b2537900c3eb091bb7531594fc1c/arch/arm/lib).
  Linux 2.6.13 carries its own copies. CI selects the MIPS word order
  before compiling them for MIPS.

| Publication | CI job | Additional source |
| --- | --- | --- |
| [fritzbox 04.29](releases/4f04782c263f.json) | [`4f04782c263f-0-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844813) | Decoder |
| [fritzbox 04.33](releases/1d8e3c2f9455.json) | [`1d8e3c2f9455-0-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844869) | Decoder |
| [fritzbox 04.40](releases/ac6fdbc257bd.json) | [`ac6fdbc257bd-0-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49559282682/job/152594390552) | Decoder and Kbuild include |
| [fritzbox 04.49](releases/7384211f7e0a.json) | [`7384211f7e0a-0-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590845014) | Decoder |
| [fritzbox 04.57](releases/078d28c614db.json) | [`078d28c614db-0-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844919) | Decoder |
| [fritzbox 04.67](releases/678e55412981.json) | [`678e55412981-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844946) | Decoder |
| [fritzbox 04.70](releases/19071552e7cd.json) | [`19071552e7cd-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844876) | Decoder |
| [fritzbox-7112 04.88](releases/cfff71dfc971.json) | [`cfff71dfc971-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844864) | Decoder |
| [fritzbox-7113 04.76](releases/aa0a170589f8.json) | [`aa0a170589f8-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590845185) | Decoder |
| [fritzbox-7141 04.15](releases/1ed22e863453.json) | [`1ed22e863453-2-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844830) | Decoder |
| [fritzbox-7141 04.30](releases/035ca0d4ee5d.json) | [`035ca0d4ee5d-0-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844933) | Decoder |
| [fritzbox-7170 04.76](releases/3e80f0057ba9.json) | [`3e80f0057ba9-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844927) | Decoder |
| [fritzbox-7170 04.80](releases/c25efb9a31d4.json) | [`0486f80f95a7-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844881) | Decoder |
| [fritzbox-7170 04.87](releases/b241d370b9ff.json) | [`b241d370b9ff-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844951) | Decoder |
| [fritzbox-7170-sl 04.76](releases/95e9a251b6e5.json) | [`3e80f0057ba9-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844927) | Decoder |
| [fritzbox-7170-sl 04.80](releases/0486f80f95a7.json) | [`0486f80f95a7-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49558282459/job/152590844881) | Decoder |
| [fritzbox 03.87](releases/be53405dc0eb.json) | [`be53405dc0eb-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49564193860/job/152611954204) | Shift helpers |
| [fritzbox 04.01](releases/90b4cf7a97ec.json) | [`90b4cf7a97ec-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49564193860/job/152611954207) | Shift helpers |
| [fritzbox 04.06](releases/437ed3f7e9b8.json) | [`437ed3f7e9b8-1-linux`](https://github.com/0-gio/kernel-atlas/actions/runs/49564193860/job/152611954568) | Shift helpers and decoder |
