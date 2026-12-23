import asyncio

from curri_workflow.events import failure_title
from curri_workflow.ingestion import report_failure, resolve_sources
from curri_workflow.models import IngestionInput, SourceRef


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
        "commits": [{"added": ["sources/eins.md"], "modified": []}],
    }


def test_resolve_webhook_without_github_call() -> None:
    github = FakeGitHub({})

    result = asyncio.run(
        resolve_sources.__original_func__(
            IngestionInput(method="POST", body=push_payload()),
            github=github,
        )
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
            IngestionInput(backfill=True, max_files=1),
            github=github,
        )
    )

    assert [ref.path for ref in result.refs] == ["sources/eins.md"]
    assert result.refs[0].revision == "abc:111"
    assert result.naechster_offset == 1
    assert [call[0] for call in github.calls] == ["list_branches", "get_file_contents"]


def test_report_failure_creates_issue_once() -> None:
    ref = SourceRef(path="sources/eins.md", commit="abc", revision="abc:111")
    title = failure_title(ref, "hs-7")
    github = FakeGitHub(
        {
            "search_issues": {"items": []},
            "issue_write": {"issue": {"number": 1}},
        }
    )

    asyncio.run(report_failure.__original_func__(ref, "hs-7", "Fehler", github=github))

    assert [call[0] for call in github.calls] == ["search_issues", "issue_write"]
    assert github.calls[1][1]["title"] == title


def test_report_failure_reuses_existing_issue() -> None:
    ref = SourceRef(path="sources/eins.md", commit="abc", revision="abc:111")
    title = failure_title(ref, "hs-7")
    github = FakeGitHub(
        {
            "search_issues": {"items": [{"title": title, "number": 1}]},
        }
    )

    asyncio.run(report_failure.__original_func__(ref, "hs-7", "Fehler", github=github))

    assert [call[0] for call in github.calls] == ["search_issues"]
