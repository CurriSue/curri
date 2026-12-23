from pathlib import Path

from mistralai import agents

ROOT = Path(__file__).resolve().parent
REPOSITORY = "CurriSue/curri"
SANDBOX_SETUP_SCRIPT = "rm -rf /workspace/repo && git clone --depth 1 --branch main https://github.com/CurriSue/curri.git /workspace/repo"

GITHUB_READ_TOOLS = (
    "connector_github_app.get_*",
    "connector_github_app.list_*",
    "connector_github_app.search_*",
    "connector_github_app.pull_request_read",
    "connector_github_app.issue_read",
)
GITHUB_WRITE_TOOLS = (
    "connector_github_app.create_branch",
    "connector_github_app.create_or_update_file",
    "connector_github_app.push_files",
    "connector_github_app.create_pull_request",
)
GITHUB_CONNECTOR = agents.connector("github_app", run_as="deployment", auto_auth=False)
PERMISSION_RULES = (
    agents.PermissionRule(tools=("file_system.*",), decision="allow"),
    agents.PermissionRule(tools=("skill.*",), decision="allow"),
    agents.PermissionRule(tools=GITHUB_READ_TOOLS, decision="allow"),
    agents.PermissionRule(tools=GITHUB_WRITE_TOOLS, decision="allow"),
)

INSTRUCTIONS = (ROOT / "INSTRUCTIONS.md").read_text(encoding="utf-8")


def build_skill_bundle() -> agents.LocalSkillBundle:
    return agents.LocalSkillBundle.from_directory(ROOT / "skills/lehrplan-einpflegen")


agent = agents.Agent(
    model="mistral-large-latest",
    name="lehrplan-frontend-agent",
    description="Überführt sächsische Lehrplan-Markdown quellengetreu in das Frontend.",
    instructions=INSTRUCTIONS,
    environment=agents.MistralSandbox(
        default_exec_timeout_seconds=300,
        network=agents.Network.all(),
        setup_script=SANDBOX_SETUP_SCRIPT,
    ),
    skills=[build_skill_bundle()],
    connectors=[GITHUB_CONNECTOR],
    permission_policy=agents.PermissionPolicy(default="deny", rules=PERMISSION_RULES),
    max_iterations=100,
    temperature=0.1,
)
