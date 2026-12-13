import re, os, html, json, base64, random, zipfile, datetime, subprocess, csv, sys
e = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = os.environ['TITLE_SLUG']; ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TD = os.path.join(ROOT, 'books', 'titles', SLUG)
sys.path.insert(0, TD)
import importlib; T = importlib.import_module('title').T; MS = importlib.import_module('manuscript')
FD = os.environ.get('FONT_DIR', '/home/claude/bk3/fonts/'); IMG = os.path.join(TD, 'img') + '/'
OUT = os.environ.get('BUILD_OUT', '/tmp/build-' + SLUG) + '/'
os.makedirs(OUT, exist_ok=True)
LANG = T['language']; LT = T['lang_tag']
TITLE, SUB, SERIES, BID = T['title'], T['subtitle'], 'Ubuntu Talks SpeakEasy', T['id']
class N:  # editorial layer for this title
    NOTES = T.get('notes', {}); FOREWORD_SHARED = T['foreword'][0]; FOREWORD_BOOK = T['foreword'][1]; FOREWORD_CLOSE = T['foreword'][2]
    FRONT_EXTRA = dict(about=T['about']); BIB = T['bib']; ACK = T['ack']
# palette extracted from the approved cover
CREAM, GREEN, RUST = T['palette']

NZ = lambda t: t.replace('\u2283', '\u0254').replace('\u2283','\u0254').replace('\u03b5', '\u025b').replace('\u0395', '\u0190').replace('⊃', 'ɔ')
def _nz_all(x):
    return NZ(x) if isinstance(x,str) else x
# ---------- assemble chapters
chs = []
for i, d in enumerate(MS.CH, 1):
    c = dict(title=d['title'], intro=d.get('intro', ''), dyk=d.get('dyk', ''), fun=d.get('fun', ''), groups=[[g, [(x[0], NZ(x[1])) for x in items]] for g, items in d['groups']],
             out=d.get('out') or T['default_out'](d), task=d.get('task') or T['default_task'](d), dialogue=d.get('dialogue'), notes=d.get('notes', []), src=d['key'], n=i)
    chs.append(c)
# number every phrase n.k
ents = []
for c in chs:
    k = 0
    for g in c['groups']:
        for j, (en, ac) in enumerate(g[1]):
            k += 1
            g[1][j] = (en, ac, f"{c['n']}.{k}")
            ents.append(dict(id=f"{c['n']}.{k}", ch=c['n'], en=en, ac=ac))

PH = T.get('captions', {})
PL = list(csv.DictReader(open(IMG + 'placements.csv', encoding='utf-8-sig'))) if os.path.exists(IMG + 'placements.csv') else []
CRED = {r['file']: r for r in PL}
def credit_line(r):
    return f"{r['credit']}, {r['license']}"

# ---------- exercises
def exercises(c):
    rnd = random.Random(1000 + c['n'])
    pool = [x for x in ents if x['ch'] == c['n'] and len(x['ac']) <= 48 and len(x['en']) <= 70]
    seen = set(); P = []
    for x in pool:
        if x['ac'] not in seen and x['en'] not in {y['en'] for y in P}:
            seen.add(x['ac']); P.append(x)
    n = len(P)
    rnd.shuffle(P)
    A = P[:4]; B = P[4:8] if n >= 8 else P[:4][::-1]
    M = P[: min(5, n)]
    ex = dict(A=A, B=B, M=M)
    ex['order'] = list(range(len(M))); rnd.shuffle(ex['order'])
    return ex
EX = {c['n']: exercises(c) for c in chs}

# ---------- footnote engine
class FN:
    def __init__(s, mode): s.mode = mode; s.order = []; s.seen = {}
    def sub(s, text):
        def r(m):
            k = m.group(1)
            if k not in N.NOTES: return m.group(0)
            if s.mode == 'print':
                if k in s.seen: return ''
                s.seen[k] = 1; return f"<span class='fn'>{e(N.NOTES[k])}</span>"
            if k not in s.seen: s.order.append(k); s.seen[k] = len(s.order)
            n = s.seen[k]; return f"<sup class='nref'><a href='#note{n}'>{n}</a></sup>"
        return re.sub(r'\{([a-z0-9]+)\}', r, text)
    def notes_html(s): return ''.join(f"<li id='note{i+1}'>{e(N.NOTES[k])}</li>" for i, k in enumerate(s.order))

