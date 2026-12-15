"""Small compiler compatibility edits in the disposable MIPS build tree only."""
import re
from pathlib import Path

for page in (Path('arch/mips/mm/page.c'), Path('arch/mips/mm/pg-r4k.c')):
    if not page.is_file() or page.is_symlink():
        continue
    text=page.read_bytes().decode('latin1')
    # Older GCC let functions alias storage for runtime-generated machine code.
    # Preserve the exact entry symbols by emitting the aliases in assembly.
    def alias(match):
        name,args,target=match.groups()
        return (f'extern void {name}({args});\n'
                f'asm(".globl {name}\\n.set {name}, {target}");')
    text,n=re.subn(r'void\s+((?:clear|copy)_page(?:_cpu)?)\(([^)]*)\)\s+__attribute__\(\(alias\("((?:clear|copy)_page_array)"\)\)\);',alias,text)
    if n:
        print('Emitting assembler aliases for generated MIPS page functions',n)
        page.write_bytes(text.encode('latin1'))

for delay in (Path('include/asm-mips/delay.h'), Path('arch/mips/include/asm/delay.h')):
    if not delay.is_file() or delay.is_symlink():
        continue
    text=delay.read_bytes().decode('latin1')
    # GCC removed the h constraint. Compute the high word of the same
    # unsigned product when building a 32-bit target.
    func=text.find('void __udelay(')
    start=text.find('if (sizeof(long) == 4)',func)
    if start<0 and func>=0:
        start=text.find('__asm__("multu',func)
    end=text.find('__delay(usecs);',start)
    region=text[start:end]
    if start>=0 and end>start and len(region)<650 and '"=h" (usecs)' in region and 'multu' in region and '"r" (lpj)' in region:
        text=text[:start]+'usecs = ((unsigned long long)(unsigned int)usecs * (unsigned int)lpj) >> 32;\n\t'+text[end:]
        print('Replacing obsolete GCC high-word constraint')
        delay.write_bytes(text.encode('latin1'))

# These early 32-bit trees also use the retired HI output in the clock
# conversion and the first stage of a 64/32 division.
timer = Path('arch/mips/kernel/time.c')
if timer.is_file() and not timer.is_symlink():
    text = timer.read_bytes().decode('latin1')
    text, n = re.subn(
        r'__asm__\("multu\s+%1,%2"\s*: "=h" \(res\)\s*'
        r': "r" \(count\), "r" \((sll32_usecs_per_cycle|quotient)\)\s*'
        r': "lo", GCC_REG_ACCUM\);',
        r'res = ((unsigned long long)(unsigned int)count * (unsigned int)\1) >> 32;', text)
    if n:
        print('Computing clock conversion high words in C', n)
        timer.write_bytes(text.encode('latin1'))

for header in ('include/asm-mips/div64.h', 'arch/mips/include/asm/div64.h'):
    path = Path(header)
    if not path.is_file() or path.is_symlink():
        continue
    text = path.read_bytes().decode('latin1')
    start = text.find('__asm__("divu')
    end = text.find(');', start) + 2
    block = text[start:end]
    if (start >= 0 and len(block) < 260 and '"=h" (__upper), "=l" (__high)' in block
            and re.search(r'"Jr" \(__high\), "Jr" \((?:__)?base\)', block)):
        print('Computing high-word quotient and remainder in C')
        base = '__base' if '(__base)' in block else '(base)'
        text = text[:start] + f'{{ unsigned long __divisor32 = {base}; __upper = __high % __divisor32; __high /= __divisor32; }}' + text[end:]
        path.write_bytes(text.encode('latin1'))

# A vendor __ndelay references the other function's argument. Widen
# before multiplying so shifting by 32 on this 32-bit target is defined.
delay_c = Path('arch/mips/lib/delay.c')
if delay_c.is_file() and not delay_c.is_symlink():
    text = delay_c.read_bytes().decode('latin1')
    broken = '__delay((us * 0x00000005 * HZ * lpj) >> 32);'
    if broken in text and 'void __ndelay(unsigned long ns)' in text:
        text = text.replace(broken, '__delay(((unsigned long long)ns * 0x00000005 * HZ * lpj) >> 32);')
        text = text.replace('__delay((us * 0x000010c7', '__delay(((unsigned long long)us * 0x000010c7')
        delay_c.write_bytes(text.encode('latin1'))
