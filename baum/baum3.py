import json, numpy as np, html
from sklearn.tree import DecisionTreeClassifier
d=json.load(open('/home/claude/model/raster.json'));C=d['columns']
R=[dict(zip(C,x)) for x in d['data']]
F=['krippe_gruppen','kiga_gruppen','hort_gruppen','buchung_kiga','buchung_krippe','buchung_hort','belegung','fb','plaetze']
X=np.array([[r['krippe_gruppen'],r['kiga_gruppen'],r['hort_gruppen'],r['buchung_kiga'] or 0,r['buchung_krippe'] or 0,r['buchung_hort'] or 0,r['belegung'],1 if r['foerderbedarf']=='hoch' else 0,r['plaetze']] for r in R],dtype=float)
sz='voll'
y=np.array([-sum((r[f'{sz}_neu_{t}']-r[f'kg_neu_{t}'])-(r[f'{sz}_alt_{t}']-r[f'kg_alt_{t}']) for t in range(2025,2030))/r['kinder']/36 for r in R])
nk=np.array([r['bz_alt_2026']/1200 for r in R]); NK=np.array([r['kinder'] for r in R])
y=y-100*nk/NK
cls=(y>0).astype(int)
t=DecisionTreeClassifier(max_depth=6,min_samples_leaf=10,random_state=0).fit(X,cls); T=t.tree_
def de(v): return ('%g' % v).replace('.',',')
def rng(v): return de(v[0]) if len(v)==1 else f"{de(v[0])}–{de(v[-1])}"
def describe(fi,th,left,idx):
    f=F[fi]; vals=sorted(set(X[idx,fi]))
    if f=='plaetze': return f"bis {int(th)} Plätze" if left else f"über {int(th)} Plätze"
    if f=='hort_gruppen':
        if vals==[0]: return "ohne Hort"
        if vals[0]==0: return "max. %d Hortgruppe%s" % (int(vals[-1]), "n" if vals[-1]>1 else "")
        iv=[int(v) for v in vals]; return "%s Hortgruppe%s" % (rng(iv), "n" if iv[-1]>1 else "")
    if f=='buchung_hort': return "ohne Hort" if vals==[0] else "mit Hort"
    if f=='belegung': return ("Belegung " + rng([int(v) for v in vals]) + " %")
    if f=='kiga_gruppen':
        if vals==[0]: return "ohne Kiga"
        if vals[0]==0: return "max. %d Kiga-Gruppe%s" % (int(vals[-1]), "n" if vals[-1]>1 else "")
        iv=[int(v) for v in vals]; return ("%d–%d Kiga-Gruppen" % (iv[0],iv[-1])) if len(iv)>1 else "%d Kiga-Gruppe%s" % (iv[0], "n" if iv[0]>1 else "")
    if f=='fb': return "Förderbedarf normal" if left else "Förderbedarf hoch"
    if f=='krippe_gruppen':
        if vals==[0]: return "ohne Krippe"
        if vals[0]==0: return f"max. {int(vals[-1])} Krippengruppe"+("n" if vals[-1]>1 else "")
        return f"{rng([int(v) for v in vals])} Krippengruppen"
    for key,name in (('buchung_kiga','Kiga'),('buchung_krippe','Krippe')):
        if f==key:
            nz=[v for v in vals if v>0]
            if not nz: return f"ohne {name}"
            s=f"{name} {rng(nz)} h"
            return f"{s} od. kein{'e' if name=='Krippe' else ''}" if 0 in vals else s
    return f
nodes=[]
def walk(n,depth,label,m,parent):
    i=len(nodes); nd=dict(depth=depth,label=label,n=int(m.sum()),parent=parent,children=[])
    nodes.append(nd)
    if parent is not None: nodes[parent]['children'].append(i)
    if T.children_left[n]==-1:
        v=y[m]; nd.update(leaf=True,up=int((v>0).sum()),mean=float(v.mean())); return
    nd['leaf']=False; fi=T.feature[n]; th=T.threshold[n]
    L=m&(X[:,fi]<=th); Rr=m&(X[:,fi]>th)
    walk(T.children_left[n],depth+1,describe(fi,th,True,L),L,i)
    walk(T.children_right[n],depth+1,describe(fi,th,False,Rr),Rr,i)
walk(0,0,"Alle Musterkitas",np.ones(len(y),bool),None)
# layout (mm)
W=277; colStep=33; bw=30.5; xr=6*colStep+bw+3.5; lw=W-xr; rowH=7.9; bh=6.9; top=0
leaves=[i for i,nd in enumerate(nodes) if nd['leaf']]
for k,i in enumerate(leaves): nodes[i]['y']=top+k*rowH+bh/2
def sety(i):
    nd=nodes[i]
    if nd['leaf']: return nd['y']
    ys=[sety(c) for c in nd['children']]; nd['y']=sum(ys)/len(ys); return nd['y']
sety(0)
for nd in nodes:
    nd['x']=nd['depth']*colStep
    nd['w']=bw
H=len(leaves)*rowH
def tsd(n): return f'{n:,}'.replace(',', '.')
def eur(v): v=round(v); return ('+' if v>0 else '−' if v<0 else '±')+f"{abs(v)} €"
fills={'bad':('#faece7','#d85a30','#712b13'),'mid':('#faeeda','#ba7517','#633806'),'ok':('#e1f5ee','#1d9e75','#085041'),'node':('#f1efe8','#b4b2a9','#2c2c2a'),'root':('#444441','#444441','#ffffff')}
svg=[]
for i,nd in enumerate(nodes):
    if nd['parent'] is None: continue
    p=nodes[nd['parent']]; x1=p['x']+p['w']; y1=p['y']; x2=nd['x']; y2=nd['y']; xm=x1+(colStep-bw)/2
    svg.append(f'<path d="M{x1:.2f} {y1:.2f} H{xm:.2f} V{y2:.2f} H{x2-0.6:.2f}" fill="none" stroke="#9c9a92" stroke-width="0.25" marker-end="url(#a)"/>')
