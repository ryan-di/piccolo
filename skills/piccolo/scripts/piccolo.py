"""Piccolo XML to static SVG or PNG."""
from contextlib import contextmanager
import math
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

GROUP = ('row', 'col', 'g')
MARK = ('l', 'a', 'path')
SHAPE = ('box', 'o', 'd')
TAGS = GROUP + MARK + SHAPE + ('t', 'b')
KEYS = 'id at s bg r pen ink fs pad align gap via line wrap fade p shade'.split()
CURATED = ('graphite','blueprint','modern')
MEASURED = ('board',) + CURATED + ('pencil',)
STYLES = ('clean','pen') + MEASURED
WRAP_ERROR = 'wrap requires one of ' + ', '.join(MEASURED)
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


# SVG 2 path data. Match at the cursor so junk between numbers cannot vanish.
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')
SPACE = re.compile(r'[ \t\r\n]*')
ARITY = dict(M=2, L=2, H=1, V=1, C=6, S=4, Q=4, T=2, A=7, Z=0)


def validate_path(d, record=None):
    check(d and d[0] in 'Mm', 'path must start with M or m and a coordinate pair')
    i, op, cmd = 0, '', ''
    while i < len(d):
        explicit = d[i] in 'MmLlHhVvCcSsQqTtAaZz'
        if explicit:
            cmd = d[i]
            op = cmd.upper()
            i = SPACE.match(d, i+1).end()
            if op == 'Z':
                if record is not None:
                    record(cmd, [])
                continue
        elif op == 'Z':
            raise ValueError(f'path character {i+1}: expected a command after Z')
        args = [] if record is not None else None
        for j in range(ARITY[op]):
            # No comma immediately after a command. At most one between
            # arguments, including the start of an implicit repeated set.
            if (j or not explicit) and d.startswith(',', i):
                i = SPACE.match(d, i+1).end()
            if d.startswith(',', i):
                raise ValueError(f'path character {i+1}: unexpected comma after {op} or another comma')
            if op == 'A' and j in (3, 4):
                # Flags are single characters, even in packed forms like 0110.
                check(i < len(d) and d[i] in '01', f'path character {i+1}: arc flag must be 0 or 1')
                if args is not None:
                    args.append(int(d[i]))
                i += 1
            else:
                token = NUMBER.match(d, i)
                if not token:
                    raise ValueError(f'path character {i+1}: expected number {j+1} of {ARITY[op]} for {op}')
                check(abs(float(token[0])) <= 100000, f'path character {i+1}: number outside ±100000')
                if args is not None:
                    args.append(float(token[0]))
                i = token.end()
            i = SPACE.match(d, i).end()
        if record is not None:
            record(cmd, args)
            if op=='M':
                cmd='l' if cmd.islower() else 'L'


class SourceError(ValueError):
    pass


@contextmanager
def located(line):
    try:
        yield
    except SourceError:
        raise
    except ValueError as exc:
        raise SourceError(f'line {line}: {exc}') from None


def xy(s):
    check(s.count(',') == 1, f'expected x,y, got {s}')
    x, y = s.split(',')
    check(NUMBER.fullmatch(x) and NUMBER.fullmatch(y), f'expected x,y, got {s}')
    return num(x, -100000), num(y, -100000)


def pin(side, w, h):
    check(side in PORTS, f'unknown compass point {side}')
    i = PORTS.index(side)
    return i % 3 * w / 2, i // 3 * h / 2