def data_uri(path):
    return 'data:image/jpeg;base64,' + base64.b64encode(open(path, 'rb').read()).decode()

# ---------- html builders
def figure(key, mode):
    if not os.path.exists(IMG + key + '.jpg'): return ''
    r = [x for x in PL if x['file'].startswith(T.get('photo_prefix', {})[key])][0]
    if mode == 'print': src = 'file://' + IMG + key + '-gray.jpg'
    elif mode == 'digital': src = 'file://' + IMG + key + '.jpg'
    elif mode == 'epub': src = 'images/' + key + '.jpg'
    else: src = data_uri(IMG + key + '-r.jpg')
    cap = e(PH[key]); cr = e(credit_line(r))
    return f"<figure class='ph-fig'><img src='{src}' alt='{cap}'/><figcaption>{cap} <span class='cr'>Photo: {cr}.</span></figcaption></figure>"

def chapter(c, fn, mode):
    n = c['n']
    o = f"<section class='pg chapter' id='ch{n}'><div class='opener'><div class='chnum'>Chapter {n}</div><h2>{e(c['title'])}</h2><div class='outs'><b>In this chapter you will learn to</b><ul>" + ''.join(f"<li>{e(x)}</li>" for x in c['out']) + "</ul></div></div>"
    if c['src'] == 'about': pass
    o += f"<p class='intro'>{fn.sub(e(c['intro']))}</p>" if c['intro'] else ''
    if c['dyk']: o += f"<div class='box dyk'><b>Did you know?</b> {fn.sub(e(c['dyk']))}</div>"
    if c['fun']: o += f"<div class='box fun'><b>Fun fact.</b> {fn.sub(e(c['fun']))}</div>"
    for note in c.get('notes', []): o += f"<div class='box note'><b>For review.</b> {e(note)}</div>"
    fig = c.get('fig')
    if fig and fig[1] is None: o += figure(fig[0], mode)
    for g, items in c['groups']:
        o += f"<div class='{'grp' if len(items) <= 12 else 'grpl'}'><h3>{e(g)}</h3><table class='ph'>" + ''.join(f"<tr><td class='no'>{k}</td><td class='en'>{e(en)}</td><td class='ac' lang='{LT}'>{e(ac)}</td></tr>" for en, ac, k in items) + "</table></div>"
        if fig and fig[1] == g: o += figure(fig[0], mode)
    if c.get('dialogue'):
        t, lines = c['dialogue']
        o += f"<h3>Dialogue: {e(t)}</h3><table class='dlg'>" + ''.join(f"<tr><td class='sp'>{e(sp)}</td><td class='ac' lang='{LT}'>{e(ac)}</td><td class='en'>{e(en)}</td></tr>" for sp, ac, en in lines) + "</table>"
    ex = EX[n]
    o += f"<div class='practice'><h3>Practice</h3><p class='small'>Answers are in the answer key at the back of the book.</p>"
    o += f"<p class='exh'>{n}.A &nbsp;Say it in {LANG}</p><ol class='ex' type='1'>" + ''.join(f"<li>{e(x['en'])}</li>" for x in ex['A']) + "</ol>"
    o += f"<p class='exh'>{n}.B &nbsp;What does it mean?</p><ol class='ex'>" + ''.join(f"<li lang='{LT}'>{e(x['ac'])}</li>" for x in ex['B']) + "</ol>"
    M = ex['M']; order = ex['order']
    o += f"<p class='exh'>{n}.C &nbsp;Match each English phrase with its {LANG}</p><table class='match'><tr><td><ol class='ex' type='A'>" + ''.join(f"<li>{e(x['en'])}</li>" for x in M) + "</ol></td><td><ol class='ex'>" + ''.join(f"<li lang='{LT}'>{e(M[i]['ac'])}</li>" for i in order) + "</ol></td></tr></table>"
    o += f"<p class='exh'>{n}.D &nbsp;Try it</p><p class='try'>{e(c['task'])}</p></div></section>"
    return o

def credits_html():
    if not PL: return ""
    rows = ''
    for r in PL:
        rows += f"<li><b>{e(r['placement'])}.</b> {e(r['caption'])} {e(r['credit'])}, {e(r['license'])}. {e(r['changes'])} <span class='url'>{e(r['source'])}</span></li>"
    return f"<section class='pg back' id='credits'><h2>Picture Credits</h2><p class='small'>Photographs are reproduced under the open licences shown.</p><ul class='cred'>{rows}</ul></section>"

