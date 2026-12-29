"""Opt-in wrapping and native reflow. Run with python3 scripts/test_wrap.py."""
import contextlib
import io
import unittest
from xml.etree import ElementTree as ET

from draw import compile_scene
from sketch import lettering


def draw(src, preset='board'):
    stream = io.StringIO()
    with contextlib.redirect_stderr(stream):
        root = ET.fromstring(compile_scene(src, preset))
    return root, stream.getvalue()


def labels(root):
    return [e.text or '' for e in root.findall('{*}text')]


class WrapTests(unittest.TestCase):
    def test_measurement(self):
        for preset in ('board', 'graphite'):
            measure = lettering(preset)
            for size in (18, 22, 32):
                phrase = 'Plan and test'
                exact = measure(phrase, size, False)[0]
                for width in (int(exact), int(exact)+1):
                    root, msg = draw(f'col\nt{size} wrap{width+16} pad8:{phrase}', preset)
                    self.assertEqual(len(labels(root)), 1 if width >= exact else 2)
                    self.assertEqual(int(root.get('width')), width+16)
                    self.assertFalse(msg)

    def test_inheritance_and_breaks(self):
        src = 'col f21\n=card box wrap160 pad6 blue\n=todo card\ntodo:one  two||three|four'
        root, msg = draw(src)
        self.assertEqual(labels(root), ['one  two', '', 'three', 'four'])
        self.assertFalse(msg)
        self.assertEqual(int(root.get('height')), 142)
        root, _ = draw('col\n=card box wrap150\ncard wrap220:One')
        self.assertEqual(root.get('width'), '220')

    def test_unmeasured_and_long(self):
        for word in ('東京 test words', 'e\u0301quipe x y', '👩‍💻 someone', 'left\u00a0right', 'Superlongword'):
            root, msg = draw('col\nt wrap36:'+word)
            self.assertEqual(labels(root), [word])
            self.assertIn('warning:', msg)

    def test_descenders(self):
        root, msg = draw('col\nb22 wrap60:g')
        self.assertGreaterEqual(int(root.get('height')), 34)
        self.assertFalse(msg)

    def test_xml(self):
        src = '<col fs="22"><box wrap="100">Hello world</box></col>'
        self.assertEqual(labels(draw(src)[0]), ['Hello', 'world'])

    def test_errors(self):
        for line in ('d wrap100:A', 'o wrap100:A', 'row wrap100', 'path wrap10:M1 1',
                     't wrap22 pad11:A', 't wrap:A', 't wrap-1:A', 'b wrap0:A',
                     't wrap1.2:A','t wrap01:A','t wrap8193:A', 'box wrap50 40x-:A',
                     't wrap88 wrap99:A','t wrap=abc:A','t *x- wrap99:A',
                     '=chip box wrap20 pad11', '=chip d wrap120'):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError,'line 2:'):
                    draw('300x180\n'+line)
        for src in ('=card box 60x60\ncard wrap70:X', '=card box wrap70\ncard *x-:X'):
            with self.assertRaisesRegex(ValueError,'line 3:'):
                draw('300x180\n'+src)
        for style in ('clean','pen'):
            with self.assertRaisesRegex(ValueError,'board'):
                draw('200x150\nbox wrap90:G',style)

    def test_reflow_and_overlay(self):
        src = ('600x450\ncol.flow 20,20 gap40\n row gap24\n'
               '  box.a wrap150 blue pad8:{}\n  box.p 90x32:Peer\n'
               ' box.b 150x50:Next\na via=y:a.s b.n\n'
               't @b.e/10,0/w:Note\nbox 420,30 140x56 orange:Fixed')
        def positions(label):
            root, msg = draw(src.format(label))
            self.assertFalse(msg)
            text = {el.text:float(el.get('y')) for el in root.findall('{*}text')}
            fixed = [el.get('d') for el in root.findall('{*}path') if el.get('fill')=='#ffedd7']
            self.assertTrue(fixed)
            return text, fixed
        a, before = positions('Start')
        b, after = positions('Review the order and check the total')
        delta = b['Next']-a['Next']
        self.assertGreater(delta, 40)
        self.assertAlmostEqual(b['Peer']-a['Peer'],delta/2)
        self.assertAlmostEqual(b['Note']-a['Note'],delta)
        self.assertEqual(b['Fixed'],a['Fixed'])
        self.assertEqual(before,after)

    def test_empty_and_whitespace(self):
        for preset, fill in (('board','#ffedd7'),('graphite','#b9b9b9')):
            def fixed(label):
                src = f'600x480\nbox 10,10 wrap156 blue:{label}\nbox 270,40 220x136 orange:Fixed'
                root, _ = draw(src, preset)
                return [p.get('d') for p in root.findall('{*}path') if p.get('fill')==fill]
            self.assertTrue(fixed(''))
            self.assertEqual(fixed(''), fixed('Hello'))
            root, msg = draw('col\nt20 wrap120:Book          |    Book|||',preset)
            self.assertEqual(labels(root), ['Book','Book','','',''])
            self.assertFalse(msg)
            self.assertGreater(int(draw('col\nt wrap120:',preset)[0].get('height')),0)

    def test_ink_outside_canvas(self):
        for preset in ('board','graphite'):
            src = '150x170\nb74 0,0 wrap120{}:j'
            self.assertIn('canvas', draw(src.format(''),preset)[1])
            self.assertFalse(draw(src.format(' pad16'),preset)[1])

    def test_width_edit_and_arrow_tips(self):
        src = ('450x450\ncol 20,20 gap40\n box.x wrap{} pad8 blue:{}\n'
               ' box.y 150x48 green:Next\na via=y:x.s y.n')
        for preset in ('board','graphite'):
            def tips(width):
                tree, msg = draw(src.format(width, 'Book Book Book Book'), preset)
                self.assertFalse(msg)
                self.assertNotIn('_continuation', ET.tostring(tree, encoding='unicode'))
                transforms = [e.get('transform') for e in tree if 'rotate(' in e.get('transform','')]
                self.assertEqual(len(transforms), 1)
                return transforms
            self.assertNotEqual(tips(90), tips(320))

    def test_tall_label_and_unsupported_alias(self):
        with self.assertRaisesRegex(ValueError, 'taller than 8192'):
            draw('col\nt22 wrap100:'+'A|'*260)
        with self.assertRaisesRegex(ValueError, 'board'):
            draw('200x200\n=card box wrap120', 'clean')

    def test_frame_limits(self):
        root, msg = draw('200x50\nrow 150x45\n t22 wrap130:One two three four five')
        self.assertEqual(root.get('height'),'50')
        self.assertIn('warning:',msg)


if __name__ == '__main__':
    unittest.main()
