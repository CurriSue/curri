import json
from datetime import date
from pathlib import Path

import fitz

from lehrplan_import import cli
from lehrplan_import.pdf_conversion import OcrReviewRequired


TODAY = date(2026, 12, 23)


def write_manifest(path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "landesschulportal": [],
                "kmk": [
                    {
                        "download_id": 1,
                        "title": "Erster Lehrplan",
                        "date": "01.01.2020",
                        "landesliste_label": "Erster Bezug",
                    },
                    {
                        "download_id": 2,
                        "title": "Zweiter Lehrplan",
                        "date": "01.01.2020",
                        "landesliste_label": "Zweiter Bezug",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )


def write_pdf(path: Path) -> None:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Lehrplan\n" + "\n".join(["Kennen"] * 20))
    document.save(path)
    document.close()


class FakeDownloader:
    def __init__(self):
        self.content = None

    def download(self, entry, destination: Path):
        if self.content is None:
            write_pdf(destination)
            self.content = destination.read_bytes()
        else:
            destination.write_bytes(self.content)
        return destination


def test_run_import_deduplicates_identical_pdfs(tmp_path: Path, monkeypatch):
    manifest_path = tmp_path / "manifest.json"
    write_manifest(manifest_path)
    monkeypatch.setattr(cli, "KMKDownloader", FakeDownloader)
    monkeypatch.setattr(cli, "LandesportalDownloader", FakeDownloader)

    report = cli.run_import(
        manifest_path,
        tmp_path / "work",
        tmp_path / "out",
        today=TODAY,
        ocr=False,
    )

    assert report["converted"] == 1
    assert report["deduplicated"] == 1
    assert report["errors"] == []
    assert len(report["results"]) == 1
    assert len(list((tmp_path / "out").glob("*.md"))) == 1
    markdown = Path(report["results"][0]["path"]).read_text(encoding="utf-8")
    assert "kmk_download_id: 1" in markdown
    assert "kmk_download_id: 2" in markdown


def test_run_import_marks_ocr_for_review(tmp_path: Path, monkeypatch):
    manifest_path = tmp_path / "manifest.json"
    write_manifest(manifest_path)
    monkeypatch.setattr(cli, "KMKDownloader", FakeDownloader)
    monkeypatch.setattr(cli, "LandesportalDownloader", FakeDownloader)

    def require_review(*args, **kwargs):
        raise OcrReviewRequired("manuelle Prüfung erforderlich")

    monkeypatch.setattr(cli, "convert_pdf", require_review)
    report = cli.run_import(
        manifest_path,
        tmp_path / "work",
        tmp_path / "out",
        today=TODAY,
    )

    assert report["converted"] == 0
    assert report["ocr_review_required"] == 2
    assert all(error["review_required"] for error in report["errors"])
    assert not list((tmp_path / "out").glob("*.md"))
