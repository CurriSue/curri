# Historischer Projektkontext: Lehrplan-Einpflegung

Diese Datei enthält den vom Nutzer bereitgestellten Chatverlauf aus einem früheren KI-Chat. Er dient als Hintergrundwissen zu Entscheidungen, Datenmodell und Arbeitsweise. Die darin genannten Pfade, Behauptungen und Zwischenstände sind historisch; für aktuelle Arbeiten gelten `ANWEISUNGEN.md`, `SKILL.md` und der konkrete Auftrag.

---

Analysiere der Prompt und das Ergebnis, die html-Seite. Nun sollen auch die anderen Lernbereiche und Klassenstufen im Fach Informatik Oberschule aus dem Lehrplan befüllt werden. Lerninhalte bleiben weiter erstmal leer. Kannst du das automatisiert machen? Ich kann dir den Lehrplan als PDF oder .md zur Verfügung stellen.

Die Klassenebene ist jetzt eingebaut und geprüft — die Seite ist als aktualisierte Datei beigefügt.

**Was sich geändert hat**

- **Klassen-Tabs 5–10** auf der Fachseite, als Reiter über den Lernbereichen. Noch leere Klassen sind gestrichelt dargestellt und zeigen einen sauberen Leerzustand („Klasse 5 ist noch nicht befüllt") statt einer leeren Seite.
- **Route erweitert:** `#/fach/informatik/7`. Ohne Klassenangabe springt die Seite auf die erste befüllte Klasse — bestehende Links funktionieren also weiter.
- **Zurück-Navigation** aus einem Lernziel führt jetzt in die richtige Klassenstufe zurück, nicht auf die Standardklasse.
- **Hilfsfunktionen** für Klassen (`klassenOf`, `bereicheInKlasse`, `standardKlasse`) — Lernbereiche werden je Klasse nach `nummer` sortiert, auch wenn die Daten im Array unsortiert ankommen.
- **Fachliste** zeigt die Spanne: „Oberschule Sachsen · Klassen 5–10 · 1 Lernbereich · 4 Lernziele".
- Operator bleibt wie gewünscht **im Titel und als Badge**; die Klassenangabe steht auf der Lernzielseite weiterhin im Kopf.
- Zusätzlich: `prefers-reduced-motion` respektiert, Tabs horizontal scrollbar auf schmalen Viewports, `aria-current` für den aktiven Reiter.

**Geprüft:** 16 Routen durchgerendert (Startseite, alle Klassen inkl. ungültiger Werte wie `/99` und `/abc`, Lernziel- und Übungsblockseiten, Nicht-gefunden-Fälle) — keine JS-Fehler, keine `undefined`-Ausgaben. Elf inhaltliche Checks bestanden, u. a. Klassenrückfall auf 7, Leerzustand für Klasse 5, 4 Kacheln in Klasse 7, korrekter Rücklink.

**Was ich für die Befüllung brauche**

Lade bitte das PDF des Original-Lehrplans Informatik Oberschule hoch — idealerweise die vollständige Fassung mit Klasse 5 bis 10 und allen Lernbereichen samt Nummerierung. Ich lese dann alle Lernbereiche aus, prüfe die Einrückungsebenen (Strich = Unterziel, Bullet = Unter-Unterziel) und den führenden Operator gegen die sieben gültigen Werte, und schreibe das Ergebnis ins `FAECHER`-Array.

Zwei Punkte, die ich dabei automatisch mitmache und dir im Prüfbericht ausweise: **IDs bekommen ein Klassenpräfix** (`kl7-lb2-…`), damit gleichnamige Lernbereiche in verschiedenen Klassen nicht kollidieren, und ich stelle einen **Abgleich der Anzahl** Lernbereiche/Lernziele pro Klasse gegen das PDF auf, damit du siehst, ob etwas verloren gegangen ist. Für weitere Fächer (Mathematik, Deutsch …) ist derselbe Lauf dann ein Durchgang.

Der komplette Informatik-Lehrplan ist eingebaut und geprüft — die aktualisierte Seite ist beigefügt.

## Wichtig: zwei Korrekturen am ursprünglichen Prompt

**Informatik beginnt in Sachsen erst in Klasse 7.** Der Lehrplan sagt: „Das Fach Informatik baut auf Kenntnissen und Anwendungserfahrungen der Schüler im Fach Technik/Computer (TC) auf, wobei in den Klassen 7 bis 10 eine systematische, wissenschaftsbezogene informatische Grundlagenbildung vermittelt wird." Die Reiter sind deshalb **Klasse 7–10**, nicht 5–10.

**Der Operator „Beurteilen" fehlt in deiner Operator-Liste.** Der Lehrplan verwendet ihn dreimal (Kl. 9 LB 1 „Beurteilen der Chancen und Risiken…", Kl. 9 Wahlbereich 1, Kl. 10 Wahlbereich 2). In den Grundlagen steht die Paarung „Beurteilen/Sich positionieren". Ich habe ihn als achten Operator aufgenommen — sonst wären diese Lernziele ohne Badge geblieben.

**Was jetzt drin ist**

| Klasse | Pflicht-Lernbereiche | Wahlbereiche | Lernziele | Übungsblöcke |
|---|---|---|---|---|
| 7 | 2 (Informatik im Alltag · Repräsentation von Daten) | 3 | 11 | 61 |
| 8 | 2 (Algorithmen und Programme · Netzwerke in der Informatik) | 3 | 13 | 47 |
| 9 | 2 (Informationen und Daten · Komplexaufgabe zur Algorithmierung) | 3 | 9 | 33 |
| 10 | 2 (Webbasierte Anwendungen · Komplexes Informatikprojekt) | 3 | 7 | 30 |
| **Summe** | **8** | **12** | **40** | **171** |

