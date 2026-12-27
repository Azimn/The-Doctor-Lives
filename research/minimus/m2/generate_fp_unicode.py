"""Build-time only: reproduce the checked-in Python 3.13 / Unicode 15.1 table."""
import sys,unicodedata
assert unicodedata.unidata_version=='15.1.0'
print('/* Generated Unicode 15.1.0 classification, Python 3.13 semantics. */')
print('static const struct fp_range {uint32_t lo,hi;unsigned flags;} fp_ranges[]={')
last=0;start=0
for cp in range(0x110001):
    c=chr(cp) if cp<0x110000 else ''
    v=(1 if c and (c.isalnum() or c=='_') else 0)|(2 if c and c.isspace() else 0)|(4 if c and c.isdecimal() else 0)
    if v!=last:
        if last:print(f'{{{start}u,{cp-1}u,{last}u}},')
        start=cp;last=v
print('};')
