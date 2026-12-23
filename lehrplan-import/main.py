from pathlib import Path

from mistralai import agents


ROOT = Path(__file__).resolve().parent
REPOSITORY = "CurriSue/curri"
SETUP_SCRIPT = """
rm -rf /workspace/repo /workspace/lehrplan-import-src /workspace/lehrplan-import-work /workspace/lehrplan-import-output
git clone --depth 1 https://github.com/CurriSue/curri.git /workspace/repo
if [ -f /workspace/repo/lehrplan-import/manifest.json ]; then
  printf '%s\\n' /workspace/repo/lehrplan-import > /workspace/lehrplan-import-project
else
  git clone --depth 1 --branch vibe/lehrplan-import-3ef636 https://github.com/CurriSue/curri.git /workspace/lehrplan-import-src
  printf '%s\\n' /workspace/lehrplan-import-src/lehrplan-import > /workspace/lehrplan-import-project
fi
PROJECT_DIR=$(cat /workspace/lehrplan-import-project)
cd "$PROJECT_DIR"
uv sync --frozen
mkdir -p /workspace/lehrplan-import-work /workspace/lehrplan-import-output
git config --global user.name 'lehrplan-import[bot]'
git config --global user.email 'lehrplan-import@users.noreply.github.com'
"""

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

INSTRUCTIONS = (ROOT / "INSTRUCTIONS.md").read_text(encoding="utf-8")


agent = agents.Agent(
    model="mistral-large-latest",
    name="lehrplan-import",
    description="Importiert aktuelle berufliche Lehrpläne als Markdown nach sources/.",
    instructions=INSTRUCTIONS,
    environment=agents.MistralSandbox(
        default_exec_timeout_seconds=300,
        network=agents.Network.all(),
        header_bindings=(agents.GitHubBinding(repos=(REPOSITORY,)),),
        setup_script=SETUP_SCRIPT,
    ),
    connectors=[agents.connector("github_app")],
    permission_policy=agents.PermissionPolicy(
        default="deny",
        rules=(
            agents.PermissionRule(tools=("file_system.*",), decision="allow"),
            agents.PermissionRule(tools=("skill.*",), decision="allow"),
            agents.PermissionRule(tools=("bash.*",), decision="allow"),
            agents.PermissionRule(tools=("process.*",), decision="allow"),
            agents.PermissionRule(tools=GITHUB_READ_TOOLS, decision="allow"),
            agents.PermissionRule(tools=GITHUB_WRITE_TOOLS, decision="ask"),
        ),
    ),
)