HOWTO = "<h3 style='margin-top:1.2em'>How to use this book</h3><ol class='how'><li>Read the short note that opens each chapter.</li><li>Say each phrase aloud; the small number beside it is its reference.</li><li>Work the four practice sets, then check the answer key.</li><li>Use it with a native speaker whenever you can.</li></ol>"
def sounds_html(fn):
    return fn.sub(f"<section class='pg' id='sounds'><h2>Sounds and Spelling</h2>{T['sounds_html']}{HOWTO}</section>")

def front(fn, mode):
    t = e(TITLE); st = e(SUB)
    fw = f"<p>{fn.sub(e(N.FOREWORD_SHARED))}</p><p>{fn.sub(e(N.FOREWORD_BOOK))}</p><p>{fn.sub(e(N.FOREWORD_CLOSE))}</p><p class='sig'>Dr. Isaac Moonzwe<br><span>Founder, Ubuntu Talks</span></p>"
    about = ''.join(f"<p>{fn.sub(e(x))}</p>" for x in N.FRONT_EXTRA['about'])
    toc = ''.join(f"<li><a href='#ch{c['n']}'><span class='tn'>{c['n']}</span>{e(c['title'])}</a></li>" for c in chs)
    tail = [('key', 'Answer Key'), ('gloss', LANG + '\u2013English Glossary')] + ([('notes', 'Notes')] if mode != 'print' and N.NOTES else []) + [('read', 'Further Reading'), ('ack', 'Acknowledgments')] + ([('credits', 'Picture Credits')] if PL else [])
    toc2 = ''.join(f"<li><a href='#{i}'><span class='tn'></span>{e(t_)}</a></li>" for i, t_ in tail)
    return f"""<section class='pg half'><div class='hl'>{e(SERIES)}</div><h1>{t}</h1></section>
<section class='pg titlepage'><div class='ser'>{e(SERIES)}</div><h1><i>Everyday</i><br>{e(LANG)}</h1><h2>{st}</h2><div class='pub'>UBUNTU TALKS</div></section>
<section class='pg copyr'><p><b>{t}</b><br>{st}</p><p>First edition, 2026. Book ID {BID}. ISBN: to be assigned.</p>
<p>Published by Ubuntu Talks Publishing. &copy; 2026 Ubuntu Talks Publishing. All rights reserved in the editorial material, introductions, notes, exercises, answer key and glossary.</p>
<p><b>Source.</b> {e(T['source_note'])}</p></section>
<section class='pg fw' id='foreword'><h2>Foreword</h2>{fw}</section>
<section class='pg toc' id='toc'><h2>Contents</h2><ol><li><a href='#foreword'><span class='tn'></span>Foreword</a></li><li><a href='#about'><span class='tn'></span>About {e(T['people'])}</a></li><li><a href='#sounds'><span class='tn'></span>Sounds and Spelling</a></li>{toc}{toc2}</ol></section>
<section class='pg' id='about'><h2>About {e(T['people'])}</h2>{about}</section>
{sounds_html(fn)}
"""

