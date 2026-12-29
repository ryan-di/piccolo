"""Colored pencil. Generate bristle ribbons and hand-shaded vector marks after layout."""
import math
from random import Random
from xml.etree.ElementTree import SubElement as add
from sketch import rgb, mix


def xy(z):
    return f'{z.real:.1f} {z.imag:.1f}'.replace('.0 ', ' ').removesuffix('.0')


def arc(start, end, args):
    # SVG endpoint-to-center conversion in a unit circle frame.
    rx, ry, ang, large, sweep = args[:5]
    rx, ry = abs(rx), abs(ry)
    if start == end or min(rx,ry)<1e-7:
        return [end]
    phi = math.radians(ang)
    turn = complex(math.cos(phi),math.sin(phi))
    half = (start-end)*.5/turn
    u = complex(half.real/rx,half.imag/ry)
    r = abs(u)
    if not r:
        return [end]
    if r>1:
        rx,ry,u,r = rx*r,ry*r,u/r,1.
    delta = 2*math.asin(r)
    if large:
        delta = math.tau-delta
    if not sweep:
        delta = -delta
    center = u*1j/r*math.sqrt(max(0,1-r*r))*(1 if large==sweep else -1)
    radial = u-center
    pts = []
    n = max(3, min(512,math.ceil(abs(delta)*max(rx,ry)/3)))
    for i in range(1,n):
        a = delta*i/n
        v = radial*complex(math.cos(a),math.sin(a))-radial
        pts.append(start+turn*complex(rx*v.real,ry*v.imag))
    return pts+[end]


def curves(d, validate):
    """Sample each SVG subpath independently. All command endpoints survive."""
    paths = []
    last = start = control = 0j
    prev = ''
    count = 0
    def command(cmd,a):
        nonlocal last,start,control,prev,count
        ref = last if cmd.islower() else 0j
        op = cmd.upper()
        if op=='Z':
            end=start
        elif op=='H':
            end=complex(ref.real+a[0],last.imag)
        elif op=='V':
            end=complex(last.real,ref.imag+a[0])
        else:
            end=ref+complex(*a[-2:])
        if op=='M':
            start=end
            paths.append([start])
        else:
            if prev=='Z':
                paths.append([start])
            points=paths[-1]
            old=len(points)
            if op in 'QCTS':
                if op in 'ST':
                    u=2*last-control if prev in ('CS' if op=='S' else 'QT') else last
                else:
                    u=ref+complex(*a[:2])
                if op in 'QT':
                    control=u
                    u,v=(last+2*u)/3,(end+2*u)/3
                else:
                    control=v=ref+complex(*a[-4:-2])
                n=max(3,min(512,math.ceil((abs(u-last)+abs(v-u)+abs(end-v))/3)))
                for j in range(1,n):
                    t=j/n
                    s=1-t
                    points.append(last*s**3+3*u*s*s*t+3*v*s*t*t+end*t**3)
                points.append(end)
            elif op=='A':
                points.extend(arc(last,end,a))
            else:
                n=max(1,min(512,math.ceil(abs(end-last)/3)))
                points.extend(last+(end-last)*(j/n) for j in range(1,n))
                points.append(end)
            count+=len(points)-old
            if count>90000:
                raise ValueError('pencil path too complex, split or simplify it')
        last,prev=end,op
    validate(d,command)
    return paths


def geometry(el):
    a=el.attrib
    if el.tag=='path':
        return a['d']
    if el.tag=='rect':
        x,y,w,h,r=(float(a[k]) for k in ('x','y','width','height','rx'))
        r=min(w/2,h/2,r)
        if r==0:
            return f'M{x} {y}h{w}v{h}H{x}Z'
        return (f'M{x+r} {y}h{w-2*r}q{r} 0 {r} {r}v{h-2*r}q0 {r} {-r} {r}'
                f'H{x+r}q{-r} 0 {-r} {-r}V{y+r}q0 {-r} {r} {-r}Z')
    if el.tag=='ellipse':
        x,y,w,h=(float(a[k]) for k in ('cx','cy','rx','ry'))
        return f'M{x-w} {y}a{w} {h} 0 1 0 {w*2} 0a{w} {h} 0 1 0 {-w*2} 0Z'
    return 'M'+a['points']+('Z' if el.tag=='polygon' else '')


