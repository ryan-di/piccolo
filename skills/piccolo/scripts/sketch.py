"""Optional, deterministic paint pass over Piccolo's already positioned elements."""
from functools import lru_cache
import zlib
import math
import random
import struct
from pathlib import Path
from xml.etree.ElementTree import SubElement as add


ASSETS = Path(__file__).resolve().parents[1]/'assets'


@lru_cache(maxsize=1)
def licenses_text():
    parts = (ASSETS/'OFL.txt').read_text(encoding='utf-8').split('=== ')
    return dict(section.split(' ===\n',1) for section in parts[1:])


class Face:
    """Index a face once. Decode and cache just the glyphs a drawing uses."""
    def __init__(self, data):
        header, size = struct.unpack_from('>HH',data)
        i, j = 4+header, 4+header+size
        self.entries = {}
        self.ready = {}
        for cp, width, n, m in struct.iter_unpack('>HBBH',data[4:i]):
            self.entries[chr(cp)] = width, data[i:i+n], data[j:j+m]
            i += n
            j += m

    def __contains__(self,c):
        return c in self.entries

    def __getitem__(self,c):
        if c not in self.ready:
            width, ops, offsets = self.entries[c]
            xy, parts, i = [0,0], [], 0
            for op in ops:
                if op!=7:  # An implicit lineto has no letter in the SVG.
                    parts.append('MLQHVZC'[op])
                axis = int(op==4)
                for _ in range((2,2,4,1,1,0,6,2)[op]):
                    xy[axis] = (xy[axis]+offsets[i]) & 255
                    parts.append(str(xy[axis]-69))
                    axis ^= 1
                    i += 1
            self.ready[c] = width, ' '.join(parts)
        return self.ready[c]


@lru_cache(maxsize=6)
def load_face(name):
    return Face(zlib.decompress((ASSETS/(name+'.z')).read_bytes()))


def rgb(c):
    return bytes.fromhex(''.join(v*2 for v in c[1:]) if len(c)==4 else c[1:])


def mix(c, other, t):
    return '#' + bytes(round(a+(b-a)*t) for a,b in zip(rgb(c),rgb(other))).hex()


@lru_cache(maxsize=1024)
def glyph_bounds(d, axis=1):
    # Absolute outlines from glyphs(). Include internal Bezier extrema, not
    # off-curve control points. M may contain implicit lineto pairs.
    tokens, values, i = d.split(), [], 0
    while i < len(tokens):
        if tokens[i].isalpha():
            op = tokens[i]
            i += 1
        if op == 'Z':
            continue
        n = dict(M=2, L=2, H=1, V=1, Q=4, C=6)[op]
        i += n
        if op == ('H' if axis else 'V'):
            continue
        end = int(tokens[i-1 if n==1 else i-2+axis])
        if op in ('Q', 'C'):
            start, ctrl = values[-1], int(tokens[i-n+axis])
            if op == 'Q':
                a, b, c = 0, start-2*ctrl+end, 2*(ctrl-start)
            else:
                other = int(tokens[i-4+axis])
                a, b, c = end-start+3*(ctrl-other), 3*(start-2*ctrl+other), 3*(ctrl-start)
            # value(t) = start + c*t + b*t² + a*t³
            det = b*b-3*a*c
            if a:
                roots = [(v-b)/(3*a) for v in (math.sqrt(det), -math.sqrt(det))] if det >= 0 else []
            else:
                roots = [-c/(2*b)] if b else []
            values.extend(start+t*(c+t*(b+t*a)) for t in roots if 0 < t < 1)
        values.append(end)
    return min(values), max(values)


def ink_bounds(font, s, baseline, sy, weight):
    # Ink relative to line center. The vertical transform inverts font y.
    bounds = [glyph_bounds(font[c][1]) for c in s if font[c][1]]
    if not bounds:
        return 0, 0
    top = max(v[1] for v in bounds) + weight/2
    bottom = min(v[0] for v in bounds) - weight/2
    return baseline-top*sy, baseline-bottom*sy


def legacy_scale(pen, size, bold):
    sy = size*(1.08 if pen else .95)/144
    weight = (4.5 if pen else 4) if bold else (.7 if pen else .9)
    return sy, weight, 0 if pen else .055*size


def legacy_vertical(style):
    font = load_face(style)
    def measure(s, size, bold):
        if any(c not in font for c in s):
            return None
        sy, weight, shift = legacy_scale(style=='pen', size, bold)
        return ink_bounds(font, s, .35*size-shift, sy, weight)
    return measure


