"""Piccolo XML to static SVG or PNG."""
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

GROUP = ('row', 'col', 'g')
MARK = ('l', 'a', 'path')
SHAPE = ('box', 'o', 'd')
TAGS = GROUP + MARK + SHAPE + ('t', 'b')
KEYS = 'id at s bg r pen ink fs pad align gap via'.split()
PORTS = 'nw n ne w c e sw s se'.split()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def num(s, low=0):
    try:
        v = float(s)
    except ValueError:
        raise ValueError(f'expected a number, got {s!r}') from None
    check(low <= v <= 100000, f'number {s} outside {low}..100000')
    return v


def color(s):
    if s == 'none':
        return s
    check(re.fullmatch('#?(?:[a-fA-F0-9]{3}){1,2}', s), f'expected RGB hex or none, got {s}')
    return '#' + s.lstrip('#')


def xy(s):
    check(s.count(',') == 1, f'expected x,y, got {s}')
    x, y = s.split(',')
    return num(x, -100000), num(y, -100000)


def pin(side, w, h):
    check(side in PORTS, f'unknown compass point {side}')
    i = PORTS.index(side)
    return i % 3 * w / 2, i // 3 * h / 2


def width(line):
    # Approximate sans advances in em. No platform font lookup in layout.
    return sum(.29 if c in " ilI.,:!|'jt" else .9 if c in 'MW@mw' else
               1 if ord(c) > 10000 else .69 if c.isupper() else .56 for c in line)


