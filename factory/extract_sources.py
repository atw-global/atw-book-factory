#!/usr/bin/env python3
"""Download every registered FSI/Peace Corps PDF, record sha256 + pages, extract the text layer per page (pdftotext, verbatim, no correction)
and classify readable vs scanned. Output goes to books/source/ (text) and books/source-report.json. No OCR here."""
import json, hashlib, subprocess, sys, urllib.request, os, re
B='https://fsi-language-courses-media.nyc3.cdn.digitaloceanspaces.com'
files=json.load(open('platform/open-courses-ingest/files.json'))
def dec(s):
    from urllib.parse import unquote
    for _ in range(2):
        d=unquote(s)
        if d==s: break
        s=d
    return s
rep=[]
os.makedirs('books/source',exist_ok=True)
for i,f in enumerate(files):
    rel=re.sub(r'^/languages(-peacecorps)?/','',dec(f['path']))
    key=('fsi/' if f['provider']=='FSI' else 'peace-corps/')+re.sub(r"[^A-Za-z0-9._/ '()-]",'_',rel)
    local=f'/tmp/src_{i}.pdf'
    urllib.request.urlretrieve(B+f['path'],local)
    data=open(local,'rb').read()
    sha=hashlib.sha256(data).hexdigest()
    info=subprocess.run(['pdfinfo',local],capture_output=True,text=True).stdout
    pages=int(re.search(r'Pages:\s+(\d+)',info).group(1))
    txt=subprocess.run(['pdftotext','-layout','-enc','UTF-8',local,'-'],capture_output=True,text=True).stdout
    per=txt.split('\f')[:pages]
    chars=[len(re.sub(r'\s','',p)) for p in per]
    readable=sum(1 for c in chars if c>=200)
    cls='readable' if readable/pages>=0.7 else ('mixed' if readable/pages>=0.2 else 'scanned')
    out=f'books/source/{key[:-4]}.txt'
    os.makedirs(os.path.dirname(out),exist_ok=True)
    if cls!='scanned': open(out,'w',encoding='utf-8').write('\f'.join(per))
    rep.append(dict(i=i,provider=f['provider'],key=key,sha256=sha,bytes=len(data),pages=pages,textPages=readable,class_=cls,text=out if cls!='scanned' else None))
    os.remove(local)
    print(i,key,pages,readable,cls,flush=True)
byhash={}
for r in rep: byhash.setdefault(r['sha256'],[]).append(r['key'])
json.dump(dict(files=rep,duplicatesByHash={h:k for h,k in byhash.items() if len(k)>1}),open('books/source-report.json','w'),indent=1)
from collections import Counter
print(Counter(r['class_'] for r in rep), 'dupe groups', sum(1 for v in byhash.values() if len(v)>1))
