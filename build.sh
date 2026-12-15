#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$PWD
IFS=- read -r id i project <<< "$1"
record=$root/releases/$id.json
source_info=$(jq -ce ".components[$i]" "$record")
get() { jq -r ".$1" <<<"$source_info"; }
test "$(get project)" = "$project"
jq '{model,version,url,sha256}' "$record"
echo "$source_info"
work=$(mktemp -d)
cd "$work"
checkout() {
    git init -q "$1"
    git -C "$1" fetch -q --depth=1 "https://github.com/0-gio/$project.git" "$2"
    test "$(git -C "$1" rev-parse 'FETCH_HEAD^{tree}')" = "$3"
    git -C "$1" checkout -q --detach FETCH_HEAD
}
checkout src "$(get commit)" "$(get tree)"
if [[ $(get package) != null ]]; then
    checkout package "$(get package_commit)" "$(get package)"
    if [[ $(get linked_files) != null ]]; then
        # The SDK links outside the kernel root. Restore only matched files.
        git -C package ls-files -z | while IFS= read -r -d '' name; do
            test -L "src/$name"
            cp --remove-destination "package/$name" "src/$name"
        done
    elif [[ $(get overlay) == 3.10.108 ]]; then
        for layer in generic ramips; do
            cp -a "package/$layer/files-3.10.108/." src/
        done
        for patchfile in package/{generic,ramips}/patches-3.10.108/*.patch; do
            echo "Applying $patchfile"
            if ! patch -d src -p1 --batch --forward < "$patchfile"; then
                echo "error: $patchfile needs a different MediaTek base"
                exit 1
            fi
        done
    else
    while read -r patchfile flags || [[ -n "$patchfile" ]]; do
        [[ -z "$patchfile" || "$patchfile" == \#* ]] && continue
        [[ "$patchfile" != */* && -z "$flags" ]] || exit 1
        if [[ "$patchfile" == 0006-avm-telnetd.patch || "$patchfile" == 0005-udhcpc-when-*.patch ]]; then
            # One line of surrounding comments differs in these backports.
            patch -d src -p1 --batch --forward --fuzz=1 < "package/$patchfile"
        else
            git -C src apply --whitespace=nowarn "../package/$patchfile"
        fi
    done < package/series
    fi
