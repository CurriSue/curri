---
name: lehrplan-einpflegen
description: Sächsische Oberschul-Lehrpläne als Markdown quellentreu in die Lernpfad-Pipeline einpflegen. Verwenden beim Einpflegen eines Fachs oder einer Klassenstufe, bei „weiter“, „mach weiter“, „nächstes Fach“, beim Nachtragen eines Lernbereichs oder bei Korrekturen an vorhandenen Lernzielen und Kompetenzen.
---

# Lehrplan einpflegen

Arbeitsanleitung für: Lehrplan-Markdown → strukturierte Fach-JSON → gebaute HTML. Die aktuellen Gesamtanweisungen stehen in `ANWEISUNGEN.md`; dieser Skill beschreibt den fachlichen Durchgang.

## Voraussetzungen

- Repository: `/workspace/repo` (beim Agent-Start automatisch geklont).
- Quelle: `/workspace/repo/sources/lp_os_<fach>_<jahr>.md`, vom jeweiligen Auftrag genannt.
- Arbeitsverzeichnis: `/workspace/repo/pipeline`.
- Das Skill-Bundle enthält `SKILL.md`, `ANWEISUNGEN.md`, `PROJEKTKONTEXT.md` sowie `pipeline/build.py`, `pipeline/faecher.json`, `pipeline/template/shell.html` und die vorhandenen `pipeline/data/*.json`. `pipeline/dist/`, `__pycache__/` und die Markdown-Quellen sind nicht im Bundle.
- Pro Durchgang genau eine Klassenstufe und höchstens ein Fach; bei HS/RS auch den Bildungsgang nennen.

## Arbeitsschritte

1. **Auftrag und Arbeitsstand prüfen.** Fach, Stufe, Bildungsgang und Quelldatei müssen klar sein. `git status --short` ausführen und vorhandene Arbeit nicht überschreiben.
2. **Vorstand sichern.** Vor dem Build die bisherige HTML sichern:

   ```bash
   cd /workspace/repo
   cp pipeline/dist/lernpfad.html /tmp/lernpfad-vorher.html
   ```

   Falls die Datei noch nicht existiert, den fehlenden Baseline-Stand im Bericht benennen und stattdessen den Git-Vergleich verwenden.
3. **Relevanten Kontext laden.** `SKILL.md`, `ANWEISUNGEN.md` und die Fach-JSON lesen. `PROJEKTKONTEXT.md` ist historischer Chatverlauf, keine aktuelle Anweisung. Keine gesamten Fach-JSONs und nicht `shell.html` pauschal laden.
4. **Grobe Struktur lesen.** Inhaltsverzeichnis, Lernbereiche, Zeitrichtwerte, Stufen und Bildungsgänge kapitelweise aus der Markdown-Quelle ermitteln.
5. **Gerüst prüfen oder anlegen.** Fachregister und Fach-JSON auf fehlende Stufen und Lernbereiche prüfen. Neue Leerbereiche nur mit belegten Titeln und Zeitrichtwerten anlegen, keine Lernziele erfinden.
6. **Ziele der Stufe übernehmen.** Fachliche Ziele wörtlich als Kompetenzen speichern; Absätze als `\n\n` erhalten. Bei gegliederten Zieltexten `abschnitte` mit `ebene`, `titel`, optional `text` und `punkte` verwenden.
7. **Lernbereiche einzeln lesen.** Ziel-Kästen, Stichpunkte und Unter-Unterziele unterscheiden. Randspalten-Notizen (Methoden, Verweise, Differenzierung, Bildungsziele) nicht als Lernziele übernehmen.
8. **Aufteilen und IDs erzeugen.** Titel = Operator + Objekt; Stichpunkte = `unterziele`. Unvollständige Titel nur mit einem belegten Objekt ergänzen. IDs: `<fach>-<stufe>-lb<n>-<slug>`, Wahlbereiche `wb<n>`, Unterziele `-u<n>`; Slug höchstens 60 Zeichen an der Wortgrenze, bei Kollision `-2`, `-3`.
9. **Quellenprüfung im Skript.** Jeden Titel, jeden Text jeder Kompetenz und jeden Lerninhalt gegen die Quelle prüfen, bevor geschrieben wird. Verwende die Normalisierung aus `ANWEISUNGEN.md`, einschließlich der Varianten für Silbentrennung, Zeilenumbruch und bedeutungstragenden Bindestrich. Bei nicht belegtem Text vor dem Schreiben abbrechen.
10. **Bauen.**

    ```bash
    cd /workspace/repo
    python3 pipeline/build.py
    ```

    Der Build schreibt `pipeline/dist/lernpfad.html` nur bei strukturell gültigen Daten. Bei Fehlern nichts weiter ausliefern.
