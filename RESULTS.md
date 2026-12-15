# Component compilation results

645 publications and 2107 source associations. The [full index](results.csv) links each snapshot to its CI job and build revision.

| Project | Associations | Distinct checks | Passed | Failed | Other |
| --- | ---: | ---: | ---: | ---: | ---: |
| busybox | 693 | 148 | 145 | 3 | 0 |
| iproute2 | 517 | 76 | 75 | 1 | 0 |
| linux | 810 | 484 | 452 | 32 | 0 |
| u-boot | 87 | 47 | 23 | 24 | 0 |

574 of 644 publications with sources passed every associated check. A publication can include secondary SDK or toolchain sources.

Identical inputs share a job. Each result refers to the latest recorded attempt for that task. See [build.sh](build.sh) at the recorded revision for configuration changes. Linux checks link vmlinux. Utility checks use the host compiler. A generic SDK or toolchain configuration only tests that source. These checks do not establish firmware contents, bootability or hardware support.

The CI script can omit standalone userspace programs from a kernel build, adapt compiler flags or disable obsolete host applets. The linked source snapshots preserve the vendor files before CI adjustments.

See the [Linux triage](TRIAGE.md) for known gaps, including the [additional inputs for early kernels](TRIAGE.md#additional-build-inputs).

## Publication issues
- [ASUS RT-AX1800S 3.0.0.4.388_33965](releases/f53149402788.json) — ASUS download contains MT798x sources. The MT7981 build does not verify the listed MT7621 board.
- [TP-Link Deco X73-DSL X73-DSL_GPL.tar.gz](releases/fef168640615.json) — Incomplete X73-DSL publication. All bytes after offset 24408064 are zero. Only complete entries before the damaged tar header were recovered.
- [TP-Link Festa FR205 fr205un_gpl.tar.gz](releases/a1f54fa28a95.json) — The vendor patches assume a modified MediaTek base. Linux is the pristine base candidate. The packages branch preserves the vendor target files. CI checks patch application before compilation.
- [TP-Link Omada ER605 v1 er605_gpl.tar.gz](releases/f0c07ac2f254.json) — The vendor patches assume a modified MediaTek base. Linux is the pristine base candidate. The packages branch preserves the vendor target files. CI checks patch application before compilation.
- [TP-Link Omada ER605 v2 er605v2_gpl.tar.gz](releases/da09582d3d97.json) — The vendor patches assume a modified MediaTek base. Linux is the pristine base candidate. The packages branch preserves the vendor target files. CI checks patch application before compilation.
- [fritzbox-6591-cable 08.26](releases/61723ece7ff4.json) — Truncated archive in host binutils. Selected components precede the damage.
- [fritzbox-7340 05.05](releases/fa43d5c42d0d.json) — Skipped truncated GPL/GPL-avmacllib.tar.gz. Separate kernel and utility archives are readable.
- [fritzbox-7620 08.51](releases/ee87fd364e7b.json) — Empty file on the vendor server

## Checks requiring follow-up

Diagnostics are selected log excerpts with temporary paths shortened. A diagnostic identifies an observed failure and may be one of several errors. The [saved excerpts](diagnostics.json) are keyed by GitHub job ID.

- [ASUS 4G-AX56 3.0.0.4.382_45718](releases/860ab4a67f6d.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628131704/job/152841627036) · c0af0f9a7d75-3-u-boot
  - `` /tmp/tmp.hWrGTulPs0/src/include/config.h:6:10: fatal error: asm/config.h: No such file or directory ``
- [ASUS DSL-AC87VG 1.05.18_build305](releases/32d2109f11c0.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628131704/job/152841631297) · 32d2109f11c0-4-linux
  - `` make[1]: *** symlinks: No such file or directory.  Stop. ``
- [ASUS DSL-AC88U (Annex A) 1.10.06_Build591](releases/7aeb0ed10432.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628131704/job/152841630748) · 7aeb0ed10432-4-linux
  - `` make[1]: *** symlinks: No such file or directory.  Stop. ``
- [ASUS Lyra 3.0.0.4.384.46249](releases/e4ce664f6639.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843624220) · 68992e5d3a6b-3-u-boot
  - `` board.c:26:20: fatal error: malloc.h: No such file or directory ``
- [ASUS Lyra 3.0.0.4.384.46249](releases/e4ce664f6639.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49625574518/job/152832362239) · c3ba07f8abfd-4-u-boot
  - `` cmd_bootqca.c:371:48: error: 'CFG_KERN_ADDR' undeclared (first use in this function) ``
- [ASUS Lyra Voice 3.0.0.4.384_48250](releases/ccb7fee6fbb9.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628131704/job/152841626921) · ccb7fee6fbb9-4-u-boot
  - `` cmd_bootqca.c:371:48: error: 'CFG_KERN_ADDR' undeclared (first use in this function) ``
- [ASUS RT-AC1300UHP 3.0.0.4.382.52243](releases/75f246f9fc04.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49625574518/job/152832363082) · 68992e5d3a6b-4-u-boot
  - `` cmd_bootqca.c:370:48: error: 'CFG_KERN_ADDR' undeclared (first use in this function) ``
- [ASUS RT-AC65U 3.0.0.4.382.50135](releases/2670efb2e79a.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49629950067/job/152848161589) · 2670efb2e79a-3-u-boot
  - `` board.c:2646:32: error: 'CFG_BOOTSTAGE1_SIZE' undeclared (first use in this function) ``
- [ASUS RT-AC85U 3.0.0.4.382.52072](releases/0b11f3b46387.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49629950067/job/152848161580) · 0b11f3b46387-3-u-boot
  - `` board.c:2656:32: error: 'CFG_BOOTSTAGE1_SIZE' undeclared (first use in this function) ``
- [ASUS RT-AX1800U 3.0.0.4.386_69086](releases/db408082781d.json) · busybox · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628131704/job/152841627076) · db408082781d-1-busybox
  - `` applets/../include/applets.h:68:32: error: 'BB_DIR_USR_BIN' undeclared here (not in a function) ``