fi
cd src
if [[ $(jq -r .vendor "$record") != null ]]; then
    # Vendor tarballs can include a completed build. Require a fresh link.
    case "$project" in
        linux) rm -f vmlinux .tmp_vmlinux* System.map ;;
        u-boot)
            rm -f u-boot
            if [[ $(get tree) == a24c30e* || $(get tree) == 3da9cbb* ]]; then
                # The included mkimage objects were built on an i386 host.
                rm -f tools/*.o tools/mkimage
            fi ;;
        busybox) rm -f busybox busybox_unstripped ;;
        iproute2)
            rm -f ip/ip tc/tc
            find . -type f \( -name '*.o' -o -name '*.a' \) -delete ;;
    esac
fi
config() {
    local hash
    hash=$(jq -r --arg pattern "$1" '[.configs | to_entries[] | select(.key|test($pattern;"i")) | .value] | unique | if length==1 then .[0] else empty end' "$record")
    [[ -n "$hash" ]] || return 1
    echo "$hash  $root/configs/$hash" | sha256sum -c -
    cp "$root/configs/$hash" .config
}
install_compiler() {
    cd ..
    tool=x86_64-gcc-$gcc-nolibc-$target.tar.xz
    for host in cdn.kernel.org www.kernel.org mirrors.edge.kernel.org; do
        if curl -fsSL --retry 1 --connect-timeout 15 "https://$host/pub/tools/crosstool/files/bin/x86_64/$gcc/$tool" -o "$tool"; then break; fi
    done
    grep -F "  $tool" "$root/gcc.sha256" | sha256sum -c -
    tar xf "$tool"
    export PATH="$work/gcc-$gcc-nolibc/$target/bin:$PATH"
    cd src
}
legacy_mpfr() {
    curl -fsSL --retry 4 --retry-all-errors --connect-timeout 20 https://archive.debian.org/debian/pool/main/m/mpfr4/libmpfr4_3.1.5-1_amd64.deb -o ../mpfr.deb
    echo "95730a4709b898ffaf677f9b3ab6f6ebef5a96866589a8cf5f775448b3413a98  ../mpfr.deb" | sha256sum -c -
    dpkg-deb -x ../mpfr.deb ../tools
    export LD_LIBRARY_PATH="$work/tools/usr/lib/x86_64-linux-gnu"
}
jobs=$(nproc)
case "$project" in
u-boot)
    board=$(get profile)
    case "$board" in
        null|qemu_mips_config) board=qemu_mips_config; target=mips-linux ;;
        ipq40xx_cdp_config|ipq5018_defconfig|ipq807x_defconfig) target=arm-linux-gnueabi ;;
        config_*|shipped|mt7621_mp|qemu_mips_defconfig) target=mips-linux ;;
        board955x_config|ap135_hnat_config|ap136_config|ap135_config) target=mips-linux ;;
        *) echo "Unsupported U-Boot profile $board"; exit 1 ;;
    esac
    echo "U-Boot configuration: $board"
    gcc=8.5.0
    if [[ $(get profile) != null ]]; then gcc=4.9.4; fi
    if [[ $gcc == 4.9.4 ]]; then legacy_mpfr; fi
    install_compiler
    echo 'CFLAGS += -std=gnu89 -fcommon' >> config.mk
    if [[ $board == qemu_mips_config ]] && grep -qs 'CONFIG_ENV_SIZE = CONFIG_ENV_SIZE_MAX;' common/cmd_nvedit.c; then
        # Both macros are identical constants on the reference board.
        sed -i '/CONFIG_ENV_SIZE = CONFIG_ENV_SIZE_MAX;/d' common/cmd_nvedit.c
    fi
    if [[ $board == board955x_config || $board == ap136_config || $board == ap135_hnat_config ]]; then
        # Vendor makefiles require an explicit choice to link board955x/extra.o.
        export COMPRESSED_UBOOT=0
        sed -i '/^\.depend *: *CC *=/d' config.mk
    fi
    if [[ -f mkconfig ]]; then chmod +x mkconfig; fi
    if [[ $board == config_* ]]; then
        [[ $board =~ ^config_[a-z0-9_]+$ ]]
        cp "$board" .config
        # The old Menuconfig writes this header only on interactive save.
        awk -F= '
            BEGIN {print "#define AUTOCONF_INCLUDED"}
            /^[A-Za-z_][A-Za-z_0-9]*=/ {
                v=substr($0,length($1)+2)
                if (v=="y") v=1
                else if ($1=="DDR_CHIP") v="\"" v "\""
                print "#define", $1, v
            }' .config > autoconf.h
    elif [[ $board == mt7621_mp ]]; then
        export MT7621_MP=y
    elif [[ $board != shipped ]]; then
        make CROSS_COMPILE="$target-" "$board"
    fi
    if [[ $board == ipq40xx_cdp_config ]]; then
        make CROSS_COMPILE="$target-" include/generated/generic-asm-offsets.h
    fi
    if [[ $board == ipq*_defconfig ]] && grep -q '^combine_dtb_Linker:' Makefile; then
        # The combined DTB is produced as a side effect. Order its consumers.
        printf '\ndtb_combined: combine_dtb_Linker\n$(compressed_dtb-dirs): dtb_combined.bin\ncombine_dtb_Linker: $(u-boot-init) $(u-boot-main)\n' >> Makefile
    fi
    make -j"$jobs" CROSS_COMPILE="$target-" HOSTCC="gcc -fcommon -std=gnu89" u-boot
    file=u-boot
    ;;
linux)
    sed -i -e 's/^config %config:/%config:/' -e 's|^/ %/:|%/:|' Makefile
    if [[ "$id" == 6c8b9ae8f9e6 && $(get profile) == mips/malta_defconfig ]]; then
        # The non-IFX Malta check does not select the missing IFX platform.
        git grep -l -E '(source|include).*([KM][a-z]+(file)?[.]ifx|Kconfig[.]ifx)' -- '*Kconfig*' '*Makefile*' |
            while read -r menu; do sed -i -E '/^[[:space:]]*(source|include).*([Kk]config|Makefile)[.]ifx/d' "$menu"; done
    fi
    if [[ $id == 15d7d67d9897 ]]; then
        echo 'Skipping absent MediaTek wireless sources in the wired kernel check'
        sed -i '/^source "drivers\/net\/wireless\//d' ralink/Kconfig
    fi
    if [[ $id == 6c8b9ae8f9e6 ]]; then
        # A stray duplicate expression follows the complete dx_root_limit check.
        sed -i '393{/^[[:space:]]*root->info.info_length));$/d;}' fs/ext3/namei.c
    fi
    if [[ $id == 8287f65606b6 ]]; then
        # MSM trace support is specific to ARM, outside the MIPS check.
        sed -i '/^#include <mach\/msm_rtb.h>/d' kernel/printk.c
    fi
    vars=.kernelvariables.avm
    if [[ ! -s "$vars" ]]; then vars=.kernelvariables; fi
    if [[ $(get profile) != null ]]; then
        profile=$(get profile)
        echo "Source compilation profile: $profile"
        if [[ $profile == rutx ]]; then
            config 'assets/kernel_defconfig$'
        elif [[ $profile == mt7621 ]]; then
            config 'mt7621/linux.config$'
        elif [[ $profile == config_base || $profile == config_base_7981 ]]; then
            cp "$profile" .config
        elif [[ $profile != shipped ]]; then
            [[ $profile =~ ^(mips|arm|arm64)/[a-zA-Z0-9._+-]+$ ]]
            cp "arch/${profile%/*}/configs/${profile#*/}" .config
        fi
        if ! grep -Eq '^CONFIG_(ARM|ARM64|MIPS|X86|X86_64)=y' .config; then
            case "$profile" in
                arm/*) echo CONFIG_ARM=y >> .config ;;
                arm64/*) echo CONFIG_ARM64=y >> .config ;;
                mips/*) echo CONFIG_MIPS=y >> .config ;;
            esac
        fi
    elif [[ -f .config.avm ]]; then cp .config.avm .config
    elif [[ -s "$vars" ]] && grep -Eq '^export (AVM_)?KCONFIG_CONFIG =' "$vars"; then
        selected=$(sed -nE 's|^export (AVM_)?KCONFIG_CONFIG = .*/(linux-[a-zA-Z0-9._-]+)$|\2|p' "$vars")
        echo "Using avm/conf/$selected"
        cp "avm/conf/$selected" .config
    elif [[ ( $(get path) == *'!dl/linux-'* || $(get path) == *'!dl/linux/linux-'* ) && ! -s .config ]]; then
        echo 'Toolchain input. Using a generic Malta configuration for a separate check.'
        make ARCH=mips HOSTCFLAGS="-O2 -fcommon" malta_defconfig
    elif [[ ! -s .config && -f arch/arm/configs/bcm963138_defconfig && -f Kconfig.bcm ]]; then
        echo 'Empty external configuration. Checking the supplied BCM963138 defconfig.'
        cp arch/arm/configs/bcm963138_defconfig .config
    elif [[ $(get path) == */realtek_sdk/* && ! -s .config ]]; then
        echo 'Secondary Realtek tree. Using MIPS defconfig for a generic compilation check.'
        make ARCH=mips HOSTCFLAGS="-O2 -fcommon" defconfig
    elif [[ ! -s .config && -d avm/conf ]]; then
        files=(avm/conf/linux-*)
        test "${#files[@]}" = 1
        cp "${files[0]}" .config
    elif [[ ! -s .config ]]; then config 'linux[.]config$|kernel/.+[.]config$|kernel_build/Config[.]Fritz|kernel_.*_build/Config[.]'; fi
    if [[ $(get version) == 3.4.11 ]] && grep -qx CONFIG_PLAT_BCM63138=y .config && ! grep -q '^CONFIG_BCM_CHIP_NUMBER=' .config; then
        echo 'Using the numeric chip ID from CONFIG_PLAT_BCM63138'
        echo 'CONFIG_BCM_CHIP_NUMBER=63138' >> .config
    fi
    sha256sum .config
    if grep -qx CONFIG_MIPS=y .config; then arch=mips; target=mips-linux
    elif grep -qx CONFIG_ARM64=y .config; then arch=arm64; target=aarch64-linux
    elif grep -qx CONFIG_ARM=y .config; then arch=arm; target=arm-linux-gnueabi
    elif grep -qx CONFIG_X86_64=y .config; then arch=x86; target=x86_64-linux
    elif grep -Eq '^CONFIG_(X86|X86_32)=y' .config; then arch=x86; target=i386-linux
    else echo 'Unknown architecture'; exit 1; fi
    if [[ $id == bafb300d701f && ${profile:-} == shipped ]]; then
        # The MTK directory ships metadata but no wireless driver C sources.
        echo 'Checking EA6350 without the unpublished WLAN driver'
        echo '# CONFIG_WLAN is not set' >> .config
    fi
    if [[ ${profile:-} == config_base && -f ralink/Kconfig.misc ]] &&
        grep -q '^config  *DUAL_TRX' ralink/Kconfig.misc &&
        grep -qs 'TRX_FIRMWARE_SIZE' drivers/mtd/nand/mtk_nand.c; then
        echo 'Compile the dual-image variant required by the ASUS NAND source'
        echo CONFIG_DUAL_TRX=y >> .config
    fi
    if [[ ${profile:-} == mips/mt7621_defconfig && -f drivers/net/wireless/mediatek/Kconfig ]] &&
        ! grep -Eq '^CONFIG_(CHIP_MT7915|WIFI_DRIVER|MT_WIFI)=y' .config; then
        # The optional Wi-Fi module has a recursive Kconfig dependency.
        sed -i '/mt_wifi_7915_v7400\/mt_wifi\/embedded\/Kconfig/d' drivers/net/wireless/mediatek/Kconfig
    fi
    case "$(get tree)" in
        a6a5ff7*) ln -s rt2880 arch/mips/include/asm/mach-ralink ;;
        582a113*)
            # Translate the SDK compressor options to the runner's xz CLI.
            sed -i 's/lzma e -d20 -lc1 -lp2 -pb2 -eos -si -so/xz --format=lzma --lzma1=dict=1MiB,lc=1,lp=2,pb=2 -c/' scripts/gen_initramfs_list.sh
            # This vendor config points into the publisher's local firmware build.
            sed -i 's|^CONFIG_INITRAMFS_SOURCE=.*|CONFIG_INITRAMFS_SOURCE=""|' .config ;;
        f60b537*)
            # The MIPS sigaction structure has no restorer field.
            sed -i '/ka->sa.sa_restorer = NULL;/d' kernel/signal.c
            # This vendor thread flag exists only on ARM. Keep mmput on MIPS.
            sed -i '/^\s*if (mm_released)$/i#ifdef TIF_MM_RELEASED
                /set_tsk_thread_flag(tsk, TIF_MM_RELEASED);/a#endif' kernel/exit.c ;;
        f96f2d2*)
            echo CONFIG_MFD_QCOM_RPM=y >> .config
            # The IRQ flags are used outside the multi-CPU conditional.
            sed -i '/^void skb_recycler_print_all_lists(void)/,/^}/ {
                /^\s*unsigned long flags;$/d
                /^\s*int cpu;$/a\    unsigned long flags;
            }' net/core/skbuff_recycle.c ;;
        80c3d6d*) echo '# CONFIG_RALINK_GPIO is not set' >> .config ;;
        f427904*|95c8669*)
            echo CONFIG_IPV6=y >> .config
            # Generic arm64 defaults select virtio drivers from another API revision.
            sed -i -E 's/^(CONFIG_(VIRTIO_[A-Z_]+|NET_9P_VIRTIO))=y/# \1 is not set/' .config ;;
        f338bf8*|4986c4c*|10b3360*) echo CONFIG_IMQ=y >> .config ;;
        56f4c9c*) echo CONFIG_IP_MROUTE_MULTIPLE_TABLES=y >> .config ;;
        7fabf32*) printf 'CONFIG_DNI_CONSOLE_REDIRECT_DEBUG=y\nCONFIG_MFD_QCOM_RPM=y\nCONFIG_BRIDGE=y\n' >> .config ;;
        7f260c8*) echo CONFIG_NF_CONNTRACK_EVENTS=y >> .config ;;
        55b74d1*) echo CONFIG_TP_IGMP_SNOOPING=y >> .config ;;
        4f948de*)
            # This SDK moved the MIPS headers into the common include tree.
            mkdir -p arch/mips/include
            ln -s ../../../include/asm arch/mips/include/asm ;&
        0499c80*)
            # flash_chardev unconditionally references the SPI NOR device.
            printf 'CONFIG_MTD_COMPLEX_MAPPINGS=y\nCONFIG_SPI=y\nCONFIG_SPI_MASTER=y\nCONFIG_MTD_M25P80=y\n' >> .config
            # The Malta build has no flattened device tree.
            sed -i '/^static int __init fdt_early/i#ifdef CONFIG_OF_FLATTREE
                /^early_param("fdt", fdt_early);/a#endif' arch/mips/kernel/setup.c ;;
        1fd8633*|fb4b711*) export BCM_KF=y BRCM_CHIP=63138 KERNEL_DIR="$PWD" ;;
        d4da8dd*)
            # The backported flow table requires nf_hookfn.
            sed -i 's/^# CONFIG_NETFILTER is not set$/CONFIG_NETFILTER=y/' .config
            sed -i '/^#include <linux\/in.h>/a#include <linux/netfilter.h>' include/net/netfilter/nf_flow_table.h ;;
        24b0cc4*)
            ln -s mach-ralink arch/mips/include/asm/rt2880
            # Match the configuration header layout of this Linux 2.6.36 tree.
            ln -s ../generated/autoconf.h include/linux/autoconf.h ;;
    esac
    gcc=8.5.0
    case "$(get version)-$arch" in
        2.*|3.*|4.4.60-arm)
            gcc=4.9.4
            legacy_mpfr
            ;;
    esac
    if [[ $arch == arm64 && $(get version) == 4.4.60 && $(get profile) != null ]]; then
        find . -type f -name Makefile -exec sed -i -E '/^KBUILD_CFLAGS(_KERNEL)?[[:space:]]*\+= -Werror$/d' {} +
    fi
    install_compiler
    # GNU make 3.82+ rejects recipes combining pattern and explicit targets.
    sed -i -e 's/^config %config:/%config:/' -e 's|^/ %/:|%/:|' Makefile
    if [[ $(jq -r .url "$record") == *-iks34.tar* ]]; then export KERNEL_LAYOUT=iks34; fi
    if [[ "$arch" == mips && "$gcc" == 4.9.4 ]]; then
        # Permit explicit save/restore instructions while retaining the soft-float ABI.
        cat > ../legacy-fpu.h <<'HEADER'
#ifndef LINKER_SCRIPT
#ifdef __ASSEMBLY__
.set hardfloat
#else
__asm__(".set hardfloat");
#endif
#endif
HEADER
        export KAFLAGS="-include $work/legacy-fpu.h" KCFLAGS="-include $work/legacy-fpu.h"
        if [[ -f arch/mips/kernel/r4k_switch.S ]]; then
            sed -i '/^[[:space:]]*fpu_save_double /i.set hardfloat' arch/mips/kernel/r4k_switch.S
        fi
        if [[ -f arch/mips/kernel/r4k_fpu.S ]]; then
            sed -i '/^LEAF(_save_fp_context)/i.set hardfloat' arch/mips/kernel/r4k_fpu.S
        fi
    fi
    if [[ -f kernel/timeconst.pl ]]; then sed -i 's/!defined(@val)/!@val/' kernel/timeconst.pl; fi
    if grep -qx CONFIG_CPU_MIPS_74K=y .config; then
        export KCFLAGS="${KCFLAGS:-} -march=74kc" KAFLAGS="${KAFLAGS:-} -march=74kc"
    fi
    export FRITZ_BOX_BUILD_DIR="$work" KERNEL_BUILD=output INSTALL_MOD_PATH="$work/out"
    if [[ -f drivers/net/avm_cpmac/Makefile ]]; then
        sed -i '/^extra-y.*cpmacconfig/d' drivers/net/avm_cpmac/Makefile
    fi
    if [[ -f drivers/char/arht/arht_serdes.c ]]; then
        export KCFLAGS="${KCFLAGS:-} -Wno-error=sizeof-pointer-memaccess"
    fi
    # These are separately installed userspace programs requiring a libc.
    for rules in drivers/net/{ifxmips_switch_api,ifxmips_ppa}/Makefile; do
        if [[ -f "$rules" ]]; then
            sed -i -E '/^extra-y[[:space:]]*\+=[[:space:]]*(ppacmd|switch_utility)[[:space:]]*$/d' "$rules"
        fi
    done
    if [[ -f drivers/block/compcache/Makefile ]]; then
        sed -i '/^extra-y.*rzscontrol/d' drivers/block/compcache/Makefile
    fi
    if [[ -f drivers/net/avm_cpmac/lib/Makefile ]]; then
        sed -i '/^subdir-.*notify_avmnet/d' drivers/net/avm_cpmac/lib/Makefile
    fi
    if [[ -d drivers/net/avm_cpmac && -d drivers/net/ethernet/avm && ! -e drivers/net/ethernet/avm/avm_cpmac ]]; then
        ln -sfn ../../avm_cpmac drivers/net/ethernet/avm/avm_cpmac
    fi
    if [[ ! -f fusiv_src/kernel/Kconfig && -f arch/mips/Kconfig ]] && ! grep -Eq '^CONFIG_(MIPS_FUSIV|MACH_ADI_FUSIV)=y' .config; then
        sed -i '\|^[[:space:]]*source "fusiv_src/kernel/Kconfig"|d' arch/mips/Kconfig
    fi
    if [[ ! -f drivers/vinax/Kconfig && -f drivers/net/Kconfig ]] && ! grep -qx CONFIG_VINAX=y .config; then
        # The missing VINAX module is outside vmlinux.
        sed -i '\|^[[:space:]]*source "drivers/vinax/Kconfig"|d' drivers/net/Kconfig
    fi
    if [[ -f include/asm-mips/uaccess.h ]] && grep -Eq '^CONFIG_(32BIT|MIPS32)=y' .config; then
        sed -i -E 's/__typeof(_{2})?\(\*\(ptr\)\) __gu_val = 0;/unsigned long __gu_val = 0;/' include/asm-mips/uaccess.h
    fi
    if [[ "$id" == 284448fa5a92 ]]; then
        sed -i -E 's/__typeof\(\*\(ptr\)\) __gu_val =  .* 0;/unsigned long __gu_val = 0;/' include/asm-mips/uaccess.h
    fi
    if grep -qx CONFIG_MIPS_MT=y .config && [[ -f arch/mips/kernel/yield_context.c ]]; then
        export KCFLAGS="${KCFLAGS:-} -Wa,-mmt" KAFLAGS="${KAFLAGS:-} -Wa,-mmt"
    fi
    if [[ -f include/linux/irq_cpustat.h ]]; then
        # The comma operator no longer produces an lvalue.
        sed -i 's/((void)(cpu), irq_stat\[0\].member)/(*( (void)(cpu), \&irq_stat[0].member ))/' include/linux/irq_cpustat.h
    fi
    if grep -qx CONFIG_CPU_MIPS_24K=y .config; then
        export KCFLAGS="${KCFLAGS:-} -march=24kc" KAFLAGS="${KAFLAGS:-} -march=24kc"
    fi
    if [[ $arch == mips ]] && grep -qx CONFIG_CPU_LITTLE_ENDIAN=y .config; then
        target_cc="$target-gcc -EL"
    else target_cc="$target-gcc"; fi
    if [[ -f drivers/video/Kconfig && ! -f drivers/video/davinci/Kconfig ]] && ! grep -Eq '^CONFIG_.*DAVINCI.*=y' .config; then
        sed -i '\|^[[:space:]]*source "drivers/video/davinci/Kconfig"|d' drivers/video/Kconfig
    fi
    if [[ -f drivers/net/Kconfig && ! -f drivers/net/nlaudio/Kconfig ]] && ! grep -Eq '^CONFIG_.*NLAUDIO.*=y' .config; then
        sed -i '\|^[[:space:]]*source "drivers/net/nlaudio/Kconfig"|d' drivers/net/Kconfig
    fi
    if [[ -f arch/mips/Makefile ]]; then
        sed -i -E 's/(^|[[:space:]])-Werror([[:space:]]|$)/\1\2/g; s/-Werror-implicit-function-declaration/-Wimplicit-function-declaration/g' Makefile arch/mips/Makefile
    fi
    # Ignore missing Kconfig entries only for drivers outside vmlinux.
    for entry in isdn/capi_codec:CAPI_CODEC isdn/avm_dect:AVM_DECT \
            isdn/isdn_fon5:ISDN_CAPI_ISDN_NT_PCMLINK char/dect_io:AVM_DECT_IO \
            char/Piglet_noemif:AVM_PIGLET_NOEMIF char/ubik2:UBIK2; do
        sub=drivers/${entry%:*}
        if [[ ! -f $sub/Kconfig ]] && ! grep -qx "CONFIG_${entry#*:}=y" .config; then
            for menu in drivers/isdn/Kconfig drivers/isdn/hardware/avm/Kconfig drivers/char/Kconfig; do
                if [[ -f $menu ]]; then
                    sed -i "\\|^[[:space:]]*source \"$sub/Kconfig\"|d" "$menu"
                fi
            done
        fi
    done
    switch=drivers/net/avm_cpmac/switch/ifx/common/swi_ifx_common
    if [[ -f $switch.c && -f $switch.h ]]; then
        # The exported function is called from other translation units.
        sed -i 's/^inline int avm_dev_to_mac_nr(/int avm_dev_to_mac_nr(/' "$switch.c" "$switch.h"
    fi
    for dir in drivers/net/avm_cpmac drivers/mtd/nand arch/mips/kernel; do
        if [[ -d $dir ]]; then
            find "$dir" -type f \( -name Makefile -o -name Makefile.26 \) -exec sed -i -E 's/(^|[[:space:]])-Werror([[:space:]]|$)/\1\2/g' {} +
        fi
    done
    if [[ -f arch/arm/include/asm/glue-cache.h ]]; then
        sed -i -E 's/^inline (void|int) nop_/static inline \1 nop_/' arch/arm/include/asm/glue-cache.h
    fi
    mach=arch/arm/mach-avalanche/include/mach
    if [[ -f $mach/update_tag.h && ! -e arch/arm/include/asm/arch ]]; then
        ln -sfn "../../mach-avalanche/include/mach" arch/arm/include/asm/arch
    fi
    ar9=arch/mips/include/asm/mach-infineon/ar9/ar9_avm_fritz_box.h
    if [[ -f $ar9 ]] && grep -qx CONFIG_USB_HOST_IFX_B=y .config; then
        sed -i '/^#if defined(CONFIG_USB_HOST_IFX) || defined(CONFIG_USB_HOST_IFX_MODULE)$/s/$/ || defined(CONFIG_AR9_AVM_FRITZ_BOX)/' "$ar9"
    fi
    if [[ -d brcm_sdk/bcmdrivers && -f brcm_sdk/shared/opensource/boardparms/bcm963xx/pinmux_table_63178.c ]] && grep -qx CONFIG_BCM_CHIP_NUMBER=63178 .config; then
        # The SDK uses BRCM_CHIP to select its pinmux table and BCM_KF to link board drivers.
        export BRCM_CHIP=63178 BCM_KF=y KERNEL_DIR="$PWD" SHARED_DIR=brcm_sdk/shared BRCMDRIVERS_DIR=brcm_sdk/bcmdrivers
        export INC_BRCMSHARED_PUB_PATH="$PWD/brcm_sdk/shared/opensource/include"
        export INC_BRCMDRIVER_PUB_PATH="$PWD/brcm_sdk/bcmdrivers/opensource/include"
    fi
    supplemental_file() {
        local donor=$1 path=$2 blob=$3 output=${4:-$2}
        echo "Supplemental file from 0-gio/linux@$donor/$path"
        curl -fsSL --retry 4 "https://raw.githubusercontent.com/0-gio/linux/$donor/$path" -o "$output"
        test "$(git hash-object "$output")" = "$blob"
    }
    # 04.40 and 04.49 share the top-level Makefile and all other 93 scripts.
    if [[ $(get tree) == b126ec25bba482fcf56ae80184173d3fec0c2cd5 ]]; then
        supplemental_file cd8bece2b97aeba6083b1ca16e40483cf64687e6 scripts/Makefile.lib 7cf75cc4f849dfe8a75a05a604809c2ec5a19bed
    fi
    # Some early releases omit lzma_decode.a. Build the later AVM decoder
    # only against the exact header shipped with that implementation.
    if [[ $(get version) =~ ^2[.](4[.]17|6[.]13)$ && ! -e fs/squashfs/lzma_decode.a ]] &&
            grep -Eq '^(squashfs-objs|obj-y)[[:space:]]*:= inode[.]o lzma_decode[.]a$' fs/squashfs/Makefile; then
        test "$(git hash-object include/linux/LzmaDecode.h)" = 35e37ed0dfe1e8394874b98995744be3afadae52
        supplemental_file b5baa7743875f4f11ec175455b514b0dafc265a8 fs/squashfs/LzmaDecode.c 842963227583a6053500dcdaaf989d1fe8fd4582
        sed -i 's/lzma_decode[.]a/LzmaDecode.o/' fs/squashfs/Makefile
    fi
    if [[ $arch == mips && $(get version) == 2.6.13 ]]; then
        # The compiler emits 64-bit shifts on 32-bit MIPS. Reuse this tree's
        # portable C implementations, selecting the MIPS word order.
        cp arch/arm/lib/{ashldi3,ashrdi3,lshrdi3}.c arch/mips/lib/
        sed 's/__ARMEB__/__MIPSEB__/' arch/arm/lib/gcclib.h > arch/mips/lib/gcclib.h
        echo 'lib-y += ashldi3.o ashrdi3.o lshrdi3.o' >> arch/mips/lib/Makefile
    fi
    # These three older trees need the same compiler runtime operations,
    # but predate the portable implementations above. Pin them to AVM 04.49.
    case "$id" in
        be53405dc0eb|90b4cf7a97ec|437ed3f7e9b8)
            donor=cd8bece2b97aeba6083b1ca16e40483cf64687e6
            supplemental_file "$donor" arch/arm/lib/ashldi3.c b62875cfd8f842fdc85c4e32ee9769b93fef920c arch/mips/lib/ashldi3.c
            supplemental_file "$donor" arch/arm/lib/ashrdi3.c 9a8600a7543faf8159d029bf5b2dce40c8802852 arch/mips/lib/ashrdi3.c
            supplemental_file "$donor" arch/arm/lib/lshrdi3.c 3681f49d2b6e24c43c3d4b1670e57f2f50ebb1dd arch/mips/lib/lshrdi3.c
            supplemental_file "$donor" arch/arm/lib/gcclib.h 8b6dcc656de779c3b2d030f0577238fe59e41954 arch/mips/lib/gcclib.h
            sed -i 's/__ARMEB__/__MIPSEB__/' arch/mips/lib/gcclib.h
            sed -i '/^include .*Rules.make/i obj-y += ashldi3.o ashrdi3.o lshrdi3.o' arch/mips/lib/Makefile
            ;;
    esac
    cpmac=drivers/net/avm_cpmac
    if [[ $(get version) == 2.6.* && -f $cpmac/init_cpmac ]] && grep -q '^for i in .*Makefile' "$cpmac/init_cpmac"; then
        # This wrapper sets the PHY revision lists and installs driver headers.
        (cd "$cpmac" && bash init_cpmac 26 avm_cpmac)
        sed -i '/^extra-y.*cpmacconfig/d' "$cpmac/Makefile"
    fi
    if [[ $(get version) == 2.6.19 ]] && grep -q '^static int ipv6_generate_eui64(u8 ' net/ipv6/addrconf.c; then
        sed -i '/^#define ACONF_DEBUG /a static int ipv6_generate_eui64(u8 *, struct net_device *);' net/ipv6/addrconf.c
    fi
    # Reconnect absolute links to CPMAC headers within the same checkout.
    for h in "$cpmac"/include/linux_*.h; do
        dest=include/net/${h##*/linux_}
        if [[ -f $h && -L $dest && $(readlink "$dest") == */"$h" ]]; then
            cp --remove-destination "$h" "$dest"
        fi
    done
    # Early AVM wrapper directories store Linux-facing headers alongside drivers.
    for h in drivers/char/avm_{new,power}/linux_avm_*.h drivers/net/avm_cpmac/linux_*.h drivers/net/avm_cpmac/include/linux_avmnet.h drivers/char/ubik2/linux_*.h drivers/char/avm_new/linux_{ar7wdt,simple_proc,irq_on}.h drivers/isdn/capi_oslib/linux_*.h drivers/char/avm_net_trace/avm_net_trace*.h; do
        dest=include/linux/$(basename "$h" | sed 's/^linux_//')
        if [[ -f "$h" && ! -e "$dest" ]]; then cp --remove-destination "$h" "$dest"; fi
    done
    if [[ $(get version) == 2.[46].* || $(get version) == 3.10.* ]]; then
        # The AVM wrapper selects Makefile.24 or Makefile.26 by kernel series.
        suffix=26
        if [[ $(get version) == 2.4.* ]]; then suffix=24; fi
        for rules in drivers/{*,*/*}/Makefile."$suffix"; do
            if [[ -f "$rules" && ! -e ${rules%.*} ]]; then
                cp --remove-destination "$rules" "${rules%.*}"
            fi
        done
    fi
    # init_avm starts with an empty push-button list when no rc.*.init is supplied.
    avm=drivers/char/avm_new
    if [[ $(get version) == 2.6.* && -f $avm/init_avm && -f $avm/Makefile ]] && grep -q '^AVM_NEW_HWREV_LIST=""' "$avm/init_avm" && ! grep -q AVM_NEW_HWREV_LIST "$avm/Makefile"; then
        echo 'No button revision list supplied. Using the init_avm empty default.'
        echo 'EXTRA_CFLAGS += -DAVM_NEW_HWREV_LIST=\"\"' >> "$avm/Makefile"
    fi
    if [[ -f drivers/char/dect_io/Makefile ]]; then
        # The filesystem header export is outside the kernel build.
        sed -i '/^extra-y.*:= *dio_fpapi.h[[:space:]]*$/d' drivers/char/dect_io/Makefile
    fi
    if [[ -f arch/mips/ur8/setup.c ]] && grep -q '^int __init ur8_pci_init' arch/mips/ur8/ur8_pci_generic.c; then
        sed -i '1iextern int ur8_pci_init(void);' arch/mips/ur8/setup.c
    fi
    if grep -qx CONFIG_CPU_RLX5281=y .config; then
        # The RLX startup code uses the three-operand CP0 form.
        export KAFLAGS="${KAFLAGS:-} -Wa,-mips32"
        export KCFLAGS="${KCFLAGS:-} -Wa,-mips32"
    fi
    for d in arch/mips arch/arm brcm_sdk; do
        if [[ -d "$d" ]]; then
            find "$d" \( -name Makefile -o -name Kbuild \) -type f -exec sed -i -E 's/(^|[[:space:]])-Werror([[:space:]]|$)/\1\2/g' {} +
        fi
    done
    if [[ -f brcm_sdk/bcmdrivers/Kconfig.autogen ]]; then
        sed -i 's|/GU/KERNEL_brcma9_build/src/main/linux/brcm_sdk/|brcm_sdk/|g' brcm_sdk/bcmdrivers/Kconfig.autogen
    fi
    if [[ -f arch/mips/mips-boards/generic/time.c ]]; then
        perl -0777 -i -pe 'if (s/^[ \t]+(static unsigned int mips_time_cpu_frequenz_change\([^;{}]+\);)$//m) { my $decl=$1; s/^static unsigned int __init estimate_cpu_frequency/$decl\n$&/m; }' arch/mips/mips-boards/generic/time.c
    fi
    if [[ -f include/asm-mips/pgtable.h ]]; then
        sed -i -E 's/ffz\(~sizeof\(([a-z]+_t)\)\)/__builtin_ctzl(sizeof(\1))/g' include/asm-mips/pgtable.h
    fi
    # Some AVM generators require PERL5LIB to exist even if empty.
    export PERL5LIB=""
    events=drivers/char/avm_new
    # init_avm prepends the generated types to the public 3.10 event header.
    dist=$events/avm_dist_event
    if [[ $(get version) == 3.10.* && -f $events/init_avm ]] && grep -q 'avm_event_gen_types.h .*avm_event.h' "$events/init_avm"; then
        if [[ ! -s $events/avm_event.h ]]; then
            (cd "$dist" && perl -I. avm_event_generate.pl)
            cat "$dist/avm_event_gen_types.h" "$events/linux_avm_event.h" > "$events/avm_event.h"
        fi
        for inc in include/linux include/uapi/linux; do
            cp --remove-destination "$events/avm_event.h" "$inc/avm_event.h"
        done
    fi
    if [[ -f "$events/event/struct/avm_event_generate.pl" && -d "$events/include/uapi/avm/event" && ! -e "$events/include/uapi/avm/event/gen-types.h" ]]; then
        (cd "$events/event/struct" && perl -I. avm_event_generate.pl)
        cp --remove-destination "$events/event/struct/avm_event_gen_types.h" "$events/include/uapi/avm/event/gen-types.h"
    fi
    if [[ "$arch" == mips ]] && ! grep -qx CONFIG_64BIT=y .config; then
        python3 "$root/mips_compat.py"
    fi
    if [[ -f drivers/char/avm_new/include/avm/sammel/simple_proc.h && "$gcc" == 4.9.4 ]]; then
        # GCC 4.9 for ARM rejects the options stack used for diagnostic pragmas.
        sed -i '/^#pragma GCC .*_options/d' drivers/char/avm_new/include/avm/sammel/simple_proc.h
    fi
    # Vendor -Werror defaults predate diagnostics added by newer GCC.
    export KCFLAGS="${KCFLAGS:-} -Wno-error"
    kmake() { make -s ARCH="$arch" CC="$target_cc" CROSS_COMPILE="$target-" HOSTCFLAGS="-O2 -fcommon" "$@"; }
    case "$(get version)" in
        2.4.*)
            sed -i 's/__FILE__ ":"__FUNCTION__, __LINE__/__FILE__, __LINE__/g' include/asm-mips/system.h
            sed -i 's/extern void save_fp(void\*);/extern void save_fp(struct task_struct *);/' arch/mips/kernel/process.c
            # The compiler can emit out-of-line calls. Use the kernel's own
            # lib/string.c implementation in place of its inline-only override.
            sed -i '/^#define __HAVE_ARCH_STRCPY$/,/^}$/d' include/asm-mips/string.h
            # GCC no longer accepts casts as assignment targets in get_user.
            sed -i -E '/__get_user_(no)?check\(\(__typeof__/s/\(__typeof__\(\*\(ptr\)\)\)\(x\)/(x)/' include/asm-mips/uaccess.h
            sed -i -E 's/__typeof(_{2})?\(\*\(ptr\)\) __gu_val;/__typeof__(__builtin_choose_expr(sizeof(*(ptr)) == 8, 0ULL, 0UL)) __gu_val;/' include/asm-mips/uaccess.h
            sed -i 's/((char \*) buffer)++;/buffer = (char *)buffer + 1;/' kernel/sysctl.c
            sed -i -E 's/KERN_ERR __FUNCTION__ "([^"]*)",/KERN_ERR "%s\1", __func__,/' fs/devfs/util.c
            sed -i 's/panic(__FUNCTION__": minor out of bound");/panic("%s: minor out of bound", __func__);/' drivers/mtd/mtdblock.c
            # Move casts from obsolete cast-lvalues to the assigned values.
            if [[ -f fs/squashfs/inode.c ]]; then
                sed -i 's/(unsigned short \*) \*block_p = block_listp;/*block_p = (char *)block_listp;/;s/(struct squashfs_fragment_cache \*) msBlk->fragment_index = NULL;/NULL; msBlk->fragment_index = NULL;/;s/(void \*) s->u.squashfs_sb.uid =/NULL; s->u.squashfs_sb.uid = NULL;/' fs/squashfs/inode.c
            fi
            sed -i 's/(u32)tot_len += len;/tot_len += len;/' fs/read_write.c
            sed -i '/^#include <net\/sock.h>/a#include <net/snmp.h>' include/net/{icmp,ipv6}.h
            sed -i -E 's/\*\(\((__u[0-9]+)\*\)buf\)\+\+, adr\+z\);/*(const \1*)buf, adr+z); buf += sizeof(\1);/' drivers/mtd/chips/cfi_cmdset_0001.c
            perl -0777 -i -pe 's/(printk *\(\w+\s+)__FUNCTION__(\s*(?:"[^"]*"\s*)+)(?=[,)])/$1"%s"$2, __func__/g' net/8021q/vlan{,proc,_dev}.c fs/{file,fcntl}.c
            sed -i 's/panic(__FUNCTION__ ": unable to allocate root device");/panic("%s: unable to allocate root device", __func__);/' fs/super.c
            sed -i '/__FUNCTION__/s/" __FUNCTION__ "/%s/; /(%d):%s/s/__LINE__);/__LINE__, __func__);/' include/linux/rtnetlink.h net/netlink/af_netlink.c
            sed -i 's/((char \*) dirent) += reclen;/dirent = (void *)((char *)dirent + reclen);/' fs/readdir.c
            # This local callback collides with the declaration from iw_handler.h.
            sed -i 's/dev_get_wireless_info/dev_get_wireless_info_local/g' net/core/dev.c
            # The original build assumes a little-endian linker by default.
            if grep -qx CONFIG_CPU_LITTLE_ENDIAN=y .config; then
                sed -i -E '/^(LD|AS)[[:space:]]*=[[:space:]]*\$\(CROSS_COMPILE\)(ld|as)$/s/$/ -EL/' Makefile
            fi
            if [[ ! -d drivers/atm/sangam_atm ]] && grep -qx CONFIG_MIPS_SANGAM_ATM=m .config; then
                sed -i 's| -I$(TOPDIR)/drivers/atm/sangam_atm | |' drivers/atm/Makefile
            fi
            if [[ ! -e include/linux/nsp.h ]]; then sed -i '/scripts\/split-include include\/linux\/nsp.h/d' Makefile; fi
            kmake oldconfig < <(yes '')
            # Limit dependency generation to built-ins. AVM omits several modules.
            mapfile -t modules < <(sed -n 's/^\(CONFIG_[A-Za-z0-9_]*\)=m$/\1=/p' .config)
            if grep -qx CONFIG_ISDN_CAPI_FCCLASSIC=m .config; then
                sed -i '/^mod-subdirs/s/ fcclassic//g' drivers/isdn/Makefile
            fi
            sed -i '/^ALL_SUB_DIRS.*:=/s/$(subdir-m) $(subdir-n) $(subdir-)//' Rules.make
            kmake dep "${modules[@]}" ;;
        3.4.11) kmake oldnoconfig ;;
        2.6.30) if [[ $(get tree) == b941481* ]]; then
                    kmake malta_defconfig
                else
                    kmake oldconfig < <(yes '')
                fi ;;
        2.6.31) if [[ $id == c2dd2d61096e ]]; then
                    # Use the non-interactive Kconfig target for this board.
                    kmake ap99_defconfig
                else
                    kmake oldconfig < <(yes '')
                fi ;;
        2.6.*|3.[0-6].*) kmake oldconfig < <(yes '');;
        *) kmake olddefconfig ;;
    esac
    # Old Kbuild visits module-only directories even for vmlinux.
    if [[ $(get version) == 2.6.* && -f scripts/Makefile.lib ]]; then
        sed -i '/^subdir-ym[[:space:]]*:=/s/ $(subdir-m)//' scripts/Makefile.lib
        if [[ ! -f fusiv_src/Makefile ]] && ! grep -Eq '^CONFIG_(MIPS_FUSIV|MACH_ADI_FUSIV|MACH_IKAN_MIPS|FUSIV_.*)=y' .config; then
            sed -i '/^fusiv_src-y[[:space:]]*:= fusiv_src\/$/d' Makefile
        fi
    fi
    kmake -k -j"$jobs" vmlinux
    file=vmlinux
    ;;
busybox)
    if [[ $(jq -r .vendor "$record") != null && -f scripts/config/conf.c ]]; then
        # Rebuild bundled host programs using the runner compiler.
        rm -f scripts/config/conf scripts/config/*.o
    fi
    if [[ -s .config ]] && grep -qs 'LIBRARIES+=-lmsglog' networking/udhcp/Makefile.in; then
        echo 'Omit DHCP applets requiring external TP-Link logging libraries'
        sed -i -E 's/^(CONFIG_UDHCP[CSD][A-Z_]*)=y/# \1 is not set/' .config
        sed -i '/LIBRARIES+=-lmsglog/d' networking/udhcp/Makefile.in
    fi
    if [[ $(jq -r .vendor "$record") == ASUS ]]; then
        touch ../.config
    fi
    if grep -qs 'notty = bb_progress_update(' networking/wget.c && grep -qs '^void bb_progress_update(' include/libbb.h; then
        sed -i 's/notty = bb_progress_update(/notty = !isatty(2); bb_progress_update(/' networking/wget.c
    fi
    export CROSS= CROSS_COMPILE=
    sed -i -e 's/^config %config:/%config:/' -e 's|^/ %/:|%/:|' Makefile
    if [[ -f Rules.mak ]] && grep -qs 'rpc/rpc.h' networking/inetd.c util-linux/{mount,nfsmount}.c; then
        echo 'CFLAGS += -I/usr/include/tirpc' >> Rules.mak
        echo 'LIBRARIES += -ltirpc' >> Rules.mak
    fi
    if [[ -f scripts/config/mkconfigs ]]; then sed -i '1s|^#!/bin/sh|#!/bin/bash|' scripts/config/mkconfigs; fi
    if [[ -f util-linux/mkswap.c ]]; then sed -i '\|^#include <asm/page.h>|d' util-linux/mkswap.c; fi
    if [[ -f networking/libiproute/iptunnel.c ]]; then sed -i '1i#include <netinet/in.h>' networking/libiproute/iptunnel.c; fi
    if [[ -f shell/ash.c ]]; then sed -i '1i#include <sys/resource.h>' shell/ash.c; fi
    if [[ -f include/libbb.h ]]; then sed -i '1i#include <sys/sysmacros.h>' include/libbb.h; fi
    if [[ -f docs/autodocifier.pl ]]; then chmod +x docs/autodocifier.pl; fi
    if [[ -f runit/chpst.c ]]; then sed -i '1i#include <sys/resource.h>' runit/chpst.c; fi
    if [[ -f networking/ntpd.c ]]; then sed -i '1i#include <sys/resource.h>' networking/ntpd.c; fi
    if [[ -f shell/shell_common.c ]]; then sed -i '1i#include <sys/resource.h>' shell/shell_common.c; fi
    if [[ -f libbb/printf.c ]]; then sed -i 's/defined(_STDIO_USES_IOSTREAM)/defined(_IO_ERR_SEEN)/' libbb/printf.c; fi
    if [[ -f libbb/procps.c ]]; then
        # The host runner uses 4 KiB pages.
        sed -i 's|^#include <asm/page.h>|#define PAGE_SHIFT 12|' libbb/procps.c
    fi
    for f in coreutils/date.c util-linux/rdate.c; do
        if [[ -f "$f" ]] && grep -qw stime "$f"; then
            sed -i '1i#include <time.h>' "$f"
            sed -i -E 's/stime\(\&([A-Za-z0-9_.]+)\)/clock_settime(CLOCK_REALTIME, \&(struct timespec){ .tv_sec = \1 })/g' "$f"
        fi
    done
    if [[ -f networking/inetd.c ]]; then sed -i '1i#include <sys/resource.h>' networking/inetd.c; fi
    if [[ -f networking/libiproute/iptunnel.c ]] && grep -q '^#include <linux/if_tunnel.h>' networking/libiproute/iptunnel.c; then
        sed -i '/#include <netinet\/ip.h>/d' networking/libiproute/iptunnel.c
    fi
    if [[ -f loginutils/passwd.c ]] && grep -q RLIMIT_FSIZE loginutils/passwd.c; then
        sed -i '1i#include <sys/resource.h>' loginutils/passwd.c
    fi
    if [[ -f miscutils/time.c ]]; then sed -i '1i#include <sys/resource.h>' miscutils/time.c; fi
    if [[ $(jq -r .url "$record") == *-iks34.tar* ]]; then config 'busybox.config.iks34$'; fi
    if [[ $(get path) == */realtek_sdk/* && ! -s .config ]]; then
        make defconfig
    elif config 'buildroot/busybox.config' || config 'busybox.config' || [[ -s .config ]]; then
        sed -i -E 's/^(CONFIG_EXTRA_(CFLAGS|LDFLAGS))=.*/\1=""/' .config
        sed -i -E 's/^((CONFIG_)?CROSS_COMPILER_PREFIX)=.*/\1=""/' .config
        make oldconfig < <(yes '')
    else
        echo 'No unique external configuration. Using host defconfig.'
        make defconfig
    fi
    if [[ $(get version) == 1.8.2 ]] && grep -qx CONFIG_FEATURE_2_4_MODULES=y .config; then
        # Modern libc no longer provides create_module or query_module.
        sed -i -E 's/^(CONFIG_FEATURE_(2_4_MODULES|QUERY_MODULE_INTERFACE))=y/# \1 is not set/' .config
        make oldconfig < <(yes '')
    fi
    if [[ -f Rules.mak ]]; then
        # This early insmod implementation does not support x86-64.
        sed -i -E 's/^(CONFIG_(INSMOD|RMMOD|LSMOD|FEATURE_QUERY_MODULE_INTERFACE))=y/# \1 is not set/' .config
        make oldconfig < <(yes '')
    fi
    sed -i -E 's/^(CONFIG_EXTRA_(CFLAGS|LDFLAGS))=.*/\1=""/' .config
    if [[ -f Makefile.flags ]] && { grep -qx CONFIG_FEATURE_INETD_RPC=y .config ||
            grep -q '^# *include <rpc/rpc.h>' util-linux/mount.c 2>/dev/null; }; then
        echo 'CFLAGS += -I/usr/include/tirpc' >> Makefile.flags
        echo 'LDLIBS += tirpc' >> Makefile.flags
    fi
    if grep -qs 'cms_util.h' networking/ftpgetput.c; then
        sed -i -E '/^LDLIBS.*cms_msg/s/ (cms_msg|cms_util|cms_boardctl|bcm_flashutil|bcm_crc)\b//g' Makefile.flags
        sed -i -E 's/^(CONFIG_(FTPGET|FTPPUT|PING|PING6|TFTP|TFTPD|TRACEROUTE|TRACEROUTE6|KLOGD|SYSLOGD))=y/# \1 is not set/' .config
        make oldconfig < <(yes '')
    fi
    if grep -qs 'bcm_local_kernel_include/linux/netdevice.h' networking/interface.c; then
        sed -i 's|bcm_local_kernel_include/linux/netdevice.h|linux/netdevice.h|' networking/interface.c
    fi
    if grep -qs 'ssl->state != SSL_ST_OK' networking/wget.c; then
        sed -i 's/ssl->state != SSL_ST_OK/!SSL_is_init_finished(ssl)/' networking/wget.c
    fi
    if grep -qs 'now = uptime();//time' sysklogd/syslogd.c; then
        # Get system uptime from libc without the omitted vendor helper.
        if ! grep -q '^struct sysinfo {' include/libbb.h; then
            sed -i '1i#include <sys/sysinfo.h>' sysklogd/syslogd.c
        fi
        sed -i 's/now = uptime();/struct sysinfo si; now = sysinfo(\&si) ? 0 : si.uptime;/' sysklogd/syslogd.c
    fi
    if [[ -f scripts/mkdep.c && -f Rules.mak ]]; then rm -f scripts/mkdep; fi
    if [[ -f Makefile.flags && -f networking/nslookup_lede.c ]]; then echo 'LDLIBS += resolv' >> Makefile.flags; fi
    if grep -qs 'define GETOPT32 getopt32long' networking/wget.c &&
        ! grep -qs 'getopt32long(' include/libbb.h; then
        sed -i 's/^CONFIG_FEATURE_WGET_LONG_OPTIONS=y/# CONFIG_FEATURE_WGET_LONG_OPTIONS is not set/' .config
        make oldconfig < <(yes '')
    fi
    if [[ -f networking/tc.c ]] && grep -q '^CONFIG_TC=y' .config && ! grep -q 'ifdef TCA_CBQ' networking/tc.c; then
        # CBQ was removed from the runner's headers. Omit the old host tc applet.
        sed -i 's/^CONFIG_TC=y/# CONFIG_TC is not set/' .config
        make oldconfig < <(yes '')
    fi
    if grep -qx CONFIG_MKFS_EXT2=y .config && [[ ! -f /usr/include/linux/ext2_fs.h ]] && grep -q linux/ext2_fs.h util-linux/mkfs_ext2.c; then
        sed -i 's/^CONFIG_MKFS_EXT2=y/# CONFIG_MKFS_EXT2 is not set/' .config
        make oldconfig < <(yes '')
    fi
    if [[ -f Rules.mak ]] && grep -q '^include/bb_config.h:' Makefile; then
        make SHELL=/bin/bash include/bb_config.h
    fi
    flags="-fcommon -U_FORTIFY_SOURCE"
    if [[ $(get version) == 1.8.2 ]]; then flags+=" -include netinet/in.h"; fi
    make -s SHELL=/bin/bash -j"$jobs" EXTRA_CFLAGS="$flags"
    file=busybox
    ;;
iproute2)
    if [[ ! -f Makefile && -f Makefile.iproute ]]; then
        # The wrapper in Makefile.in requires AVM's external ar7def.mk.
        if [[ -f configure ]] && grep -q 'config.mk' configure; then bash configure; fi
        cp Makefile.iproute Makefile
        sed -i 's|-I../include|-idirafter ../include|g' Makefile
        export SUBDIRS="lib ip tc"
    fi
    if [[ -f ip/iptunnel.c ]] && grep -q '^#include <linux/if_tunnel.h>' ip/iptunnel.c; then
        sed -i '/#include <netinet\/ip.h>/d' ip/iptunnel.c
    fi
    if [[ -f tc/tc_core.c ]] && grep -q UINT16_MAX tc/tc_core.c; then sed -i "1i#include <stdint.h>" tc/tc_core.c; fi
    # Recent host headers removed CBQ. Prefer the bundled scheduler API.
    mkdir -p ../compat/linux
    for header in include/{,uapi/}linux/{pkt_sched,pkt_cls}.h; do
        if [[ -f "$header" ]]; then cp "$header" ../compat/linux/; fi
    done
    if [[ $(get cake_header) != null ]]; then
        header=../compat/avm/avm_pa/pkt_sched_cake.h
        mkdir -p "$(dirname "$header")"
        curl -fsSL --retry 4 --retry-all-errors --connect-timeout 20 "https://raw.githubusercontent.com/0-gio/linux/$(get cake_header.commit)/$(get cake_header.path)" -o "$header"
        test "$(git hash-object "$header")" = "$(get cake_header.blob)"
    fi
    if [[ $(get nss_header) != null ]]; then
        header=../compat/nss.h
        curl -fsSL --retry 4 --retry-all-errors --connect-timeout 20 "https://raw.githubusercontent.com/0-gio/linux/$(get nss_header.commit)/$(get nss_header.path)" -o "$header"
        test "$(git hash-object "$header")" = "$(get nss_header.blob)"
        sed -i '1i#include "nss.h"' tc/q_nss.c
    fi
    sed -i -E 's/(^|[[:space:]])-Werror([[:space:]]|$)/\1\2/g' Makefile
    if [[ -f include/linux/types.h ]] && ! grep -q '__aligned_u64' include/linux/types.h; then
        sed -i 's|-I../include|-idirafter ../include|g' Makefile
    fi
    if grep -q '^all: config.mk' Makefile && ! grep -q '^config.mk:' Makefile; then
        sed -i 's|-I../include|-idirafter ../include|g' Makefile.iproute
        bash configure
    fi
    # Host headers no longer export the kernel-private net_device_stats.
    if [[ -f misc/ifstat.c ]] && grep -q 'struct net_device_stats' misc/ifstat.c; then
        sed -i -E '/^SUBDIRS=.* ip tc /s/ misc( |$)/ /' Makefile
    fi
    if [[ $(get tree) == 59e90c3* || "$id" == 6c8b9ae8f9e6 || "$id" == 703a0bc90960 || "$id" == 284448fa5a92 ]]; then
        # Use the installed UAPI headers before these pre-UAPI kernel copies.
        sed -i -e 's|-I../include|-idirafter ../include|g' -e 's/^all: check-kernel/all:/' -e 's/^SUBDIRS=.*/SUBDIRS=lib ip/' Makefile
    fi
    if [[ $(get tree) == 59e90c3* || $id == 284448fa5a92 || $id == 703a0bc90960 ]]; then
        echo '#ifndef NDA_RTA
#define NDA_RTA(r) ((struct rtattr *)(((char *)(r)) + NLMSG_ALIGN(sizeof(struct ndmsg))))
#endif
#ifndef NDTA_RTA
#define NDTA_RTA(r) ((struct rtattr *)(((char *)(r)) + NLMSG_ALIGN(sizeof(struct ndtmsg))))
#endif' > ../compat/nda.h
        for f in ip/ipneigh.c ip/ipntable.c; do
            if [[ -f $f ]]; then sed -i '1i#include "nda.h"' "$f"; fi
        done
    elif [[ $id == 6c8b9ae8f9e6 ]]; then
        sed -i '1i#include <linux/types.h>' lib/rt_names.c include/rt_names.h
        sed -i '/asm\/bitops.h/d; /linux\/inetdevice.h/d' include/utils.h
        sed -i '/^__PF(ECHO,echo)/d' lib/ll_proto.c
        sed -i 's/struct net_device_stats/struct rtnl_link_stats/g' ip/ipaddress.c
    fi
    if [[ $(get tree) == 59e90c3* ]]; then sed -i 's/^SUBDIRS=tc$/SUBDIRS=lib ip/' Makefile; fi
    make -j"$jobs" AR=ar KERNEL_INCLUDE=/usr/include EXTRA_INCLUDE_FLAGS="-fcommon -I$work/compat" CC="gcc -fcommon -I$work/compat"
    if [[ -s ip/ip ]]; then file=ip/ip
    elif grep -Eq '^IP=[[:space:]]*$' Makefile; then
        echo 'This vendor Makefile explicitly omits ip. Checking tc.'
        file=tc/tc
    else exit 1; fi
    ;;
*) echo "Unknown build profile $project"; exit 1 ;;
esac
test -s "$file"
readelf -h "$file" | tee ../elf
grep -Eq 'Type:.*(EXEC|DYN)' ../elf
