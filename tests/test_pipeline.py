import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT / "pipeline"


@pytest.mark.parametrize(
    "path",
    sorted((PIPELINE / "data").glob("*.json")),
    ids=lambda path: path.stem,
)
def test_subject_json_is_valid(path):
    data = json.loads(path.read_text(encoding="utf-8"))

    assert isinstance(data["stufen"], list)
    assert isinstance(data["kompetenzen"], list)
    assert isinstance(data["lernbereiche"], list)


def test_register_json_is_valid():
    register = json.loads((PIPELINE / "faecher.json").read_text(encoding="utf-8"))

    assert isinstance(register, list)
    assert len({entry["id"] for entry in register}) == len(register)
    assert {entry["id"] for entry in register} >= {
        "informatik",
        "mathematik",
        "biologie",
        "geschichte",
    }


def copy_pipeline(tmp_path: Path) -> Path:
    target = tmp_path / "pipeline"
    shutil.copytree(PIPELINE, target, ignore=shutil.ignore_patterns("dist"))
    return target


def run_build(pipeline: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python3", "build.py"],
        cwd=pipeline,
        capture_output=True,
        text=True,
        check=False,
    )


def test_baseline_build(tmp_path):
    pipeline = copy_pipeline(tmp_path)

    result = run_build(pipeline)

    assert result.returncode == 0, result.stdout + result.stderr
    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")
    assert "var FAECHER" in html
    assert "Informatik" in html
    assert "Physik" in html
    assert "folgt" in html

    # Fachinhalte werden nicht mehr in die HTML eingebettet, sondern liegen
    # als nachladbare Dateien unter dist/data/.
    informatik = json.loads((pipeline / "data/informatik.json").read_text(encoding="utf-8"))
    lernziel_titel = informatik["lernbereiche"][0]["lernziele"][0]["titel"]
    assert lernziel_titel not in html
    fachdatei = pipeline / "dist/data/informatik.js"
    assert fachdatei.exists()
    assert lernziel_titel in fachdatei.read_text(encoding="utf-8")
    assert (pipeline / "dist/data/index.js").exists()

    with zipfile.ZipFile(pipeline / "dist/lernpfad.zip") as archiv:
        assert set(archiv.namelist()) >= {
            "lernpfad.html",
            "data/informatik.js",
            "data/index.js",
        }

    # Eigenständige Einzeldatei mit allen Daten eingebettet.
    standalone = pipeline / "dist/lernpfad-standalone.html"
    assert standalone.exists()
    standalone_html = standalone.read_text(encoding="utf-8")
    assert 'window.CURRI_DATA["informatik"]' in standalone_html
    assert "window.CURRI_ID_INDEX" in standalone_html


def test_schularten_dropdown_is_built(tmp_path):
    pipeline = copy_pipeline(tmp_path)

    result = run_build(pipeline)

    assert result.returncode == 0, result.stdout + result.stderr
    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")
    assert "data-school-select" in html
    assert '#/schulart/' in html
    assert '#/start' in html
    for titel in [
        "Kindergarten",
        "Grundschule",
        "Oberschule",
        "nur Hauptschulbildungsgang",
        "nur Realschulbildungsgang",
        "Gymnasium",
        "Föderschule Lernen",
        "Förderschule Körper",
        "Förderschule Sehen",
        "berufliches Gymnasium",
        "Berufsschule",
        "Berufsschule nach §66",
        "Berufsgrundbildung",
        "Berufsvorbereitung BA",
        "BVJ",
        "duale Berufsausbildung",
        "Berufsfachschule",
        "Berufsschule duale BA",
        "Fachoberschule",
        "Fachschule",
    ]:
        assert titel in html


def test_breadcrumbs_are_built(tmp_path):
    pipeline = copy_pipeline(tmp_path)

    result = run_build(pipeline)

    assert result.returncode == 0, result.stdout + result.stderr
    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")
    assert 'aria-label="Breadcrumbs"' in html
    assert "function fachBreadcrumbs" in html
    assert "breadcrumb-separator" in html
    assert '{ titel: "Fächer", href:' in html
    assert '<div class="topbar-inner">' in html


