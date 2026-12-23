import asyncio

from curriculum.events import (
    failure_title,
    idempotency_key,
    make_batches,
    refs_for_push,
)
from curriculum.workflow import LehrplanFrontendImport, report_failure, resolve_sources, run_import
from curriculum.workflow_models import AgentResult, IngestionInput, SourceRef


class FakeGitHub:
    def __init__(self, responses: dict) -> None:
        self.responses = responses
        self.calls: list[tuple[str, dict]] = []

    async def call_tool(self, tool_name: str, arguments: dict) -> object:
        self.calls.append((tool_name, arguments))
        return self.responses[tool_name]


def push_payload() -> dict:
    return {
        "ref": "refs/heads/main",
        "after": "a" * 40,
        "repository": {"full_name": "CurriSue/curri"},
        "commits": [{"added": ["sources/eins.md"], "modified": ["sources/README.md"]}],
    }


def test_push_and_batches() -> None:
    refs = refs_for_push(push_payload())

    assert [ref.path for ref in refs] == ["sources/eins.md"]
    batches = make_batches(refs * 3, 2)
    assert [len(batch) for batch in batches] == [2, 1]
    assert batches[0] == [refs[0], refs[0]]
    assert idempotency_key("import", refs) == idempotency_key("import", refs)
    assert "eins.md" in failure_title(refs)
    assert LehrplanFrontendImport.__name__ == "LehrplanFrontendImport"


def test_resolve_webhook_without_github_call() -> None:
    github = FakeGitHub({})

    result = asyncio.run(
        resolve_sources.__original_func__(IngestionInput(method="POST", body=push_payload()), github=github)
    )

    assert [ref.path for ref in result.refs] == ["sources/eins.md"]
    assert github.calls == []


def test_resolve_backfill_batch() -> None:
    github = FakeGitHub(
        {
            "list_branches": [{"name": "main", "sha": "abc"}],
            "get_file_contents": [
                {"path": "sources/eins.md", "sha": "111", "type": "file"},
                {"path": "sources/zwei.md", "sha": "222", "type": "file"},
            ],
        }
    )

    result = asyncio.run(
        resolve_sources.__original_func__(
            IngestionInput(backfill=True, limit=1),
            github=github,
        )
    )

    assert [ref.path for ref in result.refs] == ["sources/eins.md"]
    assert result.naechster_offset == 1
    assert result.refs[0].revision == "abc:111"


def test_run_import_uses_batch_command(monkeypatch) -> None:
    captured = {}

    async def fake_run(prompt, output_type, key):
        captured["prompt"] = prompt
        captured["key"] = key
        return AgentResult(status="success", pull_request_url="https://example.test/pr/1")

    monkeypatch.setattr("curriculum.workflow.run_structured", fake_run)
    ref = SourceRef(path="sources/eins.md", commit="abc", revision="abc:111")

    result = asyncio.run(run_import.__original_func__([ref], False, None, 0, None))

    assert result.pull_request_url == "https://example.test/pr/1"
    assert "import-sources" in captured["prompt"]
    assert "--source /workspace/repo/sources/eins.md" in captured["prompt"]


def test_report_failure_creates_issue_once() -> None:
    ref = SourceRef(path="sources/eins.md", commit="abc", revision="abc:111")
    github = FakeGitHub({"search_issues": {"items": []}, "issue_write": {"issue": {"number": 1}}})

    asyncio.run(report_failure.__original_func__([ref], "Fehler", github=github))

    assert [call[0] for call in github.calls] == ["search_issues", "issue_write"]