- [ASUS RT-AX1800U 3.0.0.4.386_69086](releases/db408082781d.json) · busybox · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628131704/job/152841626945) · db408082781d-2-busybox
  - `` make[1]: *** [/tmp/tmp.o9akXiSpMK/src/scripts/kconfig/Makefile:82: defconfig] Error 1 ``
- [ASUS RT-AX89X rev Bx 3.0.0.4.388_33812](releases/d668954dcc33.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49629950067/job/152848166504) · d668954dcc33-3-u-boot
  - `` cmd_bootm.c:754:32: error: 'local_args' undeclared (first use in this function) ``
- [ASUS RT-AX89X rev Bx 3.0.0.4.388_33812](releases/d668954dcc33.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49629950067/job/152848166672) · d668954dcc33-4-u-boot
  - `` make[1]: *** No rule to make target 'arch/arm/dts/ipq807x.dtb.comb.o', needed by 'arch/arm/dts/dtbtable.S'.  Stop. ``
- [Buffalo WBMR-HP-G300H gpl_wbmr-hp-g300h_174.tar.bz2](releases/6c8b9ae8f9e6.json) · iproute2 · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49634871886/job/152865770348) · 6c8b9ae8f9e6-1-iproute2
  - `` /usr/include/linux/in6.h:33:8: error: redefinition of 'struct in6_addr' ``
- [Buffalo WSR-1166DHP gpl_wsr-1166dhp_1.08.tar.gz](releases/15d7d67d9897.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49633056044/job/152859282917) · 15d7d67d9897-2-linux
  - `` net/bridge/br_ioctl.c:27:33: error: 'struct net_bridge_port' has no member named 'allowMacList' ``
- [Buffalo WXR-5950AX12 v1 gpl_wxr-6000-series_v3.54.tar.xz](releases/f66801974a95.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843619708) · f66801974a95-5-u-boot
  - `` arch/arm/dts/ipq807x-soc.dtsi:15:43: fatal error: dt-bindings/qcom/gpio-ipq807x.h: No such file or directory ``
