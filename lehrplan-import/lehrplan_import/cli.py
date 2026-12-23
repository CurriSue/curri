from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path
from typing import Any

from .downloader import KMKDownloader, LandesportalDownloader
from .pdf_conversion import OcrReviewRequired, convert_pdf, deduplicate_markdown
from .selection import filename_for, select_entries


REPOSITORY_URL = "https://github.com/CurriSue/curri.git"


def load_manifest(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def run_import(
    manifest_path: Path,
    work_dir: Path,
    output_dir: Path,
    today: date | None = None,
    limit: int | None = None,
    source_ids: set[int] | None = None,
    source: str | None = None,
    ocr: bool = True,
    reuse: bool = False,
) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    selected, selection_report = select_entries(manifest, today=today)
    if source:
        selected = [entry for entry in selected if entry["source"] == source]
    if source_ids:
        selected = [entry for entry in selected if entry["source_id"] in source_ids]
    if limit is not None:
        selected = selected[:limit]

    work_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    kmk_downloader = KMKDownloader()
    landesportal_downloader = LandesportalDownloader()
    results = []
    errors = []
    for entry in selected:
        pdf_path = work_dir / f"{entry['source']}_{entry['source_id']}.pdf"
        try:
            if not reuse or not pdf_path.exists():
                if entry["source"] == "kmk":
                    kmk_downloader.download(entry, pdf_path)
                else:
                    landesportal_downloader.download(entry, pdf_path)
            result = convert_pdf(pdf_path, entry, output_dir, ocr=ocr)
            result["filename"] = filename_for(entry)
            results.append(result)
        except Exception as error:
            error_entry = {
                "source": entry["source"],
                "source_id": entry["source_id"],
                "title": entry["title"],
                "error": str(error),
            }
            if isinstance(error, OcrReviewRequired):
                error_entry["error_type"] = "ocr_review_required"
                error_entry["review_required"] = True
            errors.append(error_entry)

    duplicates = []
    try:
        results, duplicates = deduplicate_markdown(results)
    except Exception as error:
        for result in results:
            Path(result["path"]).unlink(missing_ok=True)
        results = []
        errors.append(
            {
                "source": "import",
                "source_id": None,
                "title": "PDF-Deduplizierung",
                "error": str(error),
                "error_type": "deduplication_failed",
            }
        )

    report = {
        "selection": selection_report,
        "requested": len(selected),
        "converted": len(results),
        "deduplicated": len(duplicates),
        "duplicates": duplicates,
        "ocr_review_required": sum(
            1 for error in errors if error.get("error_type") == "ocr_review_required"
        ),
        "errors": errors,
        "results": results,
        "output_dir": str(output_dir),
    }
    (output_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report


def _git(repo_dir: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def prepare_repo(
    repo_dir: Path,
    output_dir: Path,
    branch: str,
    base_branch: str = "main",
) -> dict[str, Any]:
    if not (repo_dir / ".git").exists():
        repo_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", REPOSITORY_URL, str(repo_dir)],
            check=True,
            capture_output=True,
            text=True,
        )
    _git(repo_dir, "checkout", base_branch)
    existing = _git(repo_dir, "branch", "--list", branch)
    if existing:
        _git(repo_dir, "checkout", branch)
    else:
        _git(repo_dir, "checkout", "-b", branch)
    if _git(repo_dir, "status", "--short"):
        raise RuntimeError("Repository hat bereits uncommittete Änderungen.")

    report_path = output_dir / "report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        filenames = {result["filename"] for result in report.get("results", [])}
        output_files = sorted(output_dir / name for name in filenames if (output_dir / name).exists())
    else:
        output_files = sorted(output_dir.glob("*.md"))
    if not output_files:
        raise RuntimeError("Keine konvertierten Markdown-Dateien vorhanden.")
    expected = []
    for output_file in output_files:
        destination = repo_dir / "sources" / output_file.name
        if destination.exists() and destination.read_bytes() != output_file.read_bytes():
            raise RuntimeError(f"Bestehende Datei würde überschrieben: {output_file.name}")
        if not destination.exists():
            shutil.copyfile(output_file, destination)
            expected.append(f"sources/{output_file.name}")
    if not expected:
        return {"branch": branch, "changed_files": [], "committed": False}
    _git(repo_dir, "add", "--", *expected)
    _git(repo_dir, "commit", "-m", "Import aktuelle berufsbildende Lehrpläne")
    return {"branch": branch, "changed_files": expected, "committed": True}


def _date(value: str) -> date:
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lehrplan-import")
    subparsers = parser.add_subparsers(dest="command", required=True)

    select_parser = subparsers.add_parser("select")
    select_parser.add_argument("--manifest", type=Path, required=True)
    select_parser.add_argument("--today", type=_date)
    select_parser.add_argument("--output", type=Path)

    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--manifest", type=Path, required=True)
    run_parser.add_argument("--work-dir", type=Path, required=True)
    run_parser.add_argument("--output-dir", type=Path, required=True)
    run_parser.add_argument("--today", type=_date)
    run_parser.add_argument("--limit", type=int)
    run_parser.add_argument("--ids", help="Komma-getrennte Detail- oder KMK-IDs")
    run_parser.add_argument("--source", choices=("landesschulportal", "kmk"))
    run_parser.add_argument("--no-ocr", action="store_true")
    run_parser.add_argument("--reuse", action="store_true")

    prepare_parser = subparsers.add_parser("prepare")
    prepare_parser.add_argument("--repo-dir", type=Path, required=True)
    prepare_parser.add_argument("--output-dir", type=Path, required=True)
    prepare_parser.add_argument("--branch", required=True)
    prepare_parser.add_argument("--base-branch", default="main")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "select":
        selected, report = select_entries(load_manifest(args.manifest), today=args.today)
        payload = {"report": report, "selected": selected}
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
        return
    if args.command == "run":
        source_ids = None
        if args.ids:
            source_ids = {int(value.strip()) for value in args.ids.split(",") if value.strip()}
        report = run_import(
            manifest_path=args.manifest,
            work_dir=args.work_dir,
            output_dir=args.output_dir,
            today=args.today,
            limit=args.limit,
            source_ids=source_ids,
            source=args.source,
            ocr=not args.no_ocr,
            reuse=args.reuse,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    if args.command == "prepare":
        result = prepare_repo(args.repo_dir, args.output_dir, args.branch, args.base_branch)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
