import base64

import main


def test_agent_uses_organization_connection_without_named_credential() -> None:
    assert main.agent.name == "lehrplan-frontend-agent"
    assert main.GITHUB_CONNECTOR.run_as == "deployment"
    assert main.GITHUB_CONNECTOR.auto_auth is False
    assert main.GITHUB_CONNECTOR.credentials_name is None


def test_github_writes_run_without_approval() -> None:
    write_rules = [
        rule
        for rule in main.PERMISSION_RULES
        if any(tool in main.GITHUB_WRITE_TOOLS for tool in rule.tools)
    ]

    assert write_rules
    assert all(rule.decision == "allow" for rule in write_rules)


def test_skill_bundle_is_current() -> None:
    bundle = main.build_skill_bundle()

    assert {file.path for file in bundle.files} == {"SKILL.md"}
    content = base64.b64decode(bundle.files[0].content_base64)
    assert content == (main.ROOT / "skills/lehrplan-einpflegen/SKILL.md").read_bytes()


def test_instructions_cover_unattended_workflow() -> None:
    assert "ohne Rückfragen" in main.INSTRUCTIONS
    assert "Draft-Pull-Request" in main.INSTRUCTIONS
    assert "import-sources" in main.INSTRUCTIONS
    assert "Kein direkter Push auf `main`" in main.INSTRUCTIONS