class Typography:
    # The same selector serves layout, wrapping and paint.
    def __init__(self, style):
        from presets import PRINT
        self.style = style
        self.weight = PRINT[style].weight
        self.faces = {}

    def select(self, size, bold):
        face = 'heavy' if bold else 'sans'
        if self.style=='blueprint':
            face = 'mono'
        if face not in self.faces:
            self.faces[face] = lettering(face)
        return self.faces[face]


def lettering(style):
    # The same native advances set both flow sizes and painted anchors.
    narrow = style=='board2'
    face = {'board2':'pen', 'boardwide':'board'}.get(style,style)
    font = load_face(face)
    def run(s, size, bold):
        if any(c not in font for c in s):
            return None
        if face in ('sans','heavy','mono'):
            # Units in the compact font files are 1/144 em.
            step = 1 if face=='sans' and size<20 else 0
            sy = size/144
            sx = sy*(.89 if face=='mono' else 1)
            weight = (3.6 if bold else .35) if face=='mono' else .45
            span = sum(font[c][0] for c in s)+step*max(0,len(s)-1)
            return span*sx, step, sx, sy, weight
        # A little more space and weight at caption sizes.
        small = max(0,min(1,(28-size)/10))
        step = (4 if narrow else 6) + round(2*small)
        sy = size*((1.14 if narrow else .97) + .04*small)/144
        sx = sy*(1.04 if narrow else .96)
        span = sum(font[c][0] for c in s)+step*max(0,len(s)-1)
        return span*sx, step, sx, sy, (3.6 if bold else 1.25)+small*.35
    def vertical(s, measured):
        _, _, _, sy, weight = measured
        return ink_bounds(font, s, run.baseline*sy, sy, weight)
    def horizontal(s, measured):
        _, step, sx, _, weight = measured
        left, right, pos = math.inf, -math.inf, 0
        for c in s:
            advance, d = font[c]
            if d:
                lo, hi = glyph_bounds(d, 0)
                left, right = min(left, pos+lo), max(right, pos+hi)
            pos += advance + step
        return (left-weight/2)*sx, (right+weight/2)*sx
    run.horizontal = horizontal
    run.vertical = vertical
    run.baseline = {'pen':46, 'board':44}.get(face,46)
    run.font,run.face = font,face
    return run


