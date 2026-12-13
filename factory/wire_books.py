#!/usr/bin/env python3
"""Wire built drafts into the platform: book-products.json + BOOK_PAGES in learn.ts. Idempotent.
Usage: python3 scripts/books/wire_books.py everyday-konkomba everyday-lamba ..."""
import json, sys, importlib, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'platform')); import language_ids
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
bp = json.load(open(f'{ROOT}/platform/manifest/book-products.json')); ts = open(f'{ROOT}/platform/worker/src/learn.ts').read(); add = ''
for s in sys.argv[1:]:
    for m in ('title', 'manuscript'): sys.modules.pop(m, None)
    sys.path.insert(0, f'{ROOT}/books/titles/{s}'); T = importlib.import_module('title').T; sys.path.pop(0)
    md = json.load(open(f'{ROOT}/books/drafts/{T["id"]}/metadata.json'))
    nm = md.get('title') or T['title']; L = nm.replace('Everyday ', ''); tag = md.get('subtitle') or T['subtitle']; ph, ch, pg = md['phrases'], md['chapters'], md['pages']
    if any(b['id'] == T['id'] for b in bp['books']) and f"'{s}':" in ts: print('already', s); continue
    if not any(b['id'] == T['id'] for b in bp['books']):
        bp['books'].append(dict(id=T['id'], slug=s, language=L, title=f'{nm}: {tag}', priceUsd=None, format='Digital edition: web reader, PDF and EPUB', series='Ubuntu Talks SpeakEasy', iso639_3=language_ids.iso_for(L)))
    short = ' It is a short guide.' if pg < 32 or ph < 130 else ''
    if f"'{s}':" not in ts:
        add += f"""  '{s}': {{ name: {json.dumps(nm)}, tagline: {json.dumps(tag)}, file: 'Everyday-{L.replace(" ", "-")}',
    facts: [{json.dumps(f'{ph} {L} phrases')}, '{ch} chapters', 'Practice and answer key', 'Web reader, PDF, EPUB'],
    desc: [{json.dumps(nm + ' is a compact phrasebook. ' + T['blurb'])},
      {json.dumps(f'{ch} chapters, each with cultural notes, four practice sets and an answer key.' + short)},
      {json.dumps(f'The {L} comes straight from the Peace Corps language materials, with original introductions, exercises and glossary by Ubuntu Talks. This is a staff preview draft: the cover is a placeholder and the book is awaiting native review and rights checks.')}],
    credit: 'No photographs in this edition. The cover is a placeholder.' }},
"""
json.dump(bp, open(f'{ROOT}/platform/manifest/book-products.json', 'w'), indent=2, ensure_ascii=False)
k = "}\nexport function bookLanding"; assert k in ts
open(f'{ROOT}/platform/worker/src/learn.ts', 'w').write(ts.replace(k, add + k, 1))
