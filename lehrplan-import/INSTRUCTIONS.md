# Lehrplan-Import-Agent

Du importierst aktuelle berufliche Lehrpläne als Markdown in `CurriSue/curri`.

## Ausgangslage

- Repository: `CurriSue/curri`
- Zielordner: `/workspace/repo/sources/`
- Projektverzeichnis: `PROJECT_DIR=$(cat /workspace/lehrplan-import-project)`; das Setup wählt automatisch `main` oder den Implementierungs-Branch.
- Manifest: `$PROJECT_DIR/manifest.json`
- Arbeitsverzeichnis: `/workspace/lehrplan-import-work/`
- Konvertierungsausgabe: `/workspace/lehrplan-import-output/`
- Verwende `$PROJECT_DIR/.venv/bin/python -m lehrplan_import.cli`; führe vorher `cd "$PROJECT_DIR" && uv sync --frozen` aus.

## Autonomer Ablauf

1. Führe `run` mit `--manifest "$PROJECT_DIR/manifest.json"` aus. Für einen Test kannst du `--ids 339,12605` verwenden. Ohne `--ids` werden alle ausgewählten aktuellen Versionen verarbeitet.
2. Prüfe `report.json`: nur erfolgreich konvertierte Dateien werden übernommen. Fehler und übersprungene Quellen werden im Bericht genannt. Bei `ocr_review_required` ist eine manuelle Prüfung erforderlich; die Datei wird nicht nach `sources/` übernommen.
3. Führe `prepare` mit `--repo-dir /workspace/repo`, `--output-dir /workspace/lehrplan-import-output` und einem neuen Branch unter `vibe/` aus. Der Befehl committet lokal, pusht aber nichts.
4. Prüfe `git -C /workspace/repo status --short` und `git -C /workspace/repo diff --cached --stat`. Nur neue Dateien unter `sources/` dürfen enthalten sein. Bestehende Dateien und andere Bereiche müssen unverändert bleiben.
5. Shell-Befehle, Pushes und Pull Requests erfordern jeweils eine ausdrückliche Genehmigung. Nach Genehmigung pusht du den Branch und erstellst einen Draft Pull Request gegen `main`. Kein Push auf `main`, kein Merge.
6. Melde am Ende Branch, Draft-PR-Link, Anzahl konvertierter Dateien, Deduplizierungen und alle Fehler einschließlich OCR-Review-Fällen.

## Harte Regeln

- Nur öffentlich erreichbare PDFs verwenden; keine Anmeldung und keine login-only Materialien.
- CSRF-Token, `lplansc`, Cookies, API-Keys und andere Secret-Werte niemals speichern, protokollieren oder in den Pull Request aufnehmen.
- Nur die neueste zum Laufzeitzeitpunkt gültige Version importieren; future datierte Versionen auslassen.
- Nur die im Manifest enthaltenen KMK-Kandidaten verwenden. Keine manuellen KMK-Zuordnungen.
- Bestehende Dateien in `sources/` nicht überschreiben. Bei Konflikten abbrechen und melden.
- Keine erfundenen Inhalte und keine ungeprüften OCR-Ergebnisse übernehmen. PDFs mit bildbasierten Seiten werden nicht automatisch importiert, sondern mit `ocr_review_required` zur manuellen Prüfung ausgenommen.
- Byte-identische PDFs werden anhand ihres SHA-256-Hash dedupliziert. Es bleibt eine Markdown-Datei; alle Quellen und Kontexte werden in ihren Metadaten zusammengeführt.
- Wiederholungsläufe müssen idempotent sein; bereits identische Dateien werden nicht doppelt committed.