def lengths(points):
    loc=[0.]
    for u,v in zip(points,points[1:]):
        loc.append(loc[-1]+abs(v-u))
    return loc


def pressure(xs, t):
    f=min(1,max(0,t))*(len(xs)-1)
    i=min(len(xs)-2,int(f))
    r=f-i
    return xs[i]+(xs[i+1]-xs[i])*r*r*(3-2*r)


def penrail(points, width, digits, rng, loose):
    # Traveling along distance keeps line weight independent of command density.
    rand=rng.uniform
    pts=[u for j,u in enumerate(points) if not j or u!=points[j-1]]
    if len(pts)<2:
        return []
    loc=lengths(pts)
    total=loc[-1]
    if digits and max(b-a for a,b in zip(loc,loc[1:]))>total/(2*(len(digits)-1)):
        # A short mark may have fewer samples than pressure changes. Add knots.
        for j in range(1,len(digits)-1):
            target=total*j/(len(digits)-1)
            k=next(i for i,v in enumerate(loc) if v>=target)
            if min(loc[k]-target,target-loc[k-1])>1e-8:
                at=pts[k-1]+(pts[k]-pts[k-1])*((target-loc[k-1])/(loc[k]-loc[k-1]))
                if at not in (pts[k-1],pts[k]):
                    pts.insert(k,at)
                    loc.insert(k,target)
    loop=pts[0]==pts[-1]
    if digits:
        levels=[int(c)/5 for c in digits]
    else:
        n=max(2,min(48,math.ceil(total/rand(52,112))))
        levels=[rand(.48,1.51) if loose else rand(.88,1.13) for _ in range(n+1)]
        if loop:
            levels[-1]=levels[0]
        elif loose:
            levels[0]=rand(.24,1.03)
            levels[-1]=rand(.07,.53)
            if rng.random()<.26:
                levels.reverse()
    phase=rand(0,math.tau)
    off=rand(0,math.tau)
    # Limit lateral motion on connectors. Pins and vertices are exact.
    swing=(min(1.55,.32*width+.18)*min(1,total/48) if loose else 0)
    rail=[]
    for i,(u,s) in enumerate(zip(pts,loc)):
        a=u-pts[i-1] if i else (u-pts[-2] if loop else pts[1]-u)
        b=pts[i+1]-u if i<len(pts)-1 else (pts[1]-u if loop else a)
        normal=1j*(a/abs(a)+b/abs(b))
        normal=normal/abs(normal) if abs(normal)>.01 else 1j*a/abs(a)
        p=pressure(levels,s/total)
        if not digits and loose and not loop:
            p*=.38+.62*min(1,s/13,(total-s)/16)
        wobble=.68*math.sin(s*.037+phase)+.32*math.sin(s*.123+off)+rand(-.13,.13)
        mid=u+normal*swing*wobble*min(1,s/13,(total-s)/13)
        wide=width*.5*p*(1+.095*math.sin(s*.15+phase)+rand(-.095,.095))
        rail.append((mid,normal,wide,s))
    return rail


def draw_ink(g,paths,ink,width,digits,rng,loose):
    # Fiber ends skip independently. The broad footprint narrows to a dry point.
    bands,smudge,grain,echo=[],[],[],[]
    rand=rng.uniform
    for points in paths:
        rail=penrail(points,width,digits,rng,loose)
        if not rail:
            if len(points)>1:
                add(g,'circle',cx=str(points[0].real),cy=str(points[0].imag),r=str(width/2),fill=ink)
            continue
        left,right,outer,inner=[],[],[],[]
        for u,n,w,_ in rail:
            left.append(xy(u+n*w*rand(.78,1.09)))
            right.append(xy(u-n*w*rand(.78,1.09)))
            if loose:
                outer.append(xy(u+n*w*rand(1.02,1.39)))
                inner.append(xy(u-n*w*rand(1.02,1.39)))
        bands.append('M'+' '.join(left+right[::-1])+'Z')
        if not loose:continue
        smudge.append('M'+' '.join(outer+inner[::-1])+'Z')
        total=rail[-1][-1]
        for j in range(min(8,1+round(width))):
            bias=rand(-1.28,1.28)
            active=False
            for u,n,w,s in rail:
                if w<.18 or rng.random()<.082:
                    active=False
                    continue
                grain.append((' ' if active else 'M')+xy(u+n*w*(bias+rand(-.12,.12))))
                active=True
        if width>=2.1 and total>52 and rng.random()<.59 and not digits:
            start=rand(.0,.48)
            shift=rng.choice([-1,1])*rand(1.3,2.2)
            drift=rand(.8,2.8)
            # A partial second pass seeks the contour, never a full parallel outline.
            first=True
            stop=start+rand(.26,.76)
            for u,n,w,s in rail:
                t=s/total
                if start<=t<=stop:
                    echo.append(('M' if first else ' ')+xy(u+n*shift*(w*.57+drift*math.sin((t-start)*6))))
                    first=False
    if not bands:return
    if smudge:add(g,'path',fill=ink,d=''.join(smudge),opacity='.22')
    add(g,'path',fill=ink,d=''.join(bands),opacity='.86' if loose else '.97')
    for trail,wide,opacity in ((grain,'.72','.56'),(echo,'1.1','.36')):
        if trail:
            add(g,'path',d=''.join(trail),fill='none',stroke=ink,opacity=opacity,**{'stroke-width':wide})