def test_topbar_text_is_not_clipped(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    result = run_build(pipeline)
    assert result.returncode == 0, result.stdout + result.stderr
    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")

    navigation = re.search(r"  \.topbar-navigation \{(.*?)\}", html, re.DOTALL).group(1)
    breadcrumbs = re.search(r"  \.breadcrumbs \{(.*?)\}", html, re.DOTALL).group(1)
    apptitle = re.search(r"  \.apptitle \{(.*?)\}", html, re.DOTALL).group(1)

    assert "position: static" in navigation
    assert "position: absolute" not in navigation
    assert "flex-wrap: wrap" in breadcrumbs
    assert "overflow-x: auto" not in breadcrumbs
    assert "overflow-wrap: anywhere" in apptitle
    assert "text-overflow: ellipsis" not in apptitle
    assert "white-space: nowrap" not in apptitle
    assert "@media (max-width: 639px)" in html


def test_startseite_is_built(tmp_path):
    pipeline = copy_pipeline(tmp_path)

    result = run_build(pipeline)

    assert result.returncode == 0, result.stdout + result.stderr
    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")
    for text in [
        "CurriSax",
        " - interaktive Lehrpläne",
        "alle Schularten",
        "Elementarstufe",
        "Primarstufe",
        "Sekundarstufe 1",
        "Sekundarstufe 2",
        "foerder-allgemein",
        'class="home-link"',
        'href="#/start"',
    ]:
        assert text in html
    assert 'if (options.start) schulartSelect = "";' in html
    assert "topbar-navigation" in html


def test_build_rejects_invalid_subject_without_output(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    subject = pipeline / "data/informatik.json"
    data = json.loads(subject.read_text(encoding="utf-8"))
    del data["lernbereiche"]
    subject.write_text(json.dumps(data), encoding="utf-8")

    result = run_build(pipeline)

    assert result.returncode != 0
    assert "lernbereiche" in result.stdout + result.stderr
    assert not (pipeline / "dist/lernpfad.html").exists()
    assert not (pipeline / "dist/data").exists()


def test_built_html_javascript_has_valid_syntax(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    result = run_build(pipeline)
    assert result.returncode == 0, result.stdout + result.stderr
    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")
    script = re.search(r"<script>(.*?)</script>", html, re.DOTALL)
    assert script is not None

    check = subprocess.run(
        ["node", "-e", "new Function(require('fs').readFileSync(0, 'utf8'))"],
        input=script.group(1),
        capture_output=True,
        text=True,
        check=False,
    )

    assert check.returncode == 0, check.stdout + check.stderr

    for datei in sorted((pipeline / "dist/data").glob("*.js")):
        check = subprocess.run(
            ["node", "-e", "new Function(require('fs').readFileSync(0, 'utf8'))"],
            input=datei.read_text(encoding="utf-8"),
            capture_output=True,
            text=True,
            check=False,
        )
        assert check.returncode == 0, f"{datei.name}: {check.stdout + check.stderr}"


def test_build_rejects_unknown_baut_auf_reference(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    subject = pipeline / "data/informatik.json"
    data = json.loads(subject.read_text(encoding="utf-8"))
    data["lernbereiche"][0]["lernziele"][0]["baut_auf"] = ["gibt-es-nicht"]
    subject.write_text(json.dumps(data), encoding="utf-8")

    result = run_build(pipeline)

    assert result.returncode != 0
    assert "baut_auf" in result.stdout + result.stderr
    assert not (pipeline / "dist/lernpfad.html").exists()


def test_build_rejects_baut_auf_self_reference(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    subject = pipeline / "data/informatik.json"
    data = json.loads(subject.read_text(encoding="utf-8"))
    ziel = data["lernbereiche"][0]["lernziele"][0]
    ziel["baut_auf"] = [ziel["id"]]
    subject.write_text(json.dumps(data), encoding="utf-8")

    result = run_build(pipeline)

    assert result.returncode != 0
    assert "baut_auf" in result.stdout + result.stderr


def test_baut_auf_is_exported_to_subject_file(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    subject = pipeline / "data/informatik.json"
    data = json.loads(subject.read_text(encoding="utf-8"))
    ziel = data["lernbereiche"][0]["lernziele"][0]
    ziel["baut_auf"] = [data["lernbereiche"][1]["lernziele"][0]["id"]]
    subject.write_text(json.dumps(data), encoding="utf-8")

    result = run_build(pipeline)
    assert result.returncode == 0, result.stdout + result.stderr

    fachdatei = (pipeline / "dist/data/informatik.js").read_text(encoding="utf-8")
    assert '"baut_auf"' in fachdatei
    assert ziel["baut_auf"][0] in fachdatei


def test_id_index_deckt_alle_deep_link_ids_ab(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    result = run_build(pipeline)
    assert result.returncode == 0, result.stdout + result.stderr

    roh = (pipeline / "dist/data/index.js").read_text(encoding="utf-8").strip()
    praefix = "window.CURRI_ID_INDEX = "
    assert roh.startswith(praefix) and roh.endswith(";")
    index = json.loads(roh[len(praefix):-1])

    for path in sorted((PIPELINE / "data").glob("*.json")):
        fach_id = path.stem
        daten = json.loads(path.read_text(encoding="utf-8"))
        for bereich in daten["lernbereiche"]:
            for lernziel in bereich["lernziele"]:
                assert index[lernziel["id"]] == fach_id
                for unterziel in lernziel["unterziele"]:
                    assert index[unterziel["id"]] == fach_id
                    for unterunterziel in unterziel.get("unterunterziele", []):
                        assert index[unterunterziel["id"]] == fach_id
        for kompetenz in daten.get("kompetenzen", []):
            assert index[kompetenz["id"]] == fach_id


def test_print_and_markdown_exports_are_built(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    result = run_build(pipeline)
    assert result.returncode == 0, result.stdout + result.stderr

    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")
    for text in [
        'data-curriculum-action="print"',
        'data-curriculum-action="markdown"',
        "function curriculumMarkdown",
        "function viewDruck",
        "window.print()",
        "@media print",
        "#/druck/",
        "Lehrplan drucken",
        "Lernbereich drucken",
        "Als .md herunterladen",
    ]:
        assert text in html


def test_optional_operator_text_and_source_metadata_are_supported(tmp_path):
    pipeline = copy_pipeline(tmp_path)
    subject = pipeline / "data/informatik.json"
    data = json.loads(subject.read_text(encoding="utf-8"))
    goal = data["lernbereiche"][0]["lernziele"][0]
    goal.pop("operator", None)
    goal["text"] = "Quelltext ohne Operator"
    subject.write_text(json.dumps(data), encoding="utf-8")

    register_path = pipeline / "faecher.json"
    register = json.loads(register_path.read_text(encoding="utf-8"))
    register[0]["quelle"] = "sources/beispiel.md"
    register[0]["lehrplanjahr"] = "2024"
    register_path.write_text(json.dumps(register), encoding="utf-8")

    result = run_build(pipeline)

    assert result.returncode == 0, result.stdout + result.stderr
    html = (pipeline / "dist/lernpfad.html").read_text(encoding="utf-8")
    fachdatei = (pipeline / "dist/data/informatik.js").read_text(encoding="utf-8")
    assert "Quelltext ohne Operator" in fachdatei
    assert "sources/beispiel.md" in html
    assert "2024" in html
    assert "undefined" not in fachdatei
