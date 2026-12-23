from datetime import timedelta

import mistralai.workflows as workflows
from mistralai.workflows import Depends
from mistralai.workflows.plugins.mistralai.connectors import ConnectorClient, connector, uses_connectors

from .agent_runner import run_structured
from .events import (
    failure_title,
    idempotency_key,
    make_batches,
    overall_status,
    refs_for_directory,
    refs_for_push,
    batch_refs,
)
from .workflow_models import (
    AgentResult,
    BatchResult,
    IngestionInput,
    ResolveResult,
    SourceRef,
    WorkflowResult,
)

OWNER = "CurriSue"
REPO = "curri"
github_connector = connector("github_app", run_as="deployment", auto_auth=False)


async def _main_sha(github: ConnectorClient) -> str:
    for page in range(1, 11):
        branches = await github.call_tool(
            "list_branches",
            {"owner": OWNER, "repo": REPO, "page": page, "perPage": 100},
        )
        for branch in branches or []:
            if branch.get("name") == "main" and branch.get("sha"):
                return branch["sha"]
        if not branches or len(branches) < 100:
            break
    raise RuntimeError("Der main-Branch wurde nicht gefunden")


@workflows.activity(
    name="resolve-frontend-sources",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=3,
)
async def resolve_sources(
    input: IngestionInput,
    github: ConnectorClient = Depends(github_connector),
) -> ResolveResult:
    if input.method is not None:
        return ResolveResult(refs=refs_for_push(input.body or {}))
    if not input.backfill and not input.prefix and not input.source_paths:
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
    if input.prefix:
        refs = [ref for ref in refs if ref.path.rsplit("/", 1)[-1].startswith(input.prefix)]
    limit = input.limit
    if input.backfill and limit is None:
        limit = 20
    selected, next_offset = batch_refs(refs, input.offset, limit)
    return ResolveResult(refs=selected, naechster_offset=next_offset)


@workflows.activity(
    name="run-frontend-import",
    start_to_close_timeout=timedelta(hours=3),
    retry_policy_max_attempts=3,
)
async def run_import(
    refs: list[SourceRef],
    backfill: bool,
    prefix: str | None,
    offset: int,
    limit: int | None,
) -> AgentResult:
    if not refs:
        raise ValueError("Keine Quellen für den Import übergeben")

    commits = sorted({ref.commit for ref in refs})
    if backfill:
        command = "uv run python -m curriculum.cli backfill --sources /workspace/repo/sources --pipeline /workspace/repo/pipeline"
        if prefix:
            command += f" --prefix {prefix}"
        if offset:
            command += f" --offset {offset}"
        if limit is not None:
            command += f" --limit {limit}"
        source_instruction = command
    else:
        arguments = " ".join(f"--source /workspace/repo/{ref.path}" for ref in refs)
        source_instruction = (
            "uv run python -m curriculum.cli import-sources "
            + arguments
            + " --pipeline /workspace/repo/pipeline"
        )

    prompt = f"""
Arbeite im Repository CurriSue/curri. Commits: {', '.join(commits)}.
Quellen: {', '.join(ref.path for ref in refs)}

Führe den automatisierten Frontend-Import für genau diese Quellen durch.
1. Checke den beziehungsweise die übergebenen Commits aus.
2. Wechsle nach /app und führe `uv sync --frozen` aus.
3. Führe diesen Konverter-Befehl aus:
{source_instruction}
4. Führe die Root-Tests mit `cd /workspace/repo && uv sync --frozen && uv run pytest` aus.
5. Baue die Pipeline mit `cd /workspace/repo/pipeline && python3 build.py`.
6. Erstelle einen Task-Branch und einen Draft-Pull-Request mit Konverter-Bericht, Warnungen und Prüfergebnis. Kein direkter Push auf main und kein Merge.

Antworte mit dem strukturierten Ausgabeformat AgentResult: status, pull_request_url, bericht, unklar und fehler. Stelle keine Rückfragen.
""".strip()
    result = await run_structured(prompt, AgentResult, idempotency_key("import", refs))
    return result


@workflows.activity(
    name="report-frontend-import-failure",
    start_to_close_timeout=timedelta(minutes=5),
    retry_policy_max_attempts=3,
)
async def report_failure(
    refs: list[SourceRef],
    error: str,
    github: ConnectorClient = Depends(github_connector),
) -> None:
    title = failure_title(refs)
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

- Quellen: {', '.join(ref.path for ref in refs)}
- Commits: {', '.join(sorted({ref.commit for ref in refs}))}

## Ursache

{error}

Es wurden keine Änderungen auf main übernommen.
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


@workflows.workflow.define(name="lehrplan-frontend-import", execution_timeout=timedelta(hours=24))
@uses_connectors(github_connector)
class LehrplanFrontendImport:
    @workflows.workflow.entrypoint
    async def run(self, input: IngestionInput) -> WorkflowResult:
        resolved = await resolve_sources(input)
        batches = make_batches(resolved.refs, input.batch_size)
        results: list[BatchResult] = []

        for refs in batches:
            try:
                agent_result = await run_import(
                    refs,
                    input.backfill,
                    input.prefix,
                    input.offset,
                    input.limit,
                )
            except Exception as error:
                agent_result = AgentResult(status="error", fehler=str(error))

            results.append(
                BatchResult(
                    status=agent_result.status,
                    quellen=[ref.path for ref in refs],
                    pull_request_url=agent_result.pull_request_url,
                    bericht=agent_result.bericht,
                    unklar=agent_result.unklar,
                    fehler=agent_result.fehler,
                )
            )
            if agent_result.status == "error":
                await report_failure(refs, agent_result.fehler or "Der Agent meldete einen Fehler")

        return WorkflowResult(
            status=overall_status(results),
            quellen=len(resolved.refs),
            batches=results,
            naechster_offset=resolved.naechster_offset,
        )