def hatches(paths, angle, pitch, rng, spill, budget):
    # Project into a moving pencil frame. Nonzero winding preserves counters,
    # disconnected lobes, and overlapping subpaths without a rectangular pattern.
    turn=complex(math.cos(angle),math.sin(angle))
    edges=[]
    for points in paths:
        vs=[z/turn for z in points]
        for a,b in zip(vs,vs[1:]+vs[:1]):
            if a.imag!=b.imag:
                sign=1 if b.imag>a.imag else -1
                if sign<0:a,b=b,a
                edges.append((a.imag,b.imag,a.real,(b.real-a.real)/(b.imag-a.imag),sign))
    if not edges:return
    edges.sort(reverse=True)
    end=max(e[1] for e in edges)
    y=edges[-1][0]+rng.random()*pitch
    pitch=max(pitch,(end-y)/650)
    active=[]
    rand=rng.uniform
    phase=rand(0,5)
    prev=None
    if not math.isfinite(end-y):
        raise ValueError('pencil coordinates too large')
    steps=0
    while y<=end:
        steps+=1
        if steps>1500:
            raise ValueError('pencil hatching exceeds its sample limit')
        while edges and edges[-1][0]<=y:active.append(edges.pop())
        active=[e for e in active if e[1]>y]
        level=0
        for x,sign in sorted((x+(y-a)*s,k) for a,b,x,s,k in active):
            if level==0:lo=x
            level+=sign
            if level!=0 or x-lo<.35:continue
            span=x-lo
            # Runs of color start or stop a few millimeters early. Some leave the outline.
            margin=min(1,span/40)*spill
            # The hand revisits some bands and barely touches the paper in others.
            drift=math.sin(y*.048+phase)+.58*math.sin(y*.135+phase)
            if margin and drift+rand(-.44,.44)<-1.06:
                prev=None
                continue
            left=lo+margin*(rand(-3.8,6.2)+3*math.sin(y*.12+phase))
            right=x+margin*(rand(-6.2,3.8)+3*math.sin(y*.18+phase))
            bow=margin*min(1,span/100)*(math.sin(y*.071+phase)*5+rand(-3,3))
            tilt=margin*(rand(-1.7,1.7)+math.sin(y*.072+phase)*1.9)
            if margin and span>28:
                # Broken swipes. Change the reach gradually along a band.
                frac=max(0,.46*math.sin(y*.069+phase)+rand(-.35,.08))
                if math.sin(y*.018+phase)<0:
                    left+=frac*min(span,152)
                else:
                    right-=frac*min(span,152)
            a=turn*complex(left,y+tilt)
            b=turn*complex(right,y-tilt)
            c=turn*complex(left+(right-left)*rand(.34,.66),y+bow)
            if prev is not None and abs(prev-b)<abs(prev-a):
                a,b=b,a
            # Only join neighboring swipes of the same stroke of the crayon.
            joined=prev is not None and abs(prev-a)<6 and rng.random()<.52
            marks=('L' if joined else 'M')+xy(a)+'Q'+xy(c)+' '+xy(b)
            prev=b
            budget[0]-=1
            if budget[0]<0:
                raise ValueError('too much pencil shading, simplify or use shade=flat')
            yield marks
        y+=pitch*rand(.58,1.38)