class Node:
    def __init__(self, e, defs, fs=18, ink='17283e', depth=0):
        check(depth < 48, 'nesting too deep')
        self.tag, defaults = defs.get(e.tag, (e.tag, {}))
        t = self.tag
        check(t in TAGS, f'unknown tag <{t}>')
        a = self.a = defaults | e.attrib
        bad = sorted(a.keys() - KEYS)
        check(not bad, f'<{t}> unknown attribute {bad}')
        self.fs = num(a.get('fs', fs), 1)
        self.ink = a.get('ink', ink)
        color(self.ink)
        check(t in ('a','l') or 'via' not in a, 'via only on a or l')
        self.pad = p = num(a.get('pad', 0))
        self.gap = num(a.get('gap', 0))
        self.axis = k = int(t == 'col')
        self.flow = []
        self.kids = []
        self.text = (e.text or '').strip()
        align = a.get('align', 'center' if t in SHAPE + ('row',) else 'start')
        check(align in ('start','center','end'), f'bad align={align}')
        self.align = ('start','center','end').index(align) / 2
        size = a.get('s', '-').split()
        check(1 <= len(size) <= 2, 'use s="width height"')
        self.size = size + ['-'] * (2-len(size))
        self.lines = self.text.split('|') if self.text and t not in MARK else []
        z = [0, 0]
        if t in GROUP:
            check(not self.text, f'put text in <t> inside <{t}>')
            for el in e:
                check(not (el.tail or '').strip(), f'unexpected text after <{el.tag}>')
                if el.tag == 'def':
                    continue
                c = Node(el, defs, self.fs, self.ink, depth+1)
                self.kids.append(c)
                c.flows = t != 'g' and c.tag not in MARK and 'at' not in c.a
                if c.flows:
                    z[k] += c.wh[k] + (self.gap if self.flow else 0)
                    z[1-k] = max(z[1-k], c.wh[1-k])
                    self.flow.append(c)
        else:
            check(not len(e), f'<{t}> cannot have children')
            if self.lines:
                z = [max(map(width, self.lines)) * self.fs * (1.07 if t == 'b' else 1),
                     len(self.lines) * self.fs * 1.2]
        self.wh = [v+2*p if s in ('-', '*') else num(s) for s,v in zip(self.size,z)]

    def paint(self, svg, ids, x, y):
        t, a = self.tag, self.a
        w,h = self.wh
        name = a.get('id')
        if name is not None:
            check(re.fullmatch(r'[a-zA-Z_][\w-]{0,63}', name) and name not in ids,
                  f'invalid or duplicate id={name}')
            check(t != 'path','use id on a group around path')
            if t not in MARK:
                ids[name] = (x,y,w,h)
        pen = a.get('pen', self.ink if t in SHAPE + MARK else 'none').split()
        check(1 <= len(pen) <= 3, 'use pen="color [width [dash]]"')
        stroke = color(pen[0])
        sw = num(pen[1] if len(pen)>1 else 2)
        style = {'fill':color(a.get('bg','none')), 'stroke':stroke, 'stroke-width':sw}
        if len(pen)==3:
            style['stroke-dasharray'] = num(pen[2], .1)

        def draw(tag, **attrs):
            ET.SubElement(svg, tag, {k:str(v) for k,v in (style | attrs).items()})

        def point(s):
            if ',' in s:
                u,v = xy(s)
                return x+u,y+v
            key,_,side = (s,'','') if s in ids else s.partition('.')
            check(key in ids and not side.startswith('p'), f'unknown {s}, check vertex index or define id earlier')
            u,v,m,n = ids[key]
            dx,dy = pin(side or 'c',m,n)
            return u+dx,v+dy

        if t == 'path':
            check(re.fullmatch(r'[Mm][MmLlHhVvCcSsQqTtAaZz0-9.,+\s-]+', self.text),
                  'path needs SVG commands starting with M')
            for op,tail in re.findall(r'([a-zA-Z])([^a-zA-Z]*)', self.text):
                n = dict(M=2,L=2,H=1,V=1,C=6,S=4,Q=4,T=2,A=7,Z=0)[op.upper()]
                vals = re.findall(r'[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)',tail)
                check((len(vals)>=n and len(vals)%n==0) if n else not vals, f'path {op} expects sets of {n} numbers')
                if op.upper()=='A':
                    check(all(v in ('0','1') for v in vals[3::7]+vals[4::7]), 'A needs 0/1 flags')
                for value in vals:
                    num(value,-100000)
            draw('path', d=self.text, transform=f'translate({x} {y})')
            return
        if t in MARK:
            pts = [point(s) for s in self.text.split()]
            check(len(pts)>=2, f'<{t}> needs at least two points')
            if 'via' in a:
                check(len(pts)==2 and a['via'] in ('x','y'), 'via needs x or y and two points')
                j = int(a['via']=='y')
                mid = (pts[0][j]+pts[1][j])/2
                pts[1:1] = [(u,mid) if j else (mid,v) for u,v in pts]
            if name:
                xs,ys = zip(*pts)
                ids[name] = min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)
                for i,(u,v) in enumerate(pts):
                    ids[f'{name}.p{i}'] = (u,v,0,0)
            draw('polyline', points=' '.join(f'{u},{v}' for u,v in pts))
            if t == 'a':
                u,v = pts[-1]
                ends = [p for p in pts if p != (u,v)]
                check(ends, 'arrow has no length')
                m,n = ends[-1]
                angle = math.degrees(math.atan2(v-n,u-m))
                draw('path', d='M0 0L-4 -2V2Z', fill=stroke, stroke='none',
                     transform=f'translate({u} {v})rotate({angle})scale({max(sw,2)})')
            return
        if t == 'o':
            draw('ellipse', cx=x+w/2, cy=y+h/2, rx=w/2, ry=h/2)
        elif t == 'd':
            draw('polygon', points=f'{x},{y+h/2} {x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h}')
        elif stroke!='none' or style['fill']!='none':
            draw('rect', x=x, y=y, width=w, height=h, rx=num(a.get('r',0)))
        p = self.pad
        for i,line in enumerate(self.lines):
            attrs = {'x':x+p+self.align*(w-2*p), 'y':y+h/2+(i-(len(self.lines)-1)/2)*self.fs*1.2+self.fs*.35,
                     'fill':color(self.ink), 'text-anchor':('start','middle','end')[int(2*self.align)],
                     'font-weight':'bold' if t=='b' else 'normal', 'font-size':self.fs}
            ET.SubElement(svg,'text',{k:str(v) for k,v in attrs.items()}).text = line

        x,y = x+p,y+p
        k = self.axis
        room = [w-2*p,h-2*p]
        fixed = sum(c.wh[k] for c in self.flow if c.size[k]!='*')
        count = sum(c.size[k]=='*' for c in self.flow)
        share = (room[k]-fixed-self.gap*(len(self.flow)-1))/max(1,count)
        if self.flow and share < -.1:
            print(f'warning: <{t}> {name or ""} flow exceeds size by {-share*max(1,count):g}px', file=sys.stderr)
        cur = 0
        for c in self.kids:
            flow = c.flows
            for j,s in enumerate(c.size):
                if s=='*':
                    c.wh[j] = max(0,share if flow and j==k else room[j])
            u,v = x,y
            if flow:
                cross = (room[1-k]-c.wh[1-k])*self.align
                u += cross if k else cur
                v += cur if k else cross
                cur += c.wh[k]+self.gap
            elif 'at' in c.a:
                parts = c.a['at'].split()
                check(parts, 'empty at')
                u,v = point(parts.pop(0))
                dx,dy = xy(parts.pop(0)) if parts and ',' in parts[0] else (0,0)
                check(len(parts)<=1,'use at="target [dx,dy] [pin]"')
                m,n = pin(parts[0] if parts else 'nw',*c.wh)
                u,v = u+dx-m,v+dy-n
            c.paint(svg, ids, u,v)