for i,nd in enumerate(nodes):
    x,yc,w=nd['x'],nd['y'],nd['w']; yt=yc-bh/2
    f,st,tc=fills['root' if i==0 else 'node']
    svg.append(f'<rect x="{x:.2f}" y="{yt:.2f}" width="{w:.2f}" height="{bh}" rx="1.2" fill="{f}" stroke="{st}" stroke-width="0.25"/>')
    svg.append(f'<text x="{x+w/2:.2f}" y="{yc-0.9:.2f}" font-size="2.3" font-weight="700" text-anchor="middle" fill="{tc}">{html.escape(nd["label"])}</text>')
    svg.append(f'<text x="{x+w/2:.2f}" y="{yc+2.2:.2f}" font-size="2.2" text-anchor="middle" fill="{tc}" opacity="0.8">{tsd(nd["n"])} Kitas</text>')
    if nd['leaf']:
        s_=nd['up']/nd['n']; kind='bad' if s_>=0.5 else 'mid' if s_>=0.2 else 'ok'
        f,st,tc=fills[kind]
        svg.append(f'<path d="M{x+w:.2f} {yc:.2f} H{xr-0.6:.2f}" fill="none" stroke="#c9c7bf" stroke-width="0.25" stroke-dasharray="0.8 0.8" marker-end="url(#a)"/>')
        svg.append(f'<rect x="{xr:.2f}" y="{yt:.2f}" width="{lw:.2f}" height="{bh}" rx="1.2" fill="{f}" stroke="{st}" stroke-width="0.25"/>')
        svg.append(f'<text x="{xr+1.8:.2f}" y="{yc-0.9:.2f}" font-size="2.5" font-weight="700" fill="{tc}">{nd["up"]} von {tsd(nd["n"])} bräuchten Erhöhung</text>')
        svg.append(f'<text x="{xr+1.8:.2f}" y="{yc+2.2:.2f}" font-size="2.35" fill="{tc}">Ø {eur(nd["mean"])} je Kind und Monat</text>')
acc=t.score(X,cls)
doc=f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><title>Entscheidungsbaum BayKiBiG-Reform</title>
<style>@page {{ size: A4 landscape; margin: 9mm 10mm 8mm 10mm; }} body {{ margin:0; font-family:'Helvetica Neue',Arial,sans-serif; color:#1f1e1c; }}
h1 {{ font-size:13pt; margin:0 0 1.5mm; font-weight:600; }} .sub {{ font-size:8.3pt; color:#555; margin:0 0 3mm; line-height:1.35; }}
.leg {{ display:flex; gap:6mm; font-size:7.8pt; color:#444; margin-top:2.5mm; }} .leg i {{ display:inline-block; width:3mm; height:3mm; border-radius:0.6mm; margin-right:1.4mm; vertical-align:-0.4mm; border:0.25mm solid; }}
.foot {{ font-size:7pt; color:#777; margin-top:1.5mm; line-height:1.35; }} svg text {{ font-family:'Helvetica Neue',Arial,sans-serif; }}</style></head><body>
<h1>Welche Kitas bräuchten wegen der Reform einen höheren Beitrag, wenn alle Kinder gleich behandelt werden?</h1>
<p class="sub">Entscheidungsbaum über 7.344 Musterkitas, bisheriger Personalbonus voll ausgeschöpft. Variante „Eltern zahlen die 100 €“: Der Träger führt den Kindergarten-Vorteil nicht fort, sondern ändert den Beitrag für alle Kinder um denselben Betrag; Kindergarteneltern zahlen zusätzlich die 100 €, die bisher der Zuschuss trug. Je Endpunkt: wie viele Kitas ab 2027 eine reformbedingte Erhöhung für alle bräuchten, um über 2025–2029 so dazustehen wie nach altem Recht, und die reformbedingte Änderung je Kind und Monat gegenüber altem Recht im Schnitt (Ø; Minus: Beitrag könnte für alle niedriger liegen). Insgesamt {int(cls.sum())} von 7.344; der Baum ordnet {(f"{acc*100:.1f}").replace(".",",")} % richtig ein.</p>
<svg width="{W}mm" height="{H:.1f}mm" viewBox="0 0 {W} {H:.1f}"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#9c9a92" stroke-width="1.4"/></marker></defs>{''.join(svg)}</svg>
<div class="leg"><span><i style="background:#faece7;border-color:#d85a30"></i>mindestens die Hälfte bräuchte eine Erhöhung</span><span><i style="background:#faeeda;border-color:#ba7517"></i>20–49 %</span><span><i style="background:#e1f5ee;border-color:#1d9e75"></i>unter 20 %</span></div>
<p class="foot">Modellrechnung mit berechneten Musterkitas (0–3 Krippengruppen à 12, 0–4 Kindergartengruppen à 25, 0–3 Hortgruppen à 25 Plätze; Kiga 3,5–8,5 h, Krippe 5,5/7,5 h, Hort 3,5/4,5 h; Belegung 70/85/100 %), keine echten Einrichtungen. Werte 2027–2029 vorläufig laut StMAS. Familien- und Krippengeld nicht enthalten. Bei typischem Personalbonus bräuchte keine Musterkita eine Erhöhung. Stand 27.11.2026.</p>
</body></html>"""
open('baum3.html','w',encoding='utf-8').write(doc)
print(len(nodes),len(leaves),H)