def arrow_ink(pts, tokens, borders, sw, line, open_v):
    # Use the first and last nonzero legs. Logical pins are already recorded.
    first = next((i for i,p in enumerate(pts) if p!=pts[0]), None)
    check(first is not None, 'arrow has no length')
    last = next(i for i in reversed(range(len(pts))) if pts[i]!=pts[-1])
    x,y = pts[last]
    u,v = pts[-1]
    angle = math.degrees(math.atan2(v-y,u-x))
    scale = max(sw,2)

    def border(token):
        key,_,side = token.partition('.')
        if key in borders and side and side!='c':
            return side,borders[key]

    start,end = border(tokens[0]),border(tokens[-1])
    # A shared straight leg must have room for both trims and the shaft.
    limit = .25 if start and end and first>last else .45

    def inset(token, edge, point, toward):
        side,width = edge
        a,b = point
        dx,dy = toward[0]-a,toward[1]-b
        length = math.hypot(dx,dy)
        approach = 1
        if side not in ('nw','ne','sw','se'):
            approach = abs(dx if side[0] in 'we' else dy)/length
        # Project onto the border normal. Allow extra ink on heavy sketch lines.
        ink = (width+scale)/2 + .15*(width-2)
        trim = min(limit*length, (2.5+ink)/max(.3,approach))
        if approach<.25 or trim*approach<ink+.75 or (first>last and length<8*scale):
            print(f'warning: line {line}: limited arrow clearance at {token}, '
                  'allow a longer, more direct approach', file=sys.stderr)
        return a+dx*(trim/length),b+dy*(trim/length)

    # Compute both positions from the original route before changing either.
    tail = inset(tokens[0],start,pts[0],pts[first]) if start else pts[0]
    if end:
        u,v = inset(tokens[-1],end,pts[-1],pts[last])
        # Open V heads already shrink with total shaft length.
        if first>last or (len(tokens)==2 and len(pts)==4 and pts[1]==pts[2]):
            if not open_v:
                scale = min(scale,math.dist(tail,(u,v))/5)
        else:
            scale = min(scale,max(1.1,math.dist(pts[last],(u,v))/5))
        pts[last+1:] = [(u,v)]
    if start:
        pts[:first] = [tail]
    return f'translate({u} {v})rotate({angle})scale({scale})',scale,bool(end)


def connector(svg,points,style,mode,marker):
    # Layout has already resolved and recorded all logical vertices.
    pts = [complex(*p) for i,p in enumerate(points) if not i or p!=points[i-1]]
    sketch = mode=='sketch'
    rand = random.Random(73+len(svg)).uniform
    weight = style['stroke-width']*(.67 if sketch else .74)
    if marker:
        transform,scale,bound = marker
        first,last = pts[1]-pts[0],pts[-1]-pts[-2]
        run = sum(abs(v-u) for u,v in zip(pts,pts[1:]))
        size = min(41,5.9*scale,.49*run,max(3*scale,.78*abs(last)))
        if sketch:
            # Leave room for the longer arm and the bend before a short leg.
            size = min(size,max(2*scale,.62*abs(last)))
        weight = min(weight,.17*size)
        # Inscribe the round caps within the painted route.
        pts[0] += first*min(.22,.5*weight/abs(first))
        pts[-1] -= last*min(.58,1.6*weight/abs(last))

    def xy(z):
        return f'{z.real:.5f} {z.imag:.5f}'

    def segment(u,v,bow):
        return (f'Q{xy((u+v)/2+bow)} ' if sketch else 'L') + xy(v)

    d = 'M'+xy(pts[0])
    for u,v in zip(pts,pts[1:]):
        if not sketch:
            d += 'L'+xy(v)
            continue
        delta = v-u
        span = abs(delta)
        side = 1j*delta/span * (-1 if rand(0,1)<.5 else 1)
        amp = min(9,span*.09)*rand(.72,1.08)
        ctrl = u+delta*rand(.32,.64)+side*amp
        d += 'Q'+xy(ctrl)+' '+xy(v)
    ink = style['stroke']
    shaft = ET.SubElement(svg,'_line',d=d,fill='none',stroke=ink)
    shaft.set('stroke-width',str(weight))
    if not marker:
        shaft.set('stroke-linecap','butt')
    if 'stroke-dasharray' in style:
        dash = style['stroke-dasharray']
        shaft.set('stroke-dasharray',f'{dash} {dash*.75:g}')
    if not marker:
        return

    # Two equal-weight arms meet on one shared seam. Allow a fraction of a
    # pixel of ink only at a bound tip. Numeric and vertex tips stay exact.
    w = weight/scale
    length = size/scale
    nib = min(.10*w,.15/scale) if bound else 0
    join = nib-2*w
    d = ''
    short = (-1 if rand(0,1)<.5 else 1) if sketch else 0
    for sign in (-1,1):
        axis = complex(-math.sqrt(.75),sign*.5)
        normal = 1j*sign*axis
        reach = (rand(.82,.98) if sign==short else rand(1.10,1.26)) if sketch else 1
        end = length*reach*axis + nib
        inner = end+w*normal
        bow = normal*length*rand(-.19,-.08) if sketch else 0
        d += (f'M{nib} 0'+segment(nib,end,bow)
              +f'A{w/2} {w/2} 0 0 {int(sign>0)} {xy(inner)}'
              +segment(inner,join,bow)+'Z')
    ET.SubElement(svg,'_line',d=d,fill=ink,stroke='none',transform=transform)



