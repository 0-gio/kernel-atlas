"""Read literal SDK and target hints. They describe evidence, never parentage."""
import re

from objects import read_blobs

FILES = ['.kernelvariables', '.config', '.config.avm', 'avm/conf/sdkversion',
         'brcm_sdk/version.make', 'luna_sdk_ver_sdk', 'luna_sdk_ver', 'sdk_ver',
         'ath_version.mk', 'Makefile', '.hhl_target_lspname', 'Kconfig.bcm',
         'arch/mips/mips-boards/ar7/ar7_setup.c', 'arch/mips/mips-boards/ohio/ohio_setup.c']
SYMBOLS = ('MIPS_OHIO', 'MIPS_UR8', 'MIPS_FUSIV', 'MACH_FUSIV', 'ARCH_PUMA5', 'AR9',
           'VR9', 'SOC_VR9', 'SOC_GRX500', 'MACH_AR724x', 'MACH_AR934x',
           'MACH_QCA955x', 'MACH_QCA956x', 'LANTIQ', 'ARCH_AVALANCHE', 'X86')


def markers(groups):
    names = {t: [(p, (t+':'+p).encode()) for p in FILES] for t in groups}
    bodies = read_blobs(key for entries in names.values() for p, key in entries)
    result = {}
    for tree, rows in groups.items():
        values = {p: (bodies[key] or b'').decode('latin1') for p, key in names[tree]}
        cfg = values['.kernelvariables']
        target = target_file = sdk = sdk_file = ''
        m = re.search(r'(?m)^(?:export )?\w*KCONFIG_CONFIG[ \t]*[:?]?=[ \t]*'
                      r'(?:\.\./linux/)?avm/conf/(\S+)', cfg)
        if m:
            target_file = '.kernelvariables'
            target = re.sub(r'^linux-\d+\.\d+\.', '', m[1])
            target = re.sub(r'^(?:arm|mips)-(.+)\.config$', r'\1', target)
        if not target:
            for name in ('.config', '.config.avm'):
                selected = set(re.findall(r'(?m)^CONFIG_(\w+)=y\s*$', values[name]))
                target = next((s for s in SYMBOLS if s in selected), '')
                if target:
                    target_file = name
                    break
        chips = sorted({c for r in rows for c in r['chips']})
        if not target and values['.hhl_target_lspname']:
            target, target_file = values['.hhl_target_lspname'].strip(), '.hhl_target_lspname'
        if not target and values['Kconfig.bcm']:
            target, target_file = 'BCM configuration', 'Kconfig.bcm'
        if not target and values['arch/mips/mips-boards/ar7/ar7_setup.c']:
            target, target_file = 'AR7 source', 'arch/mips/mips-boards/ar7/ar7_setup.c'
        if not target and values['arch/mips/mips-boards/ohio/ohio_setup.c']:
            target, target_file = 'Ohio source', 'arch/mips/mips-boards/ohio/ohio_setup.c'
        if not target and '/realtek_sdk/' in rows[0]['path']:
            target, target_file = 'realtek_sdk', rows[0]['association']
        for name in ('avm/conf/sdkversion', 'brcm_sdk/version.make', 'luna_sdk_ver',
                     'luna_sdk_ver_sdk', 'sdk_ver', 'ath_version.mk'):
            if values[name].strip():
                sdk_file = name
                if name == 'brcm_sdk/version.make':
                    fields = dict(re.findall(r'(?m)^BRCM_(\w+)=(\S+)', values[name]))
                    sdk = 'BRCM ' + '.'.join(fields[k] for k in ('VERSION', 'RELEASE', 'EXTRAVERSION'))
                else:
                    sdk = values[name].strip().splitlines()[0].removeprefix('EXTRAVERSION=-')
                break
        if not sdk:
            m = re.search(r'\b_mvl(21|31)\b', values['Makefile'])
            if m:
                sdk, sdk_file = 'mvl'+m[1], 'Makefile'
        if not sdk:
            for r in rows:
                m = re.search(r'/(broadcom-bsp-[^/]+|src-ra-[^/]+|src-qca-[^/]+|mtk_ApSoC_[^/]+|'
                              r'qca_networking[^/!]+?|ilq-[^/]+|src-mtk-[^/]+)(?:\.tar\.xz|/)', r['path'])
                if m:
                    sdk, sdk_file = m[1], r['association']
                    break
        result[tree] = dict(target=target, target_source=target_file, sdk=sdk,
                            sdk_source=sdk_file, catalogue_chips=' / '.join(chips))
    return result
