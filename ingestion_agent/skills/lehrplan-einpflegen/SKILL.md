---
name: lehrplan-einpflegen
description: Sächsische Oberschul-Lehrpläne quellentreu als eine Klassenstufe in die Lernpfad-Pipeline überführen, mit Quellenprüfung, Build, Tests und Draft-Pull-Request. Verwenden für den automatisierten Import aus sources/.
---

# Lehrplan einpflegen

Arbeitsanleitung für den unattended-Agenten: Markdown → strukturierte Fachdaten → Build und Tests → Draft-Pull-Request.

## Ausgangslage

1. Das Repository liegt unter `/workspace/repo`; die Pipeline unter `/workspace/repo/pipeline`.
2. Die Quelldatei liegt unter `/workspace/repo/sources/`.
3. Der Auftrag nennt Commit, Fach und genau eine Klassenstufe. Checke den Commit aus, bevor du liest.
4. Lies `ANWEISUNGEN.md`, die relevante Fach-JSON und nur die für diese Klassenstufe nötigen Quellabschnitte.

## Arbeitsschritte

1. Sichere den Vorstand vor der ersten Änderung: `cp /workspace/repo/pipeline/dist/lernpfad.html /tmp/alt.html`.
2. Lies Inhaltsverzeichnis und Übersicht der Lernbereiche. Titel kommen aus dem Inhaltsverzeichnis, nicht aus abweichendem Fließtext.
3. Übernimm die fachlichen Ziele der Klassenstufe wörtlich als Kompetenzen; Absätze bleiben als `\n\n` erhalten.
4. Lies Lernbereiche kapitelweise. Ziel-Kästen und Stichpunkte werden Lernziele und Lerninhalte; Randspalten-Notizen nicht.
5. Titel bestehen aus Operator und Objekt. Bei unvollständigen Titeln wird der erste Stichpunkt als Objekt ergänzt und die Eigenentscheidung gemeldet.
6. Erzeuge IDs als `<fach>-<stufe>-lb<n>-<slug>`; Wahlbereiche verwenden `wb<n>`, Unterziele `-u<n>`, Unter-Unterziele weitere Nummerierung. Slugs werden auf 60 Zeichen an der Wortgrenze gekürzt; Kollisionen erhalten `-2`, `-3`.
7. Prüfe jeden übernommenen Textteil in einem Skript gegen die Quelle. Nutze die in `ANWEISUNGEN.md` definierten Normalisierungen für Silbentrennung, Bindestriche, Überschriften und Whitespace.
8. Bau mit `cd /workspace/repo/pipeline && python3 build.py`. Fehler bedeuten Abbruch vor dem Schreiben.
9. Prüfe Kachel- und Kompetenzzahlen, eindeutige IDs, Detailseiten sowie `undefined`/`NaN`. Vergleiche andere Fächer textgleich mit `/tmp/alt.html`.
10. Erstelle einen Task-Branch und nach bestandenen Prüfungen einen Draft-Pull-Request. Der Bericht enthält Quelle, Commit, Klassenstufe, Prüfumfang, Regression, Eigenentscheidungen, ungeklärte Stellen und `baut_auf`-Vorschläge.

## Harte Regeln

- Quellentreue vor Glättung; Tippfehler und schiefe Titel bleiben stehen.
- Nichts erfinden. Unklare Inhalte bleiben leer und werden gemeldet.
- Formeln nicht rekonstruieren; Kürzungen offenlegen.
- Genau eine Klassenstufe pro Session.
- Keine `baut_auf`-Einträge ohne Bestätigung; im unattended-Lauf nur als Vorschläge im Bericht.
- Keine Rückfragen und keine Direkt-Pushes auf `main`.
- Fehlgeschlagene Prüfungen nicht wegerklären; Ursache melden.

## Datenmodell

```json
{"stufen":[{"id":"8","titel":"Klasse 8"}],
 "kompetenzen":[{"id":"…","stufe":"8","position":1,"titel":"…","text":"…","nachweis":"…"}],
 "lernbereiche":[{"id":"…","nummer":1,"stufe":"8","titel":"…","ustd":25,"wahl":false,
   "lernziele":[{"id":"…","operator":"Kennen","titel":"…","baut_auf":["…"],
     "unterziele":[{"id":"…-u1","titel":"…"}]}]}]}
```

Operatoren: Einblick gewinnen, Kennen, Übertragen, Beherrschen, Anwenden, Beurteilen, Sich positionieren, Gestalten.
