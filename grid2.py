"""Erweitertes Raster: Einrichtungen aus Gruppen (Krippe 12, Kiga 25, Hort 25 Plätze), Familiengeld nicht gezählt."""
import itertools, json, os
import model as M
KI_H = [3.5, 4.5, 5.5, 6.5, 7.5, 8.5]; KR_H = [5.5, 7.5]; HO_H = [3.5, 4.5]
COMPS = ["staat_kindbezogen", "kommune_kindbezogen", "u3_bundesmittel", "personalbonus", "assistenzkraft",
         "teamkraeftepauschale", "beitragszuschuss", "krippengeld"]
SZ = M.PERSONAL_SZEN
def fmt(h): return str(h).replace(".", ",")
cols = ["profil", "bezeichnung", "typ", "krippe_gruppen", "kiga_gruppen", "hort_gruppen", "plaetze", "buchung_kiga",
        "buchung_krippe", "buchung_hort", "belegung", "foerderbedarf", "kinder"] + [f"kosten_{y}" for y in M.YEARS]
for s in SZ:
    cols += [f"{s}_alt_{y}" for y in M.YEARS] + [f"{s}_neu_{y}" for y in M.YEARS]
cols += [f"bz_alt_{y}" for y in M.YEARS] + [f"bz_neu_{y}" for y in M.YEARS] + [f"kg_alt_{y}" for y in M.YEARS] + [f"kg_neu_{y}" for y in M.YEARS]
data, komp = [], {}
pid = 0
for nKr, nKi, nHo in itertools.product(range(4), range(5), range(4)):
    if nKr + nKi + nHo == 0: continue
    cap = 12 * nKr + 25 * nKi + 25 * nHo
    mk = f"{nKr}-{nKi}-{nHo}"
    M.MIXES[mk] = {"u3": 12 * nKr / cap, "ue3": 25 * nKi / cap, "hort": 25 * nHo / cap}
    typ = ("nur Krippe" if nKr and not nKi and not nHo else "nur Kindergarten" if nKi and not nKr and not nHo
           else "nur Hort" if nHo and not nKr and not nKi else "gemischt")
    for hKr in (KR_H if nKr else [None]):
        for hKi in (KI_H if nKi else [None]):
            for hHo in (HO_H if nHo else [None]):
                bk = f"{hKr}-{hKi}-{hHo}"
                M.BUCHUNG[bk] = {"u3": hKr or 5.5, "ue3": hKi or 5.5, "hort": hHo or 3.5}
                for bel in M.BELEGUNG:
                    for fb in M.FOERDER:
                        p = (cap, mk, bel, bk, fb)
                        teile = []
                        if nKr: teile.append(f"{nKr} Krippe ({fmt(hKr)} h)")
                        if nKi: teile.append(f"{nKi} Kiga ({fmt(hKi)} h)")
                        if nHo: teile.append(f"{nHo} Hort ({fmt(hHo)} h)")
                        bez = " + ".join(teile) + f" · {cap} Pl. · {int(bel*100)} % · FB {fb}"
                        row = [str(pid), bez, typ, nKr, nKi, nHo, cap, hKi, hKr, hHo, int(bel * 100), fb, None]
                        row += [round(M.costs(p, y)) for y in M.YEARS]
                        for s in SZ:
                            alts, neus = [], []
                            for y in M.YEARS:
                                ca, ta, k = M.calc(p, y, "alt", s); cn, tn, _ = M.calc(p, y, "neu", s)
                                alts.append(round(ta - ca["familiengeld"])); neus.append(round(tn - cn["familiengeld"]))
                                for c in COMPS:
                                    key = (s, y, c); o = komp.setdefault(key, [0, 0]); o[0] += ca[c]; o[1] += cn[c]
                            row += alts + neus
                        ba, bn, ka, kn = [], [], [], []
                        for y in M.YEARS:  # Beitragszuschuss und Krippengeld gesondert (gehen an die Eltern, unabhängig von der Personalförderung)
                            ca = M.calc(p, y, "alt", "keine")[0]; cn = M.calc(p, y, "neu", "keine")[0]
                            ba.append(round(ca["beitragszuschuss"])); bn.append(round(cn["beitragszuschuss"]))
                            ka.append(round(ca["krippengeld"])); kn.append(round(cn["krippengeld"]))
                        row += ba + bn + ka + kn
                        row[12] = round(k, 2)
                        data.append(row); pid += 1
src = open(__file__, encoding="utf-8").read()
meta = [{"label": "grid2.py", "value": src, "type": "code", "lang": "python"},
        {"label": "Rechenkern", "value": "model.py (Funktionen calc und costs), siehe Parameter-Datensatz"},
        {"label": "Stand", "value": "26.11.2026, vorläufige Werte laut StMAS/BayMBl."}]
json.dump({"columns": cols, "data": data, "meta": meta}, open(os.path.join(M.OUT, "raster.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))
LBL = {"staat_kindbezogen": "Freistaat kindbezogen", "kommune_kindbezogen": "Gemeinde kindbezogen",
       "u3_bundesmittel": "U3-Bundesmittel", "personalbonus": "Personalbonus", "assistenzkraft": "Assistenzkräfte",
       "teamkraeftepauschale": "Teamkräftepauschale", "beitragszuschuss": "Beitragszuschuss 100 €", "krippengeld": "Krippengeld"}
krows = [{"personal_alt": s, "jahr": str(y), "komponente": LBL[c], "reihenfolge": COMPS.index(c),
          "alt": round(v[0]), "neu": round(v[1]), "differenz": round(v[1] - v[0])} for (s, y, c), v in komp.items()]
json.dump({"rows": krows, "meta": meta[:1]}, open(os.path.join(M.OUT, "komponenten.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(len(data), len(cols), len(krows))