def back(fn, mode):
    o = "<section class='pg back' id='key'><h2>Answer Key</h2><div class='keycols'>"
    for c in chs:
        ex = EX[c['n']]; M = ex['M']; order = ex['order']
        o += f"<div class='kb'><h3>Chapter {c['n']}</h3><table class='ph key'>"
        o += ''.join(f"<tr><td class='no'>{c['n']}.A{i+1}</td><td class='ac'>{e(x['ac'])}</td><td class='ref'>{x['id']}</td></tr>" for i, x in enumerate(ex['A']))
        o += ''.join(f"<tr><td class='no'>{c['n']}.B{i+1}</td><td class='en'>{e(x['en'])}</td><td class='ref'>{x['id']}</td></tr>" for i, x in enumerate(ex['B']))
        mm = ', '.join(f"{j+1}–{chr(65+order[j])}" if False else f"{chr(65+order[j])}–{j+1}" for j in range(len(M)))
        # match: letter (English item index) -> number (position of its Acholi in right column)
        pos = {order[j]: j + 1 for j in range(len(M))}
        mm = ', '.join(f"{chr(65+i)}–{pos[i]}" for i in range(len(M)))
        o += f"<tr><td class='no'>{c['n']}.C</td><td colspan='2' class='en'>{mm}</td></tr></table></div>"
    o += f"</div></section><section class='pg back' id='gloss'><h2>{LANG}\u2013English Glossary</h2><div class='gl'>"
    seen = set(); rows = []
    for x in ents:
        if len(x['ac']) <= 30 and (x['ac'].lower(), x['en'].lower()) not in seen:
            seen.add((x['ac'].lower(), x['en'].lower())); rows.append(x)
    for x in sorted(rows, key=lambda x: (x['ac'].lower(), x['en'])):
        o += f"<div class='ge'><b lang='{LT}'>{e(x['ac'])}</b> {e(x['en'])} <span class='gr'>{x['id']}</span></div>"
    o += "</div></section>"
    if mode != 'print' and N.NOTES: o += "<section class='pg back' id='notes'><h2>Notes</h2><ol class='endnotes'>{NOTES}</ol></section>"
    o += "<section class='pg back' id='read'><h2>Further Reading</h2><ul class='bib'>" + ''.join(f"<li>{e(b)}</li>" for b in N.BIB) + "</ul></section>"
    o += f"<section class='pg back' id='ack'><h2>Acknowledgments</h2><p>{N.ACK}</p></section>" + credits_html()
    return o

def _merged(family, w, st):
    """WeasyPrint ignores unicode-range, so merge latin + latin-ext into one font file per face."""
    from fontTools.merge import Merger
    base = f"{FD}pkg_fontsource-{family}-5.3.1/files/{family}-"
    out = f"/tmp/fontcache/{family}-{w}-{st}.ttf"
    if not os.path.exists(out):
        os.makedirs('/tmp/fontcache', exist_ok=True)
        m = Merger().merge([base + f"latin-{w}-{st}.woff", base + f"latin-ext-{w}-{st}.woff"]); m.save(out)
    return out
def fonts_css(embed):
    css = ''
    def u(p, fmt='truetype'): return ("data:font/ttf;base64," + base64.b64encode(open(p, 'rb').read()).decode()) if embed else 'file://' + p
    for st in ('normal', 'italic'):
        for w in (400, 700):
            css += f"@font-face{{font-family:'UTSerif';font-style:{st};font-weight:{w};src:url('{u(_merged('noto-serif', w, st))}') format('truetype');}}"
    for w in (400, 700):
        css += f"@font-face{{font-family:'UTSans';font-weight:{w};src:url('{u(_merged('noto-sans', w, 'normal'))}') format('truetype');}}"
    return css

def theme(mode):
    if mode == 'print':   # grayscale paperback
        return dict(bg='#ffffff', ink='#1a1a1a', deep='#222222', accent='#4a4a4a', rule='#8a8a8a', soft='#ececec', band='#2a2a2a', bandink='#ffffff', cap='#555')
    return dict(bg=CREAM, ink='#1d1a16', deep=GREEN, accent=RUST, rule='#c9b99a', soft='#efe5cc', band=GREEN, bandink=CREAM, cap='#5a5347')

