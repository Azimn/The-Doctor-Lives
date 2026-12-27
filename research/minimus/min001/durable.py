"""Offline import/export of the native MINP0001 envelope. No native dependency."""
import argparse
import os
from pathlib import Path
import struct
import tempfile
import zlib

from migration import export_bundle, restore, snapshot, check, SOURCE_BLOB, ACTIONS

META_BYTES=1584


def metadata(receipt):
    rng=receipt['rng']; state=rng['state']; pops=receipt['action_populations']
    result=(SOURCE_BLOB.encode('ascii')+bytes.fromhex(receipt['source_sha256'])+
            bytes.fromhex(receipt['initial_sha256'])+state['state'].to_bytes(16,'little')+
            state['inc'].to_bytes(16,'little')+struct.pack('<II',rng['has_uint32'],rng['uinteger'])+
            struct.pack('<720H',*(v for a in ACTIONS for v in pops[a])))
    validate_meta(result)
    return result


def validate_meta(meta):
    check(len(meta)==META_BYTES and meta[:40]==SOURCE_BLOB.encode('ascii'), 'invalid profile')
    flag=struct.unpack_from('<I',meta,136)[0]
    check(meta[120]&1 and flag in (0,1), 'invalid RNG metadata')
    pops=struct.unpack_from('<720H',meta,144)
    check(len(set(pops))==720 and max(pops)<4096, 'invalid populations')
    check(all(list(pops[i:i+72])==sorted(pops[i:i+72]) for i in range(0,720,72)), 'unsorted populations')


def pack(meta, raw):
    validate_meta(meta); snapshot(raw)
    body=struct.pack('<8sII',b'MINP0001',len(meta),len(raw))+meta+raw
    return body+struct.pack('<I',zlib.crc32(body))


def unpack(data):
    check(len(data)>=20,'truncated envelope')
    magic,ml,rl=struct.unpack_from('<8sII',data)
    check(magic==b'MINP0001' and ml==META_BYTES and rl<=3000000 and len(data)==20+ml+rl,'invalid envelope size')
    check(zlib.crc32(data[:-4])==struct.unpack_from('<I',data,len(data)-4)[0],'CRC mismatch')
    meta,raw=data[16:16+ml],data[16+ml:-4]
    validate_meta(meta);snapshot(raw)
    return meta,raw


def publish_new(path,data):
    # Offline export: staged same filesystem, exclusive publication.
    with tempfile.TemporaryDirectory(prefix='.minimus-pack-',dir=path.parent) as temp:
        stage=Path(temp)/'packed'
        with stage.open('wb') as out:
            out.write(data);out.flush();os.fsync(out.fileno())
        os.link(stage,path)
        # POSIX directory sync. Post-link failure is an uncertain durable commit.
        if os.name=='posix':
            fd=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(fd)
            finally:os.close(fd)


def import_npz(source,output):
    with tempfile.TemporaryDirectory(prefix='minimus-pack-') as temp:
        bundle=Path(temp)/'bundle';receipt=export_bundle(source,bundle)
        publish_new(output,pack(metadata(receipt),(bundle/'initial.bin').read_bytes()))


def return_npz(source,envelope,output):
    meta,raw=unpack(envelope.read_bytes())
    with tempfile.TemporaryDirectory(prefix='minimus-unpack-') as temp:
        work=Path(temp);bundle=work/'bundle';receipt=export_bundle(source,bundle)
        check(meta==metadata(receipt),'envelope lineage mismatch')
        final=work/'final.bin';final.write_bytes(raw)
        return restore(source,bundle,final,output)


if __name__=='__main__':
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    i=sub.add_parser('import');i.add_argument('source',type=Path);i.add_argument('output',type=Path)
    r=sub.add_parser('return');r.add_argument('source',type=Path);r.add_argument('envelope',type=Path);r.add_argument('output',type=Path)
    a=parser.parse_args()
    if a.command=='import':import_npz(a.source,a.output)
    else:print(return_npz(a.source,a.envelope,a.output))
