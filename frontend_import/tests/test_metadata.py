from pathlib import Path

from curriculum.metadata import infer_school_types, parse_frontmatter, source_id


def test_frontmatter_contexts_are_read() -> None:
    text = """---
title: Beispiel
kontexte:
- school_type: Berufsschule
  bildungsgang: duale Berufsausbildung
  fach: Beispiel
---
# Beispiel
"""
    metadata, body = parse_frontmatter(text)

    assert metadata["title"] == "Beispiel"
    assert metadata["kontexte"][0]["school_type"] == "Berufsschule"
    assert metadata["kontexte"][0]["bildungsgang"] == "duale Berufsausbildung"
    assert body.startswith("# Beispiel")


def test_raw_prefix_precedes_content_words() -> None:
    metadata, _ = parse_frontmatter("# Oberschule\nGrundschule wird erwähnt")

    assert infer_school_types(metadata, "Grundschule wird erwähnt", "lp_os_deutsch_2019.md") == [
        "Oberschule Sachsen"
    ]


def test_combined_context_creates_both_school_types() -> None:
    metadata = {"kontexte": [{"school_type": "Berufliches Gymnasium/Berufsschule - Duale Berufsausbildung mit Abitur"}]}

    assert infer_school_types(metadata, "", "lp_lp_beispiel.md") == [
        "Berufliches Gymnasium",
        "Berufsschule",
    ]


def test_source_ids_are_stable_and_unique() -> None:
    first = source_id(Path("sources/beispiel.md"))
    second = source_id(Path("sources/andere.md"))

    assert first == source_id(Path("sources/beispiel.md"))
    assert first != second
