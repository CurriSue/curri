import hashlib

from .workflow_models import BatchResult, SourceRef

MAIN_REF = "refs/heads/main"
REPOSITORY = "CurriSue/curri"


def is_source_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    return (
        normalized.startswith("sources/")
        and normalized.lower().endswith(".md")
        and not normalized.lower().endswith("/readme.md")
    )


def filter_source_paths(paths: list[str]) -> list[str]:
    result: list[str] = []
    for path in paths:
        if is_source_path(path) and path not in result:
            result.append(path)
    return result


def push_commit(payload: dict) -> str | None:
    if payload.get("ref") != MAIN_REF:
        return None
    repository = payload.get("repository") or {}
    if repository.get("full_name") != REPOSITORY:
        return None
    after = payload.get("after")
    if not isinstance(after, str) or not after or set(after) == {"0"}:
        return None
    return after


def changed_source_paths(payload: dict) -> list[str]:
    paths: list[str] = []
    for commit in payload.get("commits") or []:
        for field in ("added", "modified"):
            paths.extend(commit.get(field) or [])
    return filter_source_paths(paths)


def refs_for_push(payload: dict) -> list[SourceRef]:
    commit = push_commit(payload)
    if commit is None:
        return []
    return [SourceRef(path=path, commit=commit, revision=commit) for path in changed_source_paths(payload)]


def refs_for_directory(
    main_sha: str,
    entries: list[dict],
    selected_paths: list[str] | None = None,
) -> list[SourceRef]:
    by_path: dict[str, SourceRef] = {}
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("type") not in (None, "file"):
            continue
        path = entry.get("path")
        sha = entry.get("sha")
        if not isinstance(path, str) or not isinstance(sha, str) or not is_source_path(path):
            continue
        by_path[path] = SourceRef(path=path, commit=main_sha, revision=f"{main_sha}:{sha}")

    if selected_paths is None:
        return list(by_path.values())
    selected = filter_source_paths(selected_paths)
    missing = [path for path in selected if path not in by_path]
    if missing:
        raise ValueError(f"Quellen nicht auf main gefunden: {', '.join(missing)}")
    return [by_path[path] for path in selected]


def batch_refs(
    refs: list[SourceRef],
    offset: int,
    limit: int | None,
) -> tuple[list[SourceRef], int | None]:
    end = offset + limit if limit is not None else len(refs)
    selected = refs[offset:end]
    next_offset = offset + len(selected)
    return selected, next_offset if next_offset < len(refs) else None


def make_batches(refs: list[SourceRef], batch_size: int) -> list[list[SourceRef]]:
    return [refs[index : index + batch_size] for index in range(0, len(refs), batch_size)]


def idempotency_key(prefix: str, refs: list[SourceRef]) -> str:
    raw = "|".join(sorted(f"{ref.path}|{ref.revision}" for ref in refs))
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"{prefix}:{digest}"


def failure_title(refs: list[SourceRef]) -> str:
    first = refs[0]
    label = first.path if len(refs) == 1 else f"{len(refs)} Quellen ab {first.path}"
    return f"Lehrplan-Import fehlgeschlagen: {label} {first.revision[:12]}"


def overall_status(results: list[BatchResult]) -> str:
    if not results:
        return "ignored"
    if all(result.status == "success" for result in results):
        return "success"
    if all(result.status == "error" for result in results):
        return "error"
    return "partial"
