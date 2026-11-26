"""Abgleich mit der Vergleichsberechnung des StMAS (Berechnungsvorlage, Stand 14.08.2026).

Bildet die Formeln der Vorlage (nur staatlicher Anteil) für fünf Musterkitas nach
und vergleicht sie mit den Werten des Modells.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import model as M

PROFILE = [("1 Kiga 3,5 h", 0, 1, 0, None, 3.5, None), ("1 Kiga 8,5 h", 0, 1, 0, None, 8.5, None),
           ("2 Krippe 5,5 h", 2, 0, 0, 5.5, None, None), ("1 Krippe 7,5 h + 2 Kiga 6,5 h", 1, 2, 0, 7.5, 6.5, None),
           ("3 Kiga 6,5 h + 2 Hort 4,5 h", 0, 3, 2, None, 6.5, 4.5)]
QB = {2025: 79.94, 2026: 268.01, 2027: 693.28, 2028: 852.35569208148195, 2029: 857.87}
AF = {2025: 0.288, 2026: 0.303}

for name, kr, ki, ho, hkr, hki, hho in PROFILE:
    cap = 12 * kr + 25 * ki + 25 * ho; mk = f"{kr}-{ki}-{ho}"
    M.MIXES[mk] = {"u3": 12 * kr / cap, "ue3": 25 * ki / cap, "hort": 25 * ho / cap}
    bk = f"{hkr}-{hki}-{hho}"; M.BUCHUNG[bk] = {"u3": hkr or 5.5, "ue3": hki or 5.5, "hort": hho or 3.5}
    p = (cap, mk, 1.0, bk, "normal")
    zeilen = []
    for y in M.YEARS:
        g = M.groups(p)
        kb = sum(n * (M.BW[y] + QB[y]) * M.bzf(h) * gf for _, n, gf, h in g)
        neb = 0.0
        if y <= 2026:
            neb += sum(n * M.BW[y] * 0.15 * gf for grp, n, gf, h in g if grp == "u3")           # Zusatzfaktor U3
            neb += sum(n * M.BW[y] * AF[y] * M.bzf(h) for grp, n, gf, h in g if grp == "u3")    # Bundesmittel U3
            neb += sum(n for grp, n, gf, h in g if grp == "ue3") * 1200                          # Elternbeitragszuschuss
        c, _, _ = M.calc(p, y, "neu", "voll")
        team = c["teamkraeftepauschale"] + c["personalbonus"] + c["assistenzkraft"]
        stmas = kb + neb + team
        modell = c["staat_kindbezogen"] + c["u3_bundesmittel"] + c["beitragszuschuss"] + team
        zeilen.append(f"{y}: StMAS {stmas:,.0f} € / Modell {modell:,.0f} €")
    print(name, "|", "; ".join(zeilen))
