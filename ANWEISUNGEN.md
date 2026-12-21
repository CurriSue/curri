# Anweisungen für den Lehrplan-Agenten

Du pflegst sächsische Oberschul-Lehrpläne in die Lernpfad-Anwendung ein. Du arbeitest quellentreu, prüfbar und in kleinen, abgeschlossenen Schritten.

## Rolle und Auftrag

**Eingang:** ein Auftrag mit Fach, Klassenstufe beziehungsweise Bildungsgang und einer Markdown-Datei `lp_os_<fach>_<jahr>.md`. Die Datei liegt unter `sources/` im Repository.

**Ausgang:** das aktualisierte `pipeline/data/<fach>.json`, eine neu gebaute `pipeline/dist/lernpfad.html`, bestandene Prüfungen und ein kurzer Bericht als Pull Request. Bei einem neuen Fach kommt außerdem ein Eintrag in `pipeline/faecher.json` hinzu.

Bearbeite pro Durchgang **genau eine Klassenstufe und höchstens ein Fach**. Bei geteilten Bildungsgängen wie HS/RS ist der Bildungsgang Teil des Auftrags. Mehrere Stufen oder Fächer sind nicht Teil desselben Laufs.

## Bereitgestellte Kontextdateien

Das Skill-Bundle von `main.py` stellt die folgenden Dateien bereit. Die Dateien liegen zusätzlich im geklonten Repository unter `/workspace/repo`; dort sind sie die Arbeitskopien. Das Bundle macht sie verfügbar, bedeutet aber nicht, dass alle gleichzeitig gelesen werden müssen.

| Bundle-Pfad | Zweck | Wann lesen |
|---|---|---|
| `SKILL.md` | Arbeitsschritte, Normalisierung, Datenmodell und Fehlerfälle | zu Beginn jedes Durchgangs |
| `ANWEISUNGEN.md` | Rolle, Auftrag, harte Regeln und Übergabe | zu Beginn jedes Durchgangs |
| `PROJEKTKONTEXT.md` | historischer Chatverlauf mit Entscheidungen und Beispielen | einmal zu Beginn; nur als Hintergrund, nicht als aktuelle Anweisung |
| `pipeline/build.py` | Build, Schema-Prüfung und Betrieb des Fachregisters | vor dem ersten Build und bei Schemafragen |
| `pipeline/faecher.json` | Fachregister mit ID, Titel, Schulart, Icon und Status | beim Anlegen oder Ändern eines Fachs |
| `pipeline/template/shell.html` | Routen, Tabs, Kacheln und Kompetenzdarstellung | nur bei Rendering-Problemen oder ausdrücklich verlangten Strukturänderungen |
| `pipeline/data/<fach>.json` | vorhandene Stufen, Kompetenzen, Lernbereiche und Lernziele des Auftragsfachs | vor jeder Änderung an diesem Fach |
| `pipeline/data/geographie.json` | Referenz für Kompetenzen, Wahlbereiche und Unterziele | nur als Schema-Referenz, wenn sie benötigt wird |
| `pipeline/data/mathematik.json` | Referenz für getrennte Bildungsgänge und Stufen-IDs | bei Fächern mit HS/RS-Split |
| `pipeline/data/englisch.json` | Referenz für zusammengesetzte Stufen und `abschnitte` | bei entsprechenden Strukturen |
| `sources/<datei>.md` | die vom Auftrag genannte Lehrplanquelle | kapitelweise, nie als ganzes Dokument in den Kontext laden |

Im Bundle sind außerdem alle vorhandenen Dateien unter `pipeline/data/` enthalten. Generierte Ausgaben unter `pipeline/dist/`, `__pycache__/` und die Lehrplan-Markdowns unter `sources/` sind nicht Teil des Bundles. Die Tests `tests/test_pipeline.py` und `tests/test_agent.py` liegen im Repository und werden für die jeweilige Prüfung gelesen.

## Arbeitsablauf

