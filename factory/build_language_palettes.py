#!/usr/bin/env python3
"""Build the canonical per-language national-colour palette register for EVERY language in the Ubuntu inventory
(courses, books, Lil' Ubuntu, phrasebooks, survival guides, source inventory).
Writes books/titles/language-palettes.canonical.json and docs for the shared #101 folder."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/books'))
from apply_palettes import _cr, _darken_to  # reuse contrast logic
reg = json.load(open(ROOT/'books/titles/language-palettes.json'))
F = reg['flags']
F.update({
 "South Africa":{"green":"#007749","yellow":"#ffb81c","red":"#de3831","blue":"#002395"},
 "Algeria":{"green":"#006233","red":"#d21034"},
 "Zambia":{"green":"#198a00","red":"#de2010","orange":"#ef7d00"},
 "Chad":{"blue":"#002664","yellow":"#fecb00","red":"#c60c30"},
 "Egypt":{"red":"#ce1126","black":"#000000"},
 "Rwanda":{"blue":"#00a1de","yellow":"#fad201","green":"#20603d"},
 "Somalia":{"blue":"#4189dd"},
 "Eritrea":{"green":"#12ad2b","red":"#ea0437","blue":"#4189dd"},
 "Sierra Leone":{"green":"#1eb53a","blue":"#0072c6"},
 "Cape Verde":{"blue":"#003893","red":"#cf2027","yellow":"#f7d116"},
 "Guinea-Bissau":{"red":"#ce1126","yellow":"#fcd116","green":"#009e49"},
 "Morocco":{"red":"#c1272d","green":"#006233"},
 "Cameroon":{"green":"#007a5e","red":"#ce1126","yellow":"#fcd116"},
})
def tint(h, k=0.88):
    h=h.lstrip('#'); c=[int(h[i:i+2],16) for i in (0,2,4)]
    return '#%02x%02x%02x' % tuple(round(x+(255-x)*k) for x in c)
# language -> (country, deep, accent, aliases, cream override or None)
N = {}
for slug, p in reg['languages'].items():
    N[slug.replace('everyday-','').title()] = (p['country'], p['deep'], p['accent'], [], p['cream'])
extra = {
 'Afrikaans':('South Africa','green','red',[]), 'Algerian Arabic':('Algeria','green','red',[]),
 'Amharic':('Ethiopia','green','red',[]), 'Bemba':('Zambia','green','red',['Chibemba','Icibemba','Bemba (Icibemba)']),
 'Chadian Arabic':('Chad','blue','red',[]), 'Chitonga':('Zambia','green','orange',['Tonga']),
 'Egyptian Arabic':('Egypt','red','black',[]), 'Igbo':('Nigeria','green','green',[]),
 'Kikuyu':('Kenya','red','green',[]), 'Kinyarwanda':('Rwanda','blue','green',[]),
 'Lingala':('DR Congo','blue','red',[]), 'Luganda':('Uganda','red','black',[]),
 'Somali':('Somalia','blue','blue',[]), 'Tigrinya':('Eritrea','blue','green',[]),
 'Tumbuka':('Malawi','green','red',[]), 'Xhosa':('South Africa','blue','red',['isiXhosa']),
 'Zulu':('South Africa','green','yellow',['isiZulu']), 'Yoruba':('Nigeria','green','green',['Yoruba (Yorùbá)']),
 'Shona':('Zimbabwe','green','red',[]), 'Ciluba':('DR Congo','blue','red',['Tshiluba']),
 'Kikongo':('DR Congo','yellow','blue',[]), 'Kituba':('DR Congo','red','blue',[]),
 'Ewe':('Togo','green','red',[]), 'Kanuri':('Nigeria','green','green',[]), 'Madi':('Uganda','yellow','red',[]),
 'Runyoro':('Uganda','red','yellow',['Lunyoro']), 'Temne':('Sierra Leone','green','blue',[]),
 'Mende':('Sierra Leone','blue','green',[]), 'Krio':('Sierra Leone','blue','green',[]),
 'Maninka':('Guinea','red','green',['Maninka/Malinke']), 'Tem':('Togo','red','yellow',['Tem (Tembo)']),
 'Sara':('Chad','yellow','blue',[]), 'Basaa':('Cameroon','green','red',[]),
 'Kriolu':('Cape Verde','blue','red',['Cape Verdean Kriolu']), 'Crioulo':('Guinea-Bissau','green','red',[]),
 'Tamazight':('Morocco','red','green',[]), 'Tashelhit':('Morocco','green','red',[]),
 'Nyanja':('Zambia','red','green',['Zambian (Nyanja)']),
}
for k,(c,d,a,al) in extra.items(): N[k]=(c,d,a,al,None)
# aliases for existing book languages
for k,al in {'Lamba':['Lama'],'Ikposso':['Ikposso-Kposo'],'Anufo':['Anufo-Chokossi'],'Ife':['Ifè'],
             'Malagasy':['Sakalava','Malagasy-Sakalava'],'Chichewa':['Chewa/Chinyanja','Chewa','Chinyanja'],'Pulaar':['Fula','Fula (Pulaar)','Pular'],
             'Soninke':['Sarahulle'],'Bambara':['Bambara (Bamanankan)','Bamanankan'],'Twi':['Twi (Akan)','Akan'],
             'Siswati':['siSwati'],'Kikamba':['Kamba'],'Kirundi':['Kirundi, Level 1'],'Swahili':['Swahili, Level 1']}.items():
    c,d,a,old,cr_=N[k]; N[k]=(c,d,a,old+al,cr_)
rows=[]
for name,(c,dk,ak,al,cream) in sorted(N.items()):
    fl=F[c]; deep_flag=fl[dk]; acc=fl[ak]
    cream = cream or tint(fl[dk])
    if dk==ak: acc='#1f2a24'
    deep=_darken_to(cream, deep_flag)
    rows.append({'language':name,'aliases':al,'country':c,'cream':cream,'deep':deep,'accent':acc,
                 'flagDeep':deep_flag,'headingContrast':round(_cr(cream,deep),1)})
out={'_note':'Canonical per-language national-colour palette. cream=page background, deep=headings/covers (flag hue, darkened only if needed for 4.5:1), accent=rules/ornament/buttons, flagDeep=true flag hex. One palette per language, applied to ALL products (courses, books, Lil Ubuntu, phrasebooks, survival guides, covers, store art). Owner approved national colours Dec 12 2026.',
     'languages':rows}
json.dump(out, open(ROOT/'books/titles/language-palettes.canonical.json','w'), indent=1, ensure_ascii=False)
md=['| Language | Also appears as | Country | Cream | Deep | Accent | True flag colour (deep) |','|---|---|---|---|---|---|---|']
for r in rows: md.append(f"| {r['language']} | {', '.join(r['aliases']) or '-'} | {r['country']} | `{r['cream']}` | `{r['deep']}` | `{r['accent']}` | `{r['flagDeep']}` |")
(ROOT/'books/titles/language-palettes.canonical.md').write_text('\n'.join(md)+'\n')
print(len(rows),'languages')
