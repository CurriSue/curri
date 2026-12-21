import base64

import main
from mistralai.vibe_agents.sdk.assembly.sandbox_skills import local_skill_files


def test_skill_bundle_contains_context_files():
    bundle = main.build_skill_bundle()
    paths = {file.path for file in bundle.files}

    assert {
        "SKILL.md",
        "ANWEISUNGEN.md",
        "PROJEKTKONTEXT.md",
        "pipeline/build.py",
        "pipeline/faecher.json",
        "pipeline/template/shell.html",
        "pipeline/data/informatik.json",
        "pipeline/data/mathematik.json",
        "pipeline/data/biologie.json",
        "pipeline/data/geschichte.json",
        "pipeline/data/physik.json",
    } <= paths
    assert not any(path.startswith("pipeline/dist/") for path in paths)
    assert not any(path.startswith("sources/") for path in paths)
    assert not any("__pycache__" in path for path in paths)


def test_skill_bundle_matches_source_files():
    bundle = main.build_skill_bundle()
    by_path = {file.path: base64.b64decode(file.content_base64) for file in bundle.files}

    assert by_path["SKILL.md"] == (main.ROOT / "skills/lehrplan-einpflegen/SKILL.md").read_bytes()
    assert by_path["ANWEISUNGEN.md"] == (main.ROOT / "ANWEISUNGEN.md").read_bytes()
    assert by_path["PROJEKTKONTEXT.md"] == (main.ROOT / "PROJEKTKONTEXT.md").read_bytes()
    assert by_path["pipeline/build.py"] == (main.ROOT / "pipeline/build.py").read_bytes()
    assert by_path["pipeline/faecher.json"] == (main.ROOT / "pipeline/faecher.json").read_bytes()
    assert by_path["pipeline/template/shell.html"] == (main.ROOT / "pipeline/template/shell.html").read_bytes()
    assert by_path["pipeline/data/informatik.json"] == (main.ROOT / "pipeline/data/informatik.json").read_bytes()


def test_skill_bundle_is_valid_and_within_sdk_limits():
    bundle = main.build_skill_bundle()
    files = local_skill_files(bundle)

    assert files.name == "lehrplan-einpflegen"
    assert len(files.files) == len(bundle.files)
    assert sum(len(content) for path, content in files.files.items() if path != "SKILL.md") <= 1024 * 1024
    assert all(len(content) <= 256 * 1024 for path, content in files.files.items() if path != "SKILL.md")


def test_technical_instructions_cover_focused_repository_workflow():
    assert "/workspace/repo/sources/<datei>" in main.INSTRUCTIONS
    assert "genau eine Klassenstufe" in main.INSTRUCTIONS
    assert "Lies nicht alle Fach-JSONs" in main.INSTRUCTIONS
    assert "Task-Branch und einen Pull Request" in main.INSTRUCTIONS
    assert "Kein direkter Push auf `main`" in main.INSTRUCTIONS
    assert "keine GitHub-Schreibaktionen" in main.INSTRUCTIONS
    assert "PROJEKTKONTEXT.md" in main.INSTRUCTIONS


def test_agent_configuration():
    assert main.agent.name == "lernpfad-agent"
    assert main.REPOSITORY == "CurriSue/curri"
    assert "connector_github_app.push_files" in main.GITHUB_WRITE_TOOLS
    assert "connector_github_app.create_pull_request" in main.GITHUB_WRITE_TOOLS
    assert "git clone --depth 1 --branch main" in main.SANDBOX_SETUP_SCRIPT