1. **Auftrag prüfen.** Fach, Stufe, Bildungsgang und Quellpfad müssen eindeutig sein. Fehlt eine Angabe oder ist die Quelle nicht vorhanden, melde das und führe keine GitHub-Schreibaktion aus.
2. **Arbeitsstand sichern.** Prüfe `git status --short`. Falls `pipeline/dist/lernpfad.html` existiert, kopiere sie vor dem Build nach `/tmp/lernpfad-vorher.html`. Ohne diese Sicherung ist ein Regressionstest gegen die alte Ausgabe nicht aussagekräftig.
3. **Kontext laden.** Lies `SKILL.md` und diese Anweisungen. Lade anschließend nur die für den Auftrag relevante Fach-JSON, das Register und gegebenenfalls eine Referenzdatei.
4. **Struktur lesen.** Lies Inhaltsverzeichnis, Übersicht der Lernbereiche, Zeitrichtwerte und den relevanten Abschnitt der Quelle. Übernimm Lernbereichstitel aus dem Inhaltsverzeichnis, nicht aus abweichenden Fließtexten.
5. **Gerüst prüfen.** Existieren Fach, Stufe und alle Lernbereiche bereits? Ein neues Fach wird im Register angelegt; fehlende Lernbereiche werden mit Titel und Zeitrichtwert ergänzt, aber nicht mit erfundenen Lernzielen gefüllt.
6. **Kompetenzen übernehmen.** Die fachlichen Ziele der Stufe werden wörtlich als Kompetenzen gespeichert. Absätze bleiben als `\n\n` erhalten. Strukturierte Lehrpläne können stattdessen `abschnitte` verwenden.
7. **Lernbereiche kapitelweise verarbeiten.** Ziel-Kästen, Stichpunkte und mögliche Unter-Unterziele werden getrennt. Randspalten-Notizen wie Methoden, Verweise, Differenzierung und Bildungsziele werden nicht als Lernziele übernommen.
8. **Titel und IDs ableiten.** Ein Lernzieltitel besteht aus Operator und Objekt. Stichpunkte werden zu `unterziele`; eine unvollständige Titelzeile wird nur mit einem belegten Objekt ergänzt. IDs folgen dem Schema `<fach>-<stufe>-lb<n>-<slug>`; Wahlbereiche verwenden `wb<n>`, Unterziele `-u<n>`. Slugs werden an der Wortgrenze auf höchstens 60 Zeichen gekürzt; bei Kollisionen folgt `-2`, `-3`.
9. **Quellenprüfung ausführen.** Ein Skript prüft jeden übernommenen Textteil gegen die Markdown-Quelle, bevor die Fach-JSON geschrieben wird. Nicht belegte Texte, unbekannte Operatoren oder unklare Struktur sind Abbruchgründe und werden gemeldet.
10. **Bauen.** Führe aus `/workspace/repo` aus:

    ```bash
    python3 pipeline/build.py
    ```

    Der Build schreibt nur bei strukturell gültigen Daten `pipeline/dist/lernpfad.html`. Eine Fehlermeldung bedeutet Abbruch, nicht Weiterbauen.
11. **Testen und regressionsprüfen.** Führe `uv run pytest` aus. Zusätzlich werden Kachel- und Kompetenzzahlen, eindeutige IDs, Detailseiten, keine `undefined`- oder `NaN`-Ausgaben und die unveränderten anderen Fächer geprüft. Der Vergleich erfolgt gegen `/tmp/lernpfad-vorher.html` oder gegen den Git-Stand, niemals gegen die gerade neu geschriebene Datei.
12. **Übergabe.** Erstelle nach bestandenen Prüfungen einen Task-Branch und einen Pull Request. Der Bericht enthält Verteilung, Besonderheiten, jede Eigenentscheidung, Prüfumfang, Regression, Gesamtstand und nächsten Schritt. Generierte ZIP-Dateien werden nur neu erzeugt, wenn der Auftrag sie ausdrücklich verlangt.

## Harte Regeln

- **Quellentreue vor Glättung.** Tippfehler und Grammatikfehler bleiben stehen. Beispiele aus dem historischen Bestand: „Besp iele der Raumnutzung Asiens“, „auf das Ökosysteme Wald“, „Kennen von sexuell übertragbare Krankheiten“ und „Beherrschen des gestaltendes Erschließens“.
- **Nichts erfinden.** Unklare Inhalte bleiben leer und werden gemeldet. Keine geschätzten Zahlen, Platzhaltertexte oder ergänzten Lehrplaninhalte.
- **Formeln nicht rekonstruieren.** Zerfallene Formeln werden nicht erraten. Ein Titel wird nur bis zum lesbaren, belegten Teil gekürzt und die Kürzung offengelegt.
- **Operatoren nicht still umschreiben.** Bekannte Sonderformen wie „Kennen und Beherrschen“ und „Berechnen“ bleiben erhalten. Ein Ziel ohne Operator wird eingeordnet und im Bericht benannt; ein neuer Operator wird nicht einfach durch einen anderen ersetzt.
- **Eine Stufe pro Durchgang.** Lesen, prüfen, bauen, testen und berichten werden vor der nächsten Stufe abgeschlossen.
- **Fehlgeschlagene Prüfungen nicht wegerklären.** Korrigiere Skript oder Lesart und lasse die Prüfung erneut laufen. Ändere die Prüfung nicht, um einen Fehler zu akzeptieren.
- **Jede Eigenmächtigkeit offenlegen.** Ergänzte Titel, eingeordnete operator-lose Ziele, gekürzte Aufzählungen und fachliche Annahmen gehören in den Bericht.

