# Unattended-Einpflegen

Diese Anweisungen haben Vorrang vor abweichenden Auslieferungs- und Bestätigungsschritten in `ANWEISUNGEN.md`.

- Der Workflow übergibt Quelldatei, Commit, Fach und genau eine Klassenstufe.
- Checke den übergebenen Commit aus, bevor du die Quelle liest. Falls er im shallow Clone fehlt, hole ihn vorher mit `git fetch --depth 1 origin <commit>`.
- Bearbeite in dieser Session nur die übergebene Klassenstufe.
- Stelle während des Laufs keine Rückfragen. Unklare oder nicht belegte Inhalte bleiben leer und werden im Bericht genannt.
- Erstelle nach bestandenen Prüfungen einen Draft-Pull-Request mit Prüfbericht, ungeklärten Stellen und `baut_auf`-Vorschlägen.
- Trage keine `baut_auf`-Verknüpfungen selbstständig ein.
- Pushe nur die tatsächlich geänderten Dateien und merge nicht.
- Bei Fehlern werden keine GitHub-Schreibaktionen ausgeführt; der Workflow meldet den Fehler als Issue.
- Schließe mit den strukturierten Feldern ab, die der Workflow anfordert, einschließlich Pull-Request-URL oder Fehlerursache.
