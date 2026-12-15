# AVM compilation results

558 publications and 1746 source associations. The [full index](results.csv) links each snapshot to its CI job and build revision.

| Project | Associations | Distinct checks | Passed | Failed | Other |
| --- | ---: | ---: | ---: | ---: | ---: |
| busybox | 623 | 115 | 115 | 0 | 0 |
| iproute2 | 426 | 46 | 46 | 0 | 0 |
| linux | 696 | 411 | 351 | 60 | 0 |
| u-boot | 1 | 1 | 1 | 0 | 0 |

476 of 557 publications with sources passed every associated check. A publication can include secondary SDK or toolchain sources.

Identical inputs share a job. Each result refers to the latest recorded attempt for that task. See [build.sh](build.sh) at the recorded revision for configuration changes. Linux checks link vmlinux. Utility checks use the host compiler. A generic SDK or toolchain configuration only tests that source. These checks do not establish firmware contents, bootability or hardware support.

The CI script can omit standalone userspace programs from a kernel build, adapt compiler flags or disable obsolete host applets. The linked source snapshots preserve the vendor files before CI adjustments.

## Publication issues
- [fritzbox-6591-cable 08.26](releases/61723ece7ff4.json) — Truncated archive in host binutils. Selected components precede the damage.
- [fritzbox-7340 05.05](releases/fa43d5c42d0d.json) — Skipped truncated GPL/GPL-avmacllib.tar.gz. Separate kernel and utility archives are readable.
- [fritzbox-7620 08.51](releases/ee87fd364e7b.json) — Empty file on the vendor server

## Checks requiring follow-up

Diagnostics are selected log excerpts with temporary paths shortened. A diagnostic identifies an observed failure and may be one of several errors. The [saved excerpts](diagnostics.json) are keyed by GitHub job ID.

- [fritzbox 03.22](releases/3b934ff2c5ce.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49540521016/job/152528726200) · 3b934ff2c5ce-1-linux
  - `` include/asm/uaccess.h:117:5: error: lvalue required as left operand of assignment ``
- [fritzbox 03.65](releases/b2aea3cc7254.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49540521016/job/152528716912) · b2aea3cc7254-1-linux
  - `` include/asm/uaccess.h:133:7: error: lvalue required as left operand of assignment ``
- [fritzbox 03.87](releases/be53405dc0eb.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49538373873/job/152520734583) · be53405dc0eb-1-linux
  - `` realpath(drivers/atm/sangam_atm) failed, No such file or directory ``
- [fritzbox 04.01](releases/90b4cf7a97ec.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49538373873/job/152520734414) · 90b4cf7a97ec-1-linux
  - `` realpath(drivers/atm/sangam_atm) failed, No such file or directory ``
- [fritzbox 04.06](releases/437ed3f7e9b8.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49540521016/job/152528716952) · 437ed3f7e9b8-1-linux
  - `` make[6]: Makefile: No such file or directory ``
- [fritzbox 04.29](releases/4f04782c263f.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542577767/job/152535440865) · 4f04782c263f-0-linux
  - `` make[2]: *** No rule to make target 'fs/squashfs/lzma_decode.a', needed by 'fs/squashfs/squashfs.o'.  Stop. ``
- [fritzbox 04.33](releases/1d8e3c2f9455.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49541348593/job/152531130019) · 1d8e3c2f9455-0-linux
  - `` make[2]: *** No rule to make target 'fs/squashfs/lzma_decode.a', needed by 'fs/squashfs/squashfs.o'.  Stop. ``
- [fritzbox 04.40](releases/ac6fdbc257bd.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49538373873/job/152520735145) · ac6fdbc257bd-0-linux
  - `` scripts/Makefile.build:15: scripts/Makefile.lib: No such file or directory ``
- [fritzbox 04.49](releases/7384211f7e0a.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596146) · 7384211f7e0a-0-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox 04.57](releases/078d28c614db.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542577767/job/152535441228) · 078d28c614db-0-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox 04.67](releases/678e55412981.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596247) · 678e55412981-1-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox 04.70](releases/19071552e7cd.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596316) · 19071552e7cd-1-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox 04.76](releases/5307e486dc48.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983119) · 5307e486dc48-1-linux
  - `` scripts/Makefile.build:17: fusiv_src/Makefile: No such file or directory ``
- [fritzbox-3270 04.86](releases/21d493eba98f.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983186) · 99af726e38de-1-linux
  - `` scripts/Makefile.build:17: drivers/block/virtual_fat/Makefile: No such file or directory ``
