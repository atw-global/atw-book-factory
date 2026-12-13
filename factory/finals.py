import os, re, json, zipfile, datetime, subprocess, shutil, hashlib
import weasyprint
import lib as b
from lib import e, chs, ents, OUT, IMG, TITLE, SUB, SERIES, BID, CREAM, GREEN, RUST, T, LANG
os.makedirs(IMG, exist_ok=True)
GOLD = RUST
# 0 cover (typographic, original geometric band; image cover to be swapped in when the media agent delivers one)
def cover_html(w, h, extra=''):
    band = ''.join(f"<div style='flex:1;background:{c}'></div>" for c in [GOLD, GREEN, '#8c2f1f', CREAM, GOLD, GREEN, '#8c2f1f', CREAM] * 2)
    return f"""<div style='position:relative;width:{w}in;height:{h}in;background:{GREEN};color:{CREAM};overflow:hidden;font-family:UTSerif,serif'>
<div style='position:absolute;left:.6in;top:.55in;font:700 9pt UTSans;letter-spacing:.3em;color:#e4c98f;text-transform:uppercase'>{e(SERIES)}</div>
<div style='position:absolute;left:.6in;top:2.1in;right:.6in'><div style='font:italic 28pt UTSerif;color:#e4c98f'>Everyday</div><div style='font:64pt/1 UTSerif;margin-top:-4pt'>{e(LANG)}</div>
<div style='border-top:1.5px solid #e4c98f;margin:.3in 0 .2in;width:1.2in'></div><div style='font:13pt/1.4 UTSans'>{e(SUB)}</div></div>
<div style='position:absolute;left:0;right:0;top:5.7in;height:.55in;display:flex'>{band}</div>
<div style='position:absolute;left:.6in;bottom:.6in;font:700 10pt UTSans;letter-spacing:.24em'>UBUNTU TALKS</div>{extra}</div>"""
FW, FH = 6.0, 9.0
css = lambda w, h: f"{b.fonts_css(False)}@page{{size:{w}in {h}in;margin:0}}body{{margin:0}}p{{margin:0}}"
weasyprint.HTML(string=f"<!doctype html><html><head><meta charset='utf-8'><style>{css(FW,FH)}</style></head><body>{cover_html(FW,FH)}</body></html>").write_pdf(OUT + '_front.pdf')
subprocess.run(['pdftoppm', '-r', '300', '-jpeg', '-jpegopt', 'quality=90', '-singlefile', OUT + '_front.pdf', IMG + 'front-print'])
subprocess.run(['pdftoppm', '-r', '110', '-jpeg', '-singlefile', OUT + '_front.pdf', IMG + 'front-r'])
subprocess.run(['pdftoppm', '-r', '300', '-png', '-singlefile', OUT + '_front.pdf', IMG + 'front-wrap-panel'])

# 1 PDFs
d = b.weasyprint.HTML(string=b.print_html(80, 'print')).render() if hasattr(b, 'weasyprint') else weasyprint.HTML(string=b.print_html(80, 'print')).render()
n = len(d.pages)
PAD = "<div style='page-break-before:always;height:1px'></div></body>"
h = b.print_html(n, 'print'); d = weasyprint.HTML(string=h).render(); n = len(d.pages)
if n % 2:
    n += 1; h = b.print_html(n, 'print').replace('</body>', PAD); d = weasyprint.HTML(string=h).render(); n = len(d.pages)
    assert n % 2 == 0, 'could not reach an even page count'
