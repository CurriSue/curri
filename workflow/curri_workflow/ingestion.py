from datetime import timedelta

import mistralai.workflows as workflows
from mistralai.workflows import Depends
from mistralai.workflows.plugins.mistralai.connectors import (
    ConnectorClient,
    connector,
    uses_connectors,
)

from .agent_runner import run_structured
from .events import (
    batch_refs,
    failure_title,
    idempotency_key,
    overall_status,
    refs_for_directory,
    refs_for_push,
)
from .models import (
    AgentResult,
    ClassDiscovery,
    IngestionInput,
    IngestionResult,
    Klassenangabe,
    ResolveResult,
    SourceRef,
    WorkflowResult,
)

OWNER = "CurriSue"
REPO = "curri"
CREDENTIALS_NAME = "curri-workspace"

github_connector = connector(
    "github_app",
    run_as="deployment",
    auto_auth=False,
    credentials_name=CREDENTIALS_NAME,
)


async def _main_sha(github: ConnectorClient) -> str:
    for page in range(1, 11):
        branches = await github.call_tool(
            "list_branches",
            {
                "owner": OWNER,
                "repo": REPO,
                "page": page,
                "perPage": 100,
            },
        )
        for branch in branches or []:
            if branch.get("name") == "main" and branch.get("sha"):
                return branch["sha"]
        if not branches or len(branches) < 100:
            break
    raise RuntimeError("Der main-Branch wurde nicht gefunden")


@workflows.activity(
    name="resolve-sources",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=3,
)
async def resolve_sources(
    input: IngestionInput,
    github: ConnectorClient = Depends(github_connector),
) -> ResolveResult:
    if input.method is not None:
        return ResolveResult(refs=refs_for_push(input.body or {}))

    if not input.backfill and not input.source_paths:
        return ResolveResult(refs=[])

    main_sha = await _main_sha(github)
    response = await github.call_tool(
        "get_file_contents",
        {
            "owner": OWNER,
            "repo": REPO,
            "path": "sources",
            "ref": "main",
            "fields": ["name", "path", "sha", "type"],
        },
    )
    if not isinstance(response, list):
        raise RuntimeError("Der sources-Ordner konnte nicht gelesen werden")

    refs = refs_for_directory(main_sha, response, input.source_paths or None)
    max_files = input.max_files
    if input.backfill and max_files is None:
        max_files = 10
    selected, next_offset = batch_refs(refs, input.offset, max_files)
    return ResolveResult(refs=selected, naechster_offset=next_offset)


@workflows.activity(
    name="discover-classes",
    start_to_close_timeout=timedelta(hours=3),
    retry_policy_max_attempts=3,
)
async def discover_classes(ref: SourceRef) -> ClassDiscovery:
    prompt = f"""
Arbeite im Repository CurriSue/curri und checke den Commit {ref.commit} aus.
Quelldatei: {ref.path}

Ermittle ausschließlich das Fach und die im Lehrplan enthaltenen Klassenstufen.
Lies dafür nur Inhaltsverzeichnis und Struktur. Übernimm keine Lernziele und ändere keine Dateien.
Verwende für bereits vorhandene Stufen die IDs aus der Fach-JSON unter pipeline/data/, etwa hs-7 oder rs-7.
Für neue Stufen verwende hs-<klasse> beziehungsweise rs-<klasse>, oder die Klassenzahl ohne Präfix.
Antworte mit dem strukturierten Ausgabeformat ClassDiscovery: fach und klassen mit id und titel.
""".strip()
    result = await run_structured(
        prompt,
        ClassDiscovery,
        idempotency_key("discover", ref),
    )
    if not result.klassen:
        raise RuntimeError(f"Keine Klassenstufen in {ref.path} erkannt")
    return result


