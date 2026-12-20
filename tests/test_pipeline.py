import json
import re
import shutil
import subprocess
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
