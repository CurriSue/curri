import pytest

from curri_workflow.events import (
    batch_refs,
    failure_title,
    idempotency_key,
    overall_status,
    refs_for_directory,
    refs_for_push,
)
from curri_workflow.models import IngestionResult, SourceRef


def push_payload(
    ref: str = "refs/heads/main",
    repository: str = "CurriSue/curri",
    after: str = "a" * 40,
    commits: list[dict] | None = None,
) -> dict:
    return {
        "ref": ref,
        "after": after,
        "repository": {"full_name": repository},
        "commits": commits if commits is not None else [
            {
                "added": ["sources/lp_os_deutsch_2019.md"],
                "modified": ["sources/README.md", "pipeline/data/deutsch.json"],
                "removed": ["sources/geloescht.md"],
            }
        ],
    }


def test_push_collects_only_changed_source_markdown() -> None:
    refs = refs_for_push(push_payload())

    assert [ref.path for ref in refs] == ["sources/lp_os_deutsch_2019.md"]
    assert refs[0].commit == "a" * 40
    assert refs[0].revision == "a" * 40


def test_push_ignores_other_branches_repositories_and_deletions() -> None:
    assert refs_for_push(push_payload(ref="refs/heads/feature")) == []
    assert refs_for_push(push_payload(repository="Other/repo")) == []
    assert refs_for_push(push_payload(after="0" * 40)) == []
    assert refs_for_push(
        push_payload(commits=[{"removed": ["sources/geloescht.md"]}])
    ) == []


def test_push_deduplicates_paths_across_commits() -> None:
    payload = push_payload(
        commits=[
            {"added": ["sources/eins.md"], "modified": []},
            {"added": ["sources/eins.md"], "modified": ["sources/zwei.md"]},
        ]
    )

    assert [ref.path for ref in refs_for_push(payload)] == [
        "sources/eins.md",
        "sources/zwei.md",
    ]


def test_directory_refs_use_commit_and_file_sha() -> None:
    entries = [
        {"path": "sources/eins.md", "sha": "111", "type": "file"},
        {"path": "sources/zwei.md", "sha": "222", "type": "file"},
        {"path": "sources/README.md", "sha": "333", "type": "file"},
        {"path": "sources/ordner", "sha": "444", "type": "dir"},
    ]

    refs = refs_for_directory("abc", entries)

    assert [ref.path for ref in refs] == ["sources/eins.md", "sources/zwei.md"]
    assert refs[0].revision == "abc:111"
    assert refs[1].revision == "abc:222"


def test_directory_refs_validate_explicit_selection() -> None:
    entries = [{"path": "sources/eins.md", "sha": "111", "type": "file"}]

    refs = refs_for_directory("abc", entries, ["sources/eins.md"])
    assert len(refs) == 1

    with pytest.raises(ValueError, match="nicht auf main gefunden"):
        refs_for_directory("abc", entries, ["sources/fehlt.md"])


def test_batch_returns_next_offset() -> None:
    refs = [
        SourceRef(path=f"sources/{index}.md", commit="abc", revision=f"abc:{index}")
        for index in range(5)
    ]

    selected, next_offset = batch_refs(refs, offset=1, max_files=2)

    assert [ref.path for ref in selected] == ["sources/1.md", "sources/2.md"]
    assert next_offset == 3
    assert batch_refs(refs, offset=3, max_files=2)[1] is None


def test_idempotency_is_stable_and_revision_sensitive() -> None:
    ref = SourceRef(path="sources/eins.md", commit="abc", revision="abc:111")
    changed = ref.model_copy(update={"revision": "abc:222"})

    assert idempotency_key("ingest", ref, "hs-7") == idempotency_key("ingest", ref, "hs-7")
    assert idempotency_key("ingest", ref, "hs-7") != idempotency_key("ingest", changed, "hs-7")
    assert idempotency_key("ingest", ref, "hs-7") != idempotency_key("ingest", ref, "hs-8")


def test_failure_title_and_overall_status() -> None:
    ref = SourceRef(path="sources/eins.md", commit="abc", revision="abc:111")
    success = IngestionResult(status="success", source_path=ref.path, klasse_id="hs-7")
    error = IngestionResult(status="error", source_path=ref.path, klasse_id="hs-8", fehler="x")

    assert "hs-7" in failure_title(ref, "hs-7")
    assert overall_status([success, success]) == "success"
    assert overall_status([success, error]) == "partial"
    assert overall_status([error]) == "error"
    assert overall_status([]) == "ignored"
