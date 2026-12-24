"""Navigation hints from downstream source names, not attributions or a device BOM."""
from collections import defaultdict
import re

from inputs import write

# Group literal path tokens. A large multi-platform kernel can match several.
TOKENS = {
    'AR7 / Ohio / UR8': r'(?:ar7(?=[/._-])|ohio|ur8|sangam)',
    'Avalanche / Puma': r'(?:avalanche|puma[5-7])',
    'Broadcom': r'(?:bcm|brcm)',
    'Fusiv': r'fusiv',
    'Infineon / Lantiq': r'(?:lantiq|ifx|ltq|infineon|grx[0-9]|vr9)',
    'MediaTek / Ralink': r'(?:mediatek|mtk|mt[0-9]{4}|ralink|raeth)',
    'Qualcomm / Atheros': r'(?:ar7[0-9]{3}|ar9[0-9]{3}|ath[0-9]+|atheros|qca|qcom|ipq|msm)',
    'Realtek': r'(?:realtek|rtl[0-9]+|luna|rtk_sdk)',
}
MATCH = {k: re.compile(rb'(?:^|[-_./])'+v.encode(), re.I) for k, v in TOKENS.items()}


def scan(parts, output):
    rows = []
    hits = {}
    lookup = {}
    for tree, keys in parts.items():
        groups = defaultdict(set)
        for p, blob in keys:
            if p not in lookup:
                lookup[p] = [name for name, m in MATCH.items() if m.search(p)]
            for name in lookup[p]:
                groups[name].add((p, blob))
        for name in sorted(groups, key=lambda name: (-len(groups[name]), name)):
            matches = groups[name]
            if len(matches) < 5:
                continue
            path, blob = min(matches, key=lambda k: (not k[0].endswith(b'.c'), k))
            rows.append(dict(tree=tree, token_family=name, paths=len(matches),
                             example_path=path.decode(), example_blob=blob.decode()))
            if len(matches) >= 20 and tree not in hits:
                hits[tree] = name, matches
    write(output / 'platforms.csv', rows)
    return hits