def width(line):
    # Approximate sans advances in em. No platform font lookup in layout.
    return sum(.29 if c in " ilI.,:!|'jt" else .9 if c in 'MW@mw' else
               1 if ord(c) > 10000 else .69 if c.isupper() else .56 for c in line)


def path_options(tag,attrs):
    if 'line' in attrs:
        check(tag in ('a','l') and attrs['line'] in ('sketch','mono'),
              'use line=sketch or line=mono on a or l')
    if 'shade' in attrs:
        a = attrs['shade']
        check(tag=='path' and attrs.get('bg','none')!='none' and
              (a=='flat' or (re.fullmatch('-?[0-9]{1,3}',a) and abs(int(a))<=180)),
              'shade requires a filled path and degrees -180..180 or flat')
        check(a!='flat' or 'fade' not in attrs,'omit fade with shade=flat')
    if 'p' in attrs:
        v = attrs['p']
        check(tag=='path' and re.fullmatch('[0-9]{2,12}',v) and v.strip('0') and
              attrs.get('pen','').split()[:1]!=['none'] and len(attrs.get('pen','').split())<3,
              'p needs 2..12 pressure digits with some ink on an undashed path')
    if 'fade' in attrs:
        check(tag=='path' and attrs.get('bg','none')!='none' and attrs['fade'] in ('n','s','e','w'),
              'fade=n/s/e/w requires a filled path')


def wrap_width(tag, attrs):
    value = attrs['wrap']
    check(tag in ('t', 'b', 'box'), 'wrap applies only to t, b or box')
    check('s' not in attrs, 'wrap sets width and automatic height, remove the other size')
    check(re.fullmatch(r'[1-9][0-9]{0,3}', value) and int(value) <= 8192,
          'wrap expects an integer width from 1 to 8192')
    check(int(value) > 2*num(attrs.get('pad', 0)), 'wrap width must exceed twice the padding')
    return int(value)


def wrap_lines(lines, room, metrics, size, bold, location):
    # Break only at ordinary spaces. Measure in font units before scaling,
    # including tracking between words. Scan each character a bounded number of times.
    _, step, sx, _, _ = metrics('', size, bold)
    for text in lines:
        text = text.strip(' ')
        if metrics(text, size, bold) is None:
            print(f'warning: line {location}: wrap skipped for system-font text, use | for breaks',
                  file=sys.stderr)
            yield text
            continue
        start = last = units = 0
        for word in re.finditer('[^ ]+', text):
            end = word.end()
            units += sum(metrics.font[c][0] for c in text[last:end])
            if last and (units + step*(end-start-1))*sx > room + 1e-8:
                yield text[start:last]
                start = word.start()
                units = sum(metrics.font[c][0] for c in word[0])
            last = end
        yield text[start:]


