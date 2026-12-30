"""Piccolo line notation. One node per line, no expression evaluation."""
import re,sys,xml.etree.ElementTree as ET
from piccolo import render, check, KEYS, GROUP, TAGS, options, png_bytes
from presets import PRINT, PENCIL

SIZE=r'(?:\d+(?:\.\d+)?|[-*])'
XY=r'-?(?:\d*\.)?\d+,-?(?:\d*\.)?\d+'
PIN=r'(?:nw|ne|sw|se|n|w|c|e|s)'
COLORS=dict(blue=('e2efff','21568c'),green=('dcf6e9','096449'),orange=('ffedd7','91400b'),
            red=('ffebe9','9c3327'),purple=('f0eaff','674299'),gray=('f1f5f9','47576c'),
            dark=('19334c','19334c'))

def scene(src, *, lines=None, style='board'):
    profile = PRINT.get(style)
    colors = profile.colors if profile else PENCIL if style=='graphite' else COLORS
    check(0<len(src.encode())<=262144 and '\0' not in src,'empty or over 256 KiB')
    stack=[]; root=None; aliases={}; count=0
    for i,line in enumerate(re.split(r'\r\n?|\n',src),1):
        if not line.strip():continue
        try:
            if lines is not None:lines.append(i)
            count+=1
            check(count<=4096,'limit 4096 nodes')
            header,_,body=line.strip().partition(':')
            parts=header.split();check(parts,'empty node')
            indent=len(line)-len(line.lstrip(' '))
            check(not line.lstrip(' ').startswith('\t'),'indent with spaces')
            definition=parts[0].startswith('=')
            attrs={}
            if definition:
                name=parts.pop(0)[1:]
                check(parts and name,'expected =name type')
                attrs.update(name=name)
            short=root is None and re.fullmatch(SIZE+'x'+SIZE,parts[0])
            if short:
                parts.insert(0,'g');attrs.update(bg=profile.paper if profile else 'f9f6ef' if style=='pencil' else 'fff',fs='22')
            tag,dot,ident=parts.pop(0).partition('.')
            check(not dot or ident,'missing id after .')
            check(re.fullmatch(r'[a-zA-Z_][\w-]{0,63}',tag),'invalid tag')
            if m:=re.fullmatch(r'([bt])(\d+)',tag):
                tag= m[1];attrs['fs']=m[2]
            if ident:attrs['id']=ident
            kind=aliases.get(tag,tag)
            check(kind in TAGS,'unknown command '+tag)
            if definition:
                check(not body and not re.fullmatch(r'[bt]\d+',name),'invalid definition')
                attrs['as']=tag;aliases[name]=kind
            for v in parts:
                if v in colors:
                    fill,edge=colors[v]
                    if kind in ('t','b'):attrs['ink']=edge
                    elif kind in ('l','a','path'):attrs['pen']=edge
                    else:
                        attrs.update(bg=fill,pen=edge,ink=('fff' if v=='dark' else edge))
                        if kind=='box':attrs.setdefault('r',str(profile.radius) if profile else '10')
                elif m:=re.fullmatch('('+XY+')('+PIN+')?',v):
                    attrs['at']=m[1]+(' '+m[2] if m[2] else '')
                elif re.fullmatch(SIZE+'x'+SIZE,v):attrs['s']=v.replace('x',' ')
                elif v.startswith('@'):attrs['at']=v[1:].replace('/',' ')
                elif v[0] in '+#~':attrs[{'+':'bg','#':'ink','~':'pen'}[v[0]]]=v[1:].replace(',',' ')
                elif m:=re.fullmatch(r'(r|f|gap|pad)([\d.]+)',v):attrs['fs' if m[1]=='f' else m[1]]=m[2]
                elif re.fullmatch('wrap[0-9]+',v):
                    check('wrap' not in attrs,'duplicate wrap option')
                    attrs['wrap']=v[4:]
                elif '=' in v:
                    k,_,val=v.partition('=')
                    check(k in KEYS,'unknown key '+k)
                    check(k not in ('id','wrap','shade','p','line') or k not in attrs,'duplicate '+k+' option')
                    attrs[k]=val.replace('/',' ')
                else:raise ValueError('unknown option '+v+' (missing colon?)')
            node=ET.Element('def' if definition else tag,attrs)
            node.text=body.strip()
            if root is None:
                check(kind in GROUP and not definition,'expected size or root group')
                root=node;stack=[(-1,node,kind)]
            else:
                while stack[-1][0]>=indent:stack.pop()
                check(stack[-1][2] in GROUP,'indent only within groups')
                check(len(stack)<48,'nesting too deep')
                stack[-1][1].append(node);stack.append((indent,node,kind if not definition else 'def'))
        except ValueError as e:raise ValueError(f'line {i}: {e}') from None
    check(root is not None,'missing root')
    return ET.tostring(root,encoding='unicode')

def compile_scene(src,style='board',*,animate=True):
    if src.lstrip().startswith('<'):
        return render(src,style)
    motion = None
    if re.search(r'(?:^|[\r\n])!',src):
        from motion import parse
        src,motion = parse(src,style)
    lines=[]
    xml=scene(src,lines=lines,style=style)
    return render(xml,style,lines=lines,motion=motion,animate=animate)

def main():
    try:
        src,out,style,scale=options(sys.argv,'board')
        check(out.suffix in ('.png','.svg') and not out.exists(),'use a fresh .svg or .png path')
        with src.open('rb') as f:svg=compile_scene(f.read(262145).decode(),style,animate=out.suffix=='.svg')
        if out.suffix=='.png':
            outlined=all(' opacity="0"' in t for t in re.findall(r'<text\b[^>]*>',svg))
            result=png_bytes(svg,scale,skip_system_fonts=outlined)
        else:result=svg.encode()
        with out.open('xb') as f:f.write(result)
    except (OSError,ImportError,ValueError,ET.ParseError) as e:sys.exit(str(e))

if __name__=='__main__':main()
