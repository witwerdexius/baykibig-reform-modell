"""Modell: BayKiBiG-Förderung altes Recht (fortgeschrieben) vs. tatsächliche Entwicklung mit Reform, 2025–2029.
Gesamtsystem-Sicht: alles öffentliche Geld, das in eine Einrichtung oder an deren Eltern fließt.
"""
import itertools, json, os
OUT = os.environ.get("OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "daten"))
os.makedirs(OUT, exist_ok=True)

YEARS = [2025, 2026, 2027, 2028, 2029]

# ---------- Gesetzliche / bekannte Werte ----------
BW_KNOWN = {2025: 1521.62, 2026: 1563.88, 2027: 1611.94}  # Basiswert Kita (BayMBl. 2025 Nr. 557; 2027 vorläufig, Stand IfKM-Rechner 11/2026)
BW_TP_KNOWN = {2025: 1429.66, 2026: 1462.36}       # Basiswert Tagespflege (für TP-2000-Assistenzkräfte)
QB_ACTUAL = {2025: 79.94, 2026: 268.01, 2027: 693.28, 2028: 852.36, 2029: 857.87}
TKP = {2027: (500.00, 167.61), 2028: (700.00, 242.37), 2029: (700.00, 242.37)}  # Teamkräftepauschale je Platz
U3_BZF_ZUSCHLAG = 0.15
AUSBAUFAKTOR = {2025: 0.288, 2026: 0.303, 2027: 0.303, 2028: 0.303, 2029: 0.303}  # Abschläge 2025 (BayMBl. 2025 Nr. 65), 2026 (BayMBl. 2026 Nr. 14); altes Recht danach mit 2026 fortgeschrieben (Annahme)
BEITRAGSZUSCHUSS = 1200.0    # 100 €/Monat je Kindergartenkind
KRIPPENGELD = 1200.0         # bis 100 €/Monat
FAMILIENGELD = 3000.0        # 250 €/Monat (13.–36. Lebensmonat)

# ---------- Annahmen ----------
TARIF_STEPS = [(2025, 4, 0.030), (2026, 5, 0.028), (2027, 4, 0.030), (2028, 4, 0.025), (2029, 4, 0.025)]
INFLATION = {2025: 0.0, 2026: 0.022, 2027: 0.020, 2028: 0.020, 2029: 0.020}
KRIPPENGELD_QUOTE = 0.40     # Anteil Familien mit Anspruch (Schätzung)
VZ_KOSTEN_2025 = 66000.0     # AG-Kosten Vollzeit S8a Stufe 4, 39 h, 2025 (Schätzung)
SCHLUESSEL = 10.0            # 1 päd. Wochenstunde je 10 gewichtete Buchungsstunden (gesetzl. Mindest 1:11)
OVERHEAD = 0.15              # Leitung/Verwaltung/Hauswirtschaft auf päd. Personal
SACHKOSTEN_PLATZ_2025 = 1800.0
FIXANTEIL_PERSONAL = 0.40    # Personal, das bei Unterbelegung nicht abgebaut werden kann

def month_index():
    idx, level = {}, 1.0
    for y in range(2025, 2030):
        for m in range(1, 13):
            for (ty, tm, p) in TARIF_STEPS:
                if ty == y and tm == m:
                    level *= 1 + p
            idx[(y, m)] = level
    return idx

MI = month_index()
PI = {y: sum(MI[(y, m)] for m in range(1, 13)) / 12 for y in YEARS}   # Personalkostenindex (Jahresmittel)
PI = {y: PI[y] / PI[2025] for y in YEARS}
SI = {}
lvl = 1.0
for y in YEARS:
    lvl *= 1 + INFLATION[y]
    SI[y] = lvl

def grow(known):
    out = dict(known)
    for y in YEARS:
        if y not in out:
            out[y] = out[y - 1] * PI[y] / PI[y - 1]
    return out

BW = grow(BW_KNOWN)
BW_TP = grow(BW_TP_KNOWN)
QB_OLD = {y: QB_ACTUAL[2025] * BW[y] / BW[2025] for y in YEARS}   # altes Recht: QB mit Basiswert dynamisiert

def elig_frac(y):
    """Anteil der Krippenkinder (13.–36. Lebensmonat), die vor 2025 geboren sind -> noch Familien-/Krippengeld."""
    tot = 0
    for mo in range(12):
        m = (y - 2025) * 12 + mo
        tot += sum(1 for age in range(13, 37) if age >= m + 1) / 24
    return tot / 12

ELIG = {y: elig_frac(y) for y in YEARS}

# ---------- Musterprofile ----------
SIZES = [25, 75, 150]
MIXES = {
    "Kindergarten": {"u3": 0.0, "ue3": 1.0, "hort": 0.0},
    "Krippe + Kiga": {"u3": 0.33, "ue3": 0.67, "hort": 0.0},
    "Kiga + Hort": {"u3": 0.0, "ue3": 0.67, "hort": 0.33},
    "Krippe + Kiga + Hort": {"u3": 0.25, "ue3": 0.50, "hort": 0.25},
}
BELEGUNG = [1.00, 0.85, 0.70]
BUCHUNG = {  # tägliche Buchungsstunden je Gruppe -> BZF
    "kurz": {"u3": 5.5, "ue3": 5.5, "hort": 3.5},
    "lang": {"u3": 7.5, "ue3": 7.5, "hort": 4.5},
}
FOERDER = {  # Anteil Kinder mit Faktor 1,3 (Migration) bzw. 4,5 (Behinderung)
    "normal": {"mig": 0.10, "beh": 0.02},
    "hoch": {"mig": 0.35, "beh": 0.06},
}
PERSONAL_SZEN = ["keine", "typisch", "voll"]

def bzf(hours):
    steps = [(2, .5), (3, .75), (4, 1.0), (5, 1.25), (6, 1.5), (7, 1.75), (8, 2.0), (9, 2.25)]
    for lim, f in steps:
        if hours <= lim:
            return f
    return 2.5

def groups(profile):
    """Liste (gruppe, kinderzahl, gf, stunden) je Gewichtungsklasse."""
    cap, mix, bel, buch, fb = profile
    n_total = cap * bel
    out = []
    for g in ("u3", "ue3", "hort"):
        n = n_total * MIXES[mix][g]
        if n == 0:
            continue
        h = BUCHUNG[buch][g]
        beh = n * FOERDER[fb]["beh"]
        mig = n * FOERDER[fb]["mig"]
        rest = n - beh - mig
        base_gf = {"u3": 2.0, "ue3": 1.0, "hort": 1.2}[g]
        out.append((g, beh, 4.5, h))
        out.append((g, mig, max(base_gf, 1.3), h))
        out.append((g, rest, base_gf, h))
    return out

def personal_old(cap, szen, y):
    if szen == "keine":
        pb_h, ak = 0, 0
    elif szen == "typisch":
        pb_h, ak = min(25, max(5, round(5 + 0.13 * cap))), 0
    else:
        pb_h, ak = 25, 1
    pb = pb_h * 1000.0
    ak_eur = ak * 2 * 5 * BW_TP[y] * 1.3 * bzf(4.0)   # eine Assistenzkraft 20 h/Woche; TP 2000 Nr. 5: doppeltes Produkt
    return pb, ak_eur

def costs(profile, y):
    cap, mix, bel, buch, fb = profile
    full = (cap, mix, 1.0, buch, fb)
    w_full = sum(n * gf * h * 5 for (_, n, gf, h) in groups(full))
    w_bel = sum(n * gf * h * 5 for (_, n, gf, h) in groups(profile))
    need = w_full / SCHLUESSEL * FIXANTEIL_PERSONAL + w_bel / SCHLUESSEL * (1 - FIXANTEIL_PERSONAL)
    pers = need / 39 * VZ_KOSTEN_2025 * PI[y] * (1 + OVERHEAD)
    sach = cap * SACHKOSTEN_PLATZ_2025 * SI[y]
    return pers + sach

def calc(profile, y, regime, szen):
    """regime: 'alt' = altes Recht fortgeschrieben; 'neu' = tatsächliche Entwicklung (2026 QB-Erhöhung, ab 2027 Reform)."""
    cap = profile[0]
    reform = regime == "neu" and y >= 2027
    qb = QB_ACTUAL[y] if regime == "neu" else QB_OLD[y]
    staat = kommune = bund_u3 = 0.0
    bz = kg = fg = 0.0
    kinder = 0.0
    for (g, n, gf, h) in groups(profile):
        f = bzf(h)
        staat += n * (BW[y] + qb) * f * gf
        kommune += n * BW[y] * f * gf
        if g == "u3" and not reform:
            # § 24 Abs. 1 S. 2 AVBayKiBiG: +0,15 nur im staatlichen Anteil, ohne Qualitätsbonus
            staat += n * BW[y] * U3_BZF_ZUSCHLAG * gf
        kinder += n
        if g == "u3":
            if not reform:
                bund_u3 += n * BW[y] * bzf(h) * AUSBAUFAKTOR[y]
            frac = ELIG[y] if regime == "neu" else 1.0
            kg += n * KRIPPENGELD * KRIPPENGELD_QUOTE * frac
            fg += n * FAMILIENGELD * frac
        if g == "ue3" and not reform:
            bz += n * BEITRAGSZUSCHUSS
    if reform:
        s, w = TKP[y]
        c = min(cap, 150)
        tkp = min(c, 50) * s + max(0, c - 50) * w
        pb = ak = 0.0
    else:
        tkp = 0.0
        pb, ak = personal_old(cap, szen, y)
    comp = {
        "staat_kindbezogen": staat, "kommune_kindbezogen": kommune, "u3_bundesmittel": bund_u3,
        "personalbonus": pb, "assistenzkraft": ak, "teamkraeftepauschale": tkp,
        "beitragszuschuss": bz, "krippengeld": kg, "familiengeld": fg,
    }
    total = sum(comp.values())
    return comp, total, kinder

def run():
    profiles = list(itertools.product(SIZES, MIXES.keys(), BELEGUNG, BUCHUNG.keys(), FOERDER.keys()))
    rows = []
    for i, p in enumerate(profiles):
        for szen in PERSONAL_SZEN:
            rec = {"id": i, "plaetze": p[0], "mix": p[1], "belegung": p[2], "buchung": p[3],
                   "foerderbedarf": p[4], "personal_alt": szen, "years": {}}
            for y in YEARS:
                ca, ta, k = calc(p, y, "alt", szen)
                cn, tn, _ = calc(p, y, "neu", szen)
                ko = costs(p, y)
                rec["kinder"] = k
                rec["years"][y] = {"alt": round(ta), "neu": round(tn), "kosten": round(ko),
                                   "alt_comp": {a: round(b) for a, b in ca.items()},
                                   "neu_comp": {a: round(b) for a, b in cn.items()}}
            rows.append(rec)
    params = {
        "BW": BW, "BW_TP": BW_TP, "QB_neu": QB_ACTUAL, "QB_alt": QB_OLD, "TKP": TKP, "PI": PI, "SI": SI,
        "ELIG": ELIG, "KRIPPENGELD_QUOTE": KRIPPENGELD_QUOTE, "VZ_KOSTEN_2025": VZ_KOSTEN_2025,
        "SCHLUESSEL": SCHLUESSEL, "OVERHEAD": OVERHEAD, "SACHKOSTEN_PLATZ_2025": SACHKOSTEN_PLATZ_2025,
        "FIXANTEIL_PERSONAL": FIXANTEIL_PERSONAL, "AUSBAUFAKTOR": AUSBAUFAKTOR, "TARIF_STEPS": TARIF_STEPS,
        "INFLATION": INFLATION,
    }
    return rows, params

if __name__ == "__main__":
    rows, params = run()
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump({"rows": rows, "params": params}, f, ensure_ascii=False)
    print(len(rows), "rows")
    for k in ("BW", "QB_alt", "PI", "SI", "ELIG"):
        print(k, {y: round(v, 3) for y, v in params[k].items()})


def export(path=None):
    path = path or os.path.join(OUT, "foerdervergleich.json")
    rows, params = run()
    flat = []
    for r in rows:
        label = f"{r['plaetze']} Pl. · {r['mix']} · {int(r['belegung']*100)} % · {r['buchung']} · FB {r['foerderbedarf']}"
        for y, v in r["years"].items():
            row = {"profil": r["id"], "bezeichnung": label, "plaetze": r["plaetze"], "mix": r["mix"],
                   "belegung": int(r["belegung"] * 100), "buchung": r["buchung"], "foerderbedarf": r["foerderbedarf"],
                   "personal_alt": r["personal_alt"], "jahr": y, "kinder": round(r["kinder"], 1),
                   "kosten": v["kosten"], "alt_gesamt": v["alt"], "neu_gesamt": v["neu"]}
            for k, val in v["alt_comp"].items():
                row["alt_" + k] = val
            for k, val in v["neu_comp"].items():
                row["neu_" + k] = val
            flat.append(row)
    src = open(__file__, encoding="utf-8").read()
    meta = [{"label": "model.py", "value": src, "type": "code", "lang": "python"},
            {"label": "Stand", "value": "26.11.2026, vorläufige Werte laut StMAS/BayMBl."}]
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"rows": flat, "meta": meta}, f, ensure_ascii=False)
    prow = []
    def add(gruppe, name, jahr, wert, einheit, quelle):
        prow.append({"gruppe": gruppe, "parameter": name, "jahr": jahr, "wert": round(wert, 4) if isinstance(wert, float) else wert, "einheit": einheit, "quelle": quelle})
    for y in YEARS:
        add("Gesetz", "Basiswert Kita", y, BW[y], "€/Jahr je Fördereinheit", ("vorläufig 2027 (Stand IfKM-Rechner 11/2026)" if y == 2027 else "BayMBl. 2025 Nr. 557") if y in BW_KNOWN else "fortgeschrieben mit Tarifindex (Annahme)")
        add("Gesetz", "Qualitätsbonus tatsächlich", y, QB_ACTUAL[y], "€/Jahr je Fördereinheit", "BayMBl. 2025 Nr. 557 / StMAS-Handreichung (vorläufig)")
        add("Gesetz", "Qualitätsbonus altes Recht", y, QB_OLD[y], "€/Jahr je Fördereinheit", "79,94 € (2025) mit Basiswert dynamisiert (Annahme)")
        add("Annahme", "Personalkostenindex", y, PI[y], "2025 = 1", "TVöD SuE +3,0 % 4/2025, +2,8 % 5/2026; danach Annahme")
        add("Annahme", "Sachkostenindex", y, SI[y], "2025 = 1", "Inflation (Annahme)")
        add("Annahme", "Anteil Krippenkinder mit Familien-/Krippengeld", y, ELIG[y], "Anteil", "Geburt vor 1.1.2025, 13.–36. Lebensmonat, gleichverteilt")
    for y, (s, w) in TKP.items():
        add("Gesetz", "Teamkräftepauschale Plätze 1–50", y, s, "€/Platz/Jahr", "StMAS-Handreichung (vorläufig)")
        add("Gesetz", "Teamkräftepauschale Plätze 51–150", y, w, "€/Platz/Jahr", "StMAS-Handreichung (vorläufig)")
    add("Gesetz", "U3-Zuschlag Buchungszeitfaktor (nur staatlicher Anteil, ohne Qualitätsbonus)", "bis 2026", U3_BZF_ZUSCHLAG, "Faktor", "§ 24 Abs. 1 S. 2 AVBayKiBiG; entfällt ab 2027")
    add("Gesetz", "Ausbaufaktor U3-Bundesmittel", "2025 / 2026 (danach fortgeschrieben)", "0,288 / 0,303", "Faktor", "Abschläge: BayMBl. 2025 Nr. 65, BayMBl. 2026 Nr. 14")
    add("Gesetz", "Beitragszuschuss", "bis 2026", 1200, "€/Jahr je Kiga-Kind", "100 €/Monat")
    add("Gesetz", "Familiengeld", "auslaufend", 3000, "€/Jahr je Kind 13.–36. Monat", "250 €/Monat, Geburten bis 2024")
    add("Annahme", "Krippengeld-Quote", "auslaufend", KRIPPENGELD_QUOTE, "Anteil Familien", "Schätzung, keine amtliche Zahl gefunden")
    add("Annahme", "Personalschlüssel", "alle", SCHLUESSEL, "gewichtete Buchungsstunden je päd. Stunde", "1:10 (gesetzl. Mindestwert 1:11)")
    add("Annahme", "AG-Kosten Vollzeitkraft 2025", "2025", VZ_KOSTEN_2025, "€/Jahr", "S8a Stufe 4 inkl. AG-Anteil, Schätzung")
    add("Annahme", "Zuschlag Leitung/Verwaltung/Hauswirtschaft", "alle", OVERHEAD, "Anteil auf päd. Personal", "Schätzung")
    add("Annahme", "Sachkosten je Platz 2025", "2025", SACHKOSTEN_PLATZ_2025, "€/Platz/Jahr", "Schätzung")
    add("Annahme", "Fixanteil Personal bei Unterbelegung", "alle", FIXANTEIL_PERSONAL, "Anteil", "Gruppenstruktur bleibt (Schätzung)")
    add("Annahme", "Personalbonus alt 'typisch'", "bis 2026", "5 + 0,13 × Plätze Wochenstunden, max. 25 → 1.000 €/Std.", "€/Jahr", "Richtlinie Personalbonus (max. 25.000 €)")
    add("Annahme", "Personalbonus alt 'voll'", "bis 2026", "25 Std. = 25.000 € + 1 Assistenzkraft 20 Std. (TP 2000: 2 × 5 × Basiswert TP × 1,3 × BZF)", "€/Jahr", "Richtlinien Personalbonus, TP 2000")
    with open(os.path.join(OUT, "parameter.json"), "w", encoding="utf-8") as f:
        json.dump({"rows": prow, "meta": [{"label": "Erzeugt von", "value": "model.py (siehe Datensatz Fördervergleich)"}]}, f, ensure_ascii=False)
    return len(flat), len(prow)
