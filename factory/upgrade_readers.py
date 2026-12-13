#!/usr/bin/env python3
"""Idempotent post-processor: inject the shared reader upgrades (resume, full screen, swipe) into every drafted reader.html.
Run before stage_platform_assets.py. New builds already include it via factory/reader_js.txt."""
import glob, re, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
js = open(os.path.join(ROOT, 'scripts/books/factory/reader_js.txt')).read()
blk = js[js.index("\n(function(){var bk=document.querySelector('.book'),nav="):].strip().replace("%d", "")
n = 0
for f in glob.glob(os.path.join(ROOT, 'books/drafts/*/reader.html')):
    s = open(f, encoding='utf8').read()
    if 'ut_reader_' in s: continue
    i = s.rindex('</script>'); open(f, 'w', encoding='utf8').write(s[:i] + '\n' + blk + '\n' + s[i:]); n += 1
print('upgraded', n)
