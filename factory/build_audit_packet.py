#!/usr/bin/env python3
"""Pipeline step: export every phrase of a title as an audit packet and fill the linguist QA prompt.
Usage: TITLE_SLUG=everyday-twi python3 build_audit_packet.py [--audience kids|adult]
Writes books/drafts/<id>/language-audit-packet.json and language-audit-prompt.md. Findings are suggestions for the native reviewer;
they are never applied automatically and never mark the native-review gate as passed."""
import os, sys, json, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
slug = os.environ['TITLE_SLUG']; sys.path.insert(0, os.path.join(ROOT, 'books', 'titles', slug))
T = importlib.import_module('title').T; MS = importlib.import_module('manuscript')
aud = 'English-speaking children (ages 3-7) and parents' if '--audience' in sys.argv and sys.argv[sys.argv.index('--audience') + 1] == 'kids' else 'English-speaking adult learners and travellers'
NZ = lambda t: t.replace('⊃', 'ɔ').replace('ε', 'ɛ').replace('Ε', 'Ɛ')
items = []
for ci, c in enumerate(MS.CH, 1):
    k = 0
    for g, rows in c['groups']:
        for r in rows:
            k += 1; items.append({'id': f'{ci}.{k}', 'english': r[0], 'native': NZ(r[1])})
D = os.path.join(ROOT, 'books', 'drafts', T['id']); os.makedirs(D, exist_ok=True)
json.dump({'language': T['language'], 'titleId': T['id'], 'items': items}, open(os.path.join(D, 'language-audit-packet.json'), 'w'), ensure_ascii=False, indent=1)
p = open(os.path.join(HERE, 'qa', 'language-audit-prompt.md'), encoding='utf8').read().replace('{{LANGUAGE}}', T['language']).replace('{{AUDIENCE}}', aud).replace('{{CONTENT}}', json.dumps(items, ensure_ascii=False, indent=1))
open(os.path.join(D, 'language-audit-prompt.md'), 'w', encoding='utf8').write(p)
rr = os.path.join(D, 'rights-record.json')
if os.path.exists(rr):
    r = json.load(open(rr)); r['languageAudit'] = {'state': 'PACKET_READY', 'note': 'AI linguist pre-screen. Suggestions only; does not replace native review.'}; json.dump(r, open(rr, 'w'), indent=1, ensure_ascii=False)
print(slug, len(items), 'items ->', D)
