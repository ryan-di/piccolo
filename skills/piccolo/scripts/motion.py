"""Optional .pic timeline. CSS runs only in viewers that allow motion."""
import re
from xml.etree import ElementTree as ET
from piccolo import check, located


def parse(src, style):
    # Preserve line numbers and charge the entire input against the normal limit.
    check(len(src.encode()) <= 262144, 'over 256 KiB')
    body, cues, end = [], [], None
    for i,line in enumerate(re.split(r'\r\n?|\n',src),1):
        if not line.strip() or not line.startswith('!'):
            check(end is None or not line.strip(), f'line {i}: put motion after the drawing')
            body.append(line)
            continue
        with located(i):
            op,*args = line.split()
            if end is None:
                check(style!='pencil','motion is unavailable with pencil')
                check(op=='!play' and 1<=len(args)<=3,'start with !play seconds [count [#rrggbb]]')
                end = ms(args[0])
                count = args[1] if len(args)>1 else '1'
                color = args[2] if len(args)>2 else '#2864c2'
                check(1000<=end<=60000 and re.fullmatch('[1-8]',count),'use 1..60 seconds and 1..8 plays')
                check(re.fullmatch('#[0-9a-fA-F]{6}',color),'expected #rrggbb')
                first = i
                continue
            if op=='!pose':
                check(2<=len(args)<=6 and len(cues)<128,'use !pose time id [dx,dy [degrees [scale [opacity]]]]')
                t = ms(args[0])
                check(t<=end,'pose outside timeline')
                cues.append((i,op,t,pose(args[2:]),args[1]))
                continue
            check(op in ('!show','!focus','!flow','!draw') and len(args)>=3,'use !show, !focus, !flow or !draw start duration id ...')
            start,duration = map(ms,args[:2])
            check(duration>=200 and start+duration<=end,'use at least .2s and finish within !play')
            for name in args[2:]:
                check(len(cues)<128,'limit 128 motion targets')
                cues.append((i,op,start,start+duration,name))
    check(cues,f'line {first}: no motion cues')
    return '\n'.join(body), Timeline(end,count,color,cues)


def ms(s):
    check(re.fullmatch(r'(?:[0-9]{1,2}(?:\.[0-9]{1,3})?|\.[0-9]{1,3})',s),'expected seconds with up to 3 decimals')
    return round(float(s)*1000)


REST = (0,0,0,1,1)


def pose(args):
    if not args:
        return REST
    pair = args[0].split(',')
    values = pair+args[1:]
    check(len(pair)==2 and all(re.fullmatch(r'-?(?:[0-9]{1,5}(?:\.[0-9]{1,3})?|\.[0-9]{1,3})',v)
                               for v in values),'expected dx,dy then optional rotation, scale, opacity')
    p = tuple(map(float,values))+REST[len(values):]
    x,y,r,s,o = p
    check(max(abs(x),abs(y))<=16384 and abs(r)<=1440 and .01<=s<=8 and 0<=o<=1,
          'pose bounds: ±16384px, ±1440 degrees, scale .01..8, opacity 0..1')
    return p


