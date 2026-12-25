# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Vixen420
#
# Rastrokizer is free software: you may redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It comes with ABSOLUTELY NO WARRANTY. See the file LICENSE, or
# <https://www.gnu.org/licenses/>, for the full text.

"""Test the exit code and tally of grade.py on small made-up batches.  Photoshop is not needed:
python verify/test_grade.py"""
import subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image

GRADE = Path(__file__).with_name('grade.py')
CONVERTED = '  converted\n  group "G" blend=NORMAL opacity=100 fill=100 bounds=[0,0,32,32] effects=false\n'
STYLE_LEFT = CONVERTED.replace('effects=false', 'effects=true')
REFUSED = '  refused: The stroke is Inside.\n'

class GradeTest(unittest.TestCase):
    def grade(self, cases, count=None, tail=''):
        """cases: (name, report lines, size of the difference, pixels that differ)."""
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            report = f'photoshop = 27.9.1 BATCH=a\ncases={len(cases) if count is None else count}\n'
            for name, lines, delta, pixels in cases:
                report += f'== {name}\n{lines}'
                live = Image.new('RGBA', (32, 32), (100, 100, 100, 255))
                fixed = live.copy()
                for i in range(pixels): fixed.putpixel((i % 32, i // 32), (100 + delta, 100, 100, 255))
                live.save(d / f'{name}-live.png'); fixed.save(d / f'{name}-fixed.png')
            (d / 'report.txt').write_text(report + tail, encoding='utf-8')
            r = subprocess.run([sys.executable, '-B', str(GRADE), folder], capture_output=True, text=True)
            self.assertEqual(r.stderr, '')
            return r.returncode, r.stdout

    def test_good_batch_passes(self):
        code, out = self.grade([('gmode-normal', CONVERTED, 0, 0), ('gmode-hue', CONVERTED, 68, 252),
                                ('gop-pt-99', CONVERTED, 3, 1000), ('after-lab16-to-8', CONVERTED, 10, 1000),
                                ('ref-inside', REFUSED, 0, 0)])
        self.assertEqual(code, 0, out)
        self.assertIn("{'EXACT': 1, 'EDGE': 1, 'TINT': 2, 'REFUSED': 1}", out)

    def test_failed_cases_fail_the_batch(self):
        for case in [('gmode-normal', CONVERTED, 60, 1000),    # diverges
                     ('gop-pt-99', CONVERTED, 4, 1000),        # tint over its limit
                     ('after-lab16-to-8', CONVERTED, 11, 300), # color difference over its limit, on however few pixels
                     ('after-lab-to-rgb', CONVERTED, 8, 300),
                     ('after-lab-to-rgb', CONVERTED, 8, 1000),
                     ('after-rgb16-to-8', CONVERTED, 3, 1000), # small difference where no limit allows one
                     ('gfill-0', CONVERTED, 55, 244),          # a band where there must be none
                     ('after-rgb-to-cmyk', CONVERTED, 30, 228),
                     ('gmode-normal', STYLE_LEFT, 0, 0),       # stroke still on the group
                     ('gmode-normal', REFUSED, 0, 0),          # not converted
                     ('ref-inside', CONVERTED, 0, 0)]:         # converted instead of refused
            with self.subTest(case=case):
                code, out = self.grade([case])
                self.assertEqual(code, 1, out)
                self.assertIn("{'FAILED': 1}", out)

    def test_incomplete_report_fails(self):
        good = ('gmode-normal', CONVERTED, 0, 0)
        for cases, count, tail in [([], None, ''), ([good], 2, ''), ([good], None, 'FATAL=Error: stopped\n')]:
            with self.subTest(cases=len(cases), count=count, tail=tail):
                code, out = self.grade(cases, count, tail)
                self.assertEqual(code, 1, out)
                self.assertIn('INCOMPLETE', out)

if __name__ == '__main__':
    unittest.main()