def paint(svg, preset, width, metrics=None):
    pencil = preset=='pencil'
    graphite = preset=='graphite'
    pen = preset=='pen' or graphite
    flat = isinstance(metrics,Typography)
    if flat:
        from presets import crisp
    elif metrics:
        preset = metrics.face
    else:
        legacy_font = load_face(preset)
    src = list(svg)
    del svg[:]
    svg.set('xmlns:xlink','http://www.w3.org/1999/xlink')
    if flat:
        licenses = sorted({'sans' if f=='heavy' else f for f in metrics.faces})
    else:
        licenses = [preset]
    add(svg,'metadata').text = '\n'.join(licenses_text()[f] for f in licenses)
    defs = add(svg,'defs')
    seen = set()
    if pen:
        hatch = add(defs,'pattern',id='h',patternUnits='userSpaceOnUse',width='9',height='9')
        add(hatch,'path',d='M-1 1L1 -1M0 9Q5 4 9 0M8 10L10 8',
            stroke='#24364b',opacity='.112',fill='none')

    def label(el):
        s = el.text or ''
        size = float(el.get('font-size'))
        bold = el.get('font-weight')=='bold'
        face = metrics.select(size,bold) if flat else metrics
        font = face.font if face else legacy_font
        if not s or any(c not in font for c in s):
            if s and metrics:
                import sys
                print('warning: line uses system font, verify glyph coverage before export',file=sys.stderr)
            svg.append(el)
            return
        x,y = map(float,(el.get('x'),el.get('y')))
        if metrics:
            extent, step, sx, sy, weight = face(s,size,bold)
            y += face.baseline*sy - .35*size
        else:
            span = sum(font[c][0] for c in s)
            sy, weight, shift = legacy_scale(pen, size, bold)
            y -= shift
            sx = min(sy*(1.15 if pen else 1),width(s)*size*(1.05 if bold else 1)/max(1,span))
            extent, step = span*sx,0
        origin = {'start':0,'middle':.5,'end':1}[el.get('text-anchor')]
        ink = el.get('fill')
        group = add(svg,'g',{'aria-hidden':'true','fill':ink,'stroke':ink,
            'stroke-width':str(weight),
            'transform':f'translate({x-origin*extent:.4f} {y}) scale({sx:.7f} {-sy:.7f})'})
        pos = 0
        for c in s:
            advance,d = font[c]
            if d:
                key = (face.face if flat else 'u')+str(ord(c))
                if key not in seen:
                    add(defs,'path',id=key,d=d)
                    seen.add(key)
                add(group,'use',{'xlink:href':'#'+key,'x':str(pos)})
            pos += advance + step
        # Keep source text and anchors for extraction.
        el.set('opacity','0')
        svg.append(el)

    def brush(x,y,u,v):
        nonlocal done
        # Keep a thin central curve through each pin. Vary pressure on both sides.
        start, delta = complex(x,y), complex(u-x,v-y)
        L = abs(delta)
        if L < 1e-6:
            return f'C{x} {y} {u} {v} {u} {v}'
        normal = 1j*delta/L
        bow = rand(-1,1)*min(.004*L,4) if L>=6*sw and sw<=5 else 0
        def pt(t,b):
            p = start + delta*t + normal*b
            return f'{p.real:.2f} {p.imag:.2f}'
        if sw<=5 and 'stroke-dasharray' not in a and L>sw and len(pts)<256:
            n = max(3,math.ceil(18*L/run))
            left,right = [],[]
            for j in range(n+1):
                t = j/n
                f = (done+L*t)/run
                pressure = 1+.2*math.sin(phase+15*f)
                if tag=='polyline':
                    pressure *= min(1,.55+4.5*f,.4+5*(1-f))
                b = 4*bow*t*(1-t)
                half = sw*.5*pressure
                left.append(pt(t,b+half))
                right.append(pt(t,b-half))
            bands.append('M'+' '.join(left+right[::-1])+'Z')
        done += L
        return f'C{pt(1/3,4*bow/3)} {pt(2/3,4*bow/3)} {u} {v}'

    def line(points, move=True):
        x,y = points[0]
        d = f'M{x} {y}' if move else ''
        for u,v in points[1:]:
            if not pen:
                d += brush(x,y,u,v)
                x,y = u,v
                continue
            dx,dy = u-x,v-y
            a = min(.045,3.6/max(1,math.hypot(dx,dy))) if sw<=5 else 0
            d += 'C'
            for part in (.33,.67):
                jitter = rand(-a,a)
                d += f'{x+part*dx-jitter*dy:.2f} {y+part*dy+jitter*dx:.2f} '
            d += f'{u} {v}'
            x,y = u,v
        return d

    def contour(tag):
        if tag=='rect':
            x,y,w,h,r = map(float,(a[k] for k in ('x','y','width','height','rx')))
            r = min(r,w/2,h/2)
            d = f'M{x+r} {y}'
            corners = [(x+w,y,-r,0),(x+w,y+h,0,-r),(x,y+h,r,0),(x,y,0,r)]
            start = x+r,y
            for u,v,b,c in corners:
                end = u+b,v+c
                mid = (start[0]+end[0])/2,(start[1]+end[1])/2
                d += line([start,mid,end],False)
                start = u+c,v-b
                if r:
                    d += f'Q{u} {v} {start[0]} {start[1]}'
            return d+'Z'
        if tag=='ellipse':
            x,y,rx,ry = map(float,(a[k] for k in ('cx','cy','rx','ry')))
            d = f'M{x+rx} {y}'
            for u,v in [(1,0),(0,1),(-1,0),(0,-1)]:
                m,n = (rand(.49,.61),rand(.49,.61)) if pen else (rand(.53,.58),rand(.53,.58))
                d += f'C{x+rx*(u-m*v):.2f} {y+ry*(v+m*u):.2f} {x+rx*(n*u-v):.2f} {y+ry*(n*v+u):.2f} {x-rx*v} {y+ry*u}'
            return d+'Z'
        return line(pts+[pts[0]])+'Z' if tag=='polygon' else line(pts)

    # One seed slot per wrapped label keeps unrelated strokes stable as it reflows.
    extra_lines = 0
    for i,el in enumerate(src):
        tag,a = el.tag,el.attrib
        if tag=='text':
            if a.pop('_continuation',None):
                extra_lines += 1
            label(el)
            continue
        if pencil or tag=='_line':
            svg.append(el)
            continue
        if flat:
            crisp(el, preset)
            svg.append(el)
            continue
        if tag=='path':
            if graphite and 'rotate(' not in a.get('transform','') and a.get('fill','none')!='none' and max(rgb(a['fill']))<246:
                # Repeat the authored path for a pencil hatch without changing its outline.
                svg.append(el)
                add(svg,'path',d=a['d'],transform=a['transform'],fill='url(#h)')
                continue
            if 'rotate(' in a.get('transform',''):
                a.pop('stroke-dasharray',None)
                if not pen:
                    svg.append(el)
                    continue
                a.update(d='M-5 -2.4Q-2 -1.2 0 0Q-2.2 .8 -5 2.4',stroke=a['fill'],fill='none')
                a['stroke-width']='.83'
            svg.append(el)
            continue
        fill,stroke,sw = a['fill'],a['stroke'],float(a['stroke-width'])
        if (not i and tag=='rect' and float(a['x'])==float(a['y'])==0
                and all(float(a[k])>=int(svg.get(k))-1 for k in ('width','height'))):
            if pen and not graphite and fill!='none' and min(rgb(fill))>225:
                el.set('fill',mix(fill,'#fff8e6',.48))
            svg.append(el)
            continue
        # Leave full-bleed backgrounds square and aligned with the canvas.
        if not pen and tag=='rect' and stroke=='none' and any(
                float(a[k])==0 or float(a[k])+float(a[side])==int(svg.get(side))
                for k,side in [('x','width'),('y','height')]):
            svg.append(el)
            continue
        rand = random.Random(73+i-extra_lines).uniform
        area = tag in ('rect','ellipse','polygon')
        light = fill!='none' and min(rgb(fill))>246
        if area and fill!='none' and stroke=='none':
            stroke = mix(fill,'#1f2937',.28 if light else .65) if light or pen else '#1f2937'
            sw = 1 if light else (1.9 if pen else 2.5)
            if not pen and not light and tag=='rect' and float(a['height'])<=56:
                sw = 1.9
        pts = [tuple(map(float,q.split(','))) for q in a.get('points','').split()]
        bands,done = [],0
        if not pen:
            phase = rand(0,2*math.pi)
            cycle = pts+pts[:1] if tag=='polygon' else pts
            run = max(1,sum(math.dist(p,q) for p,q in zip(cycle,cycle[1:])))
            if tag=='rect':
                run = max(1,2*(float(a['width'])+float(a['height'])))
        d = contour(tag)
        if fill!='none':
            body = add(svg,'path',d=d,fill=mix(fill,'#fff9ed',.13) if pen and not graphite else fill)
            if not pen and area and not light:
                drift = min(.65*sw,1.6)
                body.set('transform',f'matrix(1 0 0 1 {rand(-drift,drift):.2f} {rand(-drift,drift):.2f})')
            if pen and area and not light and float(a.get('height',60))>(16 if graphite else 44):
                add(svg,'path',d=d,fill='url(#h)')
        if stroke!='none':
            attrs = {'fill':'none','stroke':stroke}
            if 'stroke-dasharray' in a:
                dash = a['stroke-dasharray']
                attrs['stroke-dasharray'] = dash if pen else f'{dash} {float(dash)*.75:g}'
            if pen and sw<=5 and 'stroke-dasharray' not in a:
                add(svg,'path',attrs,d=contour(tag),opacity='.73',**{'stroke-width':str(.57*sw)})
            thick = .79 if pen and sw<=5 else 1
            if bands:
                thick = .4 if tag=='polyline' else .8
                if tag=='polyline':
                    attrs['stroke-linecap']='butt'
                add(svg,'path',d=''.join(bands),fill=stroke)
            add(svg,'path',attrs,d=d,**{'stroke-width':str(thick*sw)})


