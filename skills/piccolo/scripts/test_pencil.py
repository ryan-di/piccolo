"""Geometry and grammar tests, no rasterizer required."""
from random import Random
from xml.etree import ElementTree as ET
import contextlib, io, unittest
from draw import compile_scene
from pencil import curves, penrail
from piccolo import validate_path


def render(code,style='pencil'):
    return ET.fromstring(compile_scene('640x430\n'+code,style))


def tips(svg):
    return [e.get('transform') for e in svg.iter() if 'rotate(' in e.get('transform','')]


class Pencil(unittest.TestCase):
    def test_grammar(self):
        d='M10 20 12 21 l2 3 8 1 h1e1v-4q8-2 7 9T45 33c-3-5 1 1 4 6s5 3 12 11a6 9 0 0112 0ZM0 0H8V5'
        first,second=curves(d,validate_path)
        self.assertEqual((first[0],first[-1],second[-1]),(10+20j,10+20j,8+5j))
        for v in (12+21j,32+21j,39+30j,45+33j,49+39j,61+50j,73+50j):
            self.assertIn(v,first)
        a=curves('M0 20A10 10 0 0 1 20 20',validate_path)[0]
        self.assertLess(min(p.imag for p in a),10.2)
        self.assertTrue(all(abs(abs(p-(10+20j))-10)<1e-6 for p in a))
        def trace(d):return curves(d,validate_path)
        self.assertEqual(trace('m4 2 12 0 1 3z l3 2'),trace('M4 2L16 2L17 5Z M4 2L7 4'))
        self.assertEqual(trace('M0 0 Q4 8 8 0T16 0'),trace('M0 0 Q4 8 8 0Q12 -8 16 0'))
        self.assertEqual(trace('M0 0 C3 4 8 9 9 8S15 12 18 9'),trace('M0 0 C3 4 8 9 9 8C10 7 15 12 18 9'))

    def test_pressure(self):
        for d in ['M7 8H307','M7 8H9']:
            pts=curves(d,validate_path)[0]
            rail=penrail(pts,10,'090',Random(1),True)
            self.assertEqual((rail[0][0],rail[-1][0]),(pts[0],pts[-1]))
            self.assertEqual((rail[0][2],rail[-1][2]),(0,0))
            self.assertGreater(max(p[2] for p in rail),7)
        loop=render('path ~333,4 p=157:M0 8L4 8L8 14Z')
        self.assertTrue(loop.findall('.//{*}g[@data-curve]'))
        self.assertTrue(render('path ~444,6:M90 90L90 90').findall('.//{*}circle'))

    def test_reflow(self):
        bottoms=[]
        for w in [320,130]:
            code=f'col 220,12 gap30\n box.x blue wrap{w} pad12:Review and check the shipment date\n box.y green 172x52:Done\na:30,50 x.w30\na:30,85 x.w70\na:x.s y.n'
            before,after=render(code,'board2'),render(code)
            self.assertEqual(tips(before),tips(after))
            self.assertEqual(len(tips(after)),3)
            bottoms.append(tips(after)[-1])
            def labels(svg):
                return [(e.text,e.attrib)for e in svg.findall('.//{*}text')]
            self.assertEqual(labels(before),labels(after))
        self.assertNotEqual(*bottoms)

    def test_edit(self):
        part='path ~333,6 p=191:M45 80Q120 12 210 92'
        curve=lambda s: ET.tostring(render(s).findall('.//{*}g[@data-curve]')[-1])
        self.assertEqual(curve(part),curve('t20 2,2:More\n'+part))
        self.assertNotEqual(curve(part),curve(part.replace('191','919')))
        a='path +dd905a shade=79 ~444,3,5:M20 30H110V160H20Z'
        self.assertNotEqual(curve(a),curve(a.replace('79','-32')))
        self.assertTrue(render(a).findall('.//{*}path[@stroke-dasharray]'))
        self.assertIn('data-curve',compile_scene('<g s="240 180"><path pen="333 4" p="151">M10 10L40 50</path></g>','pencil'))
        with contextlib.redirect_stderr(io.StringIO())as log:
            render('t18 12,12 wrap220:Hello 東京')
        self.assertIn('system',log.getvalue())

    def test_options(self):
        for x in ['box p=39','l shade=60:0,0 3,5','path p=00','path p=5','path p=9753197531975',
                  'path p=90 p=50','path p=123 ~none','path p=49 ~369,0','path p=19 ~789,2,4',
                  'path shade=25','path +ddd shade=181','path +dcc shade=flat fade=s',
                  'path +abc shade=40 shade=60','path +aac shade=nan','path +abc shade=-181']:
            with self.assertRaisesRegex(ValueError,'line 2'):
                render(x+':M0 0L20 30')
        for style in ('clean','board2','wash','graphite','blueprint','editorial','modern'):
            with self.assertRaisesRegex(ValueError,'pencil'):
                render('path p=191:M10 10L20 20',style)
        for f in 'nsew':
            for a in ('-180','180','0'):
                s=f'=chalk path +aac ~none shade={a} fade={f}\nchalk:M0 10L120 10L90 100Z'
                self.assertEqual(ET.tostring(render(s)),ET.tostring(render(s)))


if __name__=='__main__':
    unittest.main()
