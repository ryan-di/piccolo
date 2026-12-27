"""Optional, deterministic paint pass over Piccolo's already positioned elements."""
import gzip
import math
import random
import struct
from pathlib import Path
from xml.etree.ElementTree import SubElement as add


def glyphs(raw):
    # One 1/144-em outline per character. Seven opcodes, then biased coordinates.
    pos = 0
    while pos < len(raw):
        code,advance,n = struct.unpack_from('>HBH',raw,pos)
        pos += 5
        yield chr(code),(advance,' '.join('MLQHVZC'[v] if v < 7 else str(v-69)
                                        for v in raw[pos:pos+n]))
        pos += n


def rgb(c):
    return bytes.fromhex(''.join(v*2 for v in c[1:]) if len(c)==4 else c[1:])


def mix(c, other, t):
    return '#' + bytes(round(a+(b-a)*t) for a,b in zip(rgb(c),rgb(other))).hex()


def paint(svg, preset, width):
    pen = preset=='pen'
    path = Path(__file__).resolve().parents[1]/'assets'
    font = dict(glyphs(gzip.decompress((path/(preset+'.gz')).read_bytes())))
    src = list(svg)
    del svg[:]
    svg.set('xmlns:xlink','http://www.w3.org/1999/xlink')
    add(svg,'metadata').text = (path/(preset+'-OFL.txt')).read_text(encoding='utf-8')
    defs = add(svg,'defs')
    seen = set()
    if pen:
        hatch = add(defs,'pattern',id='h',patternUnits='userSpaceOnUse',width='9',height='9')
        add(hatch,'path',d='M-1 1L1 -1M0 9Q5 4 9 0M8 10L10 8',
            stroke='#24364b',opacity='.112',fill='none')

    def label(el):
        s = el.text or ''
        if not s or any(c not in font for c in s):
            svg.append(el)
            return
        size = float(el.get('font-size'))
        bold = el.get('font-weight')=='bold'
        x,y = map(float,(el.get('x'),el.get('y')))
        span = sum(font[c][0] for c in s)
        sy = size*(1.08 if pen else .95)/144
        if not pen:
            y -= .055*size
        sx = min(sy*(1.15 if pen else 1),width(s)*size*(1.05 if bold else 1)/max(1,span))
        origin = {'start':0,'middle':.5,'end':1}[el.get('text-anchor')]
        ink = el.get('fill')
        group = add(svg,'g',{'aria-hidden':'true','fill':ink,'stroke':ink,
            'stroke-width':str((4.5 if pen else 4) if bold else (.7 if pen else .9)),
            'transform':f'translate({x-origin*span*sx:.4f} {y}) scale({sx:.7f} {-sy:.7f})'})
        pos = 0
        for c in s:
            advance,d = font[c]
            if d:
                key = 'u'+str(ord(c))
                if c not in seen:
                    add(defs,'path',id=key,d=d)
                    seen.add(c)
                add(group,'use',{'xlink:href':'#'+key,'x':str(pos)})
            pos += advance
        # Keep source text and anchors for extraction.
        el.set('opacity','0')
        svg.append(el)

    def head(points,sw,rand):
        # Open pen arms, independently tapered from the same pinned tip.
        size = min(max(12, 6*sw), 40, .45*sum(math.dist(u,v) for u,v in zip(points,points[1:])))
        scale = max(2,sw)
        d = ''
        for sign in (-1,1):
            a = math.radians(sign*rand(24,32))
            axis = complex(-math.cos(a),math.sin(a))/scale
            L = size*rand(.85,1.15)
            def point(t,w):
                z = axis*complex(t*L,w*sw*(1.14 if sw<=3 else 1))
                return f'{z.real:.3f} {z.imag:.3f}'
            d += f'M{point(0,.42)}Q{point(.3,.72)} {point(1,.14)} Q{point(1.04,0)} {point(1,-.16)} Q{point(.45,-.65)} {point(0,-.4)}Z'
        return d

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

    for i,el in enumerate(src):
        tag,a = el.tag,el.attrib
        if tag=='text':
            label(el)
            continue
        if tag=='path':
            if 'rotate(' in a.get('transform',''):
                a.pop('stroke-dasharray',None)
                if not pen:
                    # Piccolo emits each arrowhead immediately after its route.
                    a.update(d=head(pts,sw,rand),stroke='none')
                    svg.append(el)
                    continue
                a.update(d='M-5 -2.4Q-2 -1.2 0 0Q-2.2 .8 -5 2.4',stroke=a['fill'],fill='none')
                a['stroke-width']='.83'
            svg.append(el)
            continue
        fill,stroke,sw = a['fill'],a['stroke'],float(a['stroke-width'])
        if (not i and tag=='rect' and float(a['x'])==float(a['y'])==0
                and all(float(a[k])>=int(svg.get(k))-1 for k in ('width','height'))):
            if pen and fill!='none' and min(rgb(fill))>225:
                el.set('fill',mix(fill,'#fff8e6',.48))
            svg.append(el)
            continue
        # Leave full-bleed backgrounds square and aligned with the canvas.
        if not pen and tag=='rect' and stroke=='none' and any(
                float(a[k])==0 or float(a[k])+float(a[side])==int(svg.get(side))
                for k,side in [('x','width'),('y','height')]):
            svg.append(el)
            continue
        rand = random.Random(73+i).uniform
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
            body = add(svg,'path',d=d,fill=mix(fill,'#fff9ed',.13) if pen else fill)
            if not pen and area and not light:
                drift = min(.65*sw,1.6)
                body.set('transform',f'matrix(1 0 0 1 {rand(-drift,drift):.2f} {rand(-drift,drift):.2f})')
            if pen and area and not light and float(a.get('height',60))>44:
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