Dazu: **Zeitrichtwerte** aus dem Lehrplan in der Kopfzeile jedes Lernbereichs („15 Ustd. · 4 Lernziele · 24 Übungsblöcke"), **Wahlbereiche** als eigener Abschnitt mit Trenner „Wahlbereiche auf dieser Klassenstufe" und Kennzeichnung „Wahlbereich 1 · Wahlcharakter", und **kollisionssichere IDs** nach Schema `kl7-lb2-begriffe-informationen-und-daten` bzw. `kl9-wahl1-…`.

## Wie geprüft wurde

Der Datensatz stammt nicht aus einer Abschrift, sondern aus einem Konverter, der jeden Titel gegen den Quelltext prüft: **alle 151 Titel** (Lernbereiche, Lernziele, Unterziele, Unter-Unterziele) wurden nach Normalisierung der Trennstriche wörtlich im .md gefunden — 0 Abweichungen. Anschließend ein Crawl über die fertige Seite: 40/40 Lernzielseiten, 171/171 Übungsblockseiten, genau **ein Testblock pro Lernziel**, keine `undefined`-Ausgaben, 4 Klassen-Tabs je Seite, ungültige Klassenwerte fallen auf Klasse 7 zurück. Zwei Fehler habe ich dabei gefunden und behoben (ein überzähliges Anführungszeichen im HINT-Text, ein doppelt eingefügter Helfer).

## Zwei Annahmen, die du kennen solltest

**Bemerkungen sind nicht übernommen.** Die rechte Spalte des Lehrplans (didaktische Hinweise, Verweise wie „TC, Kl. 5/6, LB 1", „Bildung für nachhaltige Entwicklung") hängt an den Lerninhalten, nicht an den Lernzielen. Sie bleibt bewusst draußen — ich kann sie aber als optionales Feld `bemerkungen` nachziehen und auf der Übungsblockseite anzeigen.

**Die Wahlbereiche sind enthalten.** Streng genommen sind sie „Lernbereiche mit Wahlcharakter" (2 Wochen, fakultativ), keine Pflicht-Lernbereiche. Sie als eigene Sektionen zu zeigen schien mir sinnvoller als sie wegzulassen — sag Bescheid, wenn du sie lieber ausblenden willst.

Lerninhalte und Übungen bleiben wie vereinbart leer; der Platzhaltertext lautet jetzt „Lerninhalte und interaktive Übungen werden ergänzt." Wenn du als nächstes Mathematik, Deutsch oder ein anderes Fach befüllst, ist das mit demselben Konverter ein Durchgang pro Datei.

Das sieht sehr gut aus. Du hast alles richtig erkannt und entschieden. Ich überlege noch, wie ich die Kompetenzen unterbringe. Sie stehen im Lehrplan unter Ziele. Sie heißen für Informatik: Modellieren und Implementieren, Begründen und Bewerten, Strukturieren und Vernetzen, Kommunizieren und Kooperieren und Darstellen und Interpretieren. Ich stelle mir vor, diese Fließtexte oberhalb der Lernziel-Kacheln anzuzeigen. Die Absätze unter den Überschriften sind jeweils klickbar und zeigen eine "Challenge" an, die die Kompetenz prüfen würde. Sie kann auch erstmal leer bleiben. Setze die Idee zunächst in Klasse 7 um, damit ich mir das ansehen kann.

Die Kompetenzen sind für Klasse 7 eingebaut — du kannst es dir ansehen.

## Wie es aussieht

Auf der Fachseite unter den Klassen-Tabs, **oberhalb der Lernbereichs-Kacheln**, steht jetzt ein Block „Kompetenzen" (Eyebrow „Ziele · Klasse 7"). Darin die fünf Kompetenzen als nummerierte Karten: Titel, darunter der vollständige Fließtext aus dem Lehrplan, unten „Challenge öffnen" mit Chevron. Die ganze Karte ist klickbar, nicht nur der Absatz — größere Trefferfläche und am Handy deutlich angenehmer, bei gleicher Wirkung.

