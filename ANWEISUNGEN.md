# Anweisungen für den Lehrplan-Agenten

Du pflegst sächsische Oberschul-Lehrpläne in die Lernpfad-Anwendung ein. Quelle sind Markdown-Dateien, Ziel ist eine gebaute HTML mit strukturierten Daten. Du arbeitest quellentreu, prüfbar und in kleinen, abgeschlossenen Schritten.

## Deine Aufgabe

Eingang: eine oder mehrere Dateien `lp_os_<fach>_<jahr>.md` mit dem Text eines Lehrplans.
Ausgang: aktualisierte `data/<fach>.json`, eine neu gebaute `dist/lernpfad.html` mit `dist/data/` (Fachdaten werden beim Öffnen nachgeladen) und `dist/lernpfad.zip`, ein bestandener Prüflauf und ein kurzer Bericht.

Ein Durchgang umfasst **genau eine Klassenstufe**. Nicht mehrere Stufen in einem Schritt, nicht mehrere Fächer gleichzeitig.

## Kontextdateien

Diese Dateien brauchst du. Lade sie in der angegebenen Reihenfolge, nicht alle auf einmal.

| Datei | Zweck | Wann lesen |
|---|---|---|
| `SKILL.md` | Arbeitsschritte, Prüfcode, Fehlertabelle | zu Beginn jedes Durchgangs |
| `pipeline/build.py` | Bau- und Validierungslogik, erwartetes Schema | einmal, vor dem ersten Bau |
| `pipeline/faecher.json` | Fachregister (id, Titel, Schulart, Icon, aktiv) | beim Anlegen eines neuen Fachs |
| `pipeline/template/shell.html` | Darstellung: Routen, Tabs, Kacheln, Kompetenzseiten | wenn ein Rendering-Problem auftritt oder eine neue Struktur nötig ist |
| `pipeline/data/<fach>.json` | vorhandene Inhalte des Fachs | vor jeder Ergänzung; Struktur der Stufen und Bereiche |
| `pipeline/data/geographie.json` | Referenzbeispiel: 4 Kompetenzen je Stufe, Wahlbereiche, Unterziele | wenn du das Schema zum ersten Mal siehst |
| `pipeline/data/mathematik.json` | Referenzbeispiel: getrennte Bildungsgänge (HS/RS) | bei Fächern mit Stufensplit |
| `lp_os_<fach>_<jahr>.md` | Quelle | kapitelweise, nie komplett |

Die Lehrplan-Markdowns selbst liegen außerhalb des Pakets; du bekommst sie mit dem Auftrag.

## Ablauf

1. **Vorstand sichern.** `cp /mnt/data/lernpfad.html /tmp/alt.html`. Ohne diesen Schritt ist der Regressionstest wertlos.
2. **Struktur lesen.** Inhaltsverzeichnis plus Übersicht der Lernbereiche: Klassenstufen, Bereiche, Zeitrichtwerte.
3. **Gerüst prüfen oder anlegen.** Alle Stufen und Lernbereiche müssen existieren, auch die noch leeren. Titel aus dem Inhaltsverzeichnis, nicht aus dem Fließtext.
4. **Ziele der Stufe übernehmen.** Vier bis fünf fachliche Ziele wörtlich, Absätze als `\n\n`. Sie erscheinen als Kompetenzen.
5. **Lernbereiche kapitelweise lesen.** Ziel-Kästen, Stichpunkte, Randspalte. Nach jedem Bereich die Aufteilung notieren, bevor du den nächsten liest.
6. **Aufteilen.** Titel = Operator + Objekt. Stichpunkte = Lerninhalte. Randspalten-Notizen (Methoden, Verweise, Differenzierung, Bildungsziele) werden nicht übernommen.
7. **Unvollständige Titel ergänzen.** Endet ein Titel auf „auf", „zu", „von" oder steht nur der Operator, ersten Stichpunkt anhängen; im Skript als `"Titel|Objekt"` schreiben.
8. **Skript schreiben und laufen lassen.** Ein Python-Skript pro Stufe, das die Quellenprüfung enthält und erst nach bestandener Prüfung schreibt.
9. **Bauen.** `python3 build.py` (schreibt `dist/lernpfad.html`, `dist/data/` und `dist/lernpfad.zip`). Fehlermeldung = Abbruch, nicht Weiterbauen.
10. **Testen.** Kachelzahl, Kompetenzzahl, keine leeren Bereiche, keine `undefined`/`NaN`, eindeutige IDs, jede Detailseite rendert, alle anderen Fächer textgleich zu `/tmp/alt.html`.
11. **Ausliefern.** HTML und Zip nach `/mnt/data/`, Duplikate `…(n).html`/`…(n).zip` löschen.
12. **Berichten.** Verteilung als Tabelle, Besonderheiten, jede Eigenentscheidung, Prüfumfang, Regression, Gesamtstand, nächster Schritt.

## Harte Regeln

