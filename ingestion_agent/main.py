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

GITHUB_CONNECTOR = agents.connector(
    "github_app",
    run_as="deployment",
    auto_auth=False,
    credentials_name="curri-workspace",
)

PERMISSION_RULES = (
    agents.PermissionRule(tools=("file_system.*",), decision="allow"),
    agents.PermissionRule(tools=("skill.*",), decision="allow"),
    agents.PermissionRule(tools=GITHUB_READ_TOOLS, decision="allow"),
    agents.PermissionRule(tools=GITHUB_WRITE_TOOLS, decision="allow"),
)

TECHNICAL_INSTRUCTIONS = """

## Unattended technische Arbeitsumgebung

- Repository: `CurriSue/curri`. Das Setup-Skript klont es nach `/workspace/repo`.
- Der Workflow übergibt Quelldatei, Commit, Fach, Klassenstufen-ID und Klassenstufentitel.
- Checke den übergebenen Commit aus. Falls er im shallow Clone fehlt, hole ihn mit `git -C /workspace/repo fetch --depth 1 origin <commit>` und checke `FETCH_HEAD` aus. Arbeite anschließend in `/workspace/repo/pipeline`.
- Bearbeite ausschließlich die übergebene Klassenstufe. Lies nur die dafür nötigen Quellabschnitte und höchstens eine Referenz-JSON.
- Nutze Skripte für Extraktion, IDs und Quellenprüfungen statt Texte manuell zu kopieren.
- Erstelle einen Branch mit Commit und Klassenstufe im Namen, pushe nur geänderte Dateien unter `pipeline/` und öffne einen Draft-Pull-Request mit Bericht.
- Ändere `build.py` oder `template/shell.html` nicht, sofern keine Strukturänderung ausdrücklich nötig ist.
- Kein direkter Push auf `main`, kein Merge und keine Rückfragen. Bei Fehlern keine GitHub-Schreibaktionen.
"""

INSTRUCTIONS = (
    (ROOT / "ANWEISUNGEN.md").read_text(encoding="utf-8")
    + "\n"
    + (ROOT / "UNATTENDED.md").read_text(encoding="utf-8")
    + TECHNICAL_INSTRUCTIONS
)


def build_skill_bundle() -> agents.LocalSkillBundle:
    return agents.LocalSkillBundle.from_directory(ROOT / "skills/lehrplan-einpflegen")


agent = agents.Agent(
    model="mistral-large-latest",
    name="lehrplan-ingestion-agent",
    description="Überführt sächsische Lehrplan-Markdown quellengetreu in die Lernpfad-Pipeline.",
    instructions=INSTRUCTIONS,
    environment=agents.MistralSandbox(
        default_exec_timeout_seconds=300,
        network=agents.Network.all(),
        setup_script=SANDBOX_SETUP_SCRIPT,
    ),
    skills=[build_skill_bundle()],
    connectors=[GITHUB_CONNECTOR],
    permission_policy=agents.PermissionPolicy(
        default="deny",
        rules=PERMISSION_RULES,
    ),
    max_iterations=100,
    temperature=0.1,
)
