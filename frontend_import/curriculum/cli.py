from __future__ import annotations

import argparse
import json
from pathlib import Path

from .convert import convert_source


def read_registry(pipeline: Path) -> list[dict]:
    path = pipeline / "faecher.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def write_converted(items: list, pipeline: Path) -> None:
    registry = read_registry(pipeline)
    by_id = {entry["id"]: entry for entry in registry}
    data_dir = pipeline / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    for item in items:
        fach_id = item.registry["id"]
        existing = by_id.get(fach_id)
        if existing and existing.get("quelle") != item.registry["quelle"]:
            raise ValueError(f"ID-Kollision mit kuratiertem Fach: {fach_id}")

    for item in items:
        fach_id = item.registry["id"]
        by_id[fach_id] = item.registry
        (data_dir / f"{fach_id}.json").write_text(
            json.dumps(item.data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    (pipeline / "faecher.json").write_text(
        json.dumps(list(by_id.values()), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def import_sources(paths: list[Path], pipeline: Path) -> dict:
    items = []
    warnings: list[str] = []
    for path in paths:
        converted = convert_source(path)
        items.extend(converted)
        for item in converted:
            warnings.extend(f"{path.name}: {warning}" for warning in item.warnings)
    write_converted(items, pipeline)
    return {
        "quellen": len(paths),
        "faecher": len(items),
        "ids": [item.registry["id"] for item in items],
        "warnungen": warnings,
    }


def source_files(sources: Path, prefix: str | None = None) -> list[Path]:
    files = [path for path in sources.glob("*.md") if path.name != "README.md"]
    if prefix:
        files = [path for path in files if path.name.startswith(prefix)]
    return sorted(files, key=lambda path: path.name)


def backfill(
    sources: Path,
    pipeline: Path,
    prefix: str | None = None,
    offset: int = 0,
    limit: int | None = None,
) -> dict:
    files = source_files(sources, prefix)
    selected = files[offset : offset + limit] if limit is not None else files[offset:]
    report = import_sources(selected, pipeline)
    next_offset = offset + len(selected)
    report["naechster_offset"] = next_offset if next_offset < len(files) else None
    report["gesamt"] = len(files)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)

    import_parser = subparsers.add_parser("import-source")
    import_parser.add_argument("--source", required=True, type=Path)
    import_parser.add_argument("--pipeline", required=True, type=Path)

    import_many_parser = subparsers.add_parser("import-sources")
    import_many_parser.add_argument("--source", required=True, action="append", type=Path)
    import_many_parser.add_argument("--pipeline", required=True, type=Path)

    backfill_parser = subparsers.add_parser("backfill")
    backfill_parser.add_argument("--sources", required=True, type=Path)
    backfill_parser.add_argument("--pipeline", required=True, type=Path)
    backfill_parser.add_argument("--prefix")
    backfill_parser.add_argument("--offset", type=int, default=0)
    backfill_parser.add_argument("--limit", type=int)
    backfill_parser.add_argument("--report", type=Path)

    args = parser.parse_args()
    if args.command in {"import-source", "import-sources"}:
        paths = args.source if isinstance(args.source, list) else [args.source]
        report = import_sources(paths, args.pipeline)
    else:
        report = backfill(args.sources, args.pipeline, args.prefix, args.offset, args.limit)

    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.command == "backfill" and args.report:
        args.report.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
