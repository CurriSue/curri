import base64

import main


def test_agent_uses_deployment_identity_without_interactive_auth() -> None:
    assert main.agent.name == "lehrplan-ingestion-agent"
    assert main.GITHUB_CONNECTOR.run_as == "deployment"
    assert main.GITHUB_CONNECTOR.auto_auth is False
    assert main.GITHUB_CONNECTOR.credentials_name == "curri-workspace"


def test_github_writes_run_without_approval() -> None:
    write_rules = [
        rule
        for rule in main.PERMISSION_RULES
        if any(tool in main.GITHUB_WRITE_TOOLS for tool in rule.tools)
    ]

    assert write_rules
    assert all(rule.decision == "allow" for rule in write_rules)
    assert "connector_github_app.create_pull_request" in main.GITHUB_WRITE_TOOLS


def test_instructions_cover_unattended_rules() -> None:
    assert "keine Rückfragen" in main.INSTRUCTIONS
    assert "Draft-Pull-Request" in main.INSTRUCTIONS
    assert "baut_auf" in main.INSTRUCTIONS
    assert "Kein direkter Push auf `main`" in main.INSTRUCTIONS


def test_skill_bundle_contains_only_current_skill() -> None:
    bundle = main.build_skill_bundle()

    assert {file.path for file in bundle.files} == {"SKILL.md"}
    content = base64.b64decode(bundle.files[0].content_base64)
    assert content == (main.ROOT / "skills/lehrplan-einpflegen/SKILL.md").read_bytes()


def test_sandbox_clones_the_repository() -> None:
    assert "git clone" in main.SANDBOX_SETUP_SCRIPT
    assert "CurriSue/curri" in main.SANDBOX_SETUP_SCRIPT
