#!/usr/bin/env python3
"""Rebuild a title with the factory and refresh its books/drafts/<ID>/ package. Keeps rights-record, qa-certificate and native-review records.
Usage: python3 scripts/books/stage_draft.py everyday-kikamba [more slugs]"""
import sys, os, json, shutil, hashlib, subprocess, importlib, glob
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
F = os.path.join(ROOT, 'scripts/books/factory')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
for slug in sys.argv[1:]:
    out = f'/tmp/build-{slug}'
    env = dict(os.environ, TITLE_SLUG=slug, BUILD_OUT=out)
    subprocess.run([sys.executable, 'finals.py'], cwd=F, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for m in ('title', 'manuscript'): sys.modules.pop(m, None)
    sys.path.insert(0, os.path.join(ROOT, 'books/titles', slug)); T = importlib.import_module('title').T; sys.path.pop(0)
    D = os.path.join(ROOT, 'books/drafts', T['id']); os.makedirs(D, exist_ok=True)
    lulu = glob.glob(out + '/lulu/*')
    cp = {'interior-print-gray.pdf': 'interior-6x9.pdf', 'digital-edition.pdf': 'digital-edition.pdf', 'ebook.epub': 'ebook.epub', 'kdp-cover-wrap.pdf': 'kdp-cover-wrap.pdf',
          'reader.html': 'reader.html', 'front-cover-print-proof.jpg': 'front-cover-print-proof.jpg', 'wrap-proof.png': 'wrap-proof.png', 'product-thumbnail.jpg': 'product-thumbnail.jpg', 'product-description.txt': 'product-description.txt'}
    for a, b in cp.items(): shutil.copy(os.path.join(out, a), os.path.join(D, b))
    for f in lulu:
        n = os.path.basename(f); d = 'lulu-interior.pdf' if n.endswith('interior.pdf') else 'lulu-cover-wrap.pdf' if n.endswith('wrap.pdf') else 'lulu-spec.json'; shutil.copy(f, os.path.join(D, d))
    nm = json.load(open(out + '/metadata.json')); old = json.load(open(D + '/metadata.json')) if os.path.exists(D + '/metadata.json') else {}
    for k in ('pages', 'phrases', 'chapters', 'spineIn', 'wrapIn', 'title', 'subtitle'): old[k] = nm.get(k, old.get(k))
    old.setdefault('id', T['id']); old['files'] = {os.path.basename(p): sha(p) for p in sorted(glob.glob(D + '/*')) if os.path.basename(p) not in ('metadata.json', 'qa-results.json', 'rights-record.json', 'qa-certificate.md', 'language-audit-packet.json', 'language-audit-prompt.md')}
    json.dump(old, open(D + '/metadata.json', 'w'), indent=1, ensure_ascii=False)
    q = D + '/qa-results.json'
    if os.path.exists(q):
        r = json.load(open(q)); r['pages'] = nm['pages']; r['pagesEven'] = nm['pages'] % 2 == 0; json.dump(r, open(q, 'w'), indent=1, ensure_ascii=False)
    subprocess.run([sys.executable, 'scripts/books/factory/build_audit_packet.py'], cwd=ROOT, env=dict(os.environ, TITLE_SLUG=slug), stdout=subprocess.DEVNULL)
    print(slug, T['id'], nm['pages'], 'pages', nm['phrases'], 'phrases')