class Node:
    def __init__(self, e, defs, fs=18, ink='17283e', depth=0, metrics=None, locations=None):
        self.line = locations.get(e) if locations else None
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
        path_options(t,a)
        self.pad = p = num(a.get('pad', 0))
        self.gap = num(a.get('gap', 0))
        self.axis = k = int(t == 'col')
        self.flow = []
        self.kids = []
        self.text = (e.text or '').strip()
        align = a.get('align', 'center' if t in SHAPE + ('row',) else 'start')
        check(align in ('start','center','end'), f'bad align={align}')
        # A preset may select different outline faces for headings and labels.
        self.weight = getattr(metrics,'weight',2)
        if t not in GROUP and hasattr(metrics,'select'):
            metrics = metrics.select(self.fs,t=='b')
        self.metrics = metrics
        self.align = ('start','center','end').index(align) / 2
        size = a.get('s', '-').split()
        check(1 <= len(size) <= 2, 'use s="width height"')
        self.size = size + ['-'] * (2-len(size))
        self.lines = self.text.split('|') if self.text and t not in MARK else []
        self.reflow = 'wrap' in a
        if self.reflow:
            w = wrap_width(t, a)
            check(metrics, WRAP_ERROR)
            self.size = [str(w), '-']
            self.lines = list(wrap_lines(self.lines or [''], w-2*p, metrics, self.fs, t=='b', self.line))
        self.leading = (1.54 if len(self.lines)>1 else 1.32) if metrics else 1.2
        z = [0, 0]
        if t in GROUP:
            check(not self.text, f'put text in <t> inside <{t}>')
            for el in e:
                check(not (el.tail or '').strip(), f'unexpected text after <{el.tag}>')
                if el.tag == 'def':
                    continue
                with located(locations.get(el) if locations else None):
                    c = Node(el, defs, self.fs, self.ink, depth+1, metrics, locations)
                self.kids.append(c)
                c.flows = t != 'g' and c.tag not in MARK and 'at' not in c.a
                if c.flows:
                    z[k] += c.wh[k] + (self.gap if self.flow else 0)
                    z[1-k] = max(z[1-k], c.wh[1-k])
                    self.flow.append(c)
                    self.reflow |= c.reflow
        else:
            check(not len(e), f'<{t}> cannot have children')
            if self.lines:
                def measure(s):
                    if metrics:
                        run = metrics(s, self.fs, t == 'b')
                        if run:
                            return run[0]
                    return width(s) * self.fs * (1.07 if t == 'b' else 1)
                z = [0 if self.reflow else max(map(measure,self.lines)), len(self.lines) * self.fs * self.leading]
        self.wh = [v+2*p if s in ('-', '*') else num(s) for s,v in zip(self.size,z)]

        if 'wrap' in a:
            needed, _ = self.ink_height()
            if needed > self.wh[1]:
                self.wh[1] = math.ceil(needed)
            check(self.wh[1] <= 8192, 'wrapped label taller than 8192px, increase width or split it')

    def ink_height(self, legacy=None):
        # Centered lines must clear both edges, including padding. Empty hard
        # breaks still reserve their original line positions.
        needed, estimated = 0, False
        for i,line in enumerate(self.lines):
            if not line.strip():
                continue
            offset = (i-(len(self.lines)-1)/2)*self.fs*self.leading
            run = self.metrics(line, self.fs, self.tag=='b') if self.metrics else None
            bounds = self.metrics.vertical(line, run) if run else None
            if legacy:
                bounds = legacy(line, self.fs, self.tag=='b')
            if bounds:
                top, bottom = bounds
            else:
                top, bottom = -.55*self.fs, .60*self.fs
                estimated = True
            needed = max(needed, 2*(self.pad + max(-offset-top, offset+bottom)))
        return needed, estimated

    def paint(self, svg, ids, borders, x, y, legacy=None, open_v=False, motion=None):
        t, a = self.tag, self.a
        w,h = self.wh
        name = a.get('id')
        if self.reflow and (x < -.1 or y < -.1 or x+w > int(svg.get('width'))+.1 or
                            y+h > int(svg.get('height'))+.1):
            print(f'warning: line {self.line}: reflow extends beyond canvas, increase canvas size',
                  file=sys.stderr)
        if name is not None:
            check(re.fullmatch(r'[a-zA-Z_][\w-]{0,63}', name) and name not in ids,
                  f'invalid or duplicate id={name}')
            check(t != 'path','use id on a group around path, e.g. g.curve 0,0 80x40 with an indented path')
            if t not in MARK:
                ids[name] = (x,y,w,h)
        pen = a.get('pen', self.ink if t in SHAPE + MARK else 'none').split()
        check(1 <= len(pen) <= 3, 'use pen="color [width [dash]]"')
        stroke = color(pen[0])
        sw = num(pen[1] if len(pen)>1 else self.weight)
        if 'p' in a:
            check(sw>0,'p needs positive stroke width')
        style = {'fill':color(a.get('bg','none')), 'stroke':stroke, 'stroke-width':sw}
        if name and t not in MARK and (stroke!='none' or style['fill']!='none'):
            # Sketch presets can outline even a fill-only shape.
            borders[name] = max(2,sw) if stroke!='none' else 2
        if len(pen)==3:
            style['stroke-dasharray'] = num(pen[2], .1)

        def draw(tag, **attrs):
            ET.SubElement(svg, tag, {k:str(v) for k,v in (style | attrs).items()})

        def point(s):
            if ',' in s:
                u,v = xy(s)
                return x+u,y+v
            if NUMBER.fullmatch(s):
                raise ValueError(f'expected x,y coordinate pairs, e.g. 10,20 30,40 instead of bare {s}')
            key,dot,side = (s,'','') if s in ids else s.partition('.')
            check(key in ids and not side.startswith('p'), f'unknown {s}, check vertex index or define id earlier')
            check(not dot or side, f'missing compass pin after {s}')
            u,v,m,n = ids[key]
            # Connector percentages run down or right along the resolved bounds.
            if t in ('a','l') and (port := re.fullmatch(r'([nsew])([0-9]+)', side)):
                edge, digits = port.groups()
                check(len(digits)==2 and 25 <= int(digits) <= 75,
                      f'use a side percentage from 25 to 75, e.g. {key}.{edge}30')
                dx,dy = pin(edge,m,n)
                if edge in 'we':
                    dy = n*int(digits)/100
                else:
                    dx = m*int(digits)/100
            else:
                dx,dy = pin(side or 'c',m,n)
            return u+dx,v+dy

        if t == 'path':
            validate_path(self.text)
            draw('path', d=self.text, transform=f'translate({x} {y})',
                 **{'_'+k:a[k] for k in ('fade','p','shade') if k in a})
            return
        if t in MARK:
            tokens = self.text.split()
            pts = [point(s) for s in tokens]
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
            mode = a.get('line','sketch' if t=='a' and open_v else None)
            marker = arrow_ink(pts,tokens,borders,sw,self.line,bool(mode)) if t=='a' else None
            if motion and name in motion.targets:
                # Use the route after pin trims. Folded lines can end where they start.
                motion.ends[name] = pts[-1]
                motion.lengths[name] = sum(math.dist(a,b) for a,b in zip(pts,pts[1:]))
            if mode:
                connector(svg,pts,style,mode,marker)
                return
            draw('polyline', points=' '.join(f'{u},{v}' for u,v in pts))
            if t == 'a':
                draw('path', d='M0 0L-4 -2V2Z', fill=stroke, stroke='none', transform=marker[0])
            return
        if t == 'o':
            draw('ellipse', cx=x+w/2, cy=y+h/2, rx=w/2, ry=h/2)
        elif t == 'd':
            draw('polygon', points=f'{x},{y+h/2} {x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h}')
        elif stroke!='none' or style['fill']!='none':
            draw('rect', x=x, y=y, width=w, height=h, rx=num(a.get('r',0)))
        p = self.pad
        for i,line in enumerate(self.lines):
            attrs = {'x':x+p+self.align*(w-2*p), 'y':y+h/2+(i-(len(self.lines)-1)/2)*self.fs*self.leading+self.fs*.35,
                     'fill':color(self.ink), 'text-anchor':('start','middle','end')[int(2*self.align)],
                     'font-weight':'bold' if t=='b' else 'normal', 'font-size':self.fs}
            run = None
            if self.metrics and line:
                run = self.metrics(line, self.fs, t=='b')
                if run and 'wrap' in a:
                    origin = attrs['x'] - self.align*run[0]
                    edge = int(svg.get('width'))
                    if origin < self.fs or origin+run[0] > edge-self.fs:
                        left, right = self.metrics.horizontal(line, run)
                        if origin+left < -.01 or origin+right > edge+.01:
                            print(f'warning: line {self.line}: ink extends beyond canvas, '
                                  'leave more space at the edge', file=sys.stderr)
                    if run[0] > w-2*p+1e-8:
                        print(f'warning: line {self.line}: word exceeds width by {run[0]-w+2*p:.1f}px, '
                              'increase wrap width or split with |', file=sys.stderr)
                elif run and run[0] > w-2*p+.1:
                    print(f'warning: label exceeds width by {run[0]-w+2*p:.1f}px, increase s or split with |', file=sys.stderr)
            if i and 'wrap' in a:
                attrs['_continuation'] = '1'
            ET.SubElement(svg,'text',{k:str(v) for k,v in attrs.items()}).text = line
        needed, estimated = self.ink_height(legacy) if len(self.lines)>1 and 'wrap' not in a else (0, False)
        if needed > h+.1:
            line_no = self.line
            where = f'line {line_no}: ' if line_no else ''
            note = ' (estimated)' if estimated else ''
            print(f'warning: {where}label {name or self.text[:28]!r} exceeds height{note}, '
                  f'increase height from {h:g} to at least {math.ceil(needed)}px or reduce font size', file=sys.stderr)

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
            with located(c.line):
                flow = c.flows
                for j,s in enumerate(c.size):
                    if s=='*':
                        c.wh[j] = max(0,share if flow and j==k else room[j])
                u,v = x,y
                if flow:
                    if c.reflow and c.wh[1-k] > room[1-k]+.1:
                        print(f'warning: line {c.line}: wrapped content exceeds <{t}> cross axis, '
                              'increase the parent size', file=sys.stderr)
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
                start = len(svg)
                c.paint(svg, ids, borders, u,v, legacy, open_v, motion)
                if motion:
                    motion.record(c,svg,start,ids)


