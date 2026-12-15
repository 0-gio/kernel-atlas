"""Choose source checks. Reference boards test a tree, not product firmware."""
from extract import git, key

def profiles(record):
    k=key(record)
    if k=='d712422b5255' and len(record['components'])==1:
        # RouterOS distributes one kernel for the two architectures.
        arm=record['components'][0].copy()
        arm.update(profile='arm/qcom_defconfig',platform='IPQ4018 / IPQ4019')
        record['components'][0].update(profile='mips/ath79_defconfig',platform='AR7242 / QCA9556 / QCA9558')
        record['components'].append(arm)
    for c in record['components']:
        if 'profile' in c:continue
        project=c['project']
        if project not in ('linux','u-boot'): continue
        tree=c['tree']
        def read(*args):return git(project,*args).decode('latin1')
        names=set(read('ls-tree','-r','--name-only',tree,'arch/arm/configs','arch/arm64/configs',
                    'arch/mips/configs','configs','include/configs','.config','config_base','config_base_7981').splitlines())
        if project=='linux':
            if k=='a8bc3c9deb24':
                c.update(profile='rutx',config=record['configs']['assets/kernel_defconfig'])
                continue
            for cfg in ['.config','config_base','config_base_7981']:
                if cfg not in names:continue
                conf=read('show',tree+':'+cfg)
                if any(('CONFIG_'+a+'=y') in conf for a in ('MIPS','ARM','ARM64','X86')):
                    c['profile']='shipped' if cfg=='.config' else cfg
                    if cfg=='config_base_7981' and record['chips'][0].startswith('MT7621'):
                        record['issue']='ASUS download contains MT798x sources. The MT7981 build does not verify the listed MT7621 board.'
                    break
            if 'profile' in c:continue
            chip=record['chips'][0]
            if record['vendor']=='Google':options=['arm/ipq4019_gale_defconfig']
            elif '/board955x/linux/' in c['path']:options=['mips/board955x_defconfig']
            elif '/ap136/' in c['path']:options=['mips/ap136_defconfig','mips/ap136_IPV6_defconfig']
            elif chip.startswith('IPQ'):
                options=['arm/qcom_defconfig','arm/multi_v7_defconfig']
                if chip.startswith(('IPQ50','IPQ80')):options.insert(0,'arm64/defconfig')
            elif chip.startswith('BCM'):options=['arm/bcm963138_defconfig','arm/multi_v7_defconfig']
            elif chip.startswith('MT'):options=['mips/mt7621_defconfig','mips/malta_defconfig']
            elif chip=='AR7242':options=['mips/ap99_defconfig','mips/ath79_defconfig']
            else:options=['mips/ap135_hnat_1043_defconfig','mips/ap135_hnat_defconfig','mips/ap136_defconfig','mips/ath79_defconfig','mips/malta_defconfig']
            c['profile']=next(x for x in options if 'arch/'+x.replace('/','/configs/') in names)
        else:
            if 'configs/ipq5018_defconfig' in names and 'IPQ5018' in record['chips']:c['profile']='ipq5018_defconfig'
            elif 'configs/ipq807x_defconfig' in names and 'IPQ8074A' in record['chips']:c['profile']='ipq807x_defconfig'
            elif 'configs/qemu_mips_defconfig' in names:c['profile']='qemu_mips_defconfig'
            elif '/board955x/boot/' in c['path'] and 'board955x_config:' in read('show',tree+':Makefile'):c['profile']='board955x_config'
            elif '/ap136/' in c['path'] and 'ap136_config:' in read('show',tree+':Makefile'):c['profile']='ap136_config'
            elif 'include/configs/ipq40xx_cdp.h' in names:c['profile']='ipq40xx_cdp_config'
            elif 'ap135_hnat_config:' in read('show',tree+':Makefile'):c['profile']='ap135_hnat_config'
            elif 'include/configs/qemu-mips.h' in names:c['profile']='qemu_mips_config'
            elif '.config' in names:c['profile']='shipped'
            elif 'include/config.mk' in read('ls-tree','--name-only',tree,'include/config.mk') and 'MT7621_MP' in read('show',tree+':Makefile') and record['vendor']=='TP-Link':
                c['profile']='mt7621_mp'
            else:
                files=read('ls-tree','--name-only',tree).splitlines()
                configs=[f for f in ('config_n800hp','config_acrh26','config_ac85p','config_ac85u','config_ac65u')
                         if f in files]
                product=record['model'].lower().replace('-','')
                match=next((f for f in configs if f[7:] in product),None)
                if match:
                    c['profile']=match
                elif 'config_ac85p' in configs:
                    c['profile']='config_ac85p'
                    c['note']='No matching product selection. Using the SDK AC85P reference board.'
                else:
                    raise ValueError((k,c['path'],'no U-Boot configuration'))