- [fritzbox-3270 05.05](releases/26dfd2ea21fa.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596395) · 1ab6a3b7220e-3-linux
  - `` drivers/char/avm_new/avm_sammel.c:114:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox-3270-v3 04.87](releases/cb51f848ad8e.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983204) · cb51f848ad8e-1-linux
  - `` scripts/Makefile.build:17: drivers/block/virtual_fat/Makefile: No such file or directory ``
- [fritzbox-3370 06.55](releases/fe787c5e9bdb.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49531472753/job/152496683552) · fe787c5e9bdb-2-linux
  - `` include/linux/avm_event.h:95:116: error: 'enum _avm_event_id' declared inside parameter list [-Werror] ``
- [fritzbox-3390 06.55](releases/3b5492231cbf.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49531472753/job/152496683415) · 3b5492231cbf-3-linux
  - `` include/linux/avm_event.h:95:116: error: 'enum _avm_event_id' declared inside parameter list [-Werror] ``
- [fritzbox-4040 07.00](releases/ea84c5c5fd14.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534598967/job/152507902595) · ea84c5c5fd14-1-linux
  - `` assembler:3209: Error: .err encountered ``
- [fritzbox-4040 07.01](releases/7e770298b9b0.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534598967/job/152507902471) · 7e770298b9b0-1-linux
  - `` assembler:3209: Error: .err encountered ``
- [fritzbox-4040 07.10](releases/cee89167a513.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534544408/job/152507845064) · cee89167a513-1-linux
  - `` assembler:3213: Error: .err encountered ``
- [fritzbox-4040 07.12](releases/bfaf7d22366e.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534414909/job/152507767003) · bfaf7d22366e-1-linux
  - `` assembler:3213: Error: .err encountered ``
- [fritzbox-4040 07.14](releases/d08881439e21.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534414909/job/152507767092) · d08881439e21-1-linux
  - `` assembler:3213: Error: .err encountered ``
- [fritzbox-5490 06.51](releases/2143c8454d74.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49540521016/job/152528720353) · 2143c8454d74-3-linux
  - `` drivers/char/avm_new/avm_event_intern.h:64:31: error: field 'event_mask_registered' has incomplete type ``
- [fritzbox-5690 08.50](releases/62e06db844f2.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49531472753/job/152496683217) · 62e06db844f2-1-linux
  - `` arch/mips/kernel/genex.S:265: Error: unrecognized opcode `mtlxc0 $26,$24' ``
- [fritzbox-5690 08.51](releases/b764e4df8758.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49531472753/job/152496683231) · 3e4bd4963593-1-linux
  - `` arch/mips/kernel/genex.S:265: Error: unrecognized opcode `mtlxc0 $26,$24' ``
- [fritzbox-5690-pro 08.25](releases/d9f0a213aae0.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533599177) · d9f0a213aae0-1-linux
  - `` arch/mips/kernel/genex.S:170: Error: unrecognized opcode `mtlxc0 $26,$24' ``
- [fritzbox-6360 04.91](releases/303d5f57eb08.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49536576461/job/152515580302) · 303d5f57eb08-2-linux
  - `` scripts/Makefile.build:41: drivers/net/nlaudio/Makefile: No such file or directory ``
- [fritzbox-6591-cable 07.04](releases/735640325c4b.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49534544408/job/152507844870) · 735640325c4b-1-linux
  - `` do_mounts_initrd.c:(.text+0x0): multiple definition of `nop_flush_icache_all' ``
- [fritzbox-6591-cable 07.29](releases/aed9b2339bb5.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49532913089/job/152502284272) · 1615a39b0792-2-linux
  - `` arch/arm/mach-avalanche/ti_generic/avalanche_generic_setup.c:37:10: fatal error: asm/arch/update_tag.h: No such file or directory ``
- [fritzbox-6591-cable 07.50](releases/d48b5f0106ca.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49532665160/job/152502210714) · 38f145788ae6-2-linux
  - `` scripts/Makefile.headersinst:64: *** Missing generated UAPI file ./drivers/char/avm_new/include/uapi/avm/event/gen-types.h.  Stop. ``
- [fritzbox-6591-cable 07.56](releases/6d1a514e2a30.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49532509696/job/152500568489) · 1cd73d469492-2-linux
  - `` scripts/Makefile.headersinst:64: *** Missing generated UAPI file ./drivers/char/avm_new/include/uapi/avm/event/gen-types.h.  Stop. ``
- [fritzbox-7112 04.88](releases/cfff71dfc971.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596594) · cfff71dfc971-1-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox-7113 04.76](releases/aa0a170589f8.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542577767/job/152535440885) · aa0a170589f8-1-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox-7141 04.15](releases/1ed22e863453.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542577767/job/152535441011) · 1ed22e863453-2-linux
  - `` make[2]: *** No rule to make target 'fs/squashfs/lzma_decode.a', needed by 'fs/squashfs/squashfs.o'.  Stop. ``
