"""Piccolo XML to static SVG or PNG."""
from contextlib import contextmanager
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

GROUP = ('row', 'col', 'g')
MARK = ('l', 'a', 'path')
SHAPE = ('box', 'o', 'd')
TAGS = GROUP + MARK + SHAPE + ('t', 'b')
KEYS = 'id at s bg r pen ink fs pad align gap via wrap fade p shade'.split()
CURATED = ('graphite','wash','editorial','blueprint','modern')
MEASURED = ('board2','boardwide') + CURATED + ('pencil',)
STYLES = ('clean','pen','board') + MEASURED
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


def width(line):
    # Approximate sans advances in em. No platform font lookup in layout.
    return sum(.29 if c in " ilI.,:!|'jt" else .9 if c in 'MW@mw' else
               1 if ord(c) > 10000 else .69 if c.isupper() else .56 for c in line)


def path_options(tag,attrs):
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
            check(metrics, 'wrap requires board2, boardwide or a curated preset')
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

    def paint(self, svg, ids, x, y, legacy=None):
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
                c.paint(svg, ids, u,v, legacy)


def render(data, style='clean', *, lines=None):
    check(len(data.encode())<=262144 and '<!' not in data and '<?' not in data and '\0' not in data,
          'use plain XML up to 256 KiB, no DTD, comments, declarations or processing instructions')
    if style == 'watercolor':
        style = 'wash'
    check(style in STYLES, 'choose ' + ', '.join(STYLES))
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
                check(style in ('wash','pencil'), 'fade requires the wash preset or pencil')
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
                check(style in MEASURED, 'wrap requires board2, boardwide or a curated preset')
            defs[name] = t,defaults
    metrics = legacy = None
    if style != 'clean':
        if str(Path(__file__).resolve().parent) not in sys.path:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
        from sketch import lettering, legacy_vertical, paint, Typography
        from presets import PRINT
        if style in ('board','pen'):
            legacy = legacy_vertical(style)
        elif style in PRINT:
            metrics = Typography(style)
            root.attrib.setdefault('ink', PRINT[style].ink)
        else:
            metrics = lettering({'pencil':'board2', 'wash':'board2', 'graphite':'boardwide'}.get(style, style))
    with located(locations[root]):
        tree = Node(root,defs,metrics=metrics,locations=locations)
    w,h = map(math.ceil,tree.wh)
    check(0<w<=8192 and 0<h<=8192 and w*h<=16000000, f'line {locations[root]}: set positive canvas s up to 8192 per side, 16 MP')
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(w), height=str(h),
                     viewBox=f'0 0 {w} {h}', **{'xml:space':'preserve','font-family':'Liberation Sans, Arial, DejaVu Sans, sans-serif',
                                               'stroke-linejoin':'round','stroke-linecap':'round'})
    with located(locations[root]):
        tree.paint(svg,{},0,0,legacy)
    if style != 'clean':
        paint(svg, style, width, metrics)
        if style=='pencil':
            from pencil import finish
            finish(svg, validate_path)
        if style in ('wash','graphite'):
            from wash import finish
            finish(svg, style)
    return ET.tostring(svg,encoding='unicode')


if __name__=='__main__':
    if len(sys.argv) not in (3,4):
        sys.exit('usage: piccolo.py input.xml out.svg|out.png [style] '+'|'.join(STYLES))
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
