import base64

import main
from mistralai.vibe_agents.sdk.assembly.sandbox_skills import local_skill_files


def test_skill_bundle_contains_only_skill_instructions():
    bundle = main.build_skill_bundle()
    paths = {file.path for file in bundle.files}

    assert paths == {"SKILL.md"}
    assert not any(path.startswith("pipeline/") for path in paths)


def test_skill_bundle_matches_source_file():
    bundle = main.build_skill_bundle()
    content = base64.b64decode(bundle.files[0].content_base64)

    assert content == (main.ROOT / "skills/lehrplan-einpflegen/SKILL.md").read_bytes()


def test_skill_bundle_is_valid_and_small():
    files = local_skill_files(main.build_skill_bundle())

    assert files.name == "lehrplan-einpflegen"
    assert len(files.files) == 1
    assert sum(len(content) for content in files.files.values()) < 100 * 1024


def test_technical_instructions_cover_focused_repository_workflow():
    assert "/workspace/repo/sources/<datei>" in main.INSTRUCTIONS
    assert "genau eine Klassenstufe" in main.INSTRUCTIONS
    assert "Lies nicht alle Fach-JSONs" in main.INSTRUCTIONS
    assert "Task-Branch und einen Pull Request" in main.INSTRUCTIONS
    assert "Kein direkter Push auf `main`" in main.INSTRUCTIONS
    assert "keine GitHub-Schreibaktionen" in main.INSTRUCTIONS


def test_agent_configuration():
    assert main.agent.name == "lernpfad-agent"
    assert main.REPOSITORY == "CurriSue/curri"
    assert "connector_github_app.push_files" in main.GITHUB_WRITE_TOOLS
    assert "connector_github_app.create_pull_request" in main.GITHUB_WRITE_TOOLS
    assert "git clone --depth 1 --branch main" in main.SANDBOX_SETUP_SCRIPT
