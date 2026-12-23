import json
from datetime import date
from pathlib import Path

from lehrplan_import.selection import (
    filename_for,
    select_entries,
    select_kmk,
    select_landesschulportal,
)


TODAY = date(2026, 12, 23)


def lp_entry(detail_id, year, contexts, revision=None):
    return {
        "detail_id": detail_id,
        "titles": [contexts[0]["fach"]],
        "year": year,
        "revision": revision,
        "contexts": contexts,
    }


def context(fach="Bäcker", school_type="Berufsschule"):
    return {
        "school_type": school_type,
        "school_type_id": 20,
        "bildungsgang": "Berufsschule - duale Berufsausbildung",
        "bereich": "Berufsbezogener Bereich",
        "fach": fach,
        "fachbereich": None,
        "fachrichtung": None,
        "schwerpunkt": None,
    }


def test_latest_version_wins_and_shared_context_is_merged():
    old = lp_entry(1, 2020, [context()])
    new = lp_entry(2, 2024, [context(), context(school_type="Fachschule")])

    selected, report = select_landesschulportal([old, new], TODAY)

    assert len(selected) == 1
    assert selected[0]["source_id"] == 2
    assert len(selected[0]["contexts"]) == 2
    assert report["skipped_older_contexts"] == 1


def test_future_version_is_excluded():
    selected, report = select_landesschulportal([lp_entry(1, 2027, [context()])], TODAY)

    assert selected == []
    assert report["skipped_future"] == 1


def test_kmk_latest_date_and_future_filter():
    entries = [
        {"download_id": 1, "title": "Alt", "date": "01.01.2020", "landesliste_label": "Bäcker"},
        {"download_id": 2, "title": "Neu", "date": "01.01.2024", "landesliste_label": "Bäcker"},
        {"download_id": 3, "title": "Zukunft", "date": "01.01.2027", "landesliste_label": "Bäcker"},
    ]

    selected, report = select_kmk(entries, TODAY)

    assert [entry["source_id"] for entry in selected] == [2]
    assert report["skipped_future"] == 1
    assert report["skipped_older_versions"] == 1


def test_manifest_contains_only_automatic_kmk_candidates():
    manifest = json.loads((Path(__file__).parents[1] / "manifest.json").read_text())

    assert len(manifest["landesschulportal"]) == 383
    assert len(manifest["kmk"]) == 175
    assert 56515 not in {entry["download_id"] for entry in manifest["kmk"]}
    assert all(entry["landesliste_label"] for entry in manifest["kmk"])


def test_filename_is_deterministic_and_ascii():
    entry = {
        "source": "landesschulportal",
        "source_id": 339,
        "title": "Bäcker",
        "year": 2004,
        "contexts": [context()],
    }

    assert filename_for(entry) == "lp_bs_baecker_2004_landesschulportal_339.md"


def test_selection_report_has_expected_totals():
    manifest = json.loads((Path(__file__).parents[1] / "manifest.json").read_text())

    selected, report = select_entries(manifest, TODAY)

    assert report["selected_total"] == len(selected)
    assert report["kmk"]["candidates"] == 175
    assert all(entry["source"] in {"landesschulportal", "kmk"} for entry in selected)
