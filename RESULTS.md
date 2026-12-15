# AVM compilation results

558 publications and 1746 source associations. The [full index](results.csv) links each snapshot to its CI job and build revision.

| Project | Associations | Distinct checks | Passed | Failed | Other |
| --- | ---: | ---: | ---: | ---: | ---: |
| busybox | 623 | 115 | 115 | 0 | 0 |
| iproute2 | 426 | 46 | 46 | 0 | 0 |
| linux | 696 | 411 | 391 | 20 | 0 |
| u-boot | 1 | 1 | 1 | 0 | 0 |

526 of 557 publications with sources passed every associated check. A publication can include secondary SDK or toolchain sources.

Identical inputs share a job. Each result refers to the latest recorded attempt for that task. See [build.sh](build.sh) at the recorded revision for configuration changes. Linux checks link vmlinux. Utility checks use the host compiler. A generic SDK or toolchain configuration only tests that source. These checks do not establish firmware contents, bootability or hardware support.

The CI script can omit standalone userspace programs from a kernel build, adapt compiler flags or disable obsolete host applets. The linked source snapshots preserve the vendor files before CI adjustments.

See the [Linux triage](TRIAGE.md) for known gaps, including the [additional inputs for early kernels](TRIAGE.md#additional-build-inputs).

## Publication issues
- [fritzbox-6591-cable 08.26](releases/61723ece7ff4.json) — Truncated archive in host binutils. Selected components precede the damage.
- [fritzbox-7340 05.05](releases/fa43d5c42d0d.json) — Skipped truncated GPL/GPL-avmacllib.tar.gz. Separate kernel and utility archives are readable.
- [fritzbox-7620 08.51](releases/ee87fd364e7b.json) — Empty file on the vendor server

## Checks requiring follow-up

Diagnostics are selected log excerpts with temporary paths shortened. A diagnostic identifies an observed failure and may be one of several errors. The [saved excerpts](diagnostics.json) are keyed by GitHub job ID.

- [fritzbox 04.76](releases/5307e486dc48.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49559282682/job/152594390380) · 5307e486dc48-1-linux
  - `` mips-linux-ld: cannot find drivers/dsl/built-in.o: No such file or directory ``
- [fritzbox-3270 04.86](releases/21d493eba98f.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49559282682/job/152594390615) · 99af726e38de-1-linux
  - `` mips-linux-ld: cannot find drivers/dsl/built-in.o: No such file or directory ``
- [fritzbox-3270 05.05](releases/26dfd2ea21fa.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49557756575/job/152588920584) · 1ab6a3b7220e-3-linux
  - `` make[3]: *** No rule to make target 'drivers/net/avm_cpmac/cpmac_product_conf.o', needed by 'drivers/net/avm_cpmac/avm_cpmac.o'.  Stop. ``
- [fritzbox-3270-v3 04.87](releases/cb51f848ad8e.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49559282682/job/152594390463) · cb51f848ad8e-1-linux
  - `` mips-linux-ld: cannot find drivers/dsl/built-in.o: No such file or directory ``
- [fritzbox-5690 08.50](releases/62e06db844f2.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49531472753/job/152496683217) · 62e06db844f2-1-linux
  - `` arch/mips/kernel/genex.S:265: Error: unrecognized opcode `mtlxc0 $26,$24' ``
- [fritzbox-5690 08.51](releases/b764e4df8758.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49531472753/job/152496683231) · 3e4bd4963593-1-linux
  - `` arch/mips/kernel/genex.S:265: Error: unrecognized opcode `mtlxc0 $26,$24' ``
- [fritzbox-5690-pro 08.25](releases/d9f0a213aae0.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533599177) · d9f0a213aae0-1-linux
  - `` arch/mips/kernel/genex.S:170: Error: unrecognized opcode `mtlxc0 $26,$24' ``
- [fritzbox-7240 05.05](releases/6bb9c47450ed.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49557494616/job/152587991026) · 6bb9c47450ed-3-linux
  - `` make[3]: *** No rule to make target 'drivers/net/avm_cpmac/cpmac_product_conf.o', needed by 'drivers/net/avm_cpmac/avm_cpmac.o'.  Stop. ``
- [fritzbox-7270 04.80](releases/bfeeb3ce86aa.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49559282682/job/152594390952) · bfeeb3ce86aa-1-linux
  - `` mips-linux-ld: cannot find drivers/dsl/built-in.o: No such file or directory ``
- [fritzbox-7320 04.86](releases/e079cc10e1c5.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49556937213/job/152586026694) · e079cc10e1c5-2-linux
  - `` drivers/atm/ifxmips_atm/ifxmips_atm_core.c:(.devinit.text+0x25ac): undefined reference to `ifx_mei_atm_showtime_check' ``
- [fritzbox-7390 04.84](releases/e0d30b7aeb31.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49536520611/job/152515514227) · e0d30b7aeb31-1-linux
  - `` arch/mips/Kconfig:1027: can't open file "fusiv_src/kernel/Kconfig" ``
- [fritzbox-7520-B 08.25](releases/348febcc7341.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49525219894/job/152475002003) · 348febcc7341-4-linux
  - `` drivers/char/Kconfig:623: can't open file "drivers/char/aipc/Kconfig" ``
- [fritzbox-7581 06.83](releases/3c03c4f84656.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983156) · 3c03c4f84656-6-linux
  - `` Period over which RT task cpu usage is measured (in us) (BCM_SCHED_RT_PERIOD) [] (NEW) aborted! ``
- [fritzbox-7581 06.85](releases/497be8f8a794.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983013) · 497be8f8a794-6-linux
  - `` Period over which RT task cpu usage is measured (in us) (BCM_SCHED_RT_PERIOD) [] (NEW) aborted! ``
- [fritzbox-7581 07.01](releases/67acfce964fc.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534598967/job/152507902452) · 67acfce964fc-1-linux
  - `` Kconfig.bcm:1367: can't open file "../../bcmdrivers/Kconfig.autogen" ``
- [fritzbox-7581 07.13](releases/223f5704de67.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534414909/job/152507766862) · 223f5704de67-1-linux
  - `` Kconfig.bcm:1367: can't open file "../../bcmdrivers/Kconfig.autogen" ``
- [fritzbox-7581 07.18](releases/2da218376948.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49535371004/job/152511997903) · 2da218376948-1-linux
  - `` Kconfig.bcm:1367: can't open file "../../bcmdrivers/Kconfig.autogen" ``
- [fritzbox-7582 07.15](releases/6531492e4fa6.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49535371004/job/152511992566) · 6531492e4fa6-1-linux
  - `` Kconfig.bcm:1367: can't open file "../../bcmdrivers/Kconfig.autogen" ``
- [fritzwlan-repeater-dvb-c 07.04](releases/942d696ac841.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596777) · 942d696ac841-1-linux
  - `` fs/Kconfig:111: can't open file "fs/antfs/Kconfig" ``
- [fritzwlan-repeater-ng 04.87](releases/d9e51f648e78.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49559282682/job/152594390506) · d9e51f648e78-1-linux
  - `` : cannot find drivers/dsl/built-in.o: No such file or directory ``