class Timeline:
    def __init__(self,end,count,color,cues):
        self.end,self.count,self.color,self.cues = end,count,color,cues
        self.spans = {}
        self.targets = {k for cue in cues for k in cue[-1].split('>')}
        self.ends = {}
        self.lengths = {}
        self.pivots = {}

    def record(self,node,svg,start,ids):
        name = node.a.get('id')
        if name in self.targets:
            x,y,w,h = ids[name]
            self.pivots[name] = x+w/2,y+h/2
            self.spans[name] = (start,len(svg),node.tag)
            if node.tag in ('box','d','o'):
                self.lengths[name] = min(node.wh)

    def track(self,items,svg):
        # Each logical item can expand into many paths, glyph groups and text.
        cuts = [len(svg)]
        for item in items:
            yield item
            cuts.append(len(svg))
        self.spans = {k:(cuts[i],cuts[j],tag) for k,(i,j,tag) in self.spans.items()}

    def finish(self,svg,animate):
        css,shows,extras,seen = [],[],[],{}

        def frame(t,value):
            return f'{t/self.end*100:.6f}%{{{value}}}'

        def rule(k,frames,props='',ease='linear'):
            css.append(f'@keyframes {k}{{{frames}}}.{k}{{{props}animation:{k} {self.end}ms {ease} {self.count}}}')

        # Pose keys share one track. Traces paint in place. Riders reuse a line's geometry.
        tracks,drawn,rides = {},[],[]
        budget = 262144
        for n,(line,op,a,b,name) in enumerate(self.cues):
            with located(line):
                rider = None
                if op=='!flow' and '>' in name:
                    name,rider = name.split('>',1)
                    check(rider in self.spans,'unknown traveler '+rider)
                check(name in self.spans,'unknown motion target '+name)
                i,j,tag = self.spans[name]
                check(j>i,'empty motion target '+name)
                if op=='!pose':
                    poses = tracks.setdefault(name,[])
                    if not poses and a:
                        poses.append((0,REST,line))
                    check(not poses or a-poses[-1][0]>=200,'order poses at least .2s apart')
                    poses.append((a,b,line))
                    continue
                check(op in ('!show','!draw') or tag in (('a','l') if op=='!flow' else ('box','o','d')),
                      '!flow needs an arrow or line, !focus needs a box, ellipse or diamond')
                intervals = seen.setdefault((name,op),[])
                check(not intervals or op not in ('!show','!draw'),'duplicate reveal for '+name)
                check(all(b<=u or a>=v for u,v in intervals),'overlapping cues for '+name)
                intervals.append((a,b))
                key = 'pc'+str(n)
                if op=='!draw':
                    check(all(j<=l or i>=r for l,r,_ in drawn),'draw each stroke once')
                    drawn.append((i,j,b))
                    ink = svg[i:j]
                    done = b
                    if tag=='a':
                        done = b-(b-a)//10
                        head = ink.pop()
                        if animate:
                            head.set('class',key+'h')
                        rule(key+'h',frame(0,'opacity:0')+frame(done,'opacity:0')+
                             frame(b,'opacity:1')+'100%{opacity:1}')
                    check((tag in ('a','l') and self.lengths[name]>=1) or
                          (tag=='g' and all(e.get('transform','').startswith('translate(') and
                          len(re.findall('[Mm]',e.get('d','')))==1 for e in ink)),
                          'draw a connector or a group of single-contour paths')
                    check(ink and all(e.tag in ('path','polyline') and e.get('fill','none')=='none'
                          and e.get('stroke','none')!='none' and float(e.get('stroke-width','1'))>0
                          and 'stroke-dasharray' not in e.attrib and 'class' not in e.attrib for e in ink),
                          'draw needs solid unfilled strokes, try line=sketch')
                    for el in ink:
                        if animate:
                            el.set('pathLength','1')
                            el.set('class',key)
                    off = 'stroke-dashoffset:1;visibility:hidden;stroke-dasharray:1 1'
                    rule(key,frame(0,off)+frame(a,off)+frame(a+1,'visibility:visible')+
                         frame(done,'stroke-dashoffset:0')+'100%{stroke-dashoffset:0;stroke-dasharray:1 1}')
                    continue
                if op=='!show':
                    shows.append((i,j,key,name,b))
                    rule(key,frame(0,'opacity:0')+frame(a,'opacity:0')+frame(b,'opacity:1')+'100%{opacity:1}')
                    continue
                if rider:
                    u,v,kind = self.spans[rider]
                    x,y = self.pivots[rider]
                    check(v>u and kind not in ('l','a') and tag=='l' and
                          max(abs(x-self.ends[name][0]),abs(y-self.ends[name][1]))<.001,
                          'use a line ending at the center of the traveler')
                    rides.append((i,j,u,v,line))
                    shows.append((u,v,key,rider,b))
                    group = None
                else:
                    group = ET.Element('g',{'class':key,'data-target':name,'opacity':'0','aria-hidden':'true'})
                    ramp = min(260,(b-a)//4)
                    rule(key,frame(a,'opacity:0')+frame(a+ramp,'opacity:1')+frame(b-ramp,'opacity:1')+frame(b,'opacity:0'))
                extras.append((group,i,j,a,line))
                if op=='!focus':
                    shape = next((e for e in svg[i:j] if e.tag in ('rect','ellipse','polygon','path')),None)
                    check(shape is not None and self.lengths[name]>0,'focus needs a painted shape with positive area')
                    attrs = {k:v for k,v in shape.items() if k in 'x y width height rx ry cx cy points d transform'.split()}
                    ET.SubElement(group,shape.tag,attrs,fill='none',stroke=self.color,
                                  **{'stroke-width':'6','stroke-opacity':'.52'})
                else:
                    # Never interpolate between box centers. Follow the painted shaft,
                    # including its bows, manual bends, line mode and pin clearances.
                    shaft = next((e for e in reversed(svg[i:j]) if e.tag in ('polyline','path')
                                  and 'transform' not in e.attrib and e.get('stroke','none')!='none'
                                  and float(e.get('stroke-width','1'))>0),None)
                    length = self.lengths[name]
                    check(shaft is not None and length>=1,'flow needs a visible shaft at least 1px long')
                    scale = min(1,length/14)
                    path = shaft.get('d') or 'M'+shaft.get('points')
                    budget -= len(path)*(2 if rider else 1)
                    check(budget>=0,'too much motion path data')
                    if rider:
                        route = f'offset-path:path("{path}");offset-distance:'
                        rule(key,frame(0,route+'0%')+frame(a,'offset-distance:0%')+
                             frame(b,'offset-distance:100%')+frame(self.end,route+'100%'),
                             f'offset-anchor:{x}px {y}px;offset-rotate:0deg;')
                        continue
                    ET.SubElement(group,'path',d=path,fill='none',stroke=self.color,
                                  **{'stroke-width':f'{3*scale:g}','stroke-opacity':'.75'})
                    dot = key+'d'
                    ET.SubElement(group,'circle',{'class':dot,'r':f'{6*scale:g}','fill':self.color,
                                                  'stroke':'white','stroke-width':f'{2*scale:g}'})
                    rule(dot,frame(a,'offset-distance:0%')+frame(b,'offset-distance:100%'),
                         f'offset-path:path("{path}");offset-rotate:0deg;')
        moving = [self.spans[name][:2] for name in tracks] + [(u,v) for _,_,u,v,_ in rides]
        for i,j,u,v,line in rides:
            check(all(j<=l or i>=r for l,r in moving) and
                  sum(u<r and v>l for l,r in moving)==1,
                  f'line {line}: use a static route and a separate traveler with one trip')
        for name,poses in tracks.items():
            i,j,_ = self.spans[name]
            t,p,line = poses[-1]
            check(len(poses)>=2 and p==REST,f'line {line}: end with !pose time {name} at rest')
            key = 'pp'+str(i)+'x'+str(len(shows))
            shows.append((i,j,key,name,t))
            x,y = self.pivots[name]
            frames = ''.join(frame(at,f'transform:translate({dx:g}px,{dy:g}px) rotate({r:g}deg) scale({s:g});opacity:{o:g}')
                             for at,(dx,dy,r,s,o),_ in poses)
            rule(key,frames,f'transform-origin:{x}px {y}px;', 'ease-in-out')
        for _,i,j,a,line in extras:
            check(all(a>=b for l,r,b in drawn if l<=i and j<=r),f'line {line}: wait for draw to finish')
            check(all(a>=b for x,y,_,_,b in shows if x<=i and j<=y),
                  f'line {line}: wait for the target reveal or pose to finish')
        if not animate:
            return
        # Wrap complete contiguous paint ranges, including nested group reveals.
        layers = list(svg)
        del svg[:]
        stack = [(len(layers),svg)]
        # Children finish painting first, even when all their ink also fills a parent.
        order = {name:i for i,name in enumerate(self.spans)}
        shows.sort(key=lambda s:(-s[0],s[1],order[s[3]] if tracks else 0))
        for pos,el in enumerate(layers):
            while pos==stack[-1][0]:
                stack.pop()
            while shows and shows[-1][0]==pos:
                _,last,key,name,_ = shows.pop()
                g = ET.SubElement(stack[-1][1],'g',{'class':key,'data-target':name})
                stack.append((last,g))
            stack[-1][1].append(el)
        svg.extend(g for g,*_ in extras if g is not None)
        support = ' and (offset-anchor:0px 0px)' if rides else ''
        ET.SubElement(svg,'style').text = ('@media (prefers-reduced-motion:no-preference){'
            '@supports (offset-path:path("M0 0L1 1"))'+support+'{' + ''.join(css) + '}}')