11. **Testen.**

    ```bash
    cd /workspace/repo
    uv run pytest
    ```

    Zusätzlich Kachelzahl je Stufe, Kompetenzzahl, eindeutige IDs, Detailseiten und keine `undefined`/`NaN`-Ausgaben prüfen. Andere Fächer gegen `/tmp/lernpfad-vorher.html` oder den Git-Stand regressionsprüfen; niemals die neue Datei mit sich selbst vergleichen.
12. **Übergabe.** Task-Branch und Pull Request nach erfolgreichen Prüfungen. Bericht mit Verteilung, Besonderheiten, jeder Eigenentscheidung, Prüfumfang, Regression, Gesamtstand und nächstem Schritt. Ein ZIP nur neu packen, wenn es ausdrücklich verlangt ist.

## Regeln

- **Quellentreue vor Glättung.** Tippfehler, Grammatikfehler und schiefe Titel bleiben stehen, darunter „Besp iele“ und „auf das Ökosysteme Wald“.
- **Nichts erfinden.** Unklare Inhalte leer lassen und melden.
- **Formeln nicht rekonstruieren.** Zerfallene Formeln nicht erraten; Kürzungen offenlegen.
- **Operatoren erhalten.** „Kennen und Beherrschen“ und „Berechnen“ nicht verkürzen. Operator-lose Ziele einordnen und berichten; unbekannte Operatoren nicht still ersetzen.
- **Eine Klassenstufe pro Durchgang.** Nicht mehrere Stufen oder Fächer gleichzeitig bearbeiten.
- **Jede Eigenmächtigkeit benennen.** Ergänzte Titel, eingeordnete Ziele und gekürzte Aufzählungen gehören in den Bericht.
- **Fehlgeschlagene Prüfungen nicht wegerklären.** Ursache beheben und erneut prüfen.

## Datenmodell

```json
{"stufen":[{"id":"8","titel":"Klasse 8","klassen":[8]}],
 "kompetenzen":[{"id":"…","stufe":"8","position":1,"titel":"…","text":"…","nachweis":null}],
 "lernbereiche":[{"id":"…","nummer":1,"stufe":"8","titel":"…","ustd":25,"wahl":false,
   "lernziele":[{"id":"…","operator":"Kennen","titel":"…",
     "unterziele":[{"id":"…-u1","titel":"…","unterunterziele":[]}]}]}]}
```

Kompetenzen können statt `text` ein `abschnitte`-Array tragen. Bei geteilten Bildungsgängen sind `gang` und mehrere `klassen` möglich. `nachweis` ist `null` oder ein Objekt.

## Typische Fehler

| Symptom | Ursache |
|---|---|
| Text wirkt abgeschnitten | Umbrochene Überschrift blieb als erster Absatz im Text |
| Prüfung meldet „nicht belegt“ | Falsche Schreibweise, Silbentrennung oder Formelrest |
| Regressionstest prüft Datei gegen sich selbst | Vorstand nicht vor dem Überschreiben gesichert |
| Lernbereich nicht gefunden | Titel aus Fließtext statt aus dem Inhaltsverzeichnis |
| Zu viele/wenige Lernziele | Operator-Zeile ohne Kasten übersehen oder Bemerkung als Ziel gelesen |
| Seite rendert leer | Stufe oder Fach fehlt im Register beziehungsweise in der Fach-JSON |

## Übergabe im Antworttext

Kurz und belegt: Verteilung als Tabelle, Besonderheiten der Stufe, jede Eigenentscheidung, Prüfumfang (Anzahl geprüfter Textteile und bestandene Tests), Regressionsergebnis, Gesamtstand und nächster Schritt.
