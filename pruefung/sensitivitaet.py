import itertools, statistics as st, importlib, sys
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
import model as M
KI_H=[3.5,4.5,5.5,6.5,7.5,8.5]; KR_H=[5.5,7.5]; HO_H=[3.5,4.5]
def profiles():
    for nKr,nKi,nHo in itertools.product(range(4),range(5),range(4)):
        if nKr+nKi+nHo==0: continue
        cap=12*nKr+25*nKi+25*nHo; mk=f"{nKr}-{nKi}-{nHo}"
        M.MIXES[mk]={"u3":12*nKr/cap,"ue3":25*nKi/cap,"hort":25*nHo/cap}
        for hKr in (KR_H if nKr else [None]):
            for hKi in (KI_H if nKi else [None]):
                for hHo in (HO_H if nHo else [None]):
                    bk=f"{hKr}-{hKi}-{hHo}"; M.BUCHUNG[bk]={"u3":hKr or 5.5,"ue3":hKi or 5.5,"hort":hHo or 3.5}
                    for bel in M.BELEGUNG:
                        for fb in M.FOERDER: yield (cap,mk,bel,bk,fb)
P=list(profiles())
def stats(s='voll'):
    pk=[];neg=0
    for p in P:
        d=0;kin=None
        for y in (2027,2028,2029):
            ca,ta,k=M.calc(p,y,'alt',s); cn,tn,_=M.calc(p,y,'neu',s)
            d+=(tn-cn['familiengeld']-cn['krippengeld'])-(ta-ca['familiengeld']-ca['krippengeld']); kin=k
        pk.append(d/kin/36); neg+=d<0
    return round(st.median(pk)), f'{neg/len(P):.1%}'
print('Basis', stats('voll'), stats('typisch'))
TK=dict(M.TKP)
for f in (0.8,):
    M.TKP={y:(a*f,b*f) for y,(a,b) in TK.items()}; print('TKP x0.8',stats('voll'),stats('typisch')); M.TKP=dict(TK)
QB=dict(M.QB_ACTUAL)
M.QB_ACTUAL[2028]*=0.95; M.QB_ACTUAL[2029]*=0.95; print('QB28/29 -5%',stats('voll'),stats('typisch')); M.QB_ACTUAL.update(QB)
AF=dict(M.AUSBAUFAKTOR)
for y in (2027,2028,2029): M.AUSBAUFAKTOR[y]=0.368
print('AF 0.368',stats('voll'),stats('typisch')); M.AUSBAUFAKTOR.update(AF)
BW=dict(M.BW); QO=dict(M.QB_OLD)
for y in (2028,2029): M.BW[y]=M.BW[2027]
M.QB_OLD.update({y:M.QB_ACTUAL[2025]*M.BW[y]/M.BW[2025] for y in M.YEARS})
print('BW flat',stats('voll'),stats('typisch')); M.BW.update(BW); M.QB_OLD.update(QO)
M.TKP={y:(a*0.8,b*0.8) for y,(a,b) in TK.items()}; M.QB_ACTUAL[2028]*=0.95; M.QB_ACTUAL[2029]*=0.95
for y in (2027,2028,2029): M.AUSBAUFAKTOR[y]=0.368
print('Kombi',stats('voll'),stats('typisch'),stats('keine'))
