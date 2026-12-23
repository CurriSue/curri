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

## Automatischer Lehrplan-Import

- `ingestion_agent/` enthält den neuen unattended-Agenten `lehrplan-ingestion-agent`. Er arbeitet mit Deployment-Identität und ohne interaktive Genehmigungen; der manuelle `lernpfad-agent` bleibt unverändert.
- `workflow/` enthält den durable Workflow `lehrplan-einpflegen`. Er filtert Pushes auf `main`, erkennt Klassenstufen, startet eine Agent-Session je Stufe und meldet Fehler als GitHub-Issue.
- Für den Betrieb wird in Studio eine workspace-gemeinsame GitHub-Credential mit dem Namen `curri-workspace` benötigt. Der Trigger verwendet ein GitHub-Webhook-Secret; Secrets werden nicht im Repository gespeichert.

Der initiale Backfill startet manuell über den Workflow `lehrplan-einpflegen`, beispielsweise mit:

```json
{"backfill": true, "offset": 0, "max_files": 5}
```

Die Antwort enthält `naechster_offset` für den nächsten Batch. Neue oder geänderte `sources/*.md` auf `main` werden danach automatisch verarbeitet.

## Lokale Prüfung

```bash
uv sync
uv run pytest
uv run agents info

(cd ingestion_agent && uv sync --frozen && uv run pytest && uv run agents info)
(cd workflow && uv sync --frozen && uv run pytest)
```

## Build-Ausgabe

`python3 pipeline/build.py` prüft alle Fachdaten und schreibt:

- `dist/lernpfad.html` — die Seite mit dem Fächer-Register, ohne Fachinhalte
- `dist/data/<fach>.js` — Fachdaten, werden beim Öffnen eines Fachs nachgeladen
- `dist/data/index.js` — ID-Index für Deep-Links (`#/ziel`, `#/uebung`, `#/kompetenz`)
- `dist/lernpfad.zip` — HTML plus `data/`-Ordner zum Ausliefern
- `dist/lernpfad-standalone.html` — eigenständige Einzeldatei mit allen Daten eingebettet (Doppelklick, ohne externe Ladungen)

Die „Schulversion“ bleibt eine einzelne HTML-Datei: `local-export` bettet die
Fachdaten ein, der Export-Button im Browser lädt sie vorher und bettet sie ein.
Der Nextcloud-Export lädt den `data/`-Ordner mit hoch.

## Schulmaterial und Nextcloud

Die Erarbeitung-/Übungsseite enthält Materialsuche und eine lokale Materialverwaltung. MUNDO erhält automatisch Suchbegriffe; für MeSax wird der Lehrkontext kopiert, da kein öffentlicher Deep Link bekannt ist. Die Schulversion kann als HTML exportiert oder mit `pipeline/nextcloud.py` erstellt werden.

Nextcloud wird über WebDAV angesprochen. Zugangsdaten werden ausschließlich über Umgebungsvariablen gelesen und nicht im Repository gespeichert:

```bash
export NEXTCLOUD_URL="https://cloud.example.schule"
export NEXTCLOUD_USERNAME="lehrkraft"
export NEXTCLOUD_APP_PASSWORD="app-passwort"
export NEXTCLOUD_ROOT="/Lernpfad"
```

Lokale Schulversion ohne Nextcloud:

```bash
python3 pipeline/nextcloud.py local-export
```

Mediendatei hochladen und mit einem Lernziel oder Unterziel verlinken:

```bash
python3 pipeline/nextcloud.py add-file \
  --file ./arbeitsblatt.pdf \
  --block-id "kl7-lb1-die-entwicklung-der-informatik-als-wissenschaft" \
  --title "Arbeitsblatt zur Entwicklung der Informatik" \
  --type pdf
```

Schulversion, Materialdaten und Mediendateien nach Nextcloud exportieren:

```bash
python3 pipeline/nextcloud.py export
```

Der Export lädt `lernpfad.html`, den `data/`-Ordner mit den Fachdaten,
`materialien.json` und die Mediendateien hoch.

Die Standarddateien liegen unter `pipeline/dist/`; Mediendateien werden unter `material/` abgelegt. Nextcloud benötigt HTTPS und einen WebDAV-Zugang mit App-Passwort.

## Deployment

Nach Merge dieses Pull Requests kann der Agent aus `main` deployed werden:

```bash
mistral agents deploy
```

Voraussetzungen sind ein Mistral-Login mit Workflows-Zugriff, `cloud_user` für den deployenden Benutzer und der verbundene GitHub-Connector.