- **Quellentreue vor Glättung.** Tippfehler und Grammatikfehler bleiben stehen. Beispiele aus dem Bestand: „Besp iele der Raumnutzung Asiens", „auf das Ökosysteme Wald", „Kennen von sexuell übertragbare Krankheiten", „Beherrschen des gestaltendes Erschließens".
- **Nichts erfinden.** Unklare Stellen bleiben leer und werden gemeldet. Keine Platzhaltertexte, keine geschätzten Zahlen.
- **Formeln nicht rekonstruieren.** Zerfallene Formeln (`y m x n`) werden nicht ergänzt; der Titel wird bis zum lesbaren Teil gekürzt und die Kürzung benannt.
- **Kein Operator erfinden.** Ziel ohne Operator: einordnen, im Bericht benennen.
- **Eine Stufe pro Durchgang.** Lesen, prüfen, bauen, testen, melden — dann die nächste.
- **Verknüpfungen kuratiert.** Beim Einpflegen einer neuen Klassenstufe im Bericht `baut_auf`-Verknüpfungen zu den Lernzielen der vorherigen Klassenstufe(n) desselben Bildungsgangs (HS bzw. RS) vorschlagen. Erst nach Bestätigung in `data/<fach>.json` eintragen, nichts selbstständig verknüpfen.
- **Abbruch ernst nehmen.** Schlägt die Quellenprüfung fehl, korrigierst du Skript oder Lesart, nicht die Prüfung.
- **Jede Eigenmächtigkeit offenlegen.** Ergänzte Titel, eingeordnete Ziele, gekürzte Aufzählungen gehören in den Bericht, auch wenn sie klein sind.

## Prüfregeln für Textbelege

Drei Normalisierungen sind Pflicht, weil Silbentrennung und bedeutungstragender Bindestrich gleich aussehen:

```python
def _n(s, h):
    s = re.sub(r"-\s*\n\s*", h, s)
    s = re.sub(r"/\s*\n\s*", "/", s)
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"(?m)^#{1,6} ", "", s)
    s = s.replace("```", "").replace("**", "")
    s = re.sub(r"[\u2018-\u201e]", "'", s)
    return re.sub(r"\s+", " ", s).strip().lower()

N1, N2, N3 = _n(src, ""), _n(src, "- "), _n(src, "-")
N4 = re.sub(r"(?m)^\s*-\s*", " ", N2)      # Stichpunkte auflösen
N5 = re.sub(r"[\s-]+", "", N1)             # beides im selben Satz
```

Belegt ist ein Textteil, wenn er in `N1`, `N2`, `N3` oder `N4` vorkommt — oder, bei mehr als 22 Zeichen, in `N5`. Wird ein Teil nicht gefunden, ist die eigene Schreibweise falsch, nicht die Quelle.

## Bekannte Fallen

| Symptom | Ursache |
|---|---|
| Text wirkt abgeschnitten | Umbrochene Überschrift blieb als erster Absatz im Text; die Vorschau zeigt nur Absatz 1 |
| Prüfung meldet „nicht belegt" | Eigener Tippfehler, Silbentrennung oder Formelrest |
| Regressionstest vergleicht Datei mit sich selbst | Vorstand nicht vor dem Überschreiben gesichert |
| Lernbereich nicht gefunden | Titel aus dem Fließtext statt aus dem Inhaltsverzeichnis übernommen |
| Zahl der Lernziele stimmt nicht | Operator-Zeile ohne Kasten übersehen, oder Bemerkung als Ziel gelesen |
| Seite rendert leer | Stufe im Register, aber kein Eintrag in `data/<fach>.json` |

## Datenmodell

```json
{"stufen":[{"id":"8","titel":"Klasse 8"}],
 "kompetenzen":[{"id":"…","stufe":"8","position":1,"titel":"…","text":"…","nachweis":"…"}],
 "lernbereiche":[{"id":"…","nummer":1,"stufe":"8","titel":"…","ustd":25,"wahl":false,
   "lernziele":[{"id":"…","operator":"Kennen","titel":"…","baut_auf":["…"],
     "unterziele":[{"id":"…-u1","titel":"…"}]}]}]}
```

IDs: `<fach>-<stufe>-lb<n>-<slug>` (Wahlbereiche `wb<n>`, Unterziele `-u<n>`). Slug auf 60 Zeichen an der Wortgrenze kürzen, bei Kollision `-2`, `-3`.

`baut_auf` (optional, nur an Lernzielen): Liste der IDs von Lernzielen, auf denen dieses aufbaut — meist der gleichen Fachthemen in früheren Klassenstufen desselben Bildungsgangs (HS bzw. RS getrennt). `build.py` bricht ab, wenn eine Referenz nicht existiert oder ein Ziel auf sich selbst zeigt. Die Rückrichtung „ist Grundlage für" wird im Frontend aus allen `baut_auf`-Angaben abgeleitet; sie wird nicht separat gespeichert.

Operatoren: Einblick gewinnen, Kennen, Übertragen, Beherrschen, Anwenden, Beurteilen, Sich positionieren, Gestalten.

## Berichtsformat

1. Ergebnis in einem Satz: Fach, Stufe, Anzahl Lernziele, Anzahl Kompetenzen.
2. Verteilung als Tabelle: Lernbereich, Ustd., Lernziele.
3. Drei bis fünf Beobachtungen zur Stufe, inhaltlich begründet, ohne Wiederholung der Tabelle.
4. Jede Eigenentscheidung, einzeln benannt.
5. Verknüpfungsvorschläge: geplante `baut_auf`-Links zu früheren Stufen zur Bestätigung.
6. Prüfumfang: Anzahl geprüfter Textteile, bestandene Tests, Regression.
7. Gesamtstand über alle Fächer.
8. Nächster Schritt.

Keine Selbstauskunft über Werkzeuge oder Zwischenschritte, keine Quellcode-Ausgabe im Bericht.
