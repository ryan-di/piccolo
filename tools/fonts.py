"""Losslessly convert Piccolo's absolute 1/144-em subset assets. Build time only."""
import gzip
import struct
import sys
import zlib
from pathlib import Path


def encode(raw):
    # Keep the header, commands and integer differences in separate streams.
    headers, ops, deltas = bytearray(), bytearray(), bytearray()
    i=0
    while i<len(raw):
        cp,width,size=struct.unpack_from('>HBH',raw,i)
        i+=5
        start,offset=len(ops),len(deltas)
        prev=[0,0]
        left=0
        for byte in raw[i:i+size]:
            if byte<7 or not left:
                assert not left
                op=byte if byte<7 else 7   # unmarked lineto after moveto
                ops.append(op)
                left=(2,2,4,1,1,0,6,2)[op]
                axis=int(op==4)
                if byte<7:
                    continue
            deltas.append((byte-prev[axis])%256)
            prev[axis]=byte
            axis^=1
            left-=1
        assert not left
        headers+=struct.pack('>HBBH',cp,width,len(ops)-start,len(deltas)-offset)
        i+=size
    assert i==len(raw)
    return struct.pack('>HH',len(headers),len(ops))+headers+ops+deltas


def main(src,dest):
    dest.mkdir(parents=True,exist_ok=True)
    for face in ('pen','board','mono','sans','heavy','serif'):
        raw=gzip.decompress((src/(face+'.gz')).read_bytes())
        (dest/(face+'.z')).write_bytes(zlib.compress(encode(raw),9))
    with (dest/'OFL.txt').open('wb') as out:
        for face in ('board','pen','mono','sans','serif'):
            out.write(b'=== '+face.encode()+b' ===\n')
            out.write((src/(face+'-OFL.txt')).read_bytes())


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
