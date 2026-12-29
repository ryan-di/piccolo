"""Arrow ink retreats while placement and logical route vertices stay put."""
import contextlib
import io
import re
import unittest
from xml.etree import ElementTree as ET

from draw import compile_scene
from piccolo import STYLES


def svg(code, style='clean'):
    return ET.fromstring(compile_scene(code, style))


def heads(tree):
    return [tuple(map(float,re.findall(r'[( ]([0-9.e+-]+)',e.get('transform'))))
            for e in tree.iter() if 'rotate(' in e.get('transform','')]


def lines(tree):
    return [[tuple(map(float,p.split(','))) for p in e.get('points').split()]
            for e in tree.findall('{*}polyline')]


class Clearance(unittest.TestCase):
    scene = '420x300\nbox.x 100,60 200x120 ~123,2\n'

    def test_sides(self):
        code = self.scene+'a:0,96 x.w30\na:350,144 x.e70\na:160,5 x.n30\na:240,248 x.s70'
        for style in STYLES:
            with self.subTest(style=style):
                tips = heads(svg(code,style))
                self.assertEqual([h[:2] for h in tips],[(95.5,96),(304.5,144),(160,55.5),(240,184.5)])
                self.assertEqual([abs(h[2]) for h in tips],[0,180,90,90])

    def test_orthogonal_and_vertices(self):
        s = self.scene+'a.k via=x:20,40 x.w70\nl:k.p0 k.p1 k.p2 k.p3 x.sw'
        shaft,anchors = lines(svg(s))
        self.assertEqual(shaft,[(20,40),(60,40),(60,144),(95.5,144)])
        self.assertEqual(anchors,shaft[:-1]+[(100,144),(100,180)])
        s = self.scene+'a.k:30,42 200,42 x.n x.n\nl:k.p2 k.p3'
        self.assertEqual(lines(svg(s)),[[(30,42),(200,42),(200,55.5)],[(200,60)]*2])

    def test_unbound(self):
        s = self.scene+'a:20,120 100,120\nl:15,120 x.w\na:15,120 x.c\na:20,60 x\nl.ln:20,90 80,90\na:10,10 ln.p1'
        self.assertEqual([h[:2] for h in heads(svg(s))],[(100,120),(200,120),(200,120),(80,90)])
        self.assertEqual(lines(svg(s))[1][-1],(100,120))

    def test_diagonal_and_short(self):
        u,v,a,_ = heads(svg(self.scene+'a:20,40 x.w'))[0]
        self.assertAlmostEqual(u,95.5)
        self.assertAlmostEqual(v,115.5)
        self.assertAlmostEqual(a,45)
        for d in [12,6,1,.25]:
            with contextlib.redirect_stderr(io.StringIO()) as log:
                tree = svg(self.scene+f'a:30,20 {100-d},120 x.w')
            self.assertEqual('limited arrow clearance' in log.getvalue(),d<8)
            u,v,a,scale = heads(tree)[0]
            self.assertTrue(100-d<u<100)
            self.assertEqual((v,a),(120,0))
            self.assertGreater(scale,0)
            self.assertEqual(lines(tree)[0][-1],(u,v))
        with self.assertRaisesRegex(ValueError,'no length'):
            svg(self.scene+'a:x.w x.w')

    def test_grazing_and_placement(self):
        with contextlib.redirect_stderr(io.StringIO()) as log:
            tree = svg(self.scene+'a.bad:96,8 x.w\nbox @bad.p1/10,10/nw 20x20')
        self.assertIn('line 3: limited arrow clearance at x.w', log.getvalue())
        self.assertLess(heads(tree)[0][0],100)
        placed = tree.findall('{*}rect')[-1]
        self.assertEqual((float(placed.get('x')),float(placed.get('y'))),(110,130))

    def test_controls(self):
        code = ('400x200\ng.area 125,25 110x120 +fff ~345,4\n'
                'a:15,85 area.w\ng.hidden 250,25 100x120\na:235,85 hidden.w\n'
                'a:10,10 area.nw\npath ~345,2:M0 85H125')
        tree = svg(code)
        self.assertEqual(heads(tree)[0][:2],(119.2,85))
        self.assertEqual(heads(tree)[1][:2],(250,85))
        self.assertLess(heads(tree)[2][0],125)
        self.assertEqual(tree[-1].get('d'),'M0 85H125')

    def test_both_pins(self):
        s = self.scene+'box.y 350,60 56x120\na.r:x.e30 y.w30\nl:r.p0 r.p1'
        self.assertEqual(lines(svg(s)),[[(304.5,96),(345.5,96)],[(300,96),(350,96)]])
        s = self.scene+'a:x.e 350,120\na:300,120 350,120\nl:x.e 350,120'
        self.assertEqual(lines(svg(s)),[[(304.5,120),(350,120)],[(300,120),(350,120)],[(300,120),(350,120)]])
        s = self.scene+'box.y 350,30 56x100\na.r via=x:x.e y.w\nl:r.p0 r.p3'
        self.assertEqual(lines(svg(s)),[[(304.5,120),(325,120),(325,80),(345.5,80)],[(300,120),(350,80)]])

    def test_shared_budget(self):
        for d in (.5,3,6,8,12,16,18,40):
            for via in ('',' via=x'):
                s = self.scene+f'box.y {300+d},60 50x120\na{via}:x.e y.w'
                with contextlib.redirect_stderr(io.StringIO()):
                    tree = svg(s)
                route = lines(tree)[0]
                start,end = route[0][0],route[-1][0]
                self.assertTrue(300<start<end<300+d)
                self.assertGreaterEqual(end-start,.5*d-1e-6)
                self.assertAlmostEqual(start-300,300+d-end)
                self.assertEqual(heads(tree)[0][0],end)
                self.assertGreater(heads(tree)[0][3],0)

    def test_short_head(self):
        code = self.scene+'box.y 314,60 50x120\na:x.e y.w'
        for style in STYLES:
            # Tapered heads already cap arm length at 45% of the shaft.
            tapered = style in ('board','board2','boardwide','wash')
            with contextlib.redirect_stderr(io.StringIO()) as log:
                self.assertAlmostEqual(heads(svg(code,style))[0][3],2 if tapered else 1.4)
            self.assertIn('limited arrow clearance',log.getvalue())
            via = code.replace('a:x.e','a via=x:x.e')
            self.assertAlmostEqual(heads(svg(via,style))[0][3],2 if tapered else 1.54)

    def test_repeats_and_bends(self):
        code = self.scene+'box.y 350,10 50x50\na.r:x.e x.e 312,120 312,35 y.w y.w\nl:r.p0 r.p1 r.p4 r.p5'
        shaft,bounds = lines(svg(code))
        self.assertEqual(shaft,[(304.5,120),(312,120),(312,35),(345.5,35)])
        self.assertEqual(bounds,[(300,120)]*2+[(350,35)]*2)
        with contextlib.redirect_stderr(io.StringIO()) as log:
            tree = svg(self.scene+'a:x.e 301,120 301,20 303,20 x.ne')
        self.assertIn('at x.e',log.getvalue())
        self.assertEqual(lines(tree)[0][1:4],[(301,120),(301,20),(303,20)])

    def test_xml(self):
        s = '<g s="400 240"><def name="end" as="box" s="80 120" pen="234 12"/><end id="x" at="120,20"/><a pen="345 4">20,80 x.w</a></g>'
        self.assertEqual(heads(svg(s))[0][:2],(108,80))
        self.assertEqual(lines(svg(s))[0],[(20,80),(108,80)])

    def test_light_arrows(self):
        for sw in (1,2,3,5,8):
            for end in ('230,40','15,40','35,125','120,30 120,110','210,92 210,92'):
                src=f'260x160 +fff\na ~125,{sw}:30,40 {end}'
                for style in ('board','board2','boardwide','wash'):
                    tree=svg(src,style)
                    self.assertEqual(heads(tree),heads(svg(src,'clean')))
                    shaft,tip=tree[-2:]
                    self.assertEqual(shaft.get('fill'),'none')
                    self.assertLess(float(shaft.get('stroke-width')),sw)
                    self.assertEqual(tip.get('d').count('A'),2)
                    self.assertNotIn('stroke-dasharray',tip.attrib)
                    self.assertEqual(tip.get('stroke'),'none')
                    self.assertEqual(len(tree),5)
                    self.assertFalse('filter' in shaft.attrib or 'filter' in tip.attrib)
                    self.assertNotIn('C',shaft.get('d'))
                    w=float(shaft.get('stroke-width'))
                    for r in re.findall(r'A([0-9.e+-]+) ',tip.get('d')):
                        self.assertAlmostEqual(2*float(r)*heads(tree)[0][-1],w)
                    self.assertEqual(shaft.get('stroke'),tip.get('fill'))

    def test_nearby_bend(self):
        # A 4px head used to reach back across the preceding vertical leg.
        tree=svg('220x200\na ~123,4:30,40 140,40 140,120 160,120','board2')
        x,y,angle,scale=heads(tree)[0]
        self.assertEqual((x,y,angle),(160,120,0))
        for arm in tree[-1].get('d').split('M')[1:]:
            before,after=arm.split('A')
            outer=float(before.split()[-2])
            radius,_,_,_,_,inner=map(float,after.split()[:6])
            self.assertGreater(x+scale*(min(outer,inner)-radius),140+2)

    def test_arrow_and_line(self):
        code='<g s="280 120"><l pen="123 2">10,30 260,30</l><a pen="123 2 6">10,90 260,90</a></g>'
        for style in ('board','board2','boardwide','wash'):
            tree=svg(code,style)
            self.assertIn('C',tree[-3].get('d'))
            self.assertEqual(tree[-2].get('stroke-dasharray'),'6.0 4.5')
            self.assertNotIn('stroke-dasharray',tree[-1].attrib)
            self.assertEqual(heads(tree)[0][:2],(260,90))

    def test_independent_line_styles(self):
        for preset in STYLES:
            for mode in ('sketch','mono'):
                code=(f'320x140 +fff\nbox.x 200,20 100x100 blue\n'
                      f'a.k line={mode}:10,70 x.w30\nl line={mode}:k.p0 k.p1')
                tree=svg(code,preset)
                self.assertEqual(heads(tree)[0][:2],(195.5,50+4.5*20/190))
                self.assertNotIn('_line',ET.tostring(tree,encoding='unicode'))
                elements=list(tree.iter())
                i=next(j for j,e in enumerate(elements) if 'rotate(' in e.get('transform',''))
                shaft,tip,plain=elements[i-1:i+2]
                self.assertEqual(tip.get('d').count('A'),2)
                for node in (shaft,plain):
                    self.assertEqual(node.get('fill'),'none')
                    self.assertEqual('Q' in node.get('d'),mode=='sketch')
                xy=list(map(float,re.findall(r'-?[\d.]+',plain.get('d'))))
                self.assertEqual(xy[:2]+xy[-2:],[10,70,200,50])

    def test_default_and_definitions(self):
        code='240x90\na:15,45 220,45'
        for preset in ('board','board2','boardwide','wash','watercolor'):
            self.assertEqual(compile_scene(code,preset),
                             compile_scene(code.replace('a:','a line=sketch:'),preset))
        doc=svg('240x90\n=edge a line=mono\nedge:15,15 220,15\nedge line=sketch:15,70 220,70')
        self.assertNotIn('Q',doc[-4].get('d'))
        self.assertIn('Q',doc[-2].get('d'))
        self.assertEqual(heads(doc)[0][:2],(220,15))
        self.assertTrue(doc[-1].get('d').startswith('M0 0'))
        for mode in ('sketch','mono'):
            code=f'240x100\nl.k:24,20 110,60\na line={mode}:24,80 k.p1'
            tree=svg(code)
            self.assertEqual(heads(tree)[0][:2],(110,60))
            self.assertTrue(tree[-1].get('d').startswith('M0 0'))
        for bad in ('a line=tiny:1,2 30,40','box line=mono','path line=mono:M0 0L50 50',
                    '=bad t line=mono','l line=mono line=sketch:0,0 10,20'):
            with self.assertRaisesRegex(ValueError,'line 2'):
                svg('200x100\n'+bad)
        doc=svg('<g s="240 90"><a line="sketch">20,12 230,60</a></g>')
        self.assertIn('Q',doc[-2].get('d'))

    def test_bowed_arc(self):
        code='360x160\na line=sketch:12,40 330,40\na line=sketch:12,100 330,100'
        doc=svg(code)
        self.assertEqual(ET.tostring(doc),ET.tostring(svg(code)))
        strokes=[]
        for y,shaft in ((40,doc[-4]),(100,doc[-2])):
            self.assertEqual(shaft.get('fill'),'none')
            self.assertGreater(float(shaft.get('stroke-width')),0)
            pts=list(map(float,re.findall(r'-?[\d.]+',shaft.get('d'))))
            xs,ys=pts[::2],pts[1::2]
            self.assertEqual(xs,sorted(xs))
            offsets=[v-y for v in ys]
            self.assertEqual(offsets[0],0)
            self.assertEqual(offsets[-1],0)
            self.assertEqual(len(offsets),3)
            # At t=.5 the quadratic reaches half the control point's offset.
            bow = abs(offsets[1])/2
            self.assertGreater(bow,3)
            self.assertLessEqual(bow,5)
            strokes.append(offsets)
        self.assertNotEqual(*strokes)
        tree=svg('200x150\nl line=sketch:10,20 180,20 180,20 180,110')
        path=tree[-1].get('d')
        self.assertIn('180.00000 20.00000',path)
        self.assertTrue(path.endswith('180.00000 110.00000'))

    def test_reflow(self):
        previous = 0
        for w in [300,120]:
            code = (f'500x400\ncol 80,40 gap40 align=start\n box.x wrap{w}:A longer label for review\n'
                    ' box.y 120x60:Next\na via=y:x.s y.n\na via=x:0,30 x.w70')
            tree = svg(code,'board2')
            u,v,_,_ = heads(tree)[0]
            self.assertGreater(v,previous)
            self.assertEqual(u,140)
            self.assertAlmostEqual(heads(tree)[1][1],40+.7*(v+4.5-80))
            previous = v


if __name__=='__main__':
    unittest.main()
