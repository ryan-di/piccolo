"""Build the standalone skill from a clean source checkout with Python 3.10+."""
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/'skills/piccolo'
MEMBERS = ['LICENSE','NOTICE','SKILL.md','REFERENCE.md','XML.md','ART.md','UI.md','STYLE.md','MOTION.md','agents/openai.yaml',
           'assets/OFL.txt','examples/flow.xml','examples/parcel.pic','examples/trail.xml','examples/wrap.pic']
MEMBERS += ['assets/'+f+'.z' for f in ('pen','board','mono','heavy','sans')]
MEMBERS += ['scripts/'+f+'.py' for f in ('draw','piccolo','pencil','presets','sketch','motion')]


def pack():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for rel in sorted(MEMBERS):
            member = zipfile.ZipInfo(rel)
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            z.writestr(member,(ROOT/rel).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return buf.getvalue()


if __name__=='__main__':
    data = pack()
    with Path(sys.argv[1]).open('xb') as f:
        f.write(data)
    print(len(data), 'bytes')
