import main


def test_agent_configuration():
    assert main.agent.name == "lehrplan-import"
    assert main.REPOSITORY == "CurriSue/curri"
    assert "connector_github_app.push_files" in main.GITHUB_WRITE_TOOLS
    assert "connector_github_app.create_pull_request" in main.GITHUB_WRITE_TOOLS
    assert "git clone" in main.SETUP_SCRIPT
    assert "/workspace/lehrplan-import-project" in main.SETUP_SCRIPT
    assert "/app/" not in main.INSTRUCTIONS


def test_instructions_require_approval_and_draft_pr():
    assert "Genehmigung" in main.INSTRUCTIONS
    assert "Draft Pull Request" in main.INSTRUCTIONS
    assert "Kein Push auf `main`" in main.INSTRUCTIONS


def test_shell_commands_require_approval():
    shell_rules = [
        rule
        for rule in main.agent.permission_policy.rules
        if "bash.*" in rule.tools or "process.*" in rule.tools
    ]

    assert len(shell_rules) == 1
    assert shell_rules[0].decision == "ask"
    assert set(shell_rules[0].tools) == {"bash.*", "process.*"}
