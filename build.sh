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
    while read -r patchfile flags || [[ -n "$patchfile" ]]; do
        [[ -z "$patchfile" || "$patchfile" == \#* ]] && continue
        [[ "$patchfile" != */* && -z "$flags" ]] || exit 1
        if [[ "$patchfile" == 0006-avm-telnetd.patch ]]; then
            # One trailing context comment changed in BusyBox 1.36.
            patch -d src -p1 --batch --forward --fuzz=1 < "package/$patchfile"
        else
            git -C src apply --whitespace=nowarn "../package/$patchfile"
        fi
    done < package/series
fi
cd src
config() {
    local hash
    hash=$(jq -r --arg pattern "$1" '[.configs | to_entries[] | select(.key|test($pattern;"i")) | .value] | unique | if length==1 then .[0] else empty end' "$record")
    [[ -n "$hash" ]] || return 1
    echo "$hash  $root/configs/$hash" | sha256sum -c -
    cp "$root/configs/$hash" .config
}
jobs=$(nproc)
case "$project" in
linux)
    if [[ -f .config.avm ]]; then cp .config.avm .config
    elif [[ ! -s .config && -d avm/conf ]]; then
        files=(avm/conf/linux-*)
        test "${#files[@]}" = 1
        cp "${files[0]}" .config
    elif [[ ! -s .config ]]; then config 'linux[.]config$|kernel/.+[.]config$|kernel_build/Config[.]Fritz'; fi
    sha256sum .config
    if grep -qx CONFIG_MIPS=y .config; then arch=mips; target=mips-linux
    elif grep -qx CONFIG_ARM64=y .config; then arch=arm64; target=aarch64-linux
    elif grep -qx CONFIG_ARM=y .config; then arch=arm; target=arm-linux-gnueabi
    elif grep -qx CONFIG_X86_64=y .config; then arch=x86; target=x86_64-linux
    elif grep -Eq '^CONFIG_(X86|X86_32)=y' .config; then arch=x86; target=i386-linux
    else echo 'Unknown architecture'; exit 1; fi
    gcc=8.5.0
    case "$(get version)" in
        2.*|3.*)
            gcc=4.9.4
            curl -fsSL --retry 3 https://archive.debian.org/debian/pool/main/m/mpfr4/libmpfr4_3.1.5-1_amd64.deb -o ../mpfr.deb
            echo "95730a4709b898ffaf677f9b3ab6f6ebef5a96866589a8cf5f775448b3413a98  ../mpfr.deb" | sha256sum -c -
            dpkg-deb -x ../mpfr.deb ../tools
            export LD_LIBRARY_PATH="$work/tools/usr/lib/x86_64-linux-gnu"
            ;;
    esac
    cd ..
    tool=x86_64-gcc-$gcc-nolibc-$target.tar.xz
    curl -fsSL --retry 3 "https://mirrors.edge.kernel.org/pub/tools/crosstool/files/bin/x86_64/$gcc/$tool" -o "$tool"
    grep -F "  $tool" "$root/gcc.sha256" | sha256sum -c -
    tar xf "$tool"
    export PATH="$work/gcc-$gcc-nolibc/$target/bin:$PATH"
    cd src
    # GNU make 3.82+ rejects recipes combining pattern and explicit targets.
    sed -i -e 's/^config %config:/%config:/' -e 's|^/ %/:|%/:|' Makefile
    if [[ $(jq -r .url "$record") == *-iks34.tar* ]]; then export KERNEL_LAYOUT=iks34; fi
    kmake() { make -s ARCH="$arch" CC="$target-gcc" CROSS_COMPILE="$target-" HOSTCFLAGS="-O2 -fcommon" "$@"; }
    case "$(get version)" in
        2.4.*)
            kmake oldconfig < <(yes '')
            # The separately built event module is missing on early releases.
            if [[ ! -d drivers/char/avm_event ]] && grep -qx CONFIG_AVM_EVENT=m .config; then
                kmake dep CONFIG_AVM_EVENT=
            else kmake dep; fi ;;
        2.6.*) kmake oldconfig < <(yes '');;
        *) kmake olddefconfig ;;
    esac
    kmake -j"$jobs" vmlinux
    file=vmlinux
    ;;
busybox)
    export CROSS= CROSS_COMPILE=
    if [[ -f loginutils/passwd.c ]] && grep -q RLIMIT_FSIZE loginutils/passwd.c; then
        sed -i '1i#include <sys/resource.h>' loginutils/passwd.c
    fi
    if config 'busybox.config' || [[ -s .config ]]; then
        sed -i -E 's/^((CONFIG_)?CROSS_COMPILER_PREFIX)=.*/\1=""/' .config
        make oldconfig < <(yes '')
    else
        echo 'No unique external configuration. Using host defconfig.'
        make defconfig
    fi
    make -s -j"$jobs" EXTRA_CFLAGS=-fcommon
    file=busybox
    ;;
iproute2)
    if [[ -f tc/tc_core.c ]] && grep -q UINT16_MAX tc/tc_core.c; then sed -i "1i#include <stdint.h>" tc/tc_core.c; fi
    # Recent host headers removed CBQ. Prefer the bundled scheduler API.
    mkdir -p ../compat/linux
    for header in include/{,uapi/}linux/{pkt_sched,pkt_cls}.h; do
        if [[ -f "$header" ]]; then cp "$header" ../compat/linux/; fi
    done
    if [[ $(get cake_header) != null ]]; then
        header=../compat/avm/avm_pa/pkt_sched_cake.h
        mkdir -p "$(dirname "$header")"
        curl -fsSL --retry 3 "https://raw.githubusercontent.com/0-gio/linux/$(get cake_header.commit)/$(get cake_header.path)" -o "$header"
        test "$(git hash-object "$header")" = "$(get cake_header.blob)"
    fi
    if [[ $(get nss_header) != null ]]; then
        header=../compat/nss.h
        curl -fsSL --retry 3 "https://raw.githubusercontent.com/0-gio/linux/$(get nss_header.commit)/$(get nss_header.path)" -o "$header"
        test "$(git hash-object "$header")" = "$(get nss_header.blob)"
        sed -i '1i#include "nss.h"' tc/q_nss.c
    fi
    make -j"$jobs" KERNEL_INCLUDE=/usr/include CC="gcc -fcommon -I$work/compat"
    file=ip/ip
    ;;
*) echo "Unknown build profile $project"; exit 1 ;;
esac
test -s "$file"
readelf -h "$file" | tee ../elf
grep -Eq 'Type:.*(EXEC|DYN)' ../elf
