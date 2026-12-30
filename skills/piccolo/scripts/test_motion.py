"""Self-contained timeline tests. No browser or PNG dependency needed."""
import unittest
from xml.etree import ElementTree as ET
from draw import compile_scene
from piccolo import STYLES

SCENE = """600x380
col.stack 40,40 gap60
 box.x wrap172 pad8 blue:Review the last three invoices
 box.y 172x56 gray:Ready
a.link via=y:x.s y.n
l.rail:310,80 440,80 440,210
t21.caption 330,240:Costs
"""
PLAY = """!play 6 2 #214a87
!show 0 .6 stack link
!focus 1 1 x
!flow 2 1 link rail
!show 3 .5 caption
!focus 4 1 y
"""
def parse(src,style='board'):
    return ET.fromstring(compile_scene(src,style))


class Motion(unittest.TestCase):
    def test_styles(self):
        for style in STYLES:
            if style=='pencil':
                with self.assertRaisesRegex(ValueError,'pencil'):
                    parse(SCENE+PLAY,style)
                continue
            with self.subTest(style=style):
                src=SCENE.replace('wrap172','172x120') if style in ('clean','pen') else SCENE
                doc=compile_scene(src+PLAY,style)
                self.assertEqual(doc,compile_scene(src+PLAY,style))
                self.assertEqual(compile_scene(src,style),compile_scene(src+PLAY,style,animate=False))
                tree=ET.fromstring(doc)
                self.assertIn('prefers-reduced-motion:no-preference',doc)
                self.assertIn('6000ms linear 2',doc)
                self.assertNotIn('<script',doc)
                self.assertEqual(len(tree.findall('.//{*}circle')),2)
                group=tree.find("*[@data-target='stack']")
                self.assertIn('Ready',[t.text for t in group.findall('.//{*}text')])
                self.assertIn('offset-path:path(',doc)
                for g in tree.findall("*[@aria-hidden='true'][@data-target]"):
                    self.assertEqual(g.get('opacity'),'0')
                for g in tree.findall("*[@data-target='link']"):
                    if g.get('opacity')=='0':
                        path=g.find('{*}path').get('d')
                        self.assertIn('offset-path:path("'+path+'")',doc)
                        self.assertTrue(path.startswith('M'))

    def test_path_reuse_and_reflow(self):
        for route in ('via=y','line=mono via=y','line=sketch via=y'):
            paths=[]
            for w in (128,288):
                tree=parse(SCENE.replace('172 pad',str(w)+' pad').replace('via=y',route)+PLAY)
                ink,overlay=tree.findall("*[@data-target='link']")
                paths.append(ink[0].get('d'))
                self.assertEqual(paths[-1],overlay[0].get('d'))
                self.assertEqual('Q' in paths[-1], 'mono' not in route)
            self.assertNotEqual(*paths)

    def test_nested(self):
        tree=parse(SCENE+'!play 5\n!show 1 .5 x\n!show 0 .5 stack\n!focus 1.5 2 x')
        group=tree.find("*[@data-target='stack']/*[@data-target='x']")
        self.assertGreater(len(group.findall('{*}text')),1)
        self.assertTrue(group.findall('{*}g'))

    def test_invalid(self):
        for bad in ('!play 1','!play -1','!play 61','!play 1 0','!play 1 9',
                    '!play 1 2.5','!play 1 2 red','!play 1 2 #fff333;','!play inf',
                    '!show 1 1 x','!play .2','!play 2\n!play 1','!play 3\nbox:late'):
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,r'line \d+:'):
                parse(SCENE+bad)
        for cue in ('!focus 0 .2 link','!flow 0 .4 x','!focus 0 .2 caption',
                    '!spin 1 1 x','!show 0 1 x x','!flow 0 1 link\n!flow .4 1 link',
                    '!show 0 .6 stack\n!focus .5 .6 y','!show 2.3 1 x','!show 2 NaN x',
                    '!flow 0 .1 link','!flow -.3 1 link','!show .0012 .3 y','!show 0 1',
                    '!show 0 1 unknown','!flow 0 .8 link.p0','!flow 0 .8 link;'):
            for animate in (True,False):
                with self.subTest(cue=cue),self.assertRaisesRegex(ValueError,r'line \d+:'):
                    compile_scene(SCENE+'!play 3\n'+cue,animate=animate)
        for line in ('l.x:1,2 1,2','l.x ~none:1,2 10,10','l.x line=mono:2,2 2,2'):
            with self.assertRaisesRegex(ValueError,'shaft|empty'):
                parse('220x100\n'+line+'\n!play 1\n!flow 0 1 x')

    def test_degenerate_motion(self):
        for shape in ('a.x:40,60 40.000001,60','l.x line=mono:20,60 20.000001,60',
                      'box.x 40,40 0x40 blue','o.x 70,60c 0x0 blue'):
            effect = 'flow' if shape.startswith(('a.', 'l.')) else 'focus'
            source = f'200x120\n{shape}\n!play 2\n!{effect} 0 1 x'
            for style in ('board','modern'):
                with self.subTest(shape=shape,style=style),self.assertRaisesRegex(ValueError,'line 4:'):
                    parse(source,style)

    def test_short_flow(self):
        for length in (1, 3, 10, 14, 40):
            source = f'100x60\nl.x:10,30 {10+length},30\n!play 2\n!flow 0 1 x'
            node = parse(source).find('.//{*}circle')
            diameter = 2*float(node.get('r')) + float(node.get('stroke-width'))
            self.assertAlmostEqual(diameter,min(length,14),places=4)
        # A U-turn has length even when the two endpoints coincide.
        route = '100x60\nl.x:10,30 90,30 10,30\n!play 2\n!flow 0 1 x'
        self.assertEqual(parse(route).find('.//{*}circle').get('r'),'6')

    def test_bounds_and_literal_text(self):
        src='320x160\nt.x 20,10:!show 1 2 & 3\n'
        self.assertNotIn('<style',compile_scene(src))
        with self.assertRaisesRegex(ValueError,'limit 128'):
            parse(src+'!play 5\n!show 1 1'+' x'*129)
        with self.assertRaisesRegex(ValueError,'256 KiB'):
            parse(src+'!play 5\n!show 1 1 x'+' '*262144)


if __name__=='__main__':
    unittest.main()