def fits(w,h):
    return 0<w<=8192 and 0<h<=8192 and w*h<=16000000


def render(data, style='clean', *, lines=None, motion=None, animate=True):
    check(len(data.encode())<=262144 and '<!' not in data and '<?' not in data and '\0' not in data,
          'use plain XML up to 256 KiB, no DTD, comments, declarations or processing instructions')
    check(style in STYLES, f'unknown style {style!r}, choose ' + ', '.join(STYLES))
    root = ET.fromstring(data)
    check(root.tag in GROUP, 'root must be row, col or g')
    check(sum(1 for _ in root.iter())<=4096, 'limit 4096 elements')
    if lines is None:
        # Plain XML forbids literal '<' except in tags. The guards above
        # exclude DTDs, comments, CDATA and processing instructions.
        lines = (i for i, row in enumerate(re.split(r'\r\n?|\n', data), 1) for _ in re.finditer(r'<(?!/)', row))
    locations = dict(zip(root.iter(), lines))
    for e in root.iter():
        if 'fade' in e.attrib:
            with located(locations[e]):
                check(style=='pencil', 'fade requires the pencil preset')
        if 'p' in e.attrib or 'shade' in e.attrib:
            with located(locations[e]):
                check(style=='pencil','p and shade require the pencil preset')
    defs = {}
    for e in root.iter('def'):
        with located(locations[e]):
            a = dict(e.attrib)
            name,t = a.pop('name',''),a.pop('as','')
            t,base = defs.get(t,(t,{}))
            check(re.fullmatch(r'[A-Za-z_][\w-]{0,63}',name) and name not in TAGS + ('def',) and name not in defs and t in TAGS and not len(e) and not (e.text or '').strip(),
                  f'bad def {name}, use unique name and an earlier tag for as')
            check(not (a.keys()-KEYS) and 'id' not in a, f'bad attributes on def {name}')
            defaults = base | a
            path_options(t,defaults)
            if 'wrap' in defaults:
                wrap_width(t, defaults)
                check(style in MEASURED, WRAP_ERROR)
            defs[name] = t,defaults
    metrics = legacy = None
    if style != 'clean':
        if str(Path(__file__).resolve().parent) not in sys.path:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
        from sketch import lettering, pen_vertical, paint, Typography
        from presets import PRINT
        if style=='pen':
            legacy = pen_vertical()
        elif style in PRINT:
            metrics = Typography(style)
            root.attrib.setdefault('ink', PRINT[style].ink)
        else:
            metrics = lettering(style)
    with located(locations[root]):
        tree = Node(root,defs,metrics=metrics,locations=locations)
    w,h = map(math.ceil,tree.wh)
    check(fits(w,h), f'line {locations[root]}: set positive canvas s up to 8192 per side, 16 MP')
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(w), height=str(h),
                     viewBox=f'0 0 {w} {h}', **{'xml:space':'preserve','font-family':'Liberation Sans, Arial, DejaVu Sans, sans-serif',
                                               'stroke-linejoin':'round','stroke-linecap':'round'})
    with located(locations[root]):
        tree.paint(svg,{},{},0,0,legacy,style=='board',motion)
    if style != 'clean':
        paint(svg, style, width, metrics, motion)
        if style=='pencil':
            from pencil import finish
            finish(svg, validate_path)
        if style=='graphite':
            from sketch import apply_graphite
            apply_graphite(svg,motion)
    # Keep resolved connectors out of the theme's shape and brush passes.
    for el in svg.iter('_line'):
        el.tag = 'path'
    if motion:
        motion.finish(svg,animate)
    return ET.tostring(svg,encoding='unicode')


