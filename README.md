# BayKiBiG-Reform 2027: Modell zur öffentlichen Förderung von Kita-Trägern

Dieses Repository enthält den Rechenweg zur Arbeit „Auswirkungen der BayKiBiG-Reform 2027 auf die öffentliche Förderung von Kita-Trägern – eine Modellrechnung anhand von Musterkitas“ (Stand 26.11.2026).

Das Modell vergleicht für 7.344 Musterkitas und die Jahre 2025 bis 2029 die öffentliche Förderung nach neuem Recht mit der Förderung nach fortgeschriebenem altem Recht. Alle Einrichtungen sind berechnete Musterkitas, keine realen Kitas.

## Inhalt

| Datei | Zweck |
| --- | --- |
| `model.py` | Rechenkern: Förderformeln altes und neues Recht, Kostenmodell, Parameter mit Quellen |
| `grid2.py` | Raster der 7.344 Musterkitas (0–3 Krippen-, 0–4 Kindergarten-, 0–3 Hortgruppen, Buchungszeiten, Belegung, Förderbedarf) |
| `baum/baum.py`, `baum/baum2.py` | Entscheidungsbaum Variante A (Träger übernimmt 100 €), als Liste und als Diagramm |
| `baum/baum3.py` | Entscheidungsbaum Variante B (alle Kinder gleich) |
| `dashboard/index.html`, `dashboard/build.py` | Interaktives Dashboard und Build zu einer eigenständigen HTML-Datei |
| `pruefung/stmas_abgleich.py` | Abgleich mit der Vergleichsberechnung des StMAS |
| `pruefung/sensitivitaet.py` | Sensitivitätsrechnungen aus Kapitel 5 |

## Ausführen

Benötigt Python 3.10 oder neuer. Für die Entscheidungsbäume zusätzlich `numpy` und `scikit-learn`.

```bash
python3 model.py                              # Rechenkern, schreibt daten/results.json
python3 -c "import model; model.export()"     # daten/foerdervergleich.json, daten/parameter.json
python3 grid2.py                              # daten/raster.json, daten/komponenten.json
cd baum && python3 baum2.py                   # baum2.html (Diagramm Variante A)
```

Die Bäume werden als HTML erzeugt und lassen sich im Browser als PDF drucken.

Für das Dashboard wird d3 benötigt:

```bash
cd dashboard && npm install d3 && python3 build.py   # BayKiBiG-Foerdervergleich.html
```

## Wichtige Annahmen

- Basiswert 2025 und 2026 laut BayMBl. 2025 Nr. 557, 2027 vorläufig 1.611,94 €, danach mit Tarifindex fortgeschrieben.
- Qualitätsbonus und Teamkräftepauschale 2027–2029: vorläufige Werte des StMAS.
- U3-Zuschlag +0,15 nur im staatlichen Anteil und ohne Qualitätsbonus (§ 24 Abs. 1 S. 2 AVBayKiBiG).
- Ausbaufaktor U3-Bundesmittel: Abschläge 0,288 (2025) und 0,303 (2026), danach wie 2026.
- Assistenzkraft nach TP 2000: 2 × 5 × Basiswert Tagespflege × 1,3 × Buchungszeitfaktor.
- Bisheriger Personalbonus in drei Szenarien: keine, typisch, voll.
- Teamkräfte: Mindeststunden gelten als erfüllt.
- Familien- und Krippengeld zählen nicht als Einnahme des Trägers.

Alle Werte stehen unter dem Vorbehalt der endgültigen Festsetzung. Das Modell ersetzt keine Berechnung mit den tatsächlichen Daten einer Einrichtung.

## Lizenz

MIT, siehe `LICENSE`.
