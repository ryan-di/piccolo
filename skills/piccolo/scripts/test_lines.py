"""In addition to the upstream XML tests."""
from draw import scene,compile_scene
from piccolo import render
from pathlib import Path
from xml.etree import ElementTree as ET

def side_pins():
    def points(src):
        tree = ET.fromstring(compile_scene(src, 'clean'))
        return [[tuple(map(float, p.split(','))) for p in line.get('points').split()]
                for line in tree.findall('{*}polyline')]

    box = '400x300\nbox.x 100,60 200x120\n'
    for edge, expected in [('n', [(160,60),(240,60)]), ('s', [(160,180),(240,180)]),
                           ('w', [(100,96),(100,144)]), ('e', [(300,96),(300,144)])]:
        a,b,pins = points(box + f'a.a1:20,10 x.{edge}30\na.a2:350,260 x.{edge}70\nl:a1.p1 a2.p1')
        assert pins == expected
        for (start,tip),(x,y) in zip((a,b),pins):
            assert tip != (x,y)
            assert abs((tip[0]-x)*(start[1]-y) - (tip[1]-y)*(start[0]-x)) < 1e-6
    assert points(box + 'l:x.n25 180,210 x.e75') == [[(150,60),(180,210),(300,150)]]
    assert points(box + 'a.k via=x:20,40 x.w70\nl:k.p1 x.sw x.w') == [
        [(20,40),(60,40),(60,144),(95.5,144)], [(60,40),(100,180),(100,120)]]
    for bad in ('w24','n76','e-1','sw30','s030','n30.5','c50'):
        try:
            points(box + 'a:0,0 x.' + bad)
        except ValueError as e:
            assert 'line 3:' in str(e)
        else:
            raise AssertionError(bad)

    for label in ('Go','Go|Next|Done'):
        src = f'400x300\ncol 100,40 gap40\n box.x wrap150 pad8:{label}\n box.y 100x40:Y\n'
        tree = ET.fromstring(compile_scene(src + 'a via=x:0,0 x.w30\na via=x:0,220 x.w70\na via=y:x.s y.n'))
        ys = [float(e.get('transform').split(')')[0].split()[1]) for e in tree
              if 'rotate(' in e.get('transform','')]
        assert len(ys) == 3
        for y, part in zip(ys, (.3,.7)):
            assert abs(y - (40 + (ys[2]+4.5-80)*part)) < 1e-6


def test():
    side_pins()
    src='800x600\n=job box 130x50 blue\njob.a 40,90:Tom & Zoe\njob.b 300,90:Done\na ~123456,3:a.e b.w\nt20 @a.s/0,20/n:1 < 2: yes'
    s=compile_scene(src)
    assert 'Tom &amp; Zoe' in s and '1 &lt; 2: yes' in s and '#123456' in s
    assert s==compile_scene(src)
    assert compile_scene('800x600\nbox 50,30 160x90:foo|bar')
    assert compile_scene('row gap8 pad4\nbox 80x70:A\ncol gap8\n t:Yes\n t:No')
    assert compile_scene('800x600\nl.k:10,20 100,300 30,10\na via=x:k.p1 45,30')
    assert compile_scene('800x600\nt -1,0:label\nl ~123,2:1,2 3,4')
    for data in ['', '800x600\nnope 0,0', '800x600\na:foo.e bar.w', '800x600\nbox.x\nbox.x', '800x600\npath:bad!', '800x600\n=hi t\ntext:hi','800x600\nt:L\n t:bad','800x600\n'*4098]:
        try:compile_scene(data)
        except ValueError:pass
        else:raise AssertionError(data[:50])
    for f in Path(__file__).resolve().parents[1].joinpath('examples').glob('*.xml'):
        assert compile_scene(f.read_text(),'board')==render(f.read_text(),'board')
    print('line checks passed')
if __name__=='__main__':test()
