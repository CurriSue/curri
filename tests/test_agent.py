import base64

import main
from mistralai.vibe_agents.sdk.assembly.sandbox_skills import local_skill_files


def test_skill_bundle_contains_all_context_files():
    bundle = main.build_skill_bundle()
    paths = {file.path for file in bundle.files}

    assert "SKILL.md" in paths
    assert "ANWEISUNGEN.md" in paths
    assert "pipeline/build.py" in paths
    assert "pipeline/faecher.json" in paths
    assert "pipeline/template/shell.html" in paths
    assert "pipeline/data/informatik.json" in paths
    assert "pipeline/data/mathematik.json" in paths
    assert "pipeline/data/biologie.json" in paths
    assert "pipeline/data/geschichte.json" in paths


def test_skill_bundle_matches_source_files():
    bundle = main.build_skill_bundle()
    by_path = {file.path: base64.b64decode(file.content_base64) for file in bundle.files}

    assert by_path["SKILL.md"] == (main.ROOT / "skills/lehrplan-einpflegen/SKILL.md").read_bytes()
    assert by_path["ANWEISUNGEN.md"] == (main.ROOT / "ANWEISUNGEN.md").read_bytes()
    assert by_path["pipeline/build.py"] == (main.ROOT / "pipeline/build.py").read_bytes()


def test_skill_bundle_is_valid_and_within_sdk_limits():
    files = local_skill_files(main.build_skill_bundle())

    assert files.name == "lehrplan-einpflegen"
    assert len(files.files) == 12
    assert sum(len(content) for path, content in files.files.items() if path != "SKILL.md") <= 1024 * 1024
    assert all(len(content) <= 256 * 1024 for path, content in files.files.items() if path != "SKILL.md")


def test_technical_instructions_cover_repository_workflow():
    assert "sources/<datei>" in main.INSTRUCTIONS
    assert "genau eine Klassenstufe" in main.INSTRUCTIONS
    assert "Task-Branch und einen Pull Request" in main.INSTRUCTIONS
    assert "Kein direkter Push auf `main`" in main.INSTRUCTIONS
    assert "keine GitHub-Schreibaktionen" in main.INSTRUCTIONS


def test_agent_configuration():
    assert main.agent.name == "lernpfad-agent"
    assert main.REPOSITORY == "CurriSue/curri"
    assert "connector_github_app.push_files" in main.GITHUB_WRITE_TOOLS
    assert "connector_github_app.create_pull_request" in main.GITHUB_WRITE_TOOLS


def test_skill_bundle_excludes_generated_output(tmp_path, monkeypatch):
    skill = tmp_path / "skills/lehrplan-einpflegen/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: test\ndescription: test\n---\n\nTest\n", encoding="utf-8")
    (tmp_path / "ANWEISUNGEN.md").write_text("Test\n", encoding="utf-8")
    (tmp_path / "pipeline").mkdir()
    (tmp_path / "pipeline/build.py").write_text("print('test')\n", encoding="utf-8")
    (tmp_path / "pipeline/dist").mkdir()
    (tmp_path / "pipeline/dist/lernpfad.html").write_text("generated", encoding="utf-8")
    (tmp_path / "pipeline/__pycache__").mkdir()
    (tmp_path / "pipeline/__pycache__/build.pyc").write_bytes(b"generated")
    monkeypatch.setattr(main, "ROOT", tmp_path)

    paths = {file.path for file in main.build_skill_bundle().files}

    assert "pipeline/build.py" in paths
    assert "pipeline/dist/lernpfad.html" not in paths
    assert "pipeline/__pycache__/build.pyc" not in paths
