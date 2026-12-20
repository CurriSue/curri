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

TECHNICAL_INSTRUCTIONS = """

## Technische Arbeitsumgebung

- Repository: `CurriSue/curri`. Es wird beim Start der Session nach `/workspace/repo` geklont.
- Arbeite in `/workspace/repo/pipeline`. Die Quell-Markdown liegt unter `/workspace/repo/sources/<datei>`.
- Lies nur den für die aktuelle Klassenstufe relevanten Quellabschnitt und höchstens eine Referenz-JSON. Lies nicht alle Fach-JSONs, `shell.html` oder weitere Repository-Dateien.
- Nutze Skripte für Extraktion, IDs und Prüfungen, statt Texte manuell zu kopieren.
- Ein Durchgang betrifft genau eine Klassenstufe und höchstens ein Fach.
- Schreibe das Ergebnis nach `/workspace/repo/pipeline/dist/`.
- Übermittle über GitHub ausschließlich die tatsächlich geänderten Dateien unter `pipeline/`. Erlaube `pipeline/faecher.json` nur bei einer Registeränderung. Verändere `build.py` und `template/shell.html` nicht, sofern keine Strukturänderung ausdrücklich verlangt wird.
- Erstelle nach erfolgreichen Prüfungen einen Task-Branch und einen Pull Request. Kein direkter Push auf `main`, kein Merge.
- Bei Fehlern, fehlender Quelle oder unvollständigen Angaben keine GitHub-Schreibaktionen ausführen und die Ursache melden.
"""


def build_skill_bundle() -> agents.LocalSkillBundle:
    return agents.LocalSkillBundle.from_directory(ROOT / "skills/lehrplan-einpflegen")


INSTRUCTIONS = (ROOT / "ANWEISUNGEN.md").read_text(encoding="utf-8") + TECHNICAL_INSTRUCTIONS

agent = agents.Agent(
    model="mistral-large-latest",
    name="lernpfad-agent",
    instructions=INSTRUCTIONS,
    environment=agents.MistralSandbox(
        default_exec_timeout_seconds=300,
        network=agents.Network.all(),
        setup_script=SANDBOX_SETUP_SCRIPT,
    ),
    skills=[build_skill_bundle()],
    connectors=[agents.connector("github_app")],
    permission_policy=agents.PermissionPolicy(
        default="deny",
        rules=(
            agents.PermissionRule(tools=("file_system.*",), decision="allow"),
            agents.PermissionRule(tools=("skill.*",), decision="allow"),
            agents.PermissionRule(tools=GITHUB_READ_TOOLS, decision="allow"),
            agents.PermissionRule(tools=GITHUB_WRITE_TOOLS, decision="ask"),
        ),
    ),
)
