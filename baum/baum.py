import os
import json, numpy as np, html
from sklearn.tree import DecisionTreeClassifier
d=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','daten','raster.json')));C=d['columns']
R=[dict(zip(C,x)) for x in d['data']]
F=['krippe_gruppen','kiga_gruppen','hort_gruppen','buchung_kiga','buchung_krippe','buchung_hort','belegung','fb','plaetze']
X=np.array([[r['krippe_gruppen'],r['kiga_gruppen'],r['hort_gruppen'],r['buchung_kiga'] or 0,r['buchung_krippe'] or 0,r['buchung_hort'] or 0,r['belegung'],1 if r['foerderbedarf']=='hoch' else 0,r['plaetze']] for r in R],dtype=float)
sz='voll'
y=np.array([-sum((r[f'{sz}_neu_{t}']-r[f'kg_neu_{t}'])-(r[f'{sz}_alt_{t}']-r[f'kg_alt_{t}']) for t in range(2025,2030))/r['kinder']/36 for r in R])
cls=(y>0).astype(int)
t=DecisionTreeClassifier(max_depth=6,min_samples_leaf=30,random_state=0).fit(X,cls)
T=t.tree_; leaf=t.apply(X); path=t.decision_path(X)
def de(v): return ('%g' % v).replace('.',',')
def rng(vals,unit):
    vals=sorted(vals); return f"{de(vals[0])} {unit}" if len(vals)==1 else f"{de(vals[0])}–{de(vals[-1])} {unit}"
def describe(fi,th,left,idx):
    f=F[fi]; vals=sorted(set(X[idx,fi]))
    if f=='plaetze': return f"bis {int(th)} Plätze" if left else f"über {int(th)} Plätze"
    if f=='hort_gruppen':
        if vals==[0]: return "ohne Hort"
        if vals[0]==0: return "max. %d Hortgruppe%s" % (int(vals[-1]), "n" if vals[-1]>1 else "")
        iv=[int(v) for v in vals]; return ("%d–%d Hortgruppen" % (iv[0],iv[-1]) if len(iv)>1 else "%d Hortgruppe%s" % (iv[0], "n" if iv[0]>1 else ""))
    if f=='buchung_hort': return "ohne Hort" if vals==[0] else "mit Hort"
    if f=='fb': return "normaler Förderbedarf" if left else "hoher Förderbedarf"
    if f=='krippe_gruppen':
        if vals==[0]: return "ohne Krippe"
        if vals[0]==0: return f"höchstens {int(vals[-1])} Krippengruppe" + ("n" if vals[-1]>1 else "")
        return f"{int(vals[0])} Krippengruppen" if len(vals)==1 else f"{int(vals[0])}–{int(vals[-1])} Krippengruppen"
    for key,name in (('buchung_kiga','Kindergarten'),('buchung_krippe','Krippe')):
        if f==key:
            nz=[v for v in vals if v>0]
            if not nz: return f"ohne {name}"
            s=f"{name} {rng(nz,'Std.')}"
            return (f"ohne {name} oder {s}") if 0 in vals else s
    return f
nodes=[]
def walk(n,depth,label,idx):
    m=idx
    if T.children_left[n]==-1:
        v=y[m]; nodes.append(dict(depth=depth,label=label,leaf=True,n=int(m.sum()),up=int((v>0).sum()),mean=float(v.mean()),mn=float(v.min()),mx=float(v.max())))
        return
    nodes.append(dict(depth=depth,label=label,leaf=False,n=int(m.sum())))
    fi=T.feature[n]; th=T.threshold[n]
    L=m & (X[:,fi]<=th); Rr=m & (X[:,fi]>th)
    walk(T.children_left[n],depth+1,describe(fi,th,True,L),L)
    walk(T.children_right[n],depth+1,describe(fi,th,False,Rr),Rr)
