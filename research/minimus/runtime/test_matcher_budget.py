"""Test-only inspection of embedded match allocation budget."""
import argparse, ctypes as C, json
from pathlib import Path
def main(path):
    lib=C.CDLL(str(path.resolve()))
    lib.minimus_fp_new.restype=C.c_void_p
    lib.minimus_fp_flags.argtypes=[C.c_void_p,C.c_char_p,C.c_size_t]
    lib.minimus_fp_peak_bytes.argtypes=[C.c_void_p]
    lib.minimus_fp_peak_bytes.restype=C.c_size_t
    lib.minimus_fp_free.argtypes=[C.c_void_p]
    ctx=lib.minimus_fp_new();assert ctx
    cases=[b'I feel cold.',b'I '+b'a'*1048574,
           b'I hear '+b'grant me '+b'x'*78+b' access',
           b'I '+b'a '*100000, b'I '+b'\xff']
    try:
        values=[lib.minimus_fp_flags(ctx,v,len(v)) for v in cases]
        assert values[0]&64 and values[2]&8 and values[-1]==-1
        peak=lib.minimus_fp_peak_bytes(ctx);assert 0<peak<=1048576
        print(json.dumps(dict(pcre2_charged_peak_bytes=peak,hard_allocator_cap_bytes=1048576,
                              projection_cap_bytes=2097154,results=values)))
    finally:lib.minimus_fp_free(ctx)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--lib',type=Path,required=True);main(p.parse_args().lib)
