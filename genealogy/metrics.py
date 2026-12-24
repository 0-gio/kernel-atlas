"""Count Git line changes by edge and net change from each Linux release."""
from compare import code as source
from inputs import git


def measure(before, after):
    out = git('-c', 'core.attributesFile=/dev/null', 'diff-tree', '-r', '--no-commit-id',
              '--no-renames', '--no-textconv', '--no-ext-diff', '--diff-algorithm=myers',
              '--no-indent-heuristic', '--numstat', '-z', before, after, '--')
    count = binary = added = removed = code_added = code_removed = 0
    for row in out.split(b'\0'):
        if not row:
            continue
        plus, minus, path = row.split(b'\t', 2)
        count += 1
        if plus == minus == b'-':
            binary += 1
        else:
            added += int(plus)
            removed += int(minus)
            if source(path):
                code_added += int(plus)
                code_removed += int(minus)
    return dict(files=count, binary=binary, added=added, removed=removed,
                code_added=code_added, code_removed=code_removed)
