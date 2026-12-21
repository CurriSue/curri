#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baut die Lernpfad-Seite aus dem Fächer-Register und den Fachdaten.

Aufruf:  python3 build.py

Quellen:
  faecher.json          Reihenfolge, Titel, Icon, Status der Fächer
  data/<fach-id>.json   klassen, kompetenzen, lernbereiche eines Faches
  template/shell.html   HTML + CSS + JS, enthält den Marker /*__FAECHER__*/

Ziel:
  dist/lernpfad.html    fertige, eigenständige Seite

Das Skript prüft die Daten und bricht bei strukturellen Fehlern ab, damit
kein unvollständiger Datensatz in die Auslieferung gerät.
"""
import io
import json
import os
import sys

BASIS = os.path.dirname(os.path.abspath(__file__))
REGISTER = os.path.join(BASIS, "faecher.json")
DATEN = os.path.join(BASIS, "data")
VORLAGE = os.path.join(BASIS, "template", "shell.html")
ZIEL = os.path.join(BASIS, "dist", "lernpfad.html")
MARKER = "/*__FAECHER__*/[]"

# Operatoren des sächsischen Lehrplans (Grundlagenteil).
OPERATOREN = [
    "Kennen und Beherrschen",
    "Einblick gewinnen",
    "Kennen",
    "Berechnen",
    "Beurteilen",
    "Sich positionieren",
    "Beherrschen",
    "Übertragen",
    "Anwenden",
    "Gestalten",
]


def lies(pfad):
    with io.open(pfad, encoding="utf-8") as datei:
        return json.load(datei)


def blockzahl(lernziel):
    """Übungsblöcke je Lernziel: Überblick + Unterziele + Test."""
    anzahl = 2 + len(lernziel.get("unterziele", []))
    for unterziel in lernziel.get("unterziele", []):
        anzahl += len(unterziel.get("unterunterziele", []))
    return anzahl


def pruefe_fach(fach, daten, fehler, warnungen, ids):
    """Struktur eines Faches prüfen und Kennzahlen zurückgeben."""
    name = fach.get("titel", fach.get("id", "?"))

    if not isinstance(daten.get("lernbereiche"), list):
        fehler.append("%s: 'lernbereiche' fehlt oder ist keine Liste" % name)
        return None

    klassen = []
    for stufe in daten.get("stufen", []):
        for klasse in stufe.get("klassen", []):
            if klasse not in klassen:
                klassen.append(klasse)
    klassen.sort()

    ziele = 0
    bloecke = 0
    gesehen = {}

    for bereich in daten["lernbereiche"]:
        bname = bereich.get("titel", "?")
        for feld in ("nummer", "stufe", "titel"):
            if bereich.get(feld) in (None, ""):
                fehler.append("%s / Lernbereich %r: '%s' fehlt" % (name, bname, feld))
        schluessel = (bereich.get("stufe"), bereich.get("nummer"), bool(bereich.get("wahl")))
        if schluessel in gesehen:
            fehler.append("%s: Klasse %s, Lernbereich %s doppelt" % (
                name, bereich.get("stufe"), bereich.get("nummer")))
        gesehen[schluessel] = True

        if not isinstance(bereich.get("lernziele"), list):
            fehler.append("%s / %s: 'lernziele' fehlt" % (name, bname))
            continue
        if not bereich["lernziele"]:
            warnungen.append("%s / %s: keine Lernziele" % (name, bname))

        for ziel in bereich["lernziele"]:
            zname = ziel.get("titel", "?")
            if not ziel.get("id"):
                fehler.append("%s / %s: Lernziel ohne id (%s)" % (name, bname, zname))
            if not isinstance(ziel.get("unterziele"), list):
                fehler.append("%s / %s: 'unterziele' fehlt" % (name, zname))
            if ziel.get("operator") not in OPERATOREN:
                warnungen.append("%s / %s: Operator %r nicht in der Liste" % (
                    name, zname, ziel.get("operator")))

            for kennung in [ziel.get("id")] + [
                u.get("id") for u in ziel.get("unterziele", [])
            ] + [
                uu.get("id")
                for u in ziel.get("unterziele", [])
                for uu in u.get("unterunterziele", [])
            ]:
                if not kennung:
                    continue
                if kennung in ids:
                    fehler.append("ID doppelt: %s (in %s)" % (kennung, name))
                ids[kennung] = True

            ziele += 1
            bloecke += blockzahl(ziel)

    for kompetenz in daten.get("kompetenzen", []):
        for feld in ("id", "stufe", "position", "titel"):
            if kompetenz.get(feld) in (None, ""):
                fehler.append("%s: Kompetenz ohne '%s'" % (name, feld))
        if not kompetenz.get("text") and not kompetenz.get("abschnitte"):
            fehler.append("%s: Kompetenz %r ohne Inhalt (text oder abschnitte)" % (
                name, kompetenz.get("titel")))
        stufen_ids = [stufe.get("id") for stufe in daten.get("stufen", [])]
        if kompetenz.get("stufe") and stufen_ids and kompetenz["stufe"] not in stufen_ids:
            warnungen.append("%s: Kompetenz in Stufe %r, die es nicht gibt" % (
                name, kompetenz["stufe"]))

    return {
        "klassen": klassen,
        "pflicht": sum(1 for b in daten["lernbereiche"] if not b.get("wahl")),
        "wahl": sum(1 for b in daten["lernbereiche"] if b.get("wahl")),
        "ziele": ziele,
        "bloecke": bloecke,
        "kompetenzen": len(daten.get("kompetenzen", [])),
    }


def js_array(faecher):
    text = json.dumps(faecher, ensure_ascii=False, indent=2)
    return "\n".join("  " + zeile for zeile in text.split("\n"))


def main():
    register = lies(REGISTER)
    if not isinstance(register, list):
        sys.exit("faecher.json muss eine Liste sein.")

    fehler, warnungen, ids = [], [], {}
    faecher, bericht = [], []

    for eintrag in register:
        for feld in ("id", "titel", "icon"):
            if not eintrag.get(feld):
                fehler.append("Register-Eintrag ohne '%s': %r" % (feld, eintrag))
        if eintrag["id"] in [f["id"] for f in faecher]:
            fehler.append("Fach doppelt im Register: %s" % eintrag["id"])
            continue

        fach = {
            "id": eintrag["id"],
            "titel": eintrag["titel"],
            "schulart": eintrag.get("schulart", "Oberschule Sachsen"),
            "icon": eintrag["icon"],
            "verfuegbar": False,
            "lernbereiche": [],
        }

        pfad = os.path.join(DATEN, eintrag["id"] + ".json")
        if os.path.exists(pfad):
            daten = lies(pfad)
            kennzahlen = pruefe_fach(eintrag, daten, fehler, warnungen, ids)
            fach["verfuegbar"] = True
            for feld in ("stufen", "kompetenzen", "lernbereiche"):
                if feld in daten:
                    fach[feld] = daten[feld]
            bericht.append((eintrag["titel"], kennzahlen))
        else:
            bericht.append((eintrag["titel"], None))

        faecher.append(fach)

    # ---------------------------------------------------------------- Bericht
    print("Fach                     Klassen    P+W  Lernziele  Bloecke  Kompetenzen")
    for titel, k in bericht:
        if k is None:
            print("%-24s %7s  %8s  %9s  %7s  %11s" % (titel, "-", "-", "-", "-", "folgt"))
            continue
        spanne = ("%s-%s" % (k["klassen"][0], k["klassen"][-1])) if k["klassen"] else "-"
        print("%-24s %7s  %6s  %9d  %7d  %11d" % (
            titel, spanne, "%d+%d" % (k["pflicht"], k["wahl"]), k["ziele"], k["bloecke"], k["kompetenzen"]))

    gruppen = {}
    for warnung in warnungen:
        fach_name, _, text = warnung.partition(": ")
        gruppen.setdefault(text, []).append(fach_name)
    for text, namen in gruppen.items():
        if len(namen) > 3:
            print("HINWEIS  %s: %dx" % (text, len(namen)))
        else:
            for fach_name in namen:
                print("HINWEIS  %s: %s" % (fach_name, text))
    for problem in fehler:
        print("FEHLER   " + problem)

    if fehler:
        sys.exit("\n%d Fehler - es wurde nichts geschrieben." % len(fehler))

    # ---------------------------------------------------------------- Ausgabe
    with io.open(VORLAGE, encoding="utf-8") as datei:
        vorlage = datei.read()
    if vorlage.count(MARKER) != 1:
        sys.exit("Marker %s muss genau einmal in der Vorlage stehen." % MARKER)

    html = vorlage.replace(MARKER, js_array(faecher))
    if not os.path.isdir(os.path.dirname(ZIEL)):
        os.makedirs(os.path.dirname(ZIEL))
    with io.open(ZIEL, "w", encoding="utf-8") as datei:
        datei.write(html)

    print("\nGeschrieben: %s (%d KB, %d Fächer, %d mit Inhalten)" % (
        os.path.relpath(ZIEL, BASIS),
        len(html.encode("utf-8")) // 1024,
        len(faecher),
        sum(1 for f in faecher if f["verfuegbar"]),
    ))


if __name__ == "__main__":
    main()