def options(argv, default):
    args=argv[3:]
    scale=2
    if '--scale' in args:
        check(len(args) in (2,3) and args[-2]=='--scale' and args[-1] in ('1','2')
              and args.count('--scale')==1, 'append --scale 1 or --scale 2')
        check(Path(argv[2]).suffix=='.png','--scale applies only to PNG')
        args,scale=args[:-2],int(args[-1])
    check(len(argv)>=3 and len(args)<=1,
          f'usage: {Path(argv[0]).name} input output [style] [--scale 1|2] '+', '.join(STYLES))
    return Path(argv[1]),Path(argv[2]),args[0] if args else default,scale


def png_bytes(svg, scale, *, skip_system_fonts=False):
    # Read only our generated opening tag. Never duplicate the full drawing tree.
    root=ET.fromstring(svg[:svg.index('>')]+'/>')
    w,h=(int(root.get(k))*scale for k in ('width','height'))
    check(scale in (1,2) and fits(w,h),
          'PNG exceeds 8192px per side or 16 MP. Use --scale 1 or a smaller canvas.')
    import resvg_py
    return resvg_py.svg_to_bytes(svg_string=svg,zoom=scale,skip_system_fonts=skip_system_fonts)


if __name__=='__main__':
    src = None
    try:
        src,out,style,scale=options(sys.argv,'clean')
        check(src.resolve()!=out.resolve() and not (out.exists() and src.samefile(out)) and out.suffix in ('.svg','.png'), 'choose a separate .svg or .png')
        with src.open('rb') as f:
            svg = render(f.read(262145).decode(),style)
        out.write_bytes(png_bytes(svg,scale) if out.suffix=='.png' else svg.encode())
    except ImportError as e:
        if e.name!='resvg_py':
            sys.exit(f'Sketch mode needs the complete skill folder ({e})')
        sys.exit('PNG requires python3 -m pip install resvg-py==0.6.0')
    except (ValueError, OSError, ET.ParseError) as e:
        sys.exit(f'{src}: {e}' if src else str(e))