def render(data, style='clean'):
    check(len(data.encode())<=262144 and '<!' not in data and '<?' not in data and '\0' not in data,
          'use plain XML up to 256 KiB, no DTD, comments, declarations or processing instructions')
    root = ET.fromstring(data)
    check(root.tag in GROUP, 'root must be row, col or g')
    check(sum(1 for _ in root.iter())<=4096, 'limit 4096 elements')
    defs = {}
    for e in root.iter('def'):
        a = dict(e.attrib)
        name,t = a.pop('name',''),a.pop('as','')
        t,base = defs.get(t,(t,{}))
        check(re.fullmatch(r'[A-Za-z_][\w-]{0,63}',name) and name not in TAGS + ('def',) and name not in defs and t in TAGS and not len(e) and not (e.text or '').strip(),
              f'bad def {name}, use unique name and an earlier tag for as')
        check(not (a.keys()-KEYS) and 'id' not in a, f'bad attributes on def {name}')
        defs[name] = t,base | a
    tree = Node(root,defs)
    w,h = map(math.ceil,tree.wh)
    check(0<w<=8192 and 0<h<=8192 and w*h<=16000000, 'set positive canvas s up to 8192 per side, 16 MP')
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(w), height=str(h),
                     viewBox=f'0 0 {w} {h}', **{'xml:space':'preserve','font-family':'Liberation Sans, Arial, DejaVu Sans, sans-serif',
                                               'stroke-linejoin':'round','stroke-linecap':'round'})
    tree.paint(svg,{},0,0)
    if style != 'clean':
        check(style in ('pen','board'), 'choose clean, pen or board')
        if str(Path(__file__).resolve().parent) not in sys.path:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
        from sketch import paint
        paint(svg, style, width)
    return ET.tostring(svg,encoding='unicode')


if __name__=='__main__':
    if len(sys.argv) not in (3,4):
        sys.exit('usage: piccolo.py input.xml out.svg|out.png [clean|pen|board]')
    src,out = map(Path,sys.argv[1:3])
    try:
        check(src.resolve()!=out.resolve() and not (out.exists() and src.samefile(out)) and out.suffix in ('.svg','.png'), 'choose a separate .svg or .png')
        with src.open('rb') as f:
            svg = render(f.read(262145).decode(),*sys.argv[3:])
        if out.suffix=='.png':
            import resvg_py
            out.write_bytes(resvg_py.svg_to_bytes(svg_string=svg))
        else:
            out.write_bytes(svg.encode())
    except ImportError as e:
        if e.name!='resvg_py':
            sys.exit(f'Sketch mode needs the complete skill folder ({e})')
        sys.exit('PNG requires python3 -m pip install resvg-py==0.6.0')
    except (ValueError, OSError, ET.ParseError) as e:
        sys.exit(f'{src}: {e}')