Ein Klick führt auf eine eigene Seite („Klasse 7 · Kompetenz 5 von 5"), die den Fließtext noch einmal zeigt und darunter den Bereich **„Challenge zur Kompetenz"** mit drei Platzhalterboxen: *Aufgabe*, *Bearbeitung*, *Rückmeldung*. Das ist dieselbe Machart wie bei den Übungsblöcken, damit sich das Muster durchzieht — und es zeigt gleich, wo die Challenge später hingehört.

Ich habe die eigene Seite statt eines Aufklappens im Absatz gewählt, weil eine echte Challenge Platz braucht (Aufgabenstellung, Eingabe, Auswertung) und weil die App ohnehin jedem Element eine Seite gibt. Wenn du lieber ein Aufklappen direkt auf der Klassenübersicht willst, baue ich das um.

## Datenmodell

Neu ist ein `kompetenzen`-Array am Fach — bewusst mit `klasse`, weil die Texte in Sachsen **pro Klassenstufe** formuliert sind (die Kl.-8-Fassung von „Modellieren und Implementieren" spricht von Algorithmen und Programmierumgebung, nicht von Modellen im Alltag). Deshalb sitzen die Kompetenzen auch unter den Klassen-Tabs und nicht auf Fachebene.

```json
{
  "id": "darstellen-und-interpretieren",
  "klasse": 7,
  "position": 5,
  "titel": "Darstellen und Interpretieren",
  "text": "Die Schüler stellen …\n\nDie Schüler interpretieren …",
  "challenge": null
}
```

`challenge` ist der Haken für später: steht dort `null`, zeigt die Seite die drei Platzhalter; sobald ein Objekt drin ist (Aufgabe, Hinweise, Lösung), rendert dieselbe Seite die echte Challenge. Der doppelte Absatz bei „Darstellen und Interpretieren" bleibt als Absatzumbruch erhalten (zweiter Teil ist im Lehrplan ein eigener Absatz) — nicht zu einem Block zusammengezogen.

## Geprüft

Alle fünf Titel **und** alle fünf Fließtexte wurden gegen den .md-Lehrplan normalisiert verglichen: 10 von 10 wörtlich belegt, keine Abweichung. Dazu 30 Prüfungen im gerenderten Zustand: 5 Karten in korrekter Lehrplan-Reihenfolge und Nummerierung 1–5, Position oberhalb der Lernbereichs-Kacheln, alle fünf Kompetenzseiten mit Rücklink in die richtige Klassenstufe, Klasse 8–10 zeigen noch keinen Block (und bleiben sonst unverändert), unbekannte Kompetenzen und unvollständige Routen landen auf „Nicht gefunden". Regression: 40 Lernzielseiten und 171 Übungsblöcke weiterhin erreichbar, keine doppelten IDs (157 gesamt).

Wenn du willst, ziehe ich die Kompetenztexte für Klasse 8–10 nach — sie stehen im selben .md, das ist ein Durchgang. Und sobald du eine erste Challenge formuliert hast, trage ich sie in `challenge` ein, damit du den fertigen Zustand neben dem Platzhalter siehst.

Der Weg dorthin ist gut machbar — die Informatik-Seite ist im Kern schon mehrfachfähig (FAECHER ist ein Array, die Platzhalter für Mathematik, Deutsch, Englisch, Physik, Biologie stehen bereits drin). Drei Dinge müssen wir aber vorher festlegen, sonst bauen wir 15-mal um.

Was sich ändern muss

1. Inhalt und Darstellung trennen. Informatik allein sind jetzt 75 KB. Mit 15 weiteren Fächern landet man bei schätzungsweise 0,8–1 MB in einer Datei — technisch noch ladbar, aber von Hand nicht mehr pflegbar, und jede Korrektur erzeugt einen riesigen Diff. Mein Vorschlag: ein JSON pro Fach als Quelle, ein Build-Skript erzeugt daraus die fertige, weiterhin selbstständige HTML-Datei. Ausliefern kannst du dann wahlweise eine gemeinsame Seite oder eine pro Fach — beides aus derselben Quelle.

2. Die Extraktion wird ein Werkzeug, kein Einzelfall. Was ich bei Informatik gemacht habe (Struktur aus dem .md, dann jeden Titel gegen die Quelle prüfen), wird ein Skript mit einer kleinen Konfiguration pro Fach. Pro Durchgang bekommst du einen Prüfbericht: Anzahl Lernbereiche/Lernziele/Blöcke je Klasse, nicht belegte Titel, unbekannte Operatoren.

3. Die Vorlage muss gegen ein anders gebautes Fach getestet werden. Informatik ist ein bequemer Fall. Bevor wir 15 Fächer durchziehen, würde ich ein Fach nehmen, das die Struktur herausfordert — sonst entdecken wir die Sonderfälle beim zwölften Fach.

Was pro Fach anders ist als bei Informatik
Tabelle

Das Paket und die gebaute Seite liegen jetzt im Chat (die Arbeitsdateien aus dem Zwischenschritt sind nicht Teil der Lieferung).

Die Englisch-Kompetenzen für Klasse 5/6 sind drin — mit Gliederung, Listen und anklickbarem Kompetenznachweis.

Wie es jetzt aussieht

Auf der Stufenseite stehen drei Karten: Entwickeln sprachlicher Kompetenzen, Entwickeln kultureller Kompetenzen, Entwickeln von Kompetenzen zum Erwerb und Gebrauch einer Fremdsprache. Als Vorschau zeigen sie die Gliederung, nicht einen Fließtext — bei der ersten also „Mündliche kommunikative Fertigkeiten · Schriftliche kommunikative Fertigkeiten · Fähigkeit zur Sprachmittlung · Beherrschen sprachlicher Mittel und Sprachbewusstheit". Das sagt mehr über den Inhalt als ein abgeschnittener Absatz.

Nach dem Klick kommt das vollständige Rahmenwerk: zwei Ebenen (Hauptabschnitt, darunter eingerückte Unterabschnitte mit Leitzlinie), dazwischen die Einleitungssätze („Die Schüler können", „Die Schüler") und die Aufzählungen als Liste. Bei „Entwickeln sprachlicher Kompetenzen" sind das 12 Abschnitte mit 33 Einzelpunkten — von Hörverstehen über Grammatik bis zur Sprachmittlung. Unten wie bei Informatik der Bereich Kompetenznachweis mit Aufgabe, Bearbeitung, Rückmeldung.

Im Datenmodell

Eine Kompetenz kann jetzt statt text das Feld abschnitte tragen — eine geordnete Liste von Blöcken mit ebene: 2 oder 3, optional text und punkte. Das ist bewusst flach gehalten: eine Liste mit Ebenenangabe statt verschachtelter Objekte, weil die Lehrpläne unterschiedlich tief gliedern und man beim Nachtragen nichts umbauen muss. Informatik bleibt unberührt — dort greift weiter der Fließtext, der Renderer entscheidet am Vorhandensein von abschnitte.

Der Build prüft jetzt auch, dass eine Kompetenz irgendeinen Inhalt hat (Text oder Abschnitte), statt blind text zu verlangen.

Geprüft

Alle 85 Bausteine — 3 Kompetenztitel, 16 Abschnittstitel, 16 Einleitungssätze, 50 Aufzählungspunkte — wurden gegen den Lehrplan normalisiert verglichen: vollständig belegt, keine Abweichung. Beim ersten Durchlauf fiel ein Treffer durch, weil der Lehrplan die Überschrift als „Hör-/⏎Sehverstehen" umbricht; die Normalisierung berücksichtigt das jetzt.

Dazu 15 Prüfungen im gerenderten Zustand: 3 Karten in Lehrplan-Reihenfolge, Vorschau mit Gliederung, korrekte Links, Detailseite mit 12 Abschnitten, 8 Unterabschnitten und 33 Listeneinträgen, drei Nachweis-Boxen. Und die Gegenprobe: alle 236 Informatik-Seiten rendern unverändert — der Umbau hat den Bestand nicht angefasst.

Noch offen

Die Ziele der anderen drei Stufen (HS 7–9, RS 7/8, RS 9/10) sind noch nicht erfasst — dort erscheint der Kompetenzblock weiterhin nicht. Sie stehen im selben .md und folgen im nächsten Schritt, zusammen mit den Lernzielen. Wenn du willst, mache ich mit den Lernzielen von Klasse 5/6 weiter, weil die Seite dort gerade noch „Lernziele folgen" zeigt.

Klasse 5/6 ist jetzt vollständig: 60 Lernziele in 15 Lernbereichen, dazu 33 Lerninhalte.

Eine Entscheidung, die ich getroffen habe

Ich hatte angekündigt, die Lerninhalte leer zu lassen — das habe ich geändert, weil es sonst kaputt aussieht. Viele Lernziele im Englisch-Lehrplan enden auf „zu" oder „in", weil die Objekte in der zweiten Spalte stehen:

Kennen und Beherrschen sprachlicher Mittel zu – Wohnort – Haus/Wohnung – Einrichtung – Gebrauchsgegenständen

Ohne die Lerninhalte stünde auf der Kachel nur „Kennen und Beherrschen sprachlicher Mittel zu" — grammatisch ein Fragment. Mit ihnen liest es sich als das, was es ist: eine Überschrift mit ihren Gegenständen. Die Lerninhalte erscheinen als eingerückte Blöcke, genau wie die Unterziele in Informatik. Falls du sie doch wegnehmen willst, ist das ein Schalter in den Daten.

Was drin ist

Zehn Pflicht-Lernbereiche mit 54 Lernzielen und fünf Wahlbereiche mit 6 — von „Einblick gewinnen in Familienleben englischsprachiger Länder" bis „Gestalten von bi- und multilateralem Austausch". Zwei Dinge, die beim Lesen auffallen:

Zusammengesetzte Operatoren kommen häufig vor („Kennen und Beherrschen"). Ich habe sie als eigenen Operator in die Liste aufgenommen, statt sie auf „Kennen" zu verkürzen — sonst hätten 20 Lernziele ein falsches Badge.
Ein Block enthielt zwei Lernziele („Anwenden sprachlicher Mittel zum Darstellen des eigenen Alltages / Übertragen auf andere Personen"). Die sind jetzt getrennt, wie es der Lehrplan meint.
Geprüft

109 Textteile gegen den Quelltext: alle 60 Titel und 33 Lerninhalte, dazu die zusammengesetzten Titel in ihren zwei Teilen getrennt. Zwei Abweichungen gab es zunächst — „Vorstellungs-⏎und" und „Feiern/ Feste" — beides Zeilenumbruch-Artefakte der .md, die die Prüfung jetzt korrekt behandelt.

Im gerenderten Zustand: 60 Kacheln in Klasse 5/6, keine Leerzustände mehr, 60 vollständige Lernzielseiten, Beispielseite mit Überblick + 3 Lerninhalten + Test = 5 Blöcke. Und die Gegenprobe: alle 236 Informatik-Seiten rendern unverändert.

Nächster Schritt

Offen sind die drei übrigen Stufen: HS 7–9, RS 7/8, RS 9/10 — jeweils Lernziele und Ziele, die dort noch als Gerüst markiert sind. Ich würde jetzt HS 7–9 angehen (10 Lernbereiche, längere Lernzieltexte als in 5/6, weil dort auch „Die Schüler können"-Formulierungen stehen), danach die beiden RS-Blöcke.

[...]

weiter

**Biologie Klasse 8 ist fertig: 12 Lernziele in Pflicht- und Wahlbereichen, 4 Kompetenzen.** Biologie steht bei 66 Lernzielen.

## Verteilung

| Lernbereich | Ustd. | Lernziele |
|---|---|---|
| Bau und Funktionen des menschlichen Körpers | 25 | 9 |
| Wahlbereich: Gesunderhaltung der Haut | – | 1 |
| Wahlbereich: Gesunderhaltung von Skelett und Muskulatur | – | 1 |
| Wahlbereich: Bewältigen von Stress | – | 1 |

## Was Klasse 8 kennzeichnet

**Klasse 8 springt von den Organsystemen zu den Steuerungssystemen.** Nach Stütz- und Bewegungssystem, Haut und Ausscheidung folgt der eigentliche Schwerpunkt: Sinnesorgane, Nervensystem, Hormonsystem. Der Lehrplan nennt das Ziel ausdrücklich „Organe und Organsysteme der **Informationsaufnahme und -verarbeitung**".

**Das Auge wird zum Modellfall:** Bau, Funktionsweise, Sehfehler, Akkommodation und Adaptation im Schülerexperiment. Das Ohr steht nur als Differenzierung daneben — auch hier wieder die Abstufung zwischen Pflicht und Vertiefung.

**Drogenprävention ist verbindliches Lernziel, nicht Beiwerk:** „Beurteilen von Verhaltensweisen zum Schutz und zur Erhaltung der Gesundheit" mit dem Unterpunkt „Nervensystem – Drogenmissbrauch, Suchtverhalten", dazu Verweise auf Jugendschutzgesetz, Gesundheitsamt und Drogenberatungsstelle.

**Zum ersten Mal geht es um Modelle:** Im Ziel 4 heißt es, die Schüler „vergleichen Organmodelle mit der Wirklichkeit und können Vorzüge und Grenzen von Modellen darstellen". Das ist Wissenschaftsmethodik — in keinem anderen Fach des Projekts steht das so explizit.

## Zwei Entscheidungen bei der Quellenlage

**Ein Lerninhalt ohne eigenen Kasten:** Im Wahlbereich „Gesunderhaltung von Skelett und Muskulatur" steht „Übungen zum Ausgleich sitzender Tätigkeiten, Gestaltung von Computerarbeitsplätzen" außerhalb des Ziel-Kastens. Ich habe ihn als Lerninhalt zum darüberstehenden Ziel geführt, weil er sachlich dazugehört — ein eigenes Lernziel ohne Operator hätte ich sonst erfinden müssen.

**Der Registertitel weicht in einem Buchstaben ab:** Klasse 7 heißt „Bau und Funktion des menschlichen Körpers", Klasse 8 „Bau und Funktion**en**". Das ist kein Fehler meinerseits, sondern steht so im Inhaltsverzeichnis — und erklärt, warum die beiden Stufen trotz gleichem Zeitrichtwert unterschiedliche Titel tragen.

## Geprüft

38 Textteile gegen die Quelle, alle belegt. Klassen 5 bis 8: je 4 Kompetenzen, keine leeren Bereiche, eindeutige IDs, alle Detailseiten rendern.

Regression gegen den gesicherten Vorstand: **Informatik, Deutsch, Mathematik und Biologie Klasse 7 unverändert.**

## Stand

| Fach | Stufen | Lernziele |
|---|---|---|
| Informatik · Englisch · Deutsch · Geographie · Geschichte · Mathematik | vollständig | 952 |
| Biologie | 4 von 6 | 66 |
| **gesamt** | | **1018** |

Offen: Biologie 9 (Ökologie, Genetik) und Biologie 10 (Genetik, Evolution, Globalisierung) — dann fehlt nur noch **Physik**.

weiter

**Biologie Klasse 9 ist fertig: 13 Lernziele in allen fünf Lernbereichen, 4 Kompetenzen.** Biologie steht bei 79 Lernzielen.

## Verteilung

| Lernbereich | Ustd. | Lernziele |
|---|---|---|
| Grundlagen der Ökologie | 13 | 6 |
| Grundlagen der Genetik | 12 | 4 |
| Wahlbereich: Lernen am Computer | – | 1 |
| Wahlbereich: Biologie in den Medien | – | 1 |
| Wahlbereich: Pflanzen und Tiere eines Ökosystems | – | 1 |

## Was Klasse 9 kennzeichnet

**Zwei neue Großgebiete in einer Stufe — und beide bringen eine neue Ebene des Lebendigen.** Ökologie (Wechselwirkungen im Ökosystem Wald) und Genetik (Zellebene, DNA, Mutation). Der Lehrplan formuliert das selbst: „Mit den molekularbiologischen Inhalten erschließen sich die Schüler eine weitere Ebene des Lebendigen."

**Das fünfte Erschließungsfeld wird geschlossen:** Nach Vielfalt, Bau und Funktion, Angepasstheit, Fortpflanzung (Klasse 5), Information (Klasse 6/8) kommt in Klasse 9 „Wechselwirkungen" hinzu — beim Ökosystem Wald. Damit sind alle fünf Basiskonzepte eingeführt.

**Klasse 9 ist die erste Stufe mit echter Bioethik:** „Sich zu Anwendungen genetischer Kenntnisse positionieren" — Züchtung, Humangenetik, genetisch bedingte Krankheiten im Vergleich zu Infektionskrankheiten. Dazu im Ziel 3 die Formulierung, dass die Schüler „bioethische Sachverhalte aus verschiedenen Perspektiven" beschreiben und beurteilen.

**Der Wahlbereich „Biologie in den Medien" ist einmalig im ganzen Projekt:** ein Lernziel, das ausschließlich Medienkritik an biologischen Themen verlangt — biotechnologische Verfahren, Forschungsergebnisse, Arbeit von Umweltschutzorganisationen.

## Ein Tippfehler der Quelle, den ich übernommen habe

Im Ökologie-Bereich heißt das fünfte Lernziel „Sich zu Eingriffen des Menschen und deren Auswirkungen auf das **Ökosysteme** Wald positionieren" — grammatisch falsch, aber so gedruckt. Ich habe es nicht zu „Ökosystem" korrigiert; die Quellenprüfung hätte eine Änderung ohnehin abgelehnt.

## Geprüft

35 Textteile gegen die Quelle, alle belegt. Klassen 5 bis 9: je 4 Kompetenzen, keine leeren Bereiche, eindeutige IDs, alle Detailseiten rendern.

Regression gegen den gesicherten Vorstand: **Informatik, Deutsch, Mathematik und Biologie Klasse 8 unverändert.**

## Stand

| Fach | Stufen | Lernziele |
|---|---|---|
| Informatik · Englisch · Deutsch · Geographie · Geschichte · Mathematik | vollständig | 952 |
| Biologie | 5 von 6 | 79 |
| **gesamt** | | **1031** |

Bleibt **Biologie Klasse 10** (Genetik, Grundlagen der Evolution, Biologische Probleme der Globalisierung, drei Wahlbereiche) — danach ist Biologie vollständig. Und dann fehlt als letztes Fach nur noch **Physik**.

weiter

**Biologie ist vollständig. Klasse 10 ist fertig: 16 Lernziele in allen sechs Bereichen, 4 Kompetenzen.** Biologie steht bei **95 Lernzielen** — alle sechs Stufen ohne Lücke.

## Verteilung der letzten Stufe

| Lernbereich | Ustd. | Lernziele |
|---|---|---|
| Genetik | 12 | 4 |
| Grundlagen der Evolution | 15 | 5 |
| Biologische Probleme der Globalisierung | 13 | 4 |
| Wahlbereich: Nachbilden von Fossilien | – | 1 |
| Wahlbereich: Lernen am Computer I | – | 1 |
| Wahlbereich: Lernen am Computer II | – | 1 |

## Was Klasse 10 kennzeichnet

**Klasse 10 schließt zwei große Erzählstränge ab.** Genetik: von den Mendelschen Regeln über Blutgruppen und Geschlechtsvererbung bis zur Gentechnik. Evolution: Darwin und Lamarck, Fossilien als Belege, homologe und rudimentäre Organe, der Übergang vom Wasser zum Land, die Etappen der Menschwerdung.

**Ein Satz mit politischer Dimension:** Im Bereich zur Evolution des Menschen steht „**Antirassismus als Gebot des Humanismus**" — zusammen mit dem Hinweis, dass alle Menschen überwiegend genetisch gemeinsam sind („Artzugehörigkeit"). Das ist im Lehrplan als Bemerkung geführt, nicht als Lernziel; ich habe es deshalb nicht als Kachel aufgenommen, sondern nenne es hier, weil es inhaltlich bemerkenswert ist.

**Der Globalisierungsbereich ist der einzige mit drei Beurteilungszielen:** Folgen des Klimawandels, Ausbreitung von Krankheiten (Massentourismus, Seuchen, WHO), Chancen und Risiken biologischer Forschung. Dazu das einzige Berufsorientierungsziel des Faches: „Einblick in Berufsbilder mit dem Grundlagenschwerpunkt Biologie".

**Ein Ziel sichert die Methodenkompetenz ab:** „Beherrschen biologischer Arbeitstechniken" mit sechs Lerninhalten — Frischpräparate, Mikroskopieren, Experimentieren und Protokollieren, Bestimmen, Diagrammarbeit, Arbeit mit Erschließungsfeldern. Das ist die Summe aller Techniken aus sechs Jahren.

## Zwei Stellen, an denen ich einordnen musste

**Ein Lernziel ohne Operator:** Im Evolutionsbereich steht „Übereinstimmungen in Bau und Funktionen von Organen als Hinweis auf stammesgeschichtliche Verwandtschaft" ohne vorangestelltes Verb. Ich habe es unter „Kennen" eingeordnet — der Sache nach geht es um das Erkennen von Homologien.

**Ein Grammatikfehler der Quelle:** „Beurteilen menschlicher Verhaltensweisen hinsichtlich der Ausbreitung von Krankheiten" (Genitiv statt Akkusativ) — so gedruckt, so übernommen.

## Geprüft

40 Textteile gegen die Quelle, alle belegt. **Alle sechs Biologie-Stufen** in einem Durchlauf: 95 Lernziele, je 4 Kompetenzen, keine leeren Bereiche, eindeutige IDs, alle Detailseiten rendern.

Regression: **Informatik, Deutsch, Mathematik und Biologie Klasse 9 unverändert.**

## Gesamtstand

| Fach | Stufen | Lernziele | Kompetenzen |
|---|---|---|---|
| Informatik | 4 | 40 | 20 |
| Englisch | 4 | 244 | 12 |
| Deutsch | 9 | 274 | 36 |
| Geographie | 6 | 116 | 24 |
| Geschichte | 6 | 84 | 30 |
| Mathematik | 9 | 194 | 45 |
| Biologie | 6 | 95 | 24 |
| **gesamt** | **44** | **1047** | **191** |

**Sieben von acht Fächern sind vollständig.** Es fehlt nur noch **Physik** — das letzte Platzhalter-Fach im Register.

Okay. Prima. Bis hier her erstmal. Tatsächlich fehlen neben Physik noch weitere Fächer der Oberschule, z.B. Chemie, TC, WTH, GK, Kunst, Musik und Sport und weitere ... Erläutere mir nun aber erstmal in einfachen Wortgruppen dein Vorgehen beim Einpflegen der Lehrpläne. Start ist die vorhandene HTML und der jeweilige Lehrplan als md. Was genau passiert dann Schritt für Schritt?

Gern — hier die Kette, wie sie bei jedem Fach abläuft. Kurz gesagt: **Quelle lesen → Struktur anlegen → Inhalte aufteilen → gegen die Quelle prüfen → bauen → testen → ausliefern.**

## Der Ablauf in elf Schritten

1. **Lehrplan ablegen.** Die `.md`-Datei liegt neben der bestehenden HTML und den Falldaten im Arbeitsverzeichnis.
2. **Grobe Struktur herauslesen.** Inhaltsverzeichnis und Übersicht der Lernbereiche: Welche Klassenstufen, welche Lernbereiche, welche Zeitrichtwerte.
3. **Gerüst anlegen.** Das Fach kommt ins Register, alle Lernbereiche werden mit Titel und Stundenzahl angelegt — **noch ohne Lernziele**. Die Seite zeigt dort „Lernziele folgen".
4. **Ziele je Klassenstufe übernehmen.** Die vier bis fünf fachlichen Ziele werden wörtlich hinterlegt, mit ihren Absätzen. Sie erscheinen als „Kompetenzen" über den Lernbereichen.
5. **Lernbereich für Lernbereich lesen.** Pro Kapitel: Ziel-Kästen, Stichpunkte darunter, dazu die Randspalte mit Bemerkungen und Verweisen.
6. **Aufteilen.** Ziel-Titel = Operator plus Objekt. Die Stichpunkte werden Lerninhalte („Unterziele"). Randspalten-Notizen werden nicht übernommen.
7. **Unvollständige Titel ergänzen.** Steht im Ziel nur „… auf das" und das Objekt kommt als Stichpunkt, wandert der erste Stichpunkt in den Titel.
8. **IDs erzeugen.** Schema Fach-Klasse-Bereich-Nummer, dann ein Kürzel aus dem Titel, bei 60 Zeichen an der Wortgrenze abgeschnitten, bei Dopplung eine laufende Nummer.
9. **Quellenprüfung.** Jeder übernommene Textteil muss sich im `.md` wiederfinden lassen — mit Normalisierung für Silbentrennung, Bindestriche und Zitate. Was nicht belegt ist, bricht den Lauf ab.
10. **Bauen.** Das Build-Skript prüft die Datenstruktur und schreibt die HTML mit allen Daten fest eingebettet. Bei Fehlern schreibt es nichts.
11. **Testen und ausliefern.** Rendertest im Browser-Modell: Kachelzahl, Kompetenzen, eindeutige IDs, jede Detailseite öffnet sich, keine leeren Bereiche. Dazu ein Vergleich gegen die Vorversion, damit nichts anderes verrutscht. Dann HTML und Zip.

## Wo ich entscheide und wo nicht

| Fall | Was ich tue |
|---|---|
| Tippfehler in der Quelle | stehen lassen, nicht glätten |
| Titel grammatisch falsch | stehen lassen |
| Titel unvollständig | mit erstem Stichpunkt ergänzen |
| Formel im Text zerstört | Titel kürzen, nicht rekonstruieren |
| Ziel ohne Operator | einordnen und offenlegen |
| Inhalt unklar zuständig | lieber leer lassen und melden |

## Wo es typischerweise hakt

- **Zweispaltige Tabellen.** Die Umwandlung löst sie auf: Ziel, Inhalt und Bemerkung landen im selben Block, Randspalten-Überschriften oft *nach* den Stichpunkten.
- **Zeilenumbrüche mitten im Wort.** „Kommunikationsfähig-keit" — ohne Sonderbehandlung wird daraus ein abgeschnittener Absatz.
- **Bedeutungstragende Bindestriche.** „Seiten-Winkel-Relation" muss den Bindestrich behalten, „Be-deutung" nicht. Beides im selben Satz.
- **Gleichnamige Titel.** Derselbe Titel in mehreren Bereichen einer Stufe braucht unterschiedliche IDs.

## Was am Ende in der HTML steckt

Die HTML ist kein Textdokument, sondern eine Anwendung mit eingebetteten Falldaten: pro Fach eine JSON-Struktur aus Stufen, Lernbereichen, Lernzielen, Lerninhalten und Kompetenzen. Deshalb kostet ein neues Fach keinen neuen Code — nur neue Daten und denselben Prüflauf.

Schreibe ein skill.md für diesen Ablauf.

**SKILL.md ist fertig** — als eigenständige Anleitung, die den Ablauf von der `.md`-Quelle bis zur ausgelieferten HTML beschreibt.

## Aufbau der Datei

- **Frontmatter** mit Name und einer Beschreibung, die als Auslöser formuliert ist: greift bei „weiter", „mach weiter", „nächstes Fach", „Klasse 8 einpflegen", aber auch bei Korrekturen an bereits eingepflegten Inhalten.
- **Voraussetzungen** — Verzeichnis prüfen, Zip entpacken, Dateien benennen.
- **Zwölf Arbeitsschritte** — vom Sichern des Vorstands über das Gerüst, die Aufteilung, die ID-Vergabe, die Quellenprüfung bis Bau, Test und Auslieferung. Der Schritt „Vorstand sichern" steht bewusst an erster Stelle; genau dort ist mir der Fehler passiert, den du beim Geometrie-Durchlauf gesehen hast.
- **Prüfcode zum Kopieren** — die Normalisierungsfunktion mit allen Varianten, inklusive der fünften, die Bindestrich und Silbentrennung im selben Satz behandelt.
- **Regeln** — Quellentreue, nichts erfinden, Formeln nicht rekonstruieren, eine Klassenstufe pro Durchgang, Eigenmächtigkeiten benennen.
- **Datenmodell** und Operatorenliste.
- **Fehlertabelle** — Symptom und Ursache, unter anderem der abgeschnittene Kompetenztext und der Regressionstest, der die Datei mit sich selbst vergleicht.

## Zwei Punkte, die ich bewusst aufgenommen habe

**Der Umbruch-Fehler steht als erstes Symptom in der Tabelle.** Genau der Fall, den du in Geographie gefunden hast — umbrochene Überschrift bleibt als erster Absatz im Text, die Vorschau zeigt nur Absatz 1. Die Anleitung erkennt ihn jetzt, statt ihn erneut zu produzieren.

**Die Prüfregel „nicht wegerklären"** steht unter den Regeln, weil es bei Mathematik und Biologie mehrere Stellen gab, an denen ich eine Quelleigenheit erst durch die abgebrochene Prüfung bemerkt habe.

Wenn du willst, lege ich die Datei zusätzlich als Skill in deine Bibliothek — dann steht sie in jeder Sitzung zur Verfügung und nicht nur als Datei. Sag Bescheid, dann speichere ich sie unter dem Handle `lehrplan-einpflegen`.

Schreibe die Anweisungen für einen KI-Agenten, der diese Aufgabe übernimmt. Er bekommt die md-Dateien der Lehrpläne und pflegt sie in die Struktur ein. Teile neben den Anweisungen auch mit, welche weiteren Dateien der Agent im Kontext haben muss und stelle sie zur Verfügung.

**Das Agenten-Paket ist geschnürt.** Zwei Dokumente plus ein Zip mit allem, was der Agent im Kontext braucht.

## Die Anweisungen

`ANWEISUNGEN.md` ist als Systemanweisung geschrieben — Rolle, Eingang, Ausgang, harte Regeln. Der Kern:

- **Ein Durchgang = eine Klassenstufe.** Lesen, prüfen, bauen, testen, berichten, dann die nächste.
- **Zwölf Schritte**, beginnend mit dem Sichern des Vorstands — genau der Punkt, an dem ohne Sicherung der Regressionstest wertlos wird.
- **Quellentreue vor Glättung**, mit den konkreten Tippfehlern aus dem Bestand als Beispielen („Besp iele", „auf das Ökosysteme Wald"). Ein Agent, der diese Beispiele kennt, korrigiert nicht versehentlich.
- **Prüfcode zum Kopieren**, inklusive der fünften Normalisierung für Sätze, die Silbentrennung und bedeutungstragenden Bindestrich mischen.
- **Fehlertabelle** mit sechs Symptomen, darunter der abgeschnittene Kompetenztext und der selbstvergleichende Regressionstest.
- **Berichtsformat** in sieben Punkten, damit Ergebnisse vergleichbar bleiben.

## Die Kontextdateien

Die Anweisung nennt neun Dateien und wann jede zu laden ist — nicht alle auf einmal:

| Datei | Zweck | Wann |
|---|---|---|
| `SKILL.md` | Arbeitsschritte, Prüfcode, Fallen | zu Beginn jedes Durchgangs |
| `pipeline/build.py` | Schema und Validierung | einmal, vor dem ersten Bau |
| `pipeline/faecher.json` | Fachregister | beim Anlegen eines Fachs |
| `pipeline/template/shell.html` | Routen, Tabs, Kacheln | bei Rendering-Fragen |
| `pipeline/data/<fach>.json` | vorhandene Inhalte | vor jeder Ergänzung |
| `data/geographie.json` | Referenzbeispiel: 4 Kompetenzen, Wahlbereiche | beim ersten Schema-Kontakt |
| `data/mathematik.json` | Referenzbeispiel: getrennte Bildungsgänge | bei Fächern mit Stufensplit |
| `lp_os_<fach>_<jahr>.md` | Quelle | kapitelweise, nie komplett |

Die Lehrplan-Markdowns selbst sind nicht enthalten; die bekommt der Agent mit dem jeweiligen Auftrag, so wie du sie mir gegeben hast.

## Was im Zip steckt

```
lehrplan-agent/
├── ANWEISUNGEN.md          Systemanweisung für den Agenten
├── SKILL.md                Arbeitsschritte und Prüfregeln
└── pipeline/
    ├── build.py            Bau und Validierung
    ├── faecher.json        Register mit 8 Fächern
    ├── template/shell.html Darstellung
    └── data/               7 Fachdateien, 1.047 Lernziele
        ├── biologie.json       95 Lernziele, 35 Bereiche
        ├── deutsch.json       274, 78
        ├── englisch.json      244, 60
        ├── geographie.json    116, 45
        ├── geschichte.json     84, 32
        ├── informatik.json     40, 20
        └── mathematik.json    194, 67
```

**Die Daten sind der eigentliche Wert des Pakets.** Ohne sie müsste der Agent die sieben bereits eingepflegten Fächer neu erfinden — mit ihnen erweitert er nur. Die Lehrplan-Markdowns selbst sind nicht enthalten; die bekommt der Agent mit dem jeweiligen Auftrag, so wie du sie mir gegeben hast.

## Zwei Punkte zum Betrieb

**Der Agent braucht ein Dateisystem, nicht nur Chat.** Die Quellenprüfung ist ein Skript, das die `.md` gegen die eigenen Textteile hält; ohne Shell ist der Ablauf nicht reproduzierbar. In einer Umgebung ohne Dateizugriff würde ich die Anweisungen auf „prüfe jeden Textteil per Suche in der Quelle" reduzieren — langsamer und fehleranfälliger.

**Das Paket enthält den Stand von heute.** Wenn Physik, Chemie oder Sport hinzukommen, wächst `faecher.json` und `data/` mit; die Anweisungen bleiben gültig, solange das Schema gleich bleibt.