walk(0,0,f"Alle Musterkitas",np.ones(len(y),bool))
acc=t.score(X,cls)
def eur(v): v=round(v); return ('+' if v>0 else '−' if v<0 else '±')+f"{abs(v)} €"
def tsd(n): return f'{n:,}'.replace(',', '.')
def arrow(nd): return '' if nd['depth']==0 else '<span class="ar">└ </span>'
rows=[]
for i,nd in enumerate(nodes):
    pad=nd['depth']*22
    if nd['leaf']:
        share=nd['up']/nd['n']
        cls_='bad' if share>=0.5 else ('mid' if share>=0.2 else 'ok')
        rows.append(f'<div class="row" style="padding-left:{pad}px"><span class="cond">{arrow(nd)}{html.escape(nd["label"])}</span><span class="leaf {cls_}"><b>{nd["up"]} von {tsd(nd["n"])}</b> müssten erhöhen · Ø {eur(nd["mean"])} <span class="r">({eur(nd["mn"])} bis {eur(nd["mx"])})</span></span></div>')
    else:
        rows.append(f'<div class="row node" style="padding-left:{pad}px"><span class="cond">{arrow(nd)}{html.escape(nd["label"])}</span><span class="cnt">{tsd(nd["n"])} Musterkitas</span></div>')
up_total=int(cls.sum())
doc=f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Entscheidungsbaum BayKiBiG-Reform</title>
<style>
@page {{ size: A4; margin: 10mm 12mm 9mm 12mm; }}
body {{ font-family: 'Helvetica Neue', Arial, sans-serif; color:#1f1e1c; font-size:9.5pt; margin:0; }}
h1 {{ font-size:15pt; font-weight:600; margin:0 0 3mm; }}
.sub {{ color:#555; font-size:9.5pt; margin:0 0 3mm; line-height:1.35; }}
.tree {{ border-top:1px solid #ddd; }}
.row {{ display:flex; justify-content:space-between; align-items:baseline; gap:4mm; padding-top:0.55mm; padding-bottom:0.55mm; border-bottom:1px solid #eee; position:relative; }}
.cond {{ flex:0 1 auto; }}
.ar {{ color:#aaa; }}
.node .cond {{ font-weight:600; }}
.cnt {{ color:#777; font-size:9pt; white-space:nowrap; }}
.leaf {{ white-space:nowrap; font-size:9pt; padding:0.6mm 2mm; border-radius:3px; }}
.leaf .r {{ color:#666; font-size:8.5pt; }}
.ok {{ background:#e1f5ee; color:#085041; }}
.mid {{ background:#faeeda; color:#633806; }}
.bad {{ background:#faece7; color:#712b13; }}
.legend {{ display:flex; gap:6mm; font-size:9pt; margin:3mm 0 1mm; }}
.legend span span {{ display:inline-block; width:3mm; height:3mm; border-radius:1px; margin-right:1.5mm; vertical-align:middle; }}
.foot {{ font-size:8.5pt; color:#666; line-height:1.45; margin-top:3mm; }}
</style></head><body>
<h1>Welche Kitas müssten den Elternbeitrag ab 2027 erhöhen?</h1>
<p class="sub">Entscheidungsbaum über 7.344 Musterkitas, strengster Fall: bisheriger Personalbonus voll ausgeschöpft, der Träger übernimmt die weggefallenen 100 € im Kindergarten. Je Endpunkt: wie viele Kitas den Elternbeitrag ab 2027 erhöhen müssten, um über 2025–2029 auszugleichen, und die dafür nötige Änderung je Kind und Monat gegenüber 2026 (Durchschnitt, in Klammern Spannweite; Minus heißt: Beitrag könnte sinken). Insgesamt müssten {up_total} von 7.344 erhöhen. Der Baum ordnet {(f"{acc*100:.1f}").replace(".",",")} % der Kitas richtig ein.</p>
<div class="tree">{''.join(rows)}</div>
<div class="legend"><span><span style="background:#faece7"></span>mindestens die Hälfte müsste erhöhen</span><span><span style="background:#faeeda"></span>20–49 %</span><span><span style="background:#e1f5ee"></span>unter 20 %</span></div>
<p class="foot">Modellrechnung mit berechneten Musterkitas (0–3 Krippengruppen à 12, 0–4 Kindergartengruppen à 25, 0–3 Hortgruppen à 25 Plätze; Buchungszeiten Kindergarten 3,5–8,5 Std., Krippe 5,5/7,5 Std., Hort 3,5/4,5 Std.; Belegung 70/85/100 %; normaler/hoher Förderbedarf), keine echten Einrichtungen. Werte 2027–2029 vorläufig laut StMAS. Familien- und Krippengeld nicht enthalten (gingen direkt an die Familien). Bei typischem Personalbonus müssten nur 4 von 7.344 erhöhen. Stand 26.11.2026.</p>
</body></html>"""
open('baum.html','w',encoding='utf-8').write(doc)
print(len(nodes), up_total, round(acc,4))