d.write_pdf(OUT + 'interior-print-gray.pdf')
weasyprint.HTML(string=b.print_html(n, 'digital')).render().write_pdf(OUT + 'digital-edition.pdf')
PAGES = n; SPINE = round(PAGES * 0.002252, 4); WRAPW = round(12 + SPINE + 0.25, 4); WRAPH = 9.25
open(OUT + 'reader.html', 'w', encoding='utf-8').write(b.reader_html())
nph = len(ents)
BACK = f"""<div style='position:absolute;left:0;top:0;width:6.125in;height:{WRAPH}in;background:{GREEN};color:{CREAM};padding:.8in .7in;box-sizing:border-box;font-family:UTSerif,serif'>
<div style='letter-spacing:.28em;font:8.5pt UTSans;color:#e4c98f;text-transform:uppercase'>{e(SERIES)}</div>
<div style='font:italic 20pt UTSerif;color:#e4c98f;margin-top:.25in'>Everyday</div><div style='font:34pt/1 UTSerif;margin-top:-4pt'>{e(LANG)}</div>
<div style='border-top:1px solid #e4c98f;margin:.18in 0 .2in'></div><p style='font-size:11pt;line-height:1.5;margin:0 0 .15in'>{e(b.BLURB_SHORT)}</p>
<p style='font:700 8.5pt UTSans;letter-spacing:.1em;text-transform:uppercase;color:#e4c98f;margin:.2in 0 .06in'>Inside</p>
<ul style='margin:0;padding-left:.18in;font-size:10pt;line-height:1.5'><li>{len(chs)} chapters with {nph} everyday {e(LANG)} words and phrases</li><li>Cultural notes, practice sets and an answer key</li><li>A {e(LANG)}–English glossary</li></ul>
<p style='font:700 13pt UTSans;color:#e4c98f;margin:.28in 0 0'>Learn. Connect. Belong.</p>
<div style='position:absolute;left:.75in;bottom:.7in;width:2in;height:1.2in;background:#fff'></div></div>"""
panel = os.path.abspath(IMG + 'front-wrap-panel.png')
def wrap_html(spine): return f"""<!doctype html><html><head><meta charset='utf-8'><style>{css(WRAPW,WRAPH)}</style></head><body><div style='position:relative;width:{WRAPW}in;height:{WRAPH}in;overflow:hidden;background:{GREEN}'>{BACK}<div style='position:absolute;left:6.125in;top:0;width:{spine}in;height:{WRAPH}in;background:{GREEN}'></div><img src='file://{panel}' style='position:absolute;left:{6.125+spine}in;top:0;width:6.0in;height:{WRAPH-0.25}in'/></div></body></html>"""
weasyprint.HTML(string=wrap_html(SPINE)).write_pdf(OUT + 'kdp-cover-wrap.pdf')
subprocess.run(['pdftoppm', '-r', '60', '-png', '-singlefile', OUT + 'kdp-cover-wrap.pdf', OUT + 'wrap-proof'])
LU = OUT + 'lulu/'; os.makedirs(LU, exist_ok=True)
shutil.copy(OUT + 'interior-print-gray.pdf', LU + f'{TITLE} - Lulu interior.pdf'); weasyprint.HTML(string=wrap_html(SPINE)).write_pdf(LU + f'{TITLE} - Lulu cover wrap.pdf')
json.dump(dict(product='Lulu print-on-demand', trim='6 x 9 in', pages=PAGES, coverWrapIn=[WRAPW, WRAPH], spineIn=SPINE, spineBasis='KDP B&W white-paper factor 0.002252 in/page; confirm with the Lulu template before upload.', status='Ready for template check; no live order placed'), open(LU + 'lulu-spec.json', 'w'), indent=1)

