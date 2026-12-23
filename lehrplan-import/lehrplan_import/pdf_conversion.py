from __future__ import annotations

import hashlib
import io
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import fitz
import yaml

from .selection import filename_for


class ConversionError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@lru_cache(maxsize=1)
def _ocr_engine():
    from rapidocr import RapidOCR

    return RapidOCR()


def _ocr_page(page: fitz.Page) -> str:
    try:
        import numpy as np
        from PIL import Image

        pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        image = Image.open(io.BytesIO(pixmap.tobytes("png")))
        output = _ocr_engine()(np.array(image))
        texts = getattr(output, "txts", ()) or ()
        return "\n".join(texts)
    except ImportError as error:
        raise ConversionError("OCR-Abhängigkeiten sind nicht installiert.") from error
    except Exception as error:
        raise ConversionError(f"OCR fehlgeschlagen: {error}") from error


def extract_pages(pdf_path: Path, ocr: bool = True) -> tuple[list[str], int]:
    try:
        document = fitz.open(pdf_path)
    except Exception as error:
        raise ConversionError(f"PDF konnte nicht geöffnet werden: {error}") from error
    pages: list[str] = []
    ocr_pages = 0
    try:
        for page in document:
            text = page.get_text("text").strip()
            if ocr and len(text) < 20 and page.get_images():
                text = _ocr_page(page).strip()
                ocr_pages += 1
            pages.append(text)
    finally:
        document.close()
    if not pages or sum(len(page) for page in pages) < 100:
        raise ConversionError("PDF enthält keine ausreichend lesbare Textmenge.")
    return pages, ocr_pages


def metadata_for(entry: dict[str, Any], pdf_hash: str) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "title": entry["title"],
        "quelle": entry["source"],
        "lehrplanjahr": entry.get("year"),
        "ueberarbeitung": entry.get("revision"),
        "sha256": pdf_hash,
    }
    if entry["source"] == "kmk":
        metadata.update(
            {
                "kmk_download_id": entry["source_id"],
                "datum": entry.get("date"),
                "landeslisten_bezug": entry.get("landesliste_label"),
                "landeslisten_seite": entry.get("landesliste_page"),
            }
        )
    else:
        metadata.update(
            {
                "detail_id": entry["source_id"],
                "kontexte": entry.get("contexts", []),
            }
        )
    return {key: value for key, value in metadata.items() if value is not None}


def redact_sensitive_values(text: str) -> str:
    patterns = (
        (r"\b(lplansc|lplanmatsc|token)=[^\s&\"']+", lambda match: f"{match.group(1)}=[redacted]"),
        (r"\b(csrf|api[_-]?key)([:=])[^\s&\"']+", lambda match: f"{match.group(1)}{match.group(2)}[redacted]"),
        (r"(authorization:\s*bearer\s+)[^\s]+", lambda match: f"{match.group(1)}[redacted]"),
    )
    for pattern, replace in patterns:
        text = re.sub(pattern, replace, text, flags=re.I)
    return text


def assert_no_sensitive_values(markdown: str) -> None:
    patterns = (
        r"lplansc=(?!\[redacted\])[^\s&\"']+",
        r"token=(?!\[redacted\])[a-fA-F0-9]{16,}",
        r"csrf=(?!\[redacted\])[^\s&\"']+",
        r"authorization:\s*bearer\s+(?!\[redacted\])\S+",
        r"api[_-]?key\s*[:=](?!\[redacted\])[^\s&\"']+",
    )
    if any(re.search(pattern, markdown, re.I) for pattern in patterns):
        raise ConversionError("Möglicher Secret-Wert in der konvertierten Datei erkannt.")


def convert_pdf(
    pdf_path: Path,
    entry: dict[str, Any],
    output_dir: Path,
    ocr: bool = True,
) -> dict[str, Any]:
    pdf_hash = sha256_file(pdf_path)
    pages, ocr_pages = extract_pages(pdf_path, ocr=ocr)
    body = "\n\n---\n\n".join(page for page in pages if page)
    metadata = metadata_for(entry, pdf_hash)
    frontmatter = yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False).strip()
    markdown = f"---\n{frontmatter}\n---\n\n# {entry['title']}\n\n{body}\n"
    markdown = redact_sensitive_values(markdown)
    assert_no_sensitive_values(markdown)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / filename_for(entry)
    output_path.write_text(markdown, encoding="utf-8")
    return {
        "source": entry["source"],
        "source_id": entry["source_id"],
        "path": str(output_path),
        "filename": output_path.name,
        "sha256": pdf_hash,
        "pages": len(pages),
        "ocr_pages": ocr_pages,
        "characters": len(body),
    }
