import io
from pathlib import Path

import fitz
import pytest
from PIL import Image

from lehrplan_import.pdf_conversion import (
    ConversionError,
    OcrReviewRequired,
    _ocr_page,
    assert_no_sensitive_values,
    convert_pdf,
    deduplicate_markdown,
    extract_pages,
    redact_sensitive_values,
)


def entry():
    return {
        "source": "landesschulportal",
        "source_id": 339,
        "title": "Bäcker",
        "year": 2004,
        "revision": 2020,
        "contexts": [{"school_type": "Berufsschule", "fach": "Bäcker"}],
    }


def make_text_pdf(path: Path) -> None:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Lehrplan Baecker\n" + "\n".join(["Kennen der Zutaten"] * 10))
    document.save(path)
    document.close()


def test_convert_pdf_creates_markdown_with_metadata(tmp_path: Path):
    pdf_path = tmp_path / "input.pdf"
    make_text_pdf(pdf_path)

    result = convert_pdf(pdf_path, entry(), tmp_path / "out", ocr=False)
    markdown = Path(result["path"]).read_text(encoding="utf-8")

    assert result["pages"] == 1
    assert result["ocr_pages"] == 0
    assert "detail_id: 339" in markdown
    assert "sha256:" in markdown
    assert "# Bäcker" in markdown
    assert "Kennen der Zutaten" in markdown


def test_invalid_pdf_is_rejected(tmp_path: Path):
    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_text("not a pdf", encoding="utf-8")

    with pytest.raises(ConversionError):
        convert_pdf(pdf_path, entry(), tmp_path / "out", ocr=False)


def test_ocr_page_reads_rapidocr_text(monkeypatch):
    class Output:
        txts = ("Erste Zeile", "Zweite Zeile")

    monkeypatch.setattr(
        "lehrplan_import.pdf_conversion._ocr_engine",
        lambda: lambda image: Output(),
    )
    document = fitz.open()
    page = document.new_page()

    assert _ocr_page(page) == "Erste Zeile\nZweite Zeile"
    document.close()


def test_blank_pages_do_not_trigger_ocr(tmp_path: Path, monkeypatch):
    pdf_path = tmp_path / "blank-page.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Lehrplan\n" + "\n".join(["Text"] * 30))
    document.new_page()
    document.save(pdf_path)
    document.close()
    monkeypatch.setattr(
        "lehrplan_import.pdf_conversion._ocr_page",
        lambda page: (_ for _ in ()).throw(AssertionError("OCR sollte nicht aufgerufen werden")),
    )

    pages, ocr_pages = extract_pages(pdf_path, ocr=True)

    assert len(pages) == 2
    assert ocr_pages == 0


def test_ocr_none_is_treated_as_empty(monkeypatch):
    class Output:
        txts = None

    monkeypatch.setattr(
        "lehrplan_import.pdf_conversion._ocr_engine",
        lambda: lambda image: Output(),
    )
    document = fitz.open()
    page = document.new_page()

    assert _ocr_page(page) == ""
    document.close()


def test_convert_pdf_requires_manual_review_for_ocr(tmp_path: Path, monkeypatch):
    pdf_path = tmp_path / "input.pdf"
    make_text_pdf(pdf_path)
    monkeypatch.setattr(
        "lehrplan_import.pdf_conversion.extract_pages",
        lambda *args, **kwargs: (["OCR Text"], 1),
    )

    with pytest.raises(OcrReviewRequired):
        convert_pdf(pdf_path, entry(), tmp_path / "out", ocr=True)

    assert not list((tmp_path / "out").glob("*.md"))


def test_no_ocr_does_not_silently_skip_image_pages(tmp_path: Path):
    pdf_path = tmp_path / "image-page.pdf"
    document = fitz.open()
    page = document.new_page()
    image = Image.new("RGB", (20, 20), "white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    page.insert_image(page.rect, stream=buffer.getvalue())
    document.save(pdf_path)
    document.close()

    with pytest.raises(OcrReviewRequired):
        extract_pages(pdf_path, ocr=False)


def test_identical_pdfs_are_merged_with_all_source_metadata(tmp_path: Path):
    pdf_path = tmp_path / "input.pdf"
    make_text_pdf(pdf_path)
    output_dir = tmp_path / "out"
    first = convert_pdf(pdf_path, entry(), output_dir, ocr=False)
    second_entry = entry()
    second_entry.update(
        {
            "source_id": 340,
            "title": "Bäcker Alternativ",
            "contexts": [{"school_type": "Berufsschule", "fach": "Alternative"}],
        }
    )
    second = convert_pdf(pdf_path, second_entry, output_dir, ocr=False)

    results, duplicates = deduplicate_markdown([first, second])

    assert len(results) == 1
    assert len(duplicates) == 1
    assert results[0]["duplicate_sources"][0]["source_id"] == 340
    assert len(list(output_dir.glob("*.md"))) == 1
    markdown = Path(results[0]["path"]).read_text(encoding="utf-8")
    assert "dedupliziert: true" in markdown
    assert "quelle_anzahl: 2" in markdown
    assert "detail_id: 340" in markdown
    assert "Alternative" in markdown


def test_source_tokens_are_redacted():
    text = "https://example.invalid/?token=0123456789abcdef&lplansc=secret"

    redacted = redact_sensitive_values(text)

    assert "token=[redacted]" in redacted
    assert "lplansc=[redacted]" in redacted
    assert_no_sensitive_values(redacted)


def test_sensitive_values_are_rejected():
    with pytest.raises(ConversionError):
        assert_no_sensitive_values("lplansc=secret")