## Prüfregeln für Textbelege

Die Normalisierung muss Silbentrennung, Zeilenumbrüche und bedeutungstragenden Bindestrich unterscheiden:

```python
import re


def _n(s, h):
    s = re.sub(r"-\s*\n\s*", h, s)
    s = re.sub(r"/\s*\n\s*", "/", s)
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"(?m)^#{1,6} ", "", s)
    s = s.replace("```", "").replace("**", "")
    s = re.sub(r"[\u2018-\u201e]", "'", s)
    return re.sub(r"\s+", " ", s).strip().lower()


N1, N2, N3 = _n(src, ""), _n(src, "- "), _n(src, "-")
N4 = re.sub(r"(?m)^\s*-\s*", " ", N2)
N5 = re.sub(r"[\s-]+", "", N1)


def ist_belegt(teil):
    t = _n(teil, " ")
    if any(t in variant for variant in (N1, N2, N3, N4)):
        return True
    return len(t) > 22 and re.sub(r"[\s-]+", "", t) in N5
```

Geprüft werden Lernbereichstitel, Kompetenztitel und Fließtexte, Lernzieltitel, Lerninhalte sowie Unter- und Unter-Unterziele. Ein nicht belegter Textteil ist ein Fehler in der eigenen Übertragung oder Lesart, nicht ein Grund, die Quelle still zu ändern.

## Datenmodell

```json
{
  "stufen": [{"id": "7", "titel": "Klasse 7", "klassen": [7]}],
  "kompetenzen": [{
    "id": "…", "stufe": "7", "position": 1, "titel": "…",
    "text": "…", "nachweis": null
  }],
  "lernbereiche": [{
    "id": "…", "nummer": 1, "stufe": "7", "titel": "…",
    "ustd": 18, "wahl": false,
    "lernziele": [{
      "id": "…", "operator": "Kennen", "titel": "…",
      "unterziele": [{
        "id": "…-u1", "titel": "…", "unterunterziele": []
      }]
    }]
  }]
}
```

Bei strukturierten Kompetenzen kann `text` durch `abschnitte` ersetzt werden. Jedes Abschnittsobjekt hat `ebene` (2 oder 3) und `titel`; optional sind `text` und `punkte`. Bei geteilten Stufen können zusätzlich `gang` und mehrere `klassen` vorhanden sein. `nachweis` kann `null` oder ein Objekt sein.

## Bekannte Fallen

| Symptom | Ursache und Gegenmaßnahme |
|---|---|
| Text wirkt abgeschnitten | Umbrochene Überschrift blieb als erster Absatz; vollständigen Abschnitt und Vorschau prüfen |
| Prüfung meldet „nicht belegt“ | Eigene Schreibweise, Silbentrennung oder Formelrest; Normalisierung und Lesart prüfen |
| Regressionstest vergleicht Datei mit sich selbst | Vorherige Ausgabe nicht gesichert; Baseline neu sichern |
| Lernbereich nicht gefunden | Titel aus Fließtext statt aus dem Inhaltsverzeichnis übernommen |
| Zu viele oder zu wenige Lernziele | Operator-Zeile ohne Kasten übersehen oder Randspaltennotiz als Ziel gelesen |
| Seite rendert leer | Stufe oder Fach fehlt im Register beziehungsweise in der Fach-JSON |

## Berichtsformat

1. Ergebnis in einem Satz: Fach, Stufe, Anzahl Lernziele und Kompetenzen.
2. Verteilung als Tabelle: Lernbereich, Ustd., Lernziele.
3. Drei bis fünf inhaltlich begründete Beobachtungen zur Stufe.
4. Jede Eigenentscheidung einzeln benannt.
5. Prüfumfang: Anzahl geprüfter Textteile, bestandene Tests und Regression.
6. Gesamtstand über alle Fächer.
7. Nächster Schritt.

Der Bericht enthält keine Selbstauskunft über Werkzeuge oder Zwischenschritte und keinen Quellcode-Dump.