def color_in(g,paths,d,fill,shade,fade,rng,loose,defs,index,budget):
    if shade=='flat' or (min(rgb(fill))>246 and not fade and not shade):
        add(g,'path',d=d,fill=fill)
        return
    dark=max(rgb(fill))<97
    if fade:
        name='pencilFade'+str(index)
        x,y={'s':(0,1),'n':(0,-1),'e':(1,0),'w':(-1,0)}[fade]
        grad=add(defs,'linearGradient',id=name+'g',x1=str(max(0,-x)),y1=str(max(0,-y)),
                 x2=str(max(0,x)),y2=str(max(0,y)))
        for t,o in [('0','1'),('.49','1'),('.8','.43'),('.96','.025'),('1','0')]:
            add(grad,'stop',offset=t,**{'stop-color':'white','stop-opacity':o})
        mask=add(defs,'mask',id=name,maskContentUnits='objectBoundingBox')
        add(mask,'rect',width='1',height='1',fill=f'url(#{name}g)')
        g=add(g,'g',mask=f'url(#{name})')
    if dark and not fade and not shade:
        add(g,'path',d=d,fill=fill)
        return
    # Scumble over a weak opaque lay-in. Preserve later silhouettes over earlier marks.
    base=mix(fill,'#fffaf2',.24 if dark else (.76 if loose else .28))
    add(g,'path',d=d,fill=base)
    angle=math.radians(int(shade) if shade else rng.choice([79,96,106,128,61,35])+rng.uniform(-7,7))
    warm=mix(fill,'#502e20',.18)
    cool=mix(fill,'#223646',.2)
    for tilt,pitch,width,op,c in [
            (0,2.46,3.89,.57,fill),(.149,2.62,1.28,.37,warm),
            (-.21,1.76,.94,.51,cool),(rng.choice([.67,-.63]),3.85,1.12,.19,warm)]:
        strokes=''.join(hatches(paths,angle+tilt,pitch,rng,1 if loose else 0,budget))
        if strokes:
            add(g,'path',d=strokes,fill='none',stroke=c,opacity=str(op if loose else op*.33),
                **{'stroke-width':str(width)})


def finish(svg,validate):
    """Keep the original object space, transforms, label glyphs and arrow tips."""
    defs=svg.find('defs')
    # One sheet of paper, shared over all the marks. The stroke silhouettes
    # and all the colored marks are ordinary geometry, even without filters.
    f=add(defs,'filter',id='tooth',x='0',y='0',width='100%',height='100%',
          filterUnits='userSpaceOnUse',**{'color-interpolation-filters':'sRGB'})
    add(f,'feTurbulence',type='fractalNoise',baseFrequency='.63',numOctaves='2',seed='48',result='fiber')
    add(f,'feColorMatrix',{'in':'fiber','type':'matrix','result':'grit',
        'values':'0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.17 0 0 0 .43'})
    add(f,'feComposite',{'in':'SourceGraphic','in2':'grit','operator':'in'})
    items=list(svg)
    del svg[:]
    ink=None
    total=0
    budget=[120000]
    for i,el in enumerate(items):
        a=el.attrib
        if el.tag in ('metadata','defs') or (ink is None and el.tag=='rect' and
                float(a['x'])==float(a['y'])==0 and float(a['width'])>=int(svg.get('width'))-1 and
                float(a['height'])>=int(svg.get('height'))-1):
            svg.append(el)
            continue
        if ink is None:
            ink=add(svg,'g',filter='url(#tooth)')
        if el.tag in ('g','text','_line') or 'rotate(' in a.get('transform',''):
            ink.append(el)
            continue
        d=geometry(el)
        g=add(ink,'g',{'data-curve':d})
        if 'transform' in a:g.set('transform',a['transform'])
        loose=el.tag=='path'
        paths=curves(d,validate)
        total+=sum(map(len,paths))
        if total>180000:
            raise ValueError('too many pencil samples, simplify the drawing')
        if a['fill']!='none':
            color_in(g,paths,d,a['fill'],a.get('_shade'),a.get('_fade'),Random(d+'fill'),loose,defs,i,budget)
        if 'stroke-dasharray' in a:
            add(g,'path',d=d,fill='none',**{k:v for k,v in a.items() if k.startswith('stroke')})
        elif a['stroke']!='none' and float(a['stroke-width']):
            draw_ink(g,paths,a['stroke'],float(a['stroke-width']),a.get('_p'),Random(d+'ink'),loose)