def base_css(mode):
    t = theme(mode)
    return f"""
*{{box-sizing:border-box}}
body{{font-family:'UTSerif','DejaVu Serif',serif;font-size:10.5pt;line-height:1.42;color:{t['ink']};margin:0}}
h1,h2,h3,.ser,.chnum,.pub,.sig span,.tn,.exh,.hl{{font-family:'UTSans','DejaVu Sans',sans-serif}}
h2{{font-size:19pt;margin:0 0 .5em;color:{t['deep']};border-bottom:2px solid {t['accent']};padding-bottom:.15em;break-after:avoid;font-family:'UTSerif',serif}}
h3{{font-size:9.5pt;margin:1.1em 0 .3em;color:{t['accent']};text-transform:uppercase;letter-spacing:.07em;break-after:avoid}}
.opener{{background:{t['band']};color:{t['bandink']};margin:0 0 .8em;padding:.9em 1em .8em;border-radius:2px}}
.opener h2{{color:{t['bandink']};border:0;font-size:22pt;margin:.1em 0 .45em;padding:0;line-height:1.1}}
.chnum{{font-size:8.5pt;letter-spacing:.24em;text-transform:uppercase;color:{'#d9a98f' if mode!='print' else '#cfcfcf'}}}
.outs{{font-size:9pt;border-top:1px solid {'rgba(246,238,219,.35)' if mode!='print' else '#888'};padding-top:.5em}}.outs b{{font-family:'UTSans',sans-serif;letter-spacing:.04em;font-size:8.5pt;text-transform:uppercase}}
.outs ul{{margin:.3em 0 0;padding-left:1.1em}}.outs li{{margin:.1em 0}}
.intro{{font-style:italic;margin:.2em 0 .6em}}
.box{{border-left:4px solid {t['accent']};background:{t['soft']};padding:.4em .7em;margin:.55em 0;font-size:9.5pt;break-inside:avoid}}
.box b{{font-family:'UTSans',sans-serif;color:{t['accent']};font-size:8.5pt;letter-spacing:.04em;text-transform:uppercase}}
.fun{{border-color:{t['deep']}}}.note{{border-color:{t['rule']}}}
table.ph,table.dlg,table.match{{width:100%;border-collapse:collapse;margin:.25em 0}}table.ph tr,table.dlg tr{{break-inside:avoid}}
table.ph td,table.dlg td{{padding:.24em .35em;border-bottom:.5pt solid {t['rule']};vertical-align:top;font-size:10pt}}
td.no,td.ref{{width:2.2em;font:7.5pt 'UTSans',sans-serif;color:{t['cap']};white-space:nowrap}}td.ref{{text-align:right}}
td.en{{width:45%}}td.ac{{font-weight:700;color:{t['deep']}}}td.sp{{width:3.4em;font:8pt 'UTSans',sans-serif;color:{t['accent']}}}
table.dlg td.ac{{width:42%}}
.snd{{column-count:3;column-gap:.2in;margin:.3em 0}}.snd.v{{column-count:3}}.sn{{break-inside:avoid;font-size:10pt;padding:.18em 0;border-bottom:.5pt solid {t['rule']}}}.sn b{{display:inline-block;width:1.5em;font-size:12pt;color:{t['accent']}}}.sn .ac{{font-weight:700;color:{t['deep']}}}.sn .en{{color:{t['cap']};font-size:9pt}}
.small{{font-size:9pt;color:{t['cap']}}}ol.ex{{margin:.2em 0 .5em;padding-left:1.5em}}ol.ex li{{margin:.12em 0}}
.exh{{font-size:8.5pt;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:{t['deep']};margin:.8em 0 .1em}}
.try{{margin:.1em 0}}table.match td{{width:50%;vertical-align:top;font-size:10pt}}
.practice{{margin-top:1em}}
.half{{text-align:center;padding-top:2.4in}}.half h1{{font-size:26pt;color:{t['deep']};margin:.2em 0;font-family:'UTSerif',serif}}.hl{{letter-spacing:.3em;text-transform:uppercase;font-size:8pt;color:{t['accent']}}}
.titlepage{{text-align:center;padding-top:1.1in}}.titlepage h1{{font-family:'UTSerif',serif;font-size:42pt;line-height:1;color:{t['deep']};margin:.2em 0}}.titlepage h1 i{{color:{t['accent']};font-size:30pt;font-weight:400}}
.titlepage h2{{border:0;font-family:'UTSans',sans-serif;font-size:11pt;color:{t['deep']};font-weight:400}}
.ser{{letter-spacing:.28em;text-transform:uppercase;font-size:8.5pt;color:{t['accent']}}}.pub{{margin-top:1.5in;letter-spacing:.22em;font-size:10pt;font-weight:700;color:{t['deep']}}}
.copyr{{font-size:8.5pt;line-height:1.4}}
.fw p{{margin:.5em 0;text-align:justify}}.sig{{margin-top:1.4em;font-size:12pt;font-weight:700;break-inside:avoid}}.sig span{{font-weight:400;font-size:9.5pt;letter-spacing:.06em;color:{t['cap']}}}
.toc ol{{padding-left:0;list-style:none;margin:0}}.toc li{{margin:.22em 0;font-size:10.5pt}}.toc a{{color:inherit;text-decoration:none;display:block}}.tn{{display:inline-block;width:2em;color:{t['accent']};font-weight:700;font-size:9pt}}
sup.nref{{font-size:.7em;line-height:0}}sup.nref a{{color:{t['accent']};text-decoration:none}}
ol.endnotes{{font-size:9.5pt;padding-left:1.4em}}ol.endnotes li{{margin:.4em 0}}ul.bib{{padding-left:1.1em;font-size:9.5pt}}ul.bib li{{margin:.3em 0}}
.url{{font-size:7.5pt;word-break:break-all;color:{t['cap']}}}ul.cred{{list-style:none;padding:0}}
figure.ph-fig{{margin:.8em 0;break-inside:avoid;text-align:center}}figure.ph-fig img{{width:100%;max-height:2.7in;object-fit:contain;display:block;margin:0 auto}}
figure.sm img{{max-height:1.9in}}figcaption{{font-size:8pt;color:{t['cap']};text-align:left;margin-top:.25em;line-height:1.3}}figcaption .cr{{color:{t['cap']};font-style:italic}}
ol.how li{{margin:.4em 0}}
.gl{{column-count:2;column-gap:.25in}}.ge{{font-size:8.6pt;line-height:1.3;margin:.12em 0;break-inside:avoid}}.ge b{{color:{t['deep']}}}.gr{{font:7pt 'UTSans',sans-serif;color:{t['cap']}}}
.keycols{{column-count:2;column-gap:.25in}}.kb{{break-inside:avoid;margin-bottom:.5em}}.kb h3{{margin:.2em 0}}.key td{{font-size:8.6pt!important}}
.practice{{break-inside:avoid}}.grp{{break-inside:avoid}}
"""

