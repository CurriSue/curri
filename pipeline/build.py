#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baut die Lernpfad-Seite aus dem Fächer-Register und den Fachdaten.

Aufruf:  python3 build.py

Quellen:
  faecher.json          Reihenfolge, Titel, Schulart, Bereich, Icon der Fächer
  data/<fach-id>.json   klassen, kompetenzen, lernbereiche eines Faches
  template/shell.html   HTML + CSS + JS, enthält den Marker /*__FAECHER__*/

Ziel:
  dist/lernpfad.html           Seite mit Fächer-Register, ohne Fachinhalte
  dist/data/<fach>.js          Fachdaten, werden beim Öffnen eines Fachs nachgeladen
  dist/data/index.js           ID-Index für Deep-Links (#/ziel, #/uebung, #/kompetenz)
  dist/lernpfad.zip            HTML plus data/-Ordner zum Ausliefern
  dist/lernpfad-standalone.html  Eigenständige Einzeldatei mit allen Daten eingebettet

Das Skript prüft die Daten und bricht bei strukturellen Fehlern ab, damit
kein unvollständiger Datensatz in die Auslieferung gerät.
"""
import io
import json
import os
import re
import sys
import zipfile

BASIS = os.path.dirname(os.path.abspath(__file__))
REGISTER = os.path.join(BASIS, "faecher.json")
DATEN = os.path.join(BASIS, "data")
VORLAGE = os.path.join(BASIS, "template", "shell.html")
DIST = os.path.join(BASIS, "dist")
DATEN_OUT = os.path.join(DIST, "data")
ZIEL = os.path.join(DIST, "lernpfad.html")
ZIP_ZIEL = os.path.join(DIST, "lernpfad.zip")
STANDALONE_ZIEL = os.path.join(DIST, "lernpfad-standalone.html")
MARKER = "/*__FAECHER__*/[]"
APP_MARKER = '<div id="app"></div>'

# Operatoren des sächsischen Lehrplans (Grundlagenteil).
OPERATOREN = [
    "Kennen und Beherrschen",
    "Einblick gewinnen",
    "Kennen",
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
    fach_lernziel_ids = set()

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
            else:
                fach_lernziel_ids.add(ziel["id"])
            baut_auf = ziel.get("baut_auf")
            if baut_auf is not None:
                if not isinstance(baut_auf, list) or not all(
                    isinstance(ref, str) and ref for ref in baut_auf
                ):
                    fehler.append("%s / %s: 'baut_auf' muss eine Liste von Lernziel-IDs sein (%s)" % (
                        name, bname, zname))
                elif ziel.get("id") in baut_auf:
                    fehler.append("%s / %s: 'baut_auf' verweist auf das Lernziel selbst (%s)" % (name, bname, zname))
            if not isinstance(ziel.get("unterziele"), list):
                fehler.append("%s / %s: 'unterziele' fehlt" % (name, bname, zname))
            if ziel.get("operator") and ziel.get("operator") not in OPERATOREN:
                warnungen.append("%s / %s: Operator %r nicht in der Liste" % (
                    name, bname, ziel.get("operator")))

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

    for bereich in daten["lernbereiche"]:
        for ziel in bereich.get("lernziele") or []:
            for ref in ziel.get("baut_auf") or []:
                if isinstance(ref, str) and ref not in fach_lernziel_ids:
                    fehler.append("%s / %s: 'baut_auf' verweist auf unbekannte Lernziel-ID %r (%s)" % (
                        name, bereich.get("titel", "?"), ref, ziel.get("titel", "?")))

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
                name, kompetenz.get("stufe")))

    return {
        "klassen": klassen,
        "pflicht": sum(1 for b in daten["lernbereiche"] if not b.get("wahl")),
        "wahl": sum(1 for b in daten["lernbereiche"] if b.get("wahl")),
        "ziele": ziele,
        "bloecke": bloecke,
        "kompetenzen": len(daten.get("kompetenzen", [])),
    }


def js_sicher(objekt):
    """JSON so in Skripte/HTML einbetten, dass kein Script-Breakout möglich ist."""
    text = json.dumps(objekt, ensure_ascii=False)
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def js_array(faecher):
    text = js_sicher(faecher)
    return "\n".join("  " + zeile for zeile in text.split("\n"))


BEREICHE = (None, "berufsuebergreifend", "berufsbezogen")


def schularten_aus_vorlage(pfad):
    """Titel aller Schularten aus dem SCHULARTEN-Block der Vorlage.

    Die Schularten leben im Template; so bleiben Register und Frontend
    zwangsläufig gleich benannt.
    """
    with io.open(pfad, encoding="utf-8") as datei:
        text = datei.read()
    block = re.search(r"var SCHULARTEN = \[(.*?)\n  \];", text, re.S)
    if not block:
        sys.exit("SCHULARTEN fehlt in der Vorlage.")
    return re.findall(r'titel: "([^"]+)"', block.group(1))


def fach_basis(eintrag):
    fach = {
        "id": eintrag["id"],
        "titel": eintrag["titel"],
        "schulart": eintrag["schulart"],
        "icon": eintrag["icon"],
        "verfuegbar": False,
    }
    if eintrag.get("bereich") is not None:
        fach["bereich"] = eintrag["bereich"]
    for feld in ("quelle", "lehrplanjahr", "kontext"):
        if eintrag.get(feld) is not None:
            fach[feld] = eintrag[feld]
    return fach


def fach_objekt(eintrag, daten):
    """Vollständiges Fachobjekt für die nachzuladende Daten-Datei."""
    fach = fach_basis(eintrag)
    fach["verfuegbar"] = True
    for feld in ("stufen", "kompetenzen", "lernbereiche", "metadaten"):
        if feld in daten:
            fach[feld] = daten[feld]
    return fach


def ableite_stufen(lernbereiche):
    """Stufen wie im Frontend aus den Lernbereichen ableiten."""
    stufen = []
    gesehen = set()
    for bereich in lernbereiche:
        stufe = bereich.get("stufe")
        if stufe and stufe not in gesehen:
            gesehen.add(stufe)
            stufen.append({"id": stufe, "titel": "Klasse %s" % stufe})
    return stufen


def fach_zusammenfassung(eintrag, daten, kennzahlen):
    """Nur die Angaben für die Fächerliste; die Inhalte werden nachgeladen."""
    lernbereiche = daten.get("lernbereiche") or []
    fach = fach_basis(eintrag)
    fach.update({
        "verfuegbar": True,
        "stufen": daten.get("stufen") or ableite_stufen(lernbereiche),
        "pflicht": kennzahlen["pflicht"],
        "wahl": kennzahlen["wahl"],
        "ziele": kennzahlen["ziele"],
        "hatInhalte": bool(lernbereiche),
    })
    return fach


def id_index(fach_id, daten):
    """Alle IDs, über die Deep-Links das Fach erreichen, mapped auf die Fach-ID."""
    index = {}
    for bereich in daten.get("lernbereiche") or []:
        for lernziel in bereich.get("lernziele") or []:
            index[lernziel["id"]] = fach_id
            for unterziel in lernziel.get("unterziele") or []:
                index[unterziel["id"]] = fach_id
                for unterunterziel in unterziel.get("unterunterziele") or []:
                    index[unterunterziel["id"]] = fach_id
    for kompetenz in daten.get("kompetenzen") or []:
        index[kompetenz["id"]] = fach_id
    return index


def schreibe_fachdatei(fach_id, objekt):
    inhalt = "window.CURRI_DATA = window.CURRI_DATA || {};\n"
    inhalt += "window.CURRI_DATA[%s] = %s;\n" % (json.dumps(fach_id), js_sicher(objekt))
    with io.open(os.path.join(DATEN_OUT, fach_id + ".js"), "w", encoding="utf-8") as datei:
        datei.write(inhalt)


def schreibe_standalone(html, fachdateien, index):
    """Eigenständige Einzeldatei: Index und alle Fachdaten fest eingebettet.

    Diese Version lädt keine externen Dateien und funktioniert auch beim
    Öffnen per Doppelklick (file://), etwa in Browsern, die das Nachladen
    lokaler Skripte blockieren.
    """
    teile = ["<script>window.CURRI_ID_INDEX = %s;</script>" % js_sicher(index)]
    for fach_id, objekt in fachdateien.items():
        teile.append(
            "<script>window.CURRI_DATA = window.CURRI_DATA || {};\n"
            "window.CURRI_DATA[%s] = %s;</script>" % (json.dumps(fach_id), js_sicher(objekt))
        )
    if APP_MARKER not in html:
        sys.exit("Marker %s fehlt in der HTML." % APP_MARKER)
    # Erste Vorkommen ist das echte div im Body; weitere Treffer stecken in JS-Strings.
    eigenstaendig = html.replace(APP_MARKER, APP_MARKER + "".join(teile), 1)
    with io.open(STANDALONE_ZIEL, "w", encoding="utf-8") as datei:
        datei.write(eigenstaendig)


def main():
    register = lies(REGISTER)
    if not isinstance(register, list):
        sys.exit("faecher.json muss eine Liste sein.")

    fehler, warnungen, ids = [], [], {}
    faecher, fachdateien, index, bericht = [], {}, {}, []
    schularten = schularten_aus_vorlage(VORLAGE)

    for eintrag in register:
        for feld in ("id", "titel", "icon", "schulart"):
            if not eintrag.get(feld):
                fehler.append("Register-Eintrag ohne '%s': %r" % (feld, eintrag))
        if eintrag.get("schulart") not in schularten:
            fehler.append("Schulart %r (%s) ist in SCHULARTEN der Vorlage nicht vorhanden" % (
                eintrag.get("schulart"), eintrag.get("id")))
        if eintrag.get("bereich") not in BEREICHE:
            fehler.append("Bereich %r (%s) ist ungültig" % (eintrag.get("bereich"), eintrag.get("id")))
        if eintrag["id"] in [f["id"] for f in faecher]:
            fehler.append("Fach doppelt im Register: %s" % eintrag["id"])
            continue

        pfad = os.path.join(DATEN, eintrag["id"] + ".json")
        if os.path.exists(pfad):
            daten = lies(pfad)
            kennzahlen = pruefe_fach(eintrag, daten, fehler, warnungen, ids)
            bericht.append((eintrag["titel"], kennzahlen))
            if kennzahlen is not None:
                faecher.append(fach_zusammenfassung(eintrag, daten, kennzahlen))
                fachdateien[eintrag["id"]] = fach_objekt(eintrag, daten)
                index.update(id_index(eintrag["id"], daten))
            else:
                faecher.append(fach_basis(eintrag))
        else:
            faecher.append(fach_basis(eintrag))
            bericht.append((eintrag["titel"], None))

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
    if not os.path.isdir(DATEN_OUT):
        os.makedirs(DATEN_OUT)
    for alt in os.listdir(DATEN_OUT):
        if alt.endswith(".js"):
            os.remove(os.path.join(DATEN_OUT, alt))

    with io.open(ZIEL, "w", encoding="utf-8") as datei:
        datei.write(html)
    for fach_id, objekt in fachdateien.items():
        schreibe_fachdatei(fach_id, objekt)
    with io.open(os.path.join(DATEN_OUT, "index.js"), "w", encoding="utf-8") as datei:
        datei.write("window.CURRI_ID_INDEX = %s;\n" % js_sicher(index))

    with zipfile.ZipFile(ZIP_ZIEL, "w", zipfile.ZIP_DEFLATED) as archiv:
        archiv.write(ZIEL, "lernpfad.html")
        for name in sorted(os.listdir(DATEN_OUT)):
            if name.endswith(".js"):
                archiv.write(os.path.join(DATEN_OUT, name), "data/" + name)

    schreibe_standalone(html, fachdateien, index)

    print("\nGeschrieben: %s (%d KB, %d Fächer, %d mit Inhalten)" % (
        os.path.relpath(ZIEL, BASIS),
        len(html.encode("utf-8")) // 1024,
        len(faecher),
        sum(1 for f in faecher if f["verfuegbar"]),
    ))
    print("Fachdaten: %s (%d Fachdateien + index.js)" % (
        os.path.relpath(DATEN_OUT, BASIS), len(fachdateien)))
    print("Archiv: %s" % os.path.relpath(ZIP_ZIEL, BASIS))
    print("Eigenständige Einzeldatei: %s" % os.path.relpath(STANDALONE_ZIEL, BASIS))


if __name__ == "__main__":
    main()
