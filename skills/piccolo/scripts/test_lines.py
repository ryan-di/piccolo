"""In addition to the upstream XML tests."""
from draw import scene,compile_scene
from piccolo import render
from pathlib import Path
from xml.etree import ElementTree as ET
def test():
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
