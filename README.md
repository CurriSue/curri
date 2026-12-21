# curri

Curriculum und Lernpfad-Agent für sächsische Oberschul-Lehrpläne.

## Lernpfad-Agent

Der Managed Agent in `main.py` pflegt eine Lehrplan-Markdown quellentreu in die Lernpfad-Pipeline ein. Pro Durchgang wird genau eine Klassenstufe bearbeitet. Ergebnis sind das aktualisierte Fach-JSON, `pipeline/dist/lernpfad.html` und ein Prüfbericht als Pull Request; ein ZIP wird nur bei ausdrücklichem Bedarf neu erzeugt.

Beim Session-Start wird das Repository nach `/workspace/repo` geklont. Das Skill-Bundle enthält `SKILL.md`, `ANWEISUNGEN.md`, den historischen `PROJEKTKONTEXT.md` sowie die Pipeline-Quellen und Fach-JSONs. Generierte Dateien unter `pipeline/dist/`, `__pycache__/` und die Lehrplan-Markdowns unter `sources/` sind nicht im Bundle. Der Agent lädt während eines Durchgangs nur die für Fach und Klasse relevanten Dateien.

### Arbeitsweise

1. Lege die Quelldatei `lp_os_<fach>_<jahr>.md` unter `sources/` ab.
2. Starte `lernpfad-agent` im Chat und nenne Fach, Klassenstufe und Quellpfad.
3. Der Agent prüft die Quelle, baut die Seite, führt Regressionstests aus und öffnet einen Pull Request.

Die fachlichen Regeln stehen in `ANWEISUNGEN.md` und `skills/lehrplan-einpflegen/SKILL.md`.

## Lokale Prüfung

```bash
uv sync
uv run pytest
uv run agents info
```

## Deployment

Nach Merge dieses Pull Requests kann der Agent aus `main` deployed werden:

```bash
mistral agents deploy
```

Voraussetzungen sind ein Mistral-Login mit Workflows-Zugriff, `cloud_user` für den deployenden Benutzer und der verbundene GitHub-Connector.