@workflows.activity(
    name="ingest-class",
    start_to_close_timeout=timedelta(hours=3),
    retry_policy_max_attempts=3,
)
async def ingest_class(
    ref: SourceRef,
    fach: str,
    klasse: Klassenangabe,
) -> AgentResult:
    prompt = f"""
Arbeite im Repository CurriSue/curri und checke den Commit {ref.commit} aus.
Quelldatei: {ref.path}
Fach: {fach}
Klassenstufe: {klasse.id} ({klasse.titel})

Führe den unattended-Einpflegen für genau diese eine Klassenstufe durch.
Befolge ANWEISUNGEN.md, UNATTENDED.md und den Skill lehrplan-einpflegen.
Erstelle nach bestandenen Build- und Tests einen Draft-Pull-Request mit Prüfbericht.
Antworte mit dem strukturierten Ausgabeformat AgentResult: status, pull_request_url, bericht, unklar und fehler.
""".strip()
    return await run_structured(
        prompt,
        AgentResult,
        idempotency_key("ingest", ref, klasse.id),
    )


@workflows.activity(
    name="report-import-failure",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=3,
)
async def report_failure(
    ref: SourceRef,
    klasse_id: str | None,
    error: str,
    github: ConnectorClient = Depends(github_connector),
) -> None:
    title = failure_title(ref, klasse_id)
    existing = await github.call_tool(
        "search_issues",
        {
            "owner": OWNER,
            "repo": REPO,
            "query": f'"{title}"',
            "perPage": 10,
            "fields": ["number", "title", "html_url"],
        },
    )
    items = (existing.get("items") or []) if isinstance(existing, dict) else []
    if any(item.get("title") == title for item in items):
        return

    body = f"""
## Importfehler

- Quelle: `{ref.path}`
- Commit: `{ref.commit}`
- Revision: `{ref.revision}`
- Klassenstufe: `{klasse_id or 'Erkennung'}`

## Ursache

{error}

Der Workflow hat keine Änderungen auf main übernommen.
""".strip()
    await github.call_tool(
        "issue_write",
        {
            "method": "create",
            "owner": OWNER,
            "repo": REPO,
            "title": title,
            "body": body,
        },
    )


@workflows.workflow.define(
    name="lehrplan-einpflegen",
    execution_timeout=timedelta(hours=24),
)
@uses_connectors(github_connector)
class LehrplanEinpflegen:
    @workflows.workflow.entrypoint
    async def run(self, input: IngestionInput) -> WorkflowResult:
        resolved = await resolve_sources(input)
        results: list[IngestionResult] = []

        for ref in resolved.refs:
            try:
                discovery = await discover_classes(ref)
            except Exception as error:
                message = str(error)
                await report_failure(ref, None, message)
                results.append(
                    IngestionResult(
                        status="error",
                        source_path=ref.path,
                        klasse_id="",
                        fehler=message,
                    )
                )
                continue

            seen: set[str] = set()
            for klasse in discovery.klassen:
                if klasse.id in seen:
                    message = f"Doppelte Klassenstufen-ID: {klasse.id}"
                    await report_failure(ref, klasse.id, message)
                    results.append(
                        IngestionResult(
                            status="error",
                            source_path=ref.path,
                            klasse_id=klasse.id,
                            fehler=message,
                        )
                    )
                    continue
                seen.add(klasse.id)

                try:
                    agent_result = await ingest_class(ref, discovery.fach, klasse)
                except Exception as error:
                    agent_result = AgentResult(status="error", fehler=str(error))

                results.append(
                    IngestionResult(
                        status=agent_result.status,
                        source_path=ref.path,
                        klasse_id=klasse.id,
                        pull_request_url=agent_result.pull_request_url,
                        bericht=agent_result.bericht,
                        unklar=agent_result.unklar,
                        fehler=agent_result.fehler,
                    )
                )
                if agent_result.status == "error":
                    await report_failure(
                        ref,
                        klasse.id,
                        agent_result.fehler or "Der Agent meldete einen Fehler",
                    )

        return WorkflowResult(
            status=overall_status(results),
            quellen=len(resolved.refs),
            ergebnisse=results,
            naechster_offset=resolved.naechster_offset,
        )