def print_css(n, mode):
    t = theme(mode); gut = 0.625 if n <= 150 else 0.75
    bg = f"background:{t['bg']};" if mode == 'digital' else ''
    digital = mode == 'digital'
    left = 0.625;
    return base_css(mode) + f"""
@page{{size:6in 9in;margin:.625in .625in .8in .625in;{bg}@bottom-center{{content:counter(page);font:8.5pt 'UTSans',sans-serif;color:{t['cap']}}}}}
@page:right{{margin-left:{gut if not digital else left}in;margin-right:.625in}}@page:left{{margin-left:.625in;margin-right:{gut if not digital else left}in}}
@page:first{{@bottom-center{{content:none}}}}
.pg{{break-before:page}}
.fn{{float:footnote;font-size:7.8pt;line-height:1.3;font-family:'UTSerif',serif;font-style:normal;color:{t['ink']}}}
::footnote-call{{content:counter(footnote);font-size:.7em;vertical-align:super;line-height:none;color:{t['accent']};font-family:'UTSans',sans-serif}}
::footnote-marker{{content:counter(footnote) '. ';font-size:7.8pt;color:{t['accent']}}}
@page{{@footnote{{border-top:.5pt solid {t['rule']};margin-top:.4em;padding-top:.25em}}}}
.toc a::after{{content:leader('.') target-counter(attr(href),page);font-family:'UTSans',sans-serif;font-size:9pt}}
"""

def print_html(n=80, mode='print'):
    fn = FN('print')
    body = front(fn, 'print') + ''.join(chapter(c, fn, mode) for c in chs) + back(fn, 'print')
    return f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{e(TITLE)}</title><style>{fonts_css(False)}{print_css(n, mode)}</style></head><body>{body}</body></html>"

