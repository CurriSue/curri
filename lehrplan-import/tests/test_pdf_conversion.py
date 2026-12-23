from pathlib import Path

import fitz
import pytest

from lehrplan_import.pdf_conversion import (
    ConversionError,
    _ocr_page,
    assert_no_sensitive_values,
    convert_pdf,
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


def test_convert_pdf_creates_markdown_with_metadata(tmp_path: Path):
    pdf_path = tmp_path / "input.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Lehrplan Baecker\n" + "\n".join(["Kennen der Zutaten"] * 10))
    document.save(pdf_path)
    document.close()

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


def test_sensitive_values_are_rejected():
    with pytest.raises(ConversionError):
        assert_no_sensitive_values("lplansc=secret")
