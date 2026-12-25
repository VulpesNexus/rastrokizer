# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Vixen420
#
# Rastrokizer is free software: you may redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It comes with ABSOLUTELY NO WARRANTY. See the file LICENSE, or
# <https://www.gnu.org/licenses/>, for the full text.

"""Grade a verify batch: pixels (live vs fixed, premultiplied, >2/255) AND structure from
report.txt (converted cases must leave group G with effects=false, and its opacity and fill are
printed for reading; refused cases must be refused and untouched).  Exits 1 if a case fails or
the report is incomplete."""
import re, sys
from pathlib import Path
import numpy as np
from PIL import Image

# Highest difference allowed per case.  By design, the solid disc is kept above 75% opacity or fill, and tints the
# whole content; Photoshop stores 75% as 74.9%, which gets the ring.  In a Lab document that changes its depth or
# color mode after the conversion, the stroke, now pixels, differs slightly in color from a live stroke: see
# docs/LIMITATIONS.md.
TINT = {'gop-pt-99': 3, 'gop-nrm-99': 3, 'gfill-99': 3,
        't-gop-pt-99': 3, 't-gfill-99': 3, 't-gop-pt-80': 35, 't-gfill-80': 35,
        'after-lab16-to-8': 10, 'after-lab-to-rgb': 7}
# Cases with no edge band to excuse: at 0% fill the pasted style leaves the right shape by itself.
NO_BAND = {'gmode-passthrough', 'gmode-normal', 'gfill-0', 'gfill-0-nrm-op50',
           'c-rgb16', 'c-rgb32', 'c-gray8', 'c-gray16', 'c-gray32', 'c-cmyk8', 'c-cmyk16', 'c-lab8', 'c-lab16', 'c-size-250',
           'after-rgb16-to-8', 'after-gray16-to-8', 'after-lab16-to-8', 'after-8-to-16', 'after-rgb-to-cmyk', 'after-lab-to-rgb',
           'after-gray16-to-rgb', 'after-new-stroke', 'after-pasted-stroke', 'after-undo-to-8'}

def load(p):
    a = np.asarray(Image.open(p).convert('RGBA')).astype(np.int32)
    a[..., :3] = a[..., :3] * a[..., 3:4] // 255
    return a

def parse(report):
    cases, cur = {}, None
    for line in report.read_text(encoding='utf-8').splitlines():
        if line.startswith('== '): cur = line[3:].strip(); cases[cur] = []
        elif cur is not None: cases[cur].append(line)
    return cases

def main(folder):
    d = Path(folder); cases = parse(d / 'report.txt')
    report = (d / 'report.txt').read_text(encoding='utf-8')
    expected = re.search(r'^cases=(\d+)$', report, re.M)
    complete = bool(cases) and 'FATAL=' not in report and expected and int(expected.group(1)) == len(cases)
    print(f"== {d.name}: {len(cases)} cases ==")
    print(f"  {'case':<26}{'px>2':>7}{'max':>5}  {'group after':<34}verdict")
    tally, bad = {}, 0
    for name, lines in cases.items():
        text = '\n'.join(lines)
        refused = any(l.strip().startswith('refused:') for l in lines)
        converted = '  converted' in text
        g = next((l for l in lines if l.startswith('  group "G"')), '')
        m = re.search(r'opacity=([\d.]+) fill=(\d+) .* effects=(true|false)', g)
        gdesc = f"op={m.group(1)} fill={m.group(2)} fx={m.group(3)}" if m else '?'
        lv, fx = d / f'{name}-live.png', d / f'{name}-fixed.png'
        px = mx = None
        if lv.exists() and fx.exists():
            dd = np.abs(load(lv) - load(fx)).max(axis=2); px, mx = int((dd > 2).sum()), int(dd.max())
        expect_refuse = name.startswith('ref-')
        if expect_refuse:
            v = 'REFUSED ok' if (refused and px == 0) else ('UNEXPECTED (' + ('converted' if converted else 'touched') + ')')
        elif converted:
            fx_gone = m and m.group(3) == 'false'
            v = ('EXACT' if px == 0 else ('EDGE' if (px is not None and px <= 400 and name not in NO_BAND) else ('TINT' if mx is not None and mx <= TINT.get(name, -1) else 'DIVERGES'))) + ('' if fx_gone else ' +STYLE-LEFT')
        else:
            v = 'NOT CONVERTED: ' + next((l.strip() for l in lines if 'refused' in l or 'ERR' in l), '?')[:70]
        ok = v in ('EXACT', 'EDGE', 'TINT', 'REFUSED ok'); bad += not ok
        key = v.split(' ')[0] if ok else 'FAILED'; tally[key] = tally.get(key, 0) + 1
        print(f"  {name:<26}{str(px):>7}{str(mx):>5}  {gdesc:<34}{v}")
    print("  tally:", tally)
    if not complete: print("  INCOMPLETE: the report has no cases, stopped early, or has a FATAL line")
    return 0 if complete and not bad else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
