---
name: lehrplan-einpflegen
description: Markdown-Lehrpläne quellengetreu mit dem curriculum-Konverter in das Frontend überführen, Build und Tests ausführen und einen Draft-Pull-Request erstellen.
---

# Frontend-Lehrplan importieren

1. Repository und Commit prüfen; Quelle und vorhandene Pipeline-Daten lesen.
2. `uv sync --frozen` in `/app` ausführen.
3. `curriculum.cli import-source`, `import-sources` oder `backfill` aus `/app` entsprechend dem Workflow-Aufruf verwenden.
4. Operator-Ziele und Lernfelder quellengetreu übernehmen; keine Operatoren oder Inhalte erfinden. Fallbacks und Warnungen im Bericht nennen.
5. Root- und Projekt-Tests sowie `python3 build.py` in `/workspace/repo/pipeline` ausführen.
6. Task-Branch und Draft-Pull-Request mit Bericht erstellen; kein Merge und keine Rückfragen.
