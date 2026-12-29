"""Check layout, bindings, CLI execution and rejected input."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import sys
import xml.etree.ElementTree as ET

cli = Path(__file__).with_name('piccolo.py').resolve()
with TemporaryDirectory() as d:
    src,out = Path(d)/'in.xml',Path(d)/'out.svg'

    def call(xml,ok=True,style=()):
        src.write_text(xml,encoding='utf8')
        r = run([sys.executable,'-I','-S','-B',cli,src,out,*style],capture_output=True)
        assert (r.returncode==0)==ok and b'Traceback' not in r.stderr, r.stderr
        if ok:
            return ET.parse(out).getroot()

    for p in (cli.parents[1]/'examples').glob('*.xml'):
        call(p.read_text(encoding='utf8'))
    flow = (cli.parents[1]/'examples/flow.xml').read_text(encoding='utf8')
    def points(svg):
        return [(e.text,e.get('x'),e.get('y'),e.get('transform'))
                for e in svg if e.tag.endswith('}text') or 'rotate' in e.get('transform','')]
    clean = points(call(flow))
    for name in ['pen','board']:
        result = call(flow,style=[name])
        actual = points(result)
        assert result.find('.//{*}use') is not None
        if name == 'pen':
            assert actual == clean
        else:
            # Measured lettering moves free captions, leaving pins and centered labels fixed.
            captions = {'Where does a return go?', 'Yes', 'No'}
            assert [x for x in actual if x[0] not in captions] == [x for x in clean if x[0] not in captions]
            assert [x[0] for x in actual] == [x[0] for x in clean]
        assert ET.tostring(result)==ET.tostring(call(flow,style=[name]))
    arrow = call('<g s="64 30" bg="fff"><a pen="369 3 6">22,15 32,15</a></g>',style=['board'])
    assert arrow[2].get('fill')=='#fff' and len(arrow)==5
    assert 'stroke-dasharray' not in arrow[-1].attrib and arrow[-1].get('d').count('M')==2
    assert len(call('<g s="20 20"/>',style=['board']))==2
    assert call('<g s="20 20" bg="eef2fc"/>',style=['board'])[2].get('fill')=='#eef2fc'
    call(flow,False,['unknown'])
    for w in (200,300):
        root = call(f'''<row s="{w} 60" gap="40" pad="10">
        <def name="n" as="box" s="* *"/><def name="m" as="n" bg="fff"/>
        <n id="x"/><m id="y"/><a id="e" via="x">x.e y.w</a>
        <t align="center" at="e.p1 0,-5 s">&amp;</t></row>''')
        assert float(root[0].get('width')) == (w-60)/2
        assert root[-1].text == '&' and float(root[-1].get('x')) == w/2
    for bad in ('<!DOCTYPE g><g/>','<g>', '<row typo="1"/>', '<g s="9000 2"/>',
                '<row><t id="x"/><t id="x"/></row>', '<script/>', '<l>0,0 missing</l>',
                '<t ink="url(x)">a</t>', '<path>M0 0L4</path>', '<o s="NaN"/>'):
        call(bad if bad[0:2] in ('<!','<g') else f'<row s="10 10">{bad}</row>',False)
    if '--png' in sys.argv:
        png = out.with_suffix('.png')
        for style in ('clean','pen','board'):
            svg = call(flow,style=[style])
            run([sys.executable,'-I','-B',cli,src,png,style],check=True)
            header = png.read_bytes()[:24]
            assert header[:8]==b'\x89PNG\r\n\x1a\n'
            assert [int.from_bytes(header[i:i+4],'big') for i in (16,20)]==[
                2*int(svg.get(k)) for k in ('width','height')]

        # Both CLIs rasterize at the requested scale without changing layout.
        for script in (cli,cli.with_name('draw.py')):
            def export(code, options=(), error=None, ext='.png'):
                path=Path(d)/('scale'+ext)
                path.unlink(missing_ok=True)
                src.write_text(code,encoding='utf8')
                r=run([sys.executable,'-B',script,src,path,*options],capture_output=True)
                if error:
                    assert r.returncode and not path.exists() and error in r.stderr, r.stderr
                    return
                assert not r.returncode,r.stderr
                return path.read_bytes()

            sample='<g s="101 47" bg="fff"><l pen="235 1">3,9 95,40</l></g>'
            vector=export(sample,ext='.svg')
            assert ET.fromstring(vector).get('viewBox')=='0 0 101 47'
            default=export(sample)
            assert default==export(sample,['--scale','2'])
            if script!=cli:
                pic='101x47\nl ~235,1:3,9 95,40'
                assert export(pic)==default
                assert export(pic,['--scale','1'])==export(sample,['--scale','1'])
            for scale in (1,2):
                data=export(sample,['board','--scale',str(scale)])
                assert [int.from_bytes(data[i:i+4],'big') for i in (16,20)]==[101*scale,47*scale]
            for args in (['--scale'],['--scale','0'],['--scale','3'],['--scale','1.5'],
                         ['--scale','-1'],['--scale','1','--scale','2']):
                export(sample,args,b'--scale')
            export(sample,['--scale','1'],b'PNG',ext='.svg')
            for size in ('4097 1','2001 2000'):
                export(f'<g s="{size}" bg="fff"/>',error=b'--scale 1')
            large='<g s="8192 1" bg="fff"/>'
            assert int.from_bytes(export(large,['--scale','1'])[16:20],'big')==8192
            assert ET.fromstring(export(large,ext='.svg')).get('width')=='8192'
print('Piccolo checks passed')
