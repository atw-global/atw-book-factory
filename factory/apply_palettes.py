#!/usr/bin/env python3
"""Resolve national-colour palettes (books/titles/language-palettes.json) into palettes.json
and every books/titles/<slug>/title.py palette=(...) line. Run, then restage books."""
import json, re, pathlib
def _lum(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    c=[x/12.92 if x<=.03928 else ((x+.055)/1.055)**2.4 for x in c]; return .2126*c[0]+.7152*c[1]+.0722*c[2]
def _cr(a,b):
    x,y=sorted([_lum(a),_lum(b)],reverse=True); return (x+.05)/(y+.05)
def _darken_to(cream, hexc, want=4.5):
    # same hue, mixed toward black until body-text contrast on the cream page is met
    r,g,b=[int(hexc[i:i+2],16) for i in (1,3,5)]; f=1.0
    while _cr(cream,'#%02x%02x%02x'%(round(r*f),round(g*f),round(b*f)))<want and f>0.2: f-=0.02
    return '#%02x%02x%02x'%(round(r*f),round(g*f),round(b*f))
R = pathlib.Path(__file__).resolve().parents[2] / 'books/titles'
reg = json.load(open(R/'language-palettes.json'))
out = json.load(open(R/'palettes.json'))
for slug, p in reg['languages'].items():
    fl = reg['flags'][p['country']]
    deep, acc = fl[p['deep']], fl[p['accent']]
    if p['deep'] == p['accent']:  # single-colour flag: use white-tint cream + flag colour + dark neutral accent
        acc = '#1f2a24'
    flag_deep = deep; deep = _darken_to(p['cream'], deep)  # headings/text must stay readable; true flag colour kept in _flag
    out.setdefault('_flag',{})[slug] = [p['cream'], flag_deep, acc]
    out[slug] = [p['cream'], deep, acc]
    tp = R/slug/'title.py'
    if not tp.exists(): tp = R/slug.replace('everyday-','')/'title.py'
    if tp.exists():
        s = tp.read_text()
        n = re.sub(r"palette=\([^)]*\)", f"palette=('{p['cream']}', '{deep}', '{acc}')", s, count=1)
        if n != s: tp.write_text(n); print('updated', slug)
json.dump(out, open(R/'palettes.json','w'), indent=1)
