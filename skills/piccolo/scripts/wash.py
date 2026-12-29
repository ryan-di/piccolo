"""Watercolor pigment and graphite, applied after native layout."""
from copy import deepcopy
from xml.etree.ElementTree import SubElement as add
from sketch import mix, rgb

WASH = {
    '#e2efff':'#9abfcf','#dcf6e9':'#a6c69b','#ffedd7':'#e2c783',
    '#ffebe9':'#d9a09a','#f0eaff':'#b7b3ce','#f1f5f9':'#c7cdc6',
    '#19334c':'#35464b', '#21568c':'#35555f','#096449':'#405e47',
    '#91400b':'#705832','#9c3327':'#794e4b','#674299':'#625a72',
    '#47576c':'#4f5754'
}
def pigment(c, line=False):
    c = c.lower()
    if c in WASH:return WASH[c]
    if not c.startswith('#'):return c
    if min(rgb(c))>=246:return '#fdfcf8' if not line else c
    return mix(c, '#45483f' if line else '#f3e9d7', .32 if line else .12)

def effect(defs, name, **attrs):
    return add(defs,'filter',{'id':name,'x':'-12%','y':'-12%','width':'124%','height':'124%',
                              'color-interpolation-filters':'sRGB',**attrs})

def noise(f, freq, octaves, seed, result):
    add(f,'feTurbulence',type='fractalNoise',baseFrequency=str(freq),
        numOctaves=str(octaves),seed=str(seed),result=result)

def alpha(f, src, values, result):
    # Map noise saturation/brightness into paper coverage, not RGB color.
    add(f,'feColorMatrix',{'in':src,'type':'matrix',
        'values':'0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  '+values,'result':result})

def inside(f, a, b, result=None):
    at={'in':a,'in2':b,'operator':'in'}
    if result:at['result']=result
    add(f,'feComposite',at)

def graphite(svg):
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


def finish(svg, style='wash'):
    defs=svg.find('defs')
    f=effect(defs,'graphite')
    noise(f,.84,2,18,'grain')
    alpha(f,'grain','1.85 0 0 0 -0.19','grit')
    inside(f,'SourceGraphic','grit')

    if style=='graphite':
        graphite(svg)
        return

    f=effect(defs,'wash-pigment')
    # Broad uneven pools of pigment plus finer paper tooth. Non-repeating
    # noise is local to the shape. A lightly displaced softened rim follows
    # the original contours, while a darker inner edge evokes drying paint.
    noise(f,.025,3,29,'water')
    add(f,'feDisplacementMap',{'in':'SourceGraphic','in2':'water','scale':'5.5',
                              'xChannelSelector':'R','yChannelSelector':'G','result':'wet'})
    add(f,'feGaussianBlur',{'in':'wet','stdDeviation':'.8','result':'soft'})
    alpha(f,'water','1.15 0 0 0 0.09','pool')
    inside(f,'soft','pool','mottle')
    noise(f,.72,3,83,'paper')
    alpha(f,'paper','0.7 0 0 0 0.49','tooth')
    inside(f,'mottle','tooth','wash')
    add(f,'feMorphology',{'in':'soft','operator':'erode','radius':'1.5','result':'inner'})
    add(f,'feComposite',{'in':'soft','in2':'inner','operator':'out','result':'rim'})
    add(f,'feComponentTransfer',{'in':'rim','result':'deposit'})
    add(f[-1],'feFuncA',type='linear',slope='.34')
    m=add(f,'feMerge')
    add(m,'feMergeNode',{'in':'wash'})
    add(m,'feMergeNode',{'in':'deposit'})

    # Dark fills with light labels require their original contrast, irrespective
    # of the paper texture. Do not apply translucent wash to those surfaces.
    count=0
    def wash(body, original, fade):
        nonlocal count
        c=pigment(original)
        body.set('fill',c)
        r,g,b = rgb(original)
        if (max(rgb(c))<135 or .2126*r+.7152*g+.0722*b<116) and not fade:
            if max(rgb(c))>=135:
                body.set('fill',original)
            return
        if fade:
            count+=1
            i='wash-fade-'+str(count)
            x1,y1,x2,y2={'s':('0','0','0','1'),'n':('0','1','0','0'),
                         'e':('0','0','1','0'),'w':('1','0','0','0')}[fade]
            g=add(defs,'linearGradient',id=i,x1=x1,y1=y1,x2=x2,y2=y2)
            for at,a in [('0','1'),('.58','1'),('.82','.48'),('1','0')]:
                add(g,'stop',{'offset':at,'stop-color':c,'stop-opacity':a})
            body.set('fill','url(#'+i+')')
        body.set('filter','url(#wash-pigment)')

    items=list(svg)
    del svg[:]
    for el in items:
        svg.append(el)
        if (el.tag=='rect' and float(el.get('x',-1))==0 and float(el.get('y',-1))==0
                and float(el.get('width',0))>=float(svg.get('width'))-1
                and float(el.get('height',0))>=float(svg.get('height'))-1):
            continue
        if el.tag not in ('path','rect','ellipse','polygon','g','text','polyline','_line'):continue
        a=el.attrib
        role=a.pop('_wash','')
        fade=a.pop('_fade','')
        fill,stroke=a.get('fill','none'),a.get('stroke','none')
        # Use the same ink on marker and shaft, including axis-aligned lines.
        if el.tag in ('g','text','_line'):
            for k in ('stroke','fill'):
                if a.get(k,'none')!='none':
                    raw = a[k].lower()
                    ink = pigment(raw,True)
                    # Keep themed text clear even over the darkest pigment pools.
                    if raw in WASH and max(rgb(ink))<145:
                        ink = mix(ink,'#151b21',.22)
                    a[k] = ink
            continue
        if stroke!='none':
            if fill!='none':
                body=deepcopy(el)
                body.set('stroke','none')
                svg.insert(len(svg)-1,body)
                wash(body,fill,fade)
                a['fill']='none'
            a['stroke']=pigment(stroke,True)
            a['stroke-width']=str(max(.8,float(a.get('stroke-width','1'))*.93))
            # SVG bounding-box filters can discard perfectly flat paths.
            # Keep a thin, unfiltered trace so every authored line survives.
            trace=deepcopy(el)
            trace.set('opacity','.65')
            trace.set('stroke-width',str(max(.8,float(a['stroke-width'])*.82)))
            svg.insert(len(svg)-1,trace)
            a['filter']='url(#graphite)'
        elif fill.startswith('#'):
            if role=='graphite' or 'rotate(' in a.get('transform',''):
                a['fill']=pigment(fill,True)
                a['filter']='url(#graphite)'
            else:
                wash(el,fill,fade)