- [MikroTik 750GL (RB750GL), hAP ac 2 (RBD52G-5HacD2HnD-TC), Audience (RBD25G-5HPacQD2HPnD), Chateau LTE12 (RBD53G-5HacD2HnD-TC &EG12-EA), hAP ac 3 (RBD53iG-5HacD2HnD), hAP ac 3 LTE6 (RBD53GR-5HacD2HnD &R11e-LTE6), hEX (RB750Gr2), RB962UiGS-5HacT2HnT (hAP ac) Linux 5.6.3](releases/d712422b5255.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49625574518/job/152832362361) · d712422b5255-0-linux
  - `` make[2]: *** No rule to make target 'arch/mips/kernel/entry.o', needed by 'arch/mips/kernel/built-in.a'. ``
- [MikroTik 750GL (RB750GL), hAP ac 2 (RBD52G-5HacD2HnD-TC), Audience (RBD25G-5HPacQD2HPnD), Chateau LTE12 (RBD53G-5HacD2HnD-TC &EG12-EA), hAP ac 3 (RBD53iG-5HacD2HnD), hAP ac 3 LTE6 (RBD53GR-5HacD2HnD &R11e-LTE6), hEX (RB750Gr2), RB962UiGS-5HacT2HnT (hAP ac) Linux 5.6.3](releases/d712422b5255.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49625574518/job/152832365975) · d712422b5255-1-linux
  - `` make[1]: *** No rule to make target 'arch/arm/vfp/entry.o', needed by 'arch/arm/vfp/built-in.a'. ``
- [NETGEAR Orbi RBR20 dfa9f63a1cfa23f30963c7ac679904a1d91efa9f](releases/8a7e344dc8fe.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835511646) · 8a7e344dc8fe-4-u-boot
  - `` cmd_bootqca.c:54:8: error: unknown type name 'board_ipq40xx_params_t' ``
- [NETGEAR Orbi RBR40 1d059529bcdc6dda08c147bbb01d253c24e9268c](releases/5c2bedb2057d.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49632912409/job/152858668489) · 5c2bedb2057d-2-linux
  - `` /tmp/tmp.InwlKJewMx/src/block/partitions/efi.c:720: undefined reference to `mmc_dni_art_read_boot_part' ``
- [NETGEAR Orbi RBR40 1d059529bcdc6dda08c147bbb01d253c24e9268c](releases/5c2bedb2057d.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835508540) · 5c2bedb2057d-4-u-boot
  - `` cmd_bootqca.c:51:8: error: unknown type name 'board_ipq40xx_params_t' ``
- [NETGEAR Orbi RBR50 c716e1336349acaa620f0581667892e54e5117f1](releases/7f7460261108.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835508522) · 7f7460261108-4-u-boot
  - `` cmd_bootqca.c:48:8: error: unknown type name 'board_ipq40xx_params_t' ``
- [TP-Link Archer AX23 v1 Archer_AX23v1_GPL.tar.gz](releases/e3a6e66b647c.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843623925) · e3a6e66b647c-1-u-boot
  - `` /tmp/tmp.ymVI0h6cAN/src/include/configs/rt2880.h:41:28: fatal error: ../../autoconf.h: No such file or directory ``
- [TP-Link Archer AX72 GPL_AX72v1.tar.gz](releases/9c719beb9673.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843624374) · 9c719beb9673-1-u-boot
  - `` arch/arm/dts/ipq5018-soc.dtsi:15:43: fatal error: dt-bindings/qcom/gpio-ipq5018.h: No such file or directory ``
- [TP-Link Archer AX72 Pro GPL_AX72Pro.tar.gz](releases/bc6341ab66ad.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843619512) · bc6341ab66ad-1-u-boot
  - `` board/qca/arm/common/cmd_bootqca.c:768:38: error: 'CONFIG_WAN_ORANGE_LED' undeclared here (not in a function) ``
- [TP-Link Archer C5 v1.20 ArcherC5v1.20_un_gpl_new.tar.bz2](releases/8e36d3d6a084.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843619356) · 8e36d3d6a084-8-u-boot
  - `` main.c:39:22: fatal error: recovery.h: No such file or directory ``
- [TP-Link Archer C58HP v1.x c58hp_gpl.tar.bz2](releases/8287f65606b6.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49632912409/job/152858668688) · 8287f65606b6-0-linux
  - `` net/core/skbuff_recycle.c:10:28: fatal error: skbuff_recycle.h: No such file or directory ``
- [TP-Link Archer C7 v2.x ArcherC7v2_un_gpl.zip](releases/ee744a34c250.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843619520) · ee744a34c250-9-u-boot
  - `` main.c:39:22: fatal error: recovery.h: No such file or directory ``
- [TP-Link Archer D7 v1.x, Archer D7b v1.x GPL_ArcherSeries.tar.gz](releases/353355fbd08d.json) · busybox · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49632912409/job/152858668637) · 353355fbd08d-1-busybox
  - `` wget.c:(.text.wget_main+0xae5): undefined reference to `SSLv3_client_method' ``
