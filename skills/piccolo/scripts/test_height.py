"""Height diagnostics are based on painted glyphs, not nominal line boxes."""
from contextlib import redirect_stderr
from io import StringIO
import unittest

from draw import compile_scene


def warnings(source, style='board2'):
    log = StringIO()
    with redirect_stderr(log):
        compile_scene(source, style)
    return log.getvalue()


class HeightTests(unittest.TestCase):
    def test_probe(self):
        for style in ('board2', 'boardwide'):
            msg = warnings('200x100\nbox 10,10 100x30 blue:hello|there|sorry', style)
            self.assertEqual(msg.count('exceeds height'), 1, msg)
            self.assertIn('increase', msg)

    def test_legacy_small_height(self):
        for preset in ('board', 'pen', 'clean'):
            src = '<g s="200 100"><box s="150 {}">A|B|C</box></g>'
            msg = warnings(src.format(30), preset)
            self.assertIn('exceeds height', msg)
            self.assertEqual('estimat' in msg, preset == 'clean')
            self.assertNotIn('exceeds height', warnings(src.format(84), preset))

    def test_legacy_descenders(self):
        src = '<g s="160 200" fs="40"><b at="80,100 c" s="120 {}">g|g</b></g>'
        for preset in ('board', 'pen'):
            with self.subTest(preset=preset):
                msg = warnings(src.format(88), preset)
                self.assertIn('exceeds height', msg)
                self.assertNotIn('estimated', msg)
                self.assertIn('105px', msg)
                self.assertNotIn('exceeds height', warnings(src.format(105), preset))
                self.assertIn('estimated', warnings(src.format(40).replace('g|g', 'g|東京'), preset))

    def test_resolved_height(self):
        src = '300x250\n=card box 200x* pad4\n=note card\ncol 240x{} f24\n note.work:A|gy\n box 200x30'
        self.assertIn('exceeds height', warnings(src.format(90)))
        self.assertNotIn('exceeds height', warnings(src.format(120)))

    def test_padding_and_font_size(self):
        src = '<g s="300 200" fs="{}"><def name="job" as="o" s="200 69" pad="{}"/><job>A|gy</job></g>'
        self.assertNotIn('exceeds height', warnings(src.format(22, 0)))
        self.assertIn('exceeds height', warnings(src.format(22, 4)))
        self.assertIn('exceeds height', warnings(src.format(28, 0)))

    def test_descender(self):
        # At 22px the second baseline is +25.12px from center. A fits within
        # 26px, but g descends an additional 8.14px including its stroke.
        src = '300x160\nbox 100x52:A|'
        self.assertNotIn('exceeds height', warnings(src+'A'))
        self.assertIn('exceeds height', warnings(src+'g'))
        self.assertIn('exceeds height', warnings(src+'|A'))
        self.assertNotIn('exceeds height', warnings(src+' '))

    def test_preset_accent_and_weight(self):
        src = '300x160\nt22 120x60:Á|A'
        self.assertIn('exceeds height', warnings(src))
        self.assertNotIn('exceeds height', warnings(src, 'boardwide'))
        src = '300x160\nt22 120x51.7:A|A'
        self.assertNotIn('exceeds height', warnings(src))
        self.assertIn('exceeds height', warnings(src.replace('t22','b22')))

    def test_fallback(self):
        src = '300x200\nb22 200x{}:Hello|東京'
        msg = warnings(src.format(25))
        self.assertIn('system font', msg)
        self.assertIn('exceeds height', msg)
        self.assertIn('estimat', msg)
        self.assertNotIn('exceeds height', warnings(src.format(110)))

    def test_unbounded_and_width(self):
        self.assertNotIn('exceeds height', warnings('300x200\nd:ab|cd|gy'))
        msg = warnings('300x200\nt20 30x20:Long caption|y')
        self.assertIn('exceeds width', msg)
        self.assertIn('exceeds height', msg)


if __name__ == '__main__':
    unittest.main()
