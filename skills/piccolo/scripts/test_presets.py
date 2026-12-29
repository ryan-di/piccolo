"""Run from the skill folder with python3 scripts/test_presets.py."""
import contextlib
import io
import unittest
from xml.etree import ElementTree as ET

from draw import compile_scene
from piccolo import CURATED, STYLES
from sketch import load_face


def scene(source, preset):
    with contextlib.redirect_stderr(io.StringIO()) as log:
        tree = ET.fromstring(compile_scene(source, preset))
    return tree, log.getvalue()


class Presets(unittest.TestCase):
    def test_faces(self):
        source = '520x240\nb38 10,10:Atlas\nb21 10,90:Atlas\nt21 10,160:Atlas'
        for style, ids in [('modern', ('heavy65','heavy65','sans65')),
                           ('blueprint', ('mono65',)*3)]:
            tree, log = scene(source,style)
            self.assertFalse(log)
            groups = tree.findall('{*}g')
            self.assertEqual(tuple(g[0].get('{http://www.w3.org/1999/xlink}href')[1:]
                                   for g in groups), ids)
            self.assertIn('SIL OPEN FONT LICENSE',tree.find('{*}metadata').text.upper())
            self.assertEqual(len(tree.findall('{*}defs/{*}path')),len(set(
                e.get('id') for e in tree.findall('{*}defs/{*}path'))))

    def test_wrap_and_pins(self):
        for style in CURATED:
            for tag in ('b36','b20','t18'):
                with self.subTest(style=style,tag=tag):
                    plain,_ = scene(f'col\n{tag}:Map key',style)
                    width = int(plain.get('width'))
                    for w,lines in [(width,1),(width-1,2)]:
                        src = (f'620x420\ncol 80,40 gap40\n {tag}.x wrap{w}:Map key\n'
                               ' box.y 150x50 dark:Next\na:10,80 x.w30\na via=y:x.s y.n')
                        tree,log = scene(src,style)
                        self.assertFalse(log)
                        self.assertEqual(len(tree.findall('{*}text')),lines+1)
                        tips = [float(e.get('transform').split(')')[0].split()[1])
                                for e in tree if 'rotate(' in e.get('transform','')]
                        self.assertEqual(len(tips),2)
                        self.assertAlmostEqual(tips[0],40+.3*(tips[1]+4.5-80))

    def test_color_and_geometry(self):
        source = '320x140\nbox 18,20 260x60 blue +053782 #fff ~132536,3 r13:Status'
        for style in ('blueprint','modern'):
            tree,_ = scene(source,style)
            box = tree.findall('{*}rect')[1]
            self.assertEqual(box.get('fill'),'#053782')
            self.assertEqual(box.get('stroke'),'#132536')
            self.assertEqual(float(box.get('rx')),13)
            self.assertEqual(float(box.get('stroke-width')),3)
        tree,_ = scene(source,'graphite')
        self.assertEqual(tree.find('{*}rect').get('fill'),'#ffffff')

    def test_single_board(self):
        self.assertEqual([s for s in STYLES if s.startswith('board')], ['board'])
        for source in ('col\nbox wrap80:Hello world',
                       '<col><box wrap="80">Hello world</box></col>'):
            svg = compile_scene(source)
            self.assertEqual(svg, compile_scene(source, 'board'))
            self.assertEqual(len(ET.fromstring(svg).findall('{*}text')), 2)
            for style, face in [('board','pen'), ('graphite','board')]:
                root = ET.fromstring(compile_scene(source, style))
                glyph = root.find(".//{*}path[@id='u72']")
                self.assertEqual(glyph.get('d'), load_face(face)['H'][1])

    def test_removed_styles(self):
        for style in ('wash','watercolor','editorial','board2','boardwide'):
            with self.assertRaisesRegex(ValueError,'choose '):
                compile_scene('120x90\nt 0,0:Hello', style)

    def test_graphite_continuity(self):
        # Flat strokes still need an unfiltered base when the filter bounds collapse.
        src='100x100\npath ~121212,2:M10 20 L90 20\npath ~121212,2:M10 30 L10 90'
        tree,_=scene(src,'graphite')
        for d in ('M10 20 L90 20','M10 30 L10 90'):
            strokes=[e for e in tree.findall('{*}path') if e.get('d')==d]
            self.assertTrue(any(e.get('stroke')!='none' and e.get('filter') is None for e in strokes))
            self.assertTrue(any(e.get('filter')=='url(#graphite)' for e in strokes))

    def test_fade_and_fallback(self):
        src='120x90\npath +66a0ba ~none fade=w:M15 15H90V70H15Z'
        for bad in ('box 10,10 60x60 blue fade=s','path ~111 fade=s:M10 10 L90 90',
                    'path +abcdef fade=x:M10 10 L90 90 Z'):
            with self.assertRaisesRegex(ValueError,'fade'):
                compile_scene('100x100\n'+bad,'pencil')
        for style in CURATED:
            text='ABC 東京'
            tree,log=scene('420x140\nt wrap160:'+text,style)
            self.assertIn('system',log)
            self.assertEqual(tree.find('{*}text').text,text)
            with self.assertRaisesRegex(ValueError,'line 2:.*fade'):
                compile_scene(src,style)


if __name__=='__main__':
    unittest.main()
