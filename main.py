import base64
from pathlib import Path

from mistralai import agents

ROOT = Path(__file__).resolve().parent
REPOSITORY = "CurriSue/curri"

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

- Repository: `CurriSue/curri`. Die Projektdateien liegen im Repository-Root.
- Rufe das Skill-Werkzeug mit dem Skill-Namen `lehrplan-einpflegen` auf. Der Rückgabewert nennt den Skill-Pfad. Kopiere den Ordner `pipeline` aus diesem Skill-Verzeichnis nach `/workspace/pipeline`.
- Lies die Quell-Markdown mit dem GitHub-Connector aus `sources/<datei>` im Repository und speichere sie als `/workspace/sources/<datei>`.
- Arbeite ausschließlich in `/workspace/pipeline`. Ein Durchgang betrifft genau eine Klassenstufe und höchstens ein Fach.
- Schreibe das Ergebnis nach `/workspace/pipeline/dist/`.
- Übermittle über GitHub ausschließlich die tatsächlich geänderten Dateien unter `pipeline/`. Erlaube `pipeline/faecher.json` nur bei einer Registeränderung. Verändere `build.py` und `template/shell.html` nicht, sofern keine Strukturänderung ausdrücklich verlangt wird.
- Erstelle nach erfolgreichen Prüfungen einen Task-Branch und einen Pull Request. Kein direkter Push auf `main`, kein Merge.
- Bei Fehlern, fehlender Quelle oder unvollständigen Angaben keine GitHub-Schreibaktionen ausführen und die Ursache melden.
"""


def _skill_file(path: Path, relative_path: str) -> agents.LocalSkillFile:
    return agents.LocalSkillFile(
        path=relative_path,
        content_base64=base64.b64encode(path.read_bytes()).decode("ascii"),
    )


def build_skill_bundle() -> agents.LocalSkillBundle:
    files = [
        _skill_file(ROOT / "skills/lehrplan-einpflegen/SKILL.md", "SKILL.md"),
        _skill_file(ROOT / "ANWEISUNGEN.md", "ANWEISUNGEN.md"),
    ]
    pipeline = ROOT / "pipeline"
    files.extend(
        _skill_file(path, f"pipeline/{path.relative_to(pipeline).as_posix()}")
        for path in sorted(pipeline.rglob("*"))
        if path.is_file()
        and path.relative_to(pipeline).parts[0] not in {"dist", "__pycache__"}
    )
    return agents.LocalSkillBundle(files=files)


INSTRUCTIONS = (ROOT / "ANWEISUNGEN.md").read_text(encoding="utf-8") + TECHNICAL_INSTRUCTIONS

agent = agents.Agent(
    model="mistral-large-latest",
    name="lernpfad-agent",
    instructions=INSTRUCTIONS,
    environment=agents.MistralSandbox(default_exec_timeout_seconds=300),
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
