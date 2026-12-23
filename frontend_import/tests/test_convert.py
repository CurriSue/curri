import json
from pathlib import Path

from curriculum.cli import import_sources
from curriculum.convert import convert_source


def write_source(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_lernfeld_is_mapped_without_operator(tmp_path: Path) -> None:
    path = write_source(
        tmp_path,
        "lp_bs_beispiel.md",
        """---
title: Beispiel
kontexte:
- school_type: Berufsschule
---
# Beispiel
Lernfeld 1:
Testen
1. Ausbildungsjahr
Zeitrichtwert: 40 Stunden
Ziel:
Die Schüler testen das Material.
Inhalte:
Werkstoffe
""",
    )

    converted = convert_source(path)[0]
    area = converted.data["lernbereiche"][0]

    assert converted.registry["schulart"] == "Berufsschule"
    assert converted.data["stufen"][0]["id"] == "aj-1"
    assert area["titel"].startswith("Lernfeld 1:")
    assert area["ustd"] == 40
    assert area["lernziele"][0]["text"] == "Die Schüler testen das Material."
    assert "operator" not in area["lernziele"][0]
    assert area["lernziele"][0]["unterziele"][0]["text"] == "Werkstoffe"


def test_operator_goal_keeps_stage_area_and_operator(tmp_path: Path) -> None:
    path = write_source(
        tmp_path,
        "lp_os_beispiel.md",
        """# Beispiel
Klassenstufe 7
Lernbereich 1: Grundlagen 25 Ustd.
Kennen
Begriffe erklären
Inhalte:
Beispiele
""",
    )

    converted = convert_source(path)[0]
    area = converted.data["lernbereiche"][0]
    goal = area["lernziele"][0]

    assert converted.data["stufen"][0]["id"] == "kl-7"
    assert area["titel"] == "Grundlagen"
    assert area["ustd"] == 25
    assert goal["operator"] == "Kennen"
    assert goal["text"].startswith("Begriffe erklären")


def test_unstructured_source_uses_complete_fallback(tmp_path: Path) -> None:
    path = write_source(tmp_path, "lp_unbekannt.md", "# Unbekannt\nVollständiger Text")

    converted = convert_source(path)[0]

    assert converted.registry["schulart"] == "Sonstige"
    assert converted.data["lernbereiche"][0]["lernziele"][0]["text"].endswith("Vollständiger Text")
    assert converted.warnings


def test_import_is_idempotent_and_preserves_curated_entries(tmp_path: Path) -> None:
    pipeline = tmp_path / "pipeline"
    (pipeline / "data").mkdir(parents=True)
    curated = {"id": "kuratiert", "titel": "Kuratiert", "icon": "book"}
    (pipeline / "faecher.json").write_text(json.dumps([curated]), encoding="utf-8")
    (pipeline / "data/kuratiert.json").write_text("{}", encoding="utf-8")
    source = write_source(
        tmp_path,
        "lp_bs_beispiel.md",
        """---
title: Beispiel
kontexte:
- school_type: Berufsschule
---
# Beispiel
Lernfeld 1:
Testen
Ziel:
Testziel
""",
    )

    first = import_sources([source], pipeline)
    second = import_sources([source], pipeline)
    registry = json.loads((pipeline / "faecher.json").read_text(encoding="utf-8"))

    assert first["faecher"] == second["faecher"] == 1
    assert len(registry) == 2
    assert registry[0] == curated
    assert (pipeline / "data/kuratiert.json").read_text(encoding="utf-8") == "{}"