W, H, M = 432, 648, 36; P = W + 2 * M
def reader_html():
    fn = FN('reader'); t = theme('digital')
    cov = f"<section class='cover'><img src='{data_uri(IMG+'front-r.jpg')}' alt='Cover of {e(TITLE)}'/></section>"
    body = front(fn, 'reader') + ''.join(chapter(c, fn, 'reader') for c in chs) + back(fn, 'reader')
    body = body.replace('{NOTES}', fn.notes_html())
    bc = f"<section class='backcover'><div><div class='ser'>{e(SERIES)}</div><h2>{e(TITLE)}</h2><p>{e(BLURB_SHORT)}</p><p class='mot'>Learn. Connect. Belong.</p><p class='sm'>Ubuntu Talks Publishing</p></div></section>"
    css = fonts_css(True) + base_css('digital').replace("body{font-family", "body.x{font-family") + f"""
body{{font-family:'UTSerif',serif;color:{t['ink']};margin:0;height:100%;background:#14231c;overflow:hidden;font-size:13px;line-height:1.42}}html{{height:100%}}
.bar{{position:fixed;top:0;left:0;right:0;background:{RUST};color:#fff;font:600 12px/1.3 'UTSans',sans-serif;padding:.4rem .8rem;text-align:center;z-index:9}}
.stage{{position:fixed;inset:34px 0 54px 0;display:flex;align-items:center;justify-content:center}}
.vp{{overflow:hidden;box-shadow:0 10px 40px rgba(0,0,0,.55);border-radius:3px}}
.scaler{{transform-origin:top left;width:{P}px;height:{H}px}}
.book{{width:{P}px;height:{H}px;padding:0 {M}px;overflow-x:auto;overflow-y:hidden;column-width:{W}px;column-gap:{2*M}px;column-fill:auto;scrollbar-width:none;touch-action:pan-x;
 background:repeating-linear-gradient(90deg,{CREAM} 0,{CREAM} {P-1}px,#e0d3b6 {P-1}px,#e0d3b6 {P}px);background-attachment:local}}
.book::-webkit-scrollbar{{display:none}}
.book section{{padding:28px 0 34px}}
.book .pg{{break-before:column}}
.book table.ph td,.book table.dlg td{{font-size:12.5px}}.book .snd{{column-count:2}}
.book h2{{font-size:20px}}.book .opener h2{{font-size:24px}}.book .titlepage h1{{font-size:44px}}.book .half h1{{font-size:28px}}

.book figure.ph-fig img{{max-height:260px}}
.cover{{padding:0!important;margin:0 -{M}px;width:{P}px;height:{H}px;break-after:column;overflow:hidden}}.cover{{background:#14231c}}.cover img{{width:100%;height:100%;object-fit:contain;display:block}}
.backcover{{break-before:column;margin:0 -{M}px;width:{P}px;height:{H}px;background:{GREEN};color:{CREAM};display:flex;align-items:center;padding:0 48px!important}}
.backcover h2{{color:{CREAM};border-color:#d9a98f}}.backcover .mot{{font:700 17px 'UTSans',sans-serif;color:#f1c9b0;margin-top:24px}}.backcover .sm,.backcover .ser{{font:11px 'UTSans',sans-serif;letter-spacing:.12em;color:#d9a98f}}
.nav{{position:fixed;bottom:0;left:0;right:0;height:54px;display:flex;align-items:center;justify-content:center;gap:14px;color:{CREAM};font:600 13px 'UTSans',sans-serif}}
.nav button{{background:{RUST};border:0;color:#fff;border-radius:20px;padding:.5rem 1.1rem;font:700 14px 'UTSans',sans-serif;cursor:pointer}}.nav button:disabled{{opacity:.35}}
.nav select{{background:#2b4a3b;color:{CREAM};border:1px solid #4f7a63;border-radius:6px;padding:.35rem;font:12px 'UTSans',sans-serif;max-width:40vw}}
.prog{{position:fixed;left:0;bottom:0;height:3px;background:#f1c9b0;transition:width .3s}}
@media (max-width:520px){{.nav button{{padding:.45rem .8rem}}.nav select{{max-width:34vw}}}}
"""
    js = open(os.path.join(HERE, 'reader_js.txt')).read() % (P, H)
    ids = [('foreword', 'Foreword'), ('toc', 'Contents'), ('about', 'About ' + T['people']), ('sounds', 'Sounds and Spelling')] + [(f"ch{c['n']}", f"{c['n']}. {c['title']}") for c in chs] + [('key', 'Answer key'), ('gloss', 'Glossary'), ('notes', 'Notes'), ('read', 'Further reading'), ('ack', 'Acknowledgments'), ('credits', 'Picture credits')]
    if not N.NOTES: ids = [x for x in ids if x[0] != 'notes']
    if not PL: ids = [x for x in ids if x[0] != 'credits']
    opts = ''.join(f"<option value='#{i}'>{e(t_)}</option>" for i, t_ in ids)
    return f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{e(TITLE)} – review copy</title><style>{css}</style></head><body><div class='bar'>PRIVATE REVIEW COPY &middot; draft for owner review &middot; not for sale</div><div class='stage'><div class='vp'><div class='scaler'><div class='book'>{cov}{body}{bc}</div></div></div></div><div class='nav'><button id='pv'>&larr; Prev</button><span id='cnt'></span><select id='toc'><option value=''>Contents</option>{opts}</select><button id='nx'>Next &rarr;</button></div><div class='prog' id='pr'></div><script>{js}</script></body></html>"

BLURB_SHORT = T['blurb']