# EPUB
fn = b.FN('reader'); body = b.front(fn, 'reader') + ''.join(b.chapter(c, fn, 'epub') for c in chs) + b.back(fn, 'reader')
body = body.replace('{NOTES}', fn.notes_html()).replace('<br>', '<br/>').replace('&nbsp;', '&#160;').replace('&copy;', '©')
body = re.sub(r"<section class='pg half'>.*?</section>", '', body, count=1, flags=re.S).replace("class='pg ", "class='").replace("class='pg'", "class=''")
ecss = f"body{{font-family:serif;line-height:1.45}}h2{{color:{GREEN};border-bottom:2px solid {RUST}}}h3{{color:{RUST};font-size:.85em;text-transform:uppercase}}table{{width:100%;border-collapse:collapse}}td{{padding:.25em;border-bottom:1px solid #d6c9ac;vertical-align:top}}td.ac{{font-weight:bold;color:{GREEN}}}td.no,td.ref{{font-size:.7em;color:#6b6354}}.box{{border-left:4px solid {RUST};background:#efe5cc;padding:.4em .7em;margin:.6em 0}}.opener{{background:{GREEN};color:{CREAM};padding:.8em 1em}}.opener h2{{color:{CREAM};border:0}}section{{page-break-before:always}}.titlepage{{text-align:center}}"
def xh(t, inner): return f"<?xml version='1.0' encoding='utf-8'?><html xmlns='http://www.w3.org/1999/xhtml' lang='en'><head><meta charset='utf-8'/><title>{e(t)}</title><link rel='stylesheet' href='s.css'/></head><body>{inner}</body></html>"
shutil.copy(IMG + 'front-r.jpg', OUT + 'epub-cover.jpg')
z = zipfile.ZipFile(OUT + 'ebook.epub', 'w'); z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
z.writestr('META-INF/container.xml', "<?xml version='1.0'?><container version='1.0' xmlns='urn:oasis:names:tc:opendocument:xmlns:container'><rootfiles><rootfile full-path='OEBPS/content.opf' media-type='application/oebps-package+xml'/></rootfiles></container>")
z.writestr('OEBPS/s.css', ecss); z.writestr('OEBPS/cover.jpg', open(OUT + 'epub-cover.jpg', 'rb').read())
z.writestr('OEBPS/cover.xhtml', xh('Cover', f"<div style='text-align:center'><img src='cover.jpg' alt='Cover of {e(TITLE)}' style='max-width:100%'/></div>")); z.writestr('OEBPS/book.xhtml', xh(TITLE, body))
ids = [('foreword', 'Foreword'), ('toc', 'Contents')] + [(f"ch{c['n']}", f"{c['n']}. {c['title']}") for c in chs] + [('key', 'Answer Key'), ('gloss', 'Glossary'), ('read', 'Further Reading'), ('ack', 'Acknowledgments')]
z.writestr('OEBPS/nav.xhtml', "<?xml version='1.0' encoding='utf-8'?><html xmlns='http://www.w3.org/1999/xhtml' xmlns:epub='http://www.idpf.org/2007/ops'><head><meta charset='utf-8'/><title>Contents</title></head><body><nav epub:type='toc'><ol>" + ''.join(f"<li><a href='book.xhtml#{i}'>{e(t_)}</a></li>" for i, t_ in ids) + "</ol></nav></body></html>")
z.writestr('OEBPS/content.opf', f"<?xml version='1.0' encoding='utf-8'?><package xmlns='http://www.idpf.org/2007/opf' version='3.0' unique-identifier='id'><metadata xmlns:dc='http://purl.org/dc/elements/1.1/'><dc:identifier id='id'>urn:ubuntu:{BID}</dc:identifier><dc:title>{e(TITLE)}</dc:title><dc:language>en</dc:language><dc:creator>Ubuntu Talks Publishing</dc:creator><meta property='dcterms:modified'>{datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}</meta></metadata><manifest><item id='nav' href='nav.xhtml' media-type='application/xhtml+xml' properties='nav'/><item id='css' href='s.css' media-type='text/css'/><item id='cimg' href='cover.jpg' media-type='image/jpeg' properties='cover-image'/><item id='cov' href='cover.xhtml' media-type='application/xhtml+xml'/><item id='bk' href='book.xhtml' media-type='application/xhtml+xml'/></manifest><spine><itemref idref='cov'/><itemref idref='bk'/></spine></package>")
z.close()
shutil.copy(IMG + 'front-print.jpg', OUT + 'front-cover-print-proof.jpg')
from PIL import Image
Image.open(IMG + 'front-print.jpg').resize((600, 900)).save(OUT + 'product-thumbnail.jpg', quality=90)
open(OUT + 'product-description.txt', 'w').write(f"{TITLE}: {SUB}\n\n{T['blurb']}\n\n{len(chs)} chapters, {nph} phrases. Digital edition price to be set by the owner; paperback price from actual KDP/Lulu costs.\n")
meta = dict(id=BID, title=TITLE, subtitle=SUB, series=SERIES, language=f'English ({LANG} phrases)', pages=PAGES, phrases=nph, chapters=len(chs), trim='6x9in', spineIn=SPINE, wrapIn=[WRAPW, WRAPH], isbn='to be assigned',
  digitalPriceUSD=None, status='STAGED-DRAFT', assets=dict(cover='placeholder typographic cover: ASSET_PENDING (media agent cover and interior images not delivered)', interiorImages='ASSET_PENDING'),
  kdp=dict(aiContentDisclosure='Required at submission: interior editorial text is AI-assisted and human-reviewed; source phrases are unaltered third-party text apart from documented normalisations.'),
  files={k: k for k in sorted(os.listdir(OUT)) if os.path.isfile(OUT + k) and not k.startswith('_')})
json.dump(meta, open(OUT + 'metadata.json', 'w'), indent=1)
print(PAGES, SPINE, WRAPW, nph, len(chs))
