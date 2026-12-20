# curri

Curriculum und Lernpfad-Agent für sächsische Oberschul-Lehrpläne.

## Lernpfad-Agent

Der Managed Agent in `main.py` pflegt eine Lehrplan-Markdown quellentreu in die Lernpfad-Pipeline ein. Pro Durchgang wird genau eine Klassenstufe bearbeitet. Ergebnis sind das aktualisierte Fach-JSON, `pipeline/dist/lernpfad.html`, ein ZIP und ein Prüfbericht als Pull Request.

Beim Session-Start wird das Repository nach `/workspace/repo` geklont. Das Skill-Bundle enthält nur die Anweisungen; große Pipeline-Assets werden nicht in den Agent-Kontext geladen.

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
