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
            check(op in ('!show','!focus','!flow') and len(args)>=3,'use !show, !focus or !flow start duration id ...')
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


class Timeline:
    def __init__(self,end,count,color,cues):
        self.end,self.count,self.color,self.cues = end,count,color,cues
        self.spans = {}
        self.targets = {cue[-1] for cue in cues}
        self.lengths = {}

    def record(self,node,svg,start):
        name = node.a.get('id')
        if name in self.targets:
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
        budget = 262144
        for n,(line,op,a,b,name) in enumerate(self.cues):
            with located(line):
                check(name in self.spans,'unknown motion target '+name)
                i,j,tag = self.spans[name]
                check(j>i,'empty motion target '+name)
                check(op=='!show' or tag in (('a','l') if op=='!flow' else ('box','o','d')),
                      '!flow needs an arrow or line, !focus needs a box, ellipse or diamond')
                intervals = seen.setdefault((name,op),[])
                check(not intervals or op!='!show','duplicate reveal for '+name)
                check(all(b<=u or a>=v for u,v in intervals),'overlapping cues for '+name)
                intervals.append((a,b))
                key = 'pc'+str(n)
                def frame(t,value):
                    return f'{t/self.end*100:.6f}%{{{value}}}'
                def rule(k,frames,props=''):
                    css.append(f'@keyframes {k}{{{frames}}}.{k}{{{props}animation:{k} {self.end}ms linear {self.count}}}')
                if op=='!show':
                    shows.append((i,j,key,name,b))
                    rule(key,frame(0,'opacity:0')+frame(a,'opacity:0')+frame(b,'opacity:1')+'100%{opacity:1}')
                    continue
                group = ET.Element('g',{'class':key,'data-target':name,'opacity':'0','aria-hidden':'true'})
                extras.append((group,i,j,a,line))
                ramp = min(260,(b-a)//4)
                rule(key,frame(a,'opacity:0')+frame(a+ramp,'opacity:1')+frame(b-ramp,'opacity:1')+frame(b,'opacity:0'))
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
                    budget -= len(path)
                    check(budget>=0,'too much motion path data')
                    ET.SubElement(group,'path',d=path,fill='none',stroke=self.color,
                                  **{'stroke-width':f'{3*scale:g}','stroke-opacity':'.75'})
                    dot = key+'d'
                    ET.SubElement(group,'circle',{'class':dot,'r':f'{6*scale:g}','fill':self.color,
                                                  'stroke':'white','stroke-width':f'{2*scale:g}'})
                    rule(dot,frame(a,'offset-distance:0%')+frame(b,'offset-distance:100%'),
                         f'offset-path:path("{path}");offset-rotate:0deg;')
        for _,i,j,a,line in extras:
            check(all(a>=b for x,y,_,_,b in shows if x<=i and j<=y),
                  f'line {line}: wait for the target reveal to finish')
        if not animate:
            return
        # Wrap complete contiguous paint ranges, including nested group reveals.
        layers = list(svg)
        del svg[:]
        stack = [(len(layers),svg)]
        shows.sort(key=lambda s:(-s[0],s[1]))
        for pos,el in enumerate(layers):
            while pos==stack[-1][0]:
                stack.pop()
            while shows and shows[-1][0]==pos:
                _,last,key,name,_ = shows.pop()
                g = ET.SubElement(stack[-1][1],'g',{'class':key,'data-target':name})
                stack.append((last,g))
            stack[-1][1].append(el)
        svg.extend(g for g,*_ in extras)
        ET.SubElement(svg,'style').text = ('@media (prefers-reduced-motion:no-preference){'
            '@supports (offset-path:path("M0 0L1 1")){' + ''.join(css) + '}}')
