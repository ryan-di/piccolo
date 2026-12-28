"""Check the watercolor preset's deterministic local renders and layout."""
import re
from pathlib import Path
import xml.etree.ElementTree as ET
from draw import compile_scene

N = {'s':'http://www.w3.org/2000/svg'}
root = Path(__file__).resolve().parents[1]
for f in (root/'examples').iterdir():
    if f.suffix not in ('.pic','.xml'): continue
    source = f.read_text()
    base = compile_scene(re.sub(r' fade=[nsew]\b','',source),'board2')
    svg = compile_scene(source,'wash')
    assert svg == compile_scene(source,'wash'), f
    before,after = ET.fromstring(base),ET.fromstring(svg)
    assert before.attrib == after.attrib, f
    def label_layout(r):
        return [(e.text, e.get('x'),e.get('y'),e.get('font-size'),e.get('text-anchor')) for e in r.findall('s:text',N)]
    assert label_layout(before)==label_layout(after), f
    assert '_wash=' not in svg and '_fade=' not in svg and 'data:image/' not in svg, f
    assert 'url(#graphite)' in svg and 'url(#wash-pigment)' in svg, f
    # Direct rasterization, no browser; check valid nonempty PNGs.
    import resvg_py
    png = resvg_py.svg_to_bytes(svg_string=svg,skip_system_fonts=True)
    assert png.startswith(b'\x89PNG\r\n\x1a\n') and len(png)>1000, f
    print(f.name, 'OK', len(svg), 'SVG bytes',len(png),'PNG bytes')
print('watercolor checks passed')

def check_invalid(source, style='wash'):
    try: compile_scene(source,style)
    except ValueError as e: assert 'fade' in str(e),str(e)
    else: raise AssertionError(source)
for direction in 'nsew':
    source=f'100x100\npath +85ac9f ~none fade={direction}:M10 10 L90 10 L90 90 L10 90 Z'
    svg=compile_scene(source,'wash')
    assert 'id="wash-fade-1"' in svg and 'stop-opacity="0"' in svg
    check_invalid(source,'board2')
for src in ('box 10,10 60x60 blue fade=s','path ~111 fade=s:M10 10 L90 90',
            'path +abcdef fade=x:M10 10 L90 90 Z'):
    check_invalid('100x100\n'+src)
# Raw axis-aligned paths need an unfiltered stroke backup: their filter
# bounding boxes have zero height or width in standards-compliant renderers.
svg=ET.fromstring(compile_scene('100x100\npath ~121212,2:M10 20 L90 20\npath ~121212,2:M10 30 L10 90','wash'))
for d in ('M10 20 L90 20','M10 30 L10 90'):
    strokes=[e for e in svg.findall('s:path',N) if e.get('d')==d]
    assert any(e.get('stroke')!='none' and e.get('filter') is None for e in strokes)
    assert any(e.get('filter')=='url(#graphite)' for e in strokes)
print('fade validation and graphite continuity passed')
