"""Small compiler compatibility edits in the disposable MIPS build tree only."""
import re
from pathlib import Path

page=Path('arch/mips/mm/page.c')
if page.is_file() and not page.is_symlink():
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

delay=Path('include/asm-mips/delay.h')
if delay.is_file() and not delay.is_symlink():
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
