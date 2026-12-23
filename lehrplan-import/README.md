# lehrplan-import

Dieser Agent importiert aktuelle berufsbildende Lehrpläne als Markdown nach `sources/` im Repository `CurriSue/curri`.

## Lokale Prüfung

```bash
uv sync
uv run pytest
uv run agents info
```

## CLI

Die Auswahl wird aus `manifest.json` erzeugt. `run` lädt PDFs temporär und konvertiert sie; `prepare` überträgt die Ergebnisse in einen lokalen Task-Branch und committet sie, ohne zu pushen. Byte-identische PDFs werden dedupliziert und ihre Quellen-Metadaten zusammengeführt. PDFs mit OCR-seitigen Seiten werden mit `ocr_review_required` ausgenommen und müssen manuell geprüft werden, bevor sie importiert werden dürfen.

```bash
uv run python -m lehrplan_import.cli select --manifest manifest.json
uv run python -m lehrplan_import.cli run \
  --manifest manifest.json \
  --work-dir /tmp/lehrplan-pdf \
  --output-dir /tmp/lehrplan-md \
  --ids 339,12605
uv run python -m lehrplan_import.cli prepare \
  --repo-dir /workspace/repo \
  --output-dir /tmp/lehrplan-md \
  --branch vibe/lehrplan-import-test
```

Vor jedem Shell-Befehl, Push und Pull Request ist eine ausdrückliche Genehmigung erforderlich. Es gibt keinen Push auf `main` und keinen Merge.