- [TP-Link Archer D7 v1.x, Archer D7b v1.x GPL_ArcherSeries.tar.gz](releases/353355fbd08d.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49632912409/job/152858668487) · 353355fbd08d-9-linux
  - `` Period over which RT task cpu usage is measured (in us) (BCM_SCHED_RT_PERIOD) [] (NEW) aborted! ``
- [TP-Link Archer D7 v1.x, Archer D7b v1.x GPL_ArcherSeries.tar.gz](releases/353355fbd08d.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49629950067/job/152848161672) · 353355fbd08d-11-u-boot
  - `` main.c:(.text+0xac8): undefined reference to `athrs17_enable_allmac' ``
- [TP-Link Archer VR200 ArcherVR200_GPL.tar.gz](releases/9b968a5a4612.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49631652893/job/152854195617) · 9b968a5a4612-5-u-boot
  - `` make[1]: *** arch/mips/cpu/qemu-mips/: No such file or directory.  Stop. ``
- [TP-Link Archer VR200v ArcherVR200v_GPL.tar.bz2](releases/df9c6af3db80.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49631652893/job/152854195530) · df9c6af3db80-5-u-boot
  - `` make[1]: *** arch/mips/cpu/qemu-mips/: No such file or directory.  Stop. ``
- [TP-Link Deco X73-DSL X73-DSL_GPL.tar.gz](releases/fef168640615.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835512673) · fef168640615-0-linux
  - `` make: *** No rule to make target 'arch/arm64/Makefile'.  Stop. ``
- [TP-Link Deco X80-5G v1 X80-5G.tar](releases/e9a1eeaa54d9.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628687811/job/152843619412) · e9a1eeaa54d9-1-u-boot
  - `` arch/arm/dts/ipq807x-soc.dtsi:15:43: fatal error: dt-bindings/qcom/gpio-ipq807x.h: No such file or directory ``
- [TP-Link Festa FR205 fr205un_gpl.tar.gz](releases/a1f54fa28a95.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835512154) · a1f54fa28a95-0-linux
  - `` error: package/generic/patches-3.10.108/400-mtd-patches.patch needs a different MediaTek base ``
- [TP-Link Omada ER605 v1 er605_gpl.tar.gz](releases/f0c07ac2f254.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835512438) · f0c07ac2f254-0-linux
  - `` error: package/generic/patches-3.10.108/400-mtd-patches.patch needs a different MediaTek base ``
- [TP-Link Omada ER605 v2 er605v2_gpl.tar.gz](releases/da09582d3d97.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835512469) · da09582d3d97-0-linux
  - `` error: package/generic/patches-3.10.108/400-mtd-patches.patch needs a different MediaTek base ``
- [TP-Link TD-W8970 v1 GPL_TD-W8970.tar.gz](releases/b31ce43e8ba2.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49628131704/job/152841626954) · 904ba492dada-5-u-boot
  - `` make[1]: *** arch/mips/cpu/qemu-mips/: No such file or directory.  Stop. ``
- [TP-Link TD-W9980 v1.x GPL_TD-W9980.tar.gz](releases/4f98031d446c.json) · u-boot · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49626414438/job/152835508144) · 4f98031d446c-5-u-boot
  - `` make[1]: *** arch/mips/cpu/qemu-mips/: No such file or directory.  Stop. ``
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