def apply_graphite(svg):
    from copy import deepcopy
    f=add(svg.find('defs'),'filter',{'id':'graphite','x':'-12%','y':'-12%','width':'124%','height':'124%',
                                    'color-interpolation-filters':'sRGB'})
    add(f,'feTurbulence',type='fractalNoise',baseFrequency='0.84',
        numOctaves='2',seed='18',result='grain')
    add(f,'feColorMatrix',{'in':'grain','type':'matrix',
        'values':'0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.85 0 0 0 -0.19','result':'grit'})
    add(f,'feComposite',{'in':'SourceGraphic','in2':'grit','operator':'in'})

    # Shade by perceived brightness. A solid underdrawing also covers paths
    # whose zero-area object bounds disable SVG filters in some rasterizers.
    for el in svg.iter():
        for k in ('fill','stroke'):
            color = el.get(k,'none')
            if color.startswith('#'):
                r,g,b = rgb(color)
                value = round(.2126*r+.7152*g+.0722*b)
                el.set(k,'#'+f'{value:02x}'*3)
    items=list(svg)
    del svg[:]
    for el in items:
        svg.append(el)
        if el.tag=='path' and el.get('stroke','none')!='none' and 'rotate(' not in el.get('transform',''):
            pencil=deepcopy(el)
            pencil.set('fill','none')
            pencil.set('filter','url(#graphite)')
            pencil.set('stroke-width',str(1.23*float(el.get('stroke-width',1))))
            el.set('stroke-opacity','.62')
            svg.append(pencil)
