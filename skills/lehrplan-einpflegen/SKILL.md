---
name: lehrplan-einpflegen
description: Sächsische Oberschul-Lehrpläne (LaSuB) als Markdown in die Lernpfad-Anwendung einpflegen — Klassenstufe für Klassenstufe, mit Quellenprüfung, Build und Regressionstest. Verwenden, wenn ein Lehrplan-Fach in die bestehende HTML übernommen, eine Klassenstufe ergänzt („weiter", „mach weiter", „nächstes Fach", „Klasse 8 einpflegen"), ein Lernbereich nachgetragen oder eine inhaltliche Korrektur an bereits eingepflegten Lernzielen oder Kompetenzen vorgenommen werden soll. Gilt für die Pipeline mit data/*.json, build.py und template/shell.html.
---

# Lehrplan einpflegen

Fachweise Arbeitsanleitung für die Lernpfad-Anwendung: Lehrplan-Markdown → strukturierte Daten → gebaute HTML.

## Voraussetzungen prüfen

1. Arbeitsverzeichnis `/mnt/data/pipeline` vorhanden? Sonst aus `lernpfad-pipeline.zip` entpacken.
2. Quelle als `.md` in `/mnt/data/` (z. B. `lp_os_biologie_2025.md`).
3. Struktur kennen: `faecher.json` (Register), `data/<fach>.json` (Inhalte), `template/shell.html` (Darstellung), `build.py` (Bau + Validierung).

```bash
cd /mnt/data && unzip -q -o lernpfad-pipeline.zip && cd pipeline && ls data
```

## Arbeitsschritte

1. **Vorstand sichern.** Vor jeder Änderung die bisherige Ausgabe kopieren, sonst vergleicht der Regressionstest die Datei mit sich selbst:
   `cp /mnt/data/lernpfad.html /tmp/alt.html`
2. **Grobe Struktur lesen.** Inhaltsverzeichnis und Übersicht der Lernbereiche: Klassenstufen, Lernbereiche, Zeitrichtwerte.
3. **Gerüst anlegen.** Fach ins Register (`aktiv: true`, Icon), alle Lernbereiche mit Titel und Ustd. anlegen — ohne Lernziele. Die Seite zeigt dort „Lernziele folgen". Titel aus dem Inhaltsverzeichnis nehmen, nicht aus dem Fließtext (sie weichen ab).
4. **Ziele je Klassenstufe übernehmen.** Vier bis fünf fachliche Ziele wörtlich, Absätze erhalten (`\n\n`). Sie erscheinen als Kompetenzen über den Lernbereichen.
5. **Lernbereiche einzeln lesen.** Ziel-Kästen, Stichpunkte darunter, dazu Randspalte mit Bemerkungen. Kapitelweise lesen, nicht das ganze Dokument.
6. **Aufteilen.** Ziel-Titel = Operator + Objekt; Stichpunkte werden Lerninhalte. Randspalten-Notizen (Methoden, Verweise, Differenzierung) werden nicht übernommen.
7. **Unvollständige Titel ergänzen.** Endet ein Titel auf „auf", „zu", „von" oder steht nur der Operator, den ersten Stichpunkt anhängen. Im Skript als `"Titel|Objekt"` schreiben, die Nahtstelle wird beim Bau entfernt.
8. **IDs erzeugen.** `<fach>-<stufe>-lb<n>-<slug>` (Wahlbereiche `wb<n>`, Unterziele `-u<n>`). Slug auf 60 Zeichen an der Wortgrenze kürzen, bei Kollision `-2`, `-3` anhängen.
9. **Quellenprüfung im Skript.** Jeder Textteil muss in der Quelle belegbar sein, sonst Abbruch vor dem Schreiben:
   ```python
   def _n(s, h):
       s = re.sub(r"-\s*\n\s*", h, s)              # Silbentrennung
       s = re.sub(r"/\s*\n\s*", "/", s)
       s = s.replace("–", "-").replace("—", "-")
       s = re.sub(r"(?m)^#{1,6} ", "", s)          # Überschriftenmarker
       s = s.replace("```", "").replace("**", "")
       s = re.sub(r"[\u2018-\u201e]", "'", s)
       return re.sub(r"\s+", " ", s).strip().lower()

   N1, N2, N3 = _n(src, ""), _n(src, "- "), _n(src, "-")
   N4 = re.sub(r"(?m)^\s*-\s*", " ", N2)           # Stichpunkte auflösen
   N5 = re.sub(r"[\s-]+", "", N1)                  # Bindestrich + Trennung gemischt
   ```
   Drei Varianten sind Pflicht: Trennung ohne Bindestrich, mit Bindestrich, mit bedeutungstragendem Bindestrich. Bei Sätzen, die beide Fälle mischen, zusätzlich `N5` prüfen (nur für Teile über 22 Zeichen).
10. **Bauen.** `python3 build.py` — prüft Struktur und schreibt `dist/lernpfad.html`, `dist/data/*.js` (wird beim Öffnen eines Fachs nachgeladen) und `dist/lernpfad.zip`. Bei Fehlern wird nichts geschrieben.
11. **Testen.** Node-Skript rendert die HTML über `new Function` und vergleicht Textinhalte:
    - Kachelzahl je Stufe = Anzahl Lernziele
    - Kompetenzzahl je Stufe (Geographie 4, Mathematik 5, Biologie 4 …)
    - keine leeren Bereiche, keine `undefined`/`NaN`
    - IDs eindeutig, jede Detailseite rendert
    - Regression: alle anderen Fächer/Stufen textgleich zu `/tmp/alt.html`

    Die HTML enthält nur das Fächer-Register; Fachinhalte liegen in `dist/data/<fach>.js` — für Textvergleiche die Fachdaten heranziehen, nicht die HTML.
12. **Ausliefern.** `cp dist/lernpfad.html dist/lernpfad.zip /mnt/data/` (der Zip enthält bereits den `data/`-Ordner), Duplikate `…(n).html`/`…(n).zip` löschen, dann beide Dateien übergeben.

## Regeln

- **Quellentreue vor Glättung.** Tippfehler, Grammatikfehler und schiefe Titel bleiben stehen („Besp iele", „auf das Ökosysteme Wald", „Kennen von sexuell übertragbare Krankheiten").
- **Nichts erfinden.** Unklare Inhalte leer lassen und melden, statt zu füllen.
- **Formeln nicht rekonstruieren.** Zerfallen Formeln in der Umwandlung (`y m x n`), Titel bis zum lesbaren Teil kürzen und das offenlegen.
- **Eine Klassenstufe pro Durchgang.** Lesen, prüfen, bauen, testen, ausliefern — nicht mehrere Stufen in einem Schritt.
- **Verknüpfungen kuratiert.** Beim Einpflegen einer neuen Klassenstufe im Antworttext `baut_auf`-Verknüpfungen zu den Lernzielen der vorherigen Klassenstufe(n) desselben Bildungsgangs (HS bzw. RS) vorschlagen. Erst nach Bestätigung in `data/<fach>.json` eintragen, nichts selbstständig verknüpfen.
- **Jede Eigenmächtigkeit benennen.** Ergänzte Titel, eingeordnete Operator-lose Ziele, gekürzte Aufzählungen im Antworttext auflisten.
- **Fehlgeschlagene Prüfungen nicht wegerklären.** Abbruch melden, Ursache nennen, Skript korrigieren, erneut laufen lassen.

## Datenmodell

```json
{"stufen":[{"id":"8","titel":"Klasse 8"}],
 "kompetenzen":[{"id":"…","stufe":"8","position":1,"titel":"…","text":"…","nachweis":"…"}],
 "lernbereiche":[{"id":"…","nummer":1,"stufe":"8","titel":"…","ustd":25,"wahl":false,
   "lernziele":[{"id":"…","operator":"Kennen","titel":"…","baut_auf":["…"],
     "unterziele":[{"id":"…-u1","titel":"…"}]}]}]}
```

`baut_auf` (optional): IDs von Lernzielen, auf denen dieses aufbaut (frühere Klassenstufe, gleicher Bildungsgang). `build.py` prüft alle Referenzen. Die Rückrichtung „ist Grundlage für" leitet das Frontend aus allen `baut_auf`-Angaben ab.

Operatoren: Einblick gewinnen, Kennen, Übertragen, Beherrschen, Anwenden, Beurteilen, Sich positionieren, Gestalten.

## Typische Fehler

| Symptom | Ursache |
|---|---|
| Text wirkt abgeschnitten | Umbrochene Überschrift blieb als erster Absatz im Text; Vorschau zeigt nur Absatz 1 |
| Prüfung meldet „nicht belegt" | Falsche Schreibweise, Silbentrennung oder Formelrest |
| Regressionstest prüft Datei gegen sich selbst | Vorstand nicht vor dem Überschreiben gesichert |
| Lernbereich nicht gefunden | Titel aus Fließtext statt aus dem Inhaltsverzeichnis |
| Zu viele/wenige Lernziele | Kasten mit Operator-Zeile übersehen oder Bemerkung als Ziel gelesen |

## Übergabe im Antworttext

Kurz und belegt: Verteilung als Tabelle, Besonderheiten der Stufe, jede Eigenentscheidung, **Verknüpfungsvorschläge (`baut_auf`) zur Bestätigung**, Prüfumfang (Anzahl geprüfter Textteile, bestandene Tests), Regressionsergebnis, Gesamtstand, nächster Schritt.