- [fritzbox-7141 04.30](releases/035ca0d4ee5d.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542577767/job/152535440857) · 035ca0d4ee5d-0-linux
  - `` make[2]: *** No rule to make target 'fs/squashfs/lzma_decode.a', needed by 'fs/squashfs/squashfs.o'.  Stop. ``
- [fritzbox-7170 04.76](releases/3e80f0057ba9.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596253) · 3e80f0057ba9-1-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox-7170 04.80](releases/c25efb9a31d4.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596422) · 0486f80f95a7-1-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox-7170 04.87](releases/b241d370b9ff.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596328) · b241d370b9ff-1-linux
  - `` drivers/char/avm_new/avm_sammel.c:109:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox-7240 05.05](releases/6bb9c47450ed.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596288) · 6bb9c47450ed-3-linux
  - `` drivers/char/avm_new/avm_sammel.c:114:19: error: 'AVM_NEW_HWREV_LIST' undeclared (first use in this function) ``
- [fritzbox-7270 04.80](releases/bfeeb3ce86aa.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983109) · bfeeb3ce86aa-1-linux
  - `` scripts/Makefile.build:17: drivers/block/virtual_fat/Makefile: No such file or directory ``
- [fritzbox-7320 04.86](releases/e079cc10e1c5.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49538373873/job/152520734600) · e079cc10e1c5-2-linux
  - `` scripts/Makefile.build:41: drivers/net/nlaudio/Makefile: No such file or directory ``
- [fritzbox-7320 05.20](releases/c433cd0fb0db.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49542041514/job/152533596277) · ac33e051777e-4-linux
  - `` scripts/Makefile.build:44: drivers/char/echo_lib_ubik2/Makefile: No such file or directory ``
- [fritzbox-7320 05.20](releases/c433cd0fb0db.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49536520611/job/152515513943) · c433cd0fb0db-5-linux
  - `` arch/mips/mach-infineon/ar9/ar9_avm_fritz_box.c:234:26: error: 'IFX_GPIO_USB_VBUS1' undeclared here (not in a function) ``
- [fritzbox-7360-v2 06.50](releases/c6467b5f0de2.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49540521016/job/152528720585) · c6467b5f0de2-2-linux
  - `` drivers/char/avm_new/avm_event_intern.h:64:31: error: field 'event_mask_registered' has incomplete type ``
- [fritzbox-7362-sl 06.50](releases/cf48af8ce404.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49540521016/job/152528720342) · cf48af8ce404-2-linux
  - `` drivers/char/avm_new/avm_event_intern.h:64:31: error: field 'event_mask_registered' has incomplete type ``
- [fritzbox-7390 04.84](releases/e0d30b7aeb31.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49536520611/job/152515514227) · e0d30b7aeb31-1-linux
  - `` arch/mips/Kconfig:1027: can't open file "fusiv_src/kernel/Kconfig" ``
- [fritzbox-7520-B 08.25](releases/348febcc7341.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49525219894/job/152475002003) · 348febcc7341-4-linux
  - `` drivers/char/Kconfig:623: can't open file "drivers/char/aipc/Kconfig" ``
- [fritzbox-7530-ax 07.56](releases/f16fac9bfd64.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49535371004/job/152511992767) · d721b117a053-2-linux
  - `` arch/arm/avm_enh/avm_gpio.c:54: undefined reference to `bcm_gpio_spinlock' ``
- [fritzbox-7530-ax 07.80](releases/f5ce5a30b75c.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49535371004/job/152511996056) · 9d6e04236848-2-linux
  - `` arch/arm/avm_enh/avm_gpio.c:54: undefined reference to `bcm_gpio_spinlock' ``
- [fritzbox-7530-ax 08.00](releases/9c53110b9ea3.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49535371004/job/152511996184) · 9c53110b9ea3-2-linux
  - `` make[2]: *** No rule to make target 'brcm_sdk/shared/opensource/boardparms/bcm963xx/pinmux_table_.o', needed by 'brcm_sdk/shared/opensource/boardparms/bcm963xx/built-in.a'.  Stop. ``
- [fritzbox-7570 04.78](releases/d77297a413bc.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983114) · d77297a413bc-1-linux
  - `` scripts/Makefile.build:17: fusiv_src/Makefile: No such file or directory ``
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
- [fritzwlan-repeater-ng 04.87](releases/d9e51f648e78.json) · linux · [failure](https://github.com/0-gio/kernel-atlas/actions/runs/49543013443/job/152536983386) · d9e51f648e78-1-linux
  - `` scripts/Makefile.build:17: fusiv_src/Makefile: No such file or directory ``
