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


class OcrReviewRequired(ConversionError):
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
            if len(text) < 20 and page.get_images():
                if not ocr:
                    raise OcrReviewRequired(
                        "PDF benötigt OCR; die automatische Konvertierung ist nicht erlaubt."
                    )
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
    if ocr_pages:
        raise OcrReviewRequired(
            f"PDF enthält {ocr_pages} OCR-seitige Seite(n); manuelle Prüfung erforderlich."
        )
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


def _read_markdown(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not match:
        raise ConversionError(f"Markdown-Frontmatter fehlt: {path.name}")
    metadata = yaml.safe_load(match.group(1)) or {}
    if not isinstance(metadata, dict):
        raise ConversionError(f"Markdown-Frontmatter ist ungültig: {path.name}")
    return metadata, text[match.end() :]


def _render_markdown(metadata: dict[str, Any], body: str) -> str:
    frontmatter = yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False).strip()
    return f"---\n{frontmatter}\n---\n{body}"


def _pdf_text_body(body: str) -> str:
    return re.sub(r"\A\s*# [^\n]*\n", "", body, count=1)


def deduplicate_markdown(
    results: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for result in results:
        groups.setdefault(result["sha256"], []).append(result)

    unique_results: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    for group in groups.values():
        canonical = group[0]
        if len(group) == 1:
            unique_results.append(canonical)
            continue

        canonical_path = Path(canonical["path"])
        metadata, body = _read_markdown(canonical_path)
        additional_sources = []
        contexts = list(metadata.get("kontexte") or [])
        for duplicate in group[1:]:
            duplicate_path = Path(duplicate["path"])
            duplicate_metadata, duplicate_body = _read_markdown(duplicate_path)
            if _pdf_text_body(duplicate_body) != _pdf_text_body(body):
                raise ConversionError("Identische PDFs haben unterschiedliche Textextraktion.")
            additional_sources.append(duplicate_metadata)
            for context in duplicate_metadata.get("kontexte") or []:
                if context not in contexts:
                    contexts.append(context)

        metadata["zusaetzliche_quellen"] = additional_sources
        if contexts:
            metadata["kontexte"] = contexts
        metadata["dedupliziert"] = True
        metadata["quelle_anzahl"] = len(group)
        merged_markdown = _render_markdown(metadata, body)
        merged_markdown = redact_sensitive_values(merged_markdown)
        assert_no_sensitive_values(merged_markdown)
        canonical_path.write_text(merged_markdown, encoding="utf-8")

        duplicate_sources = []
        for duplicate in group[1:]:
            duplicate_path = Path(duplicate["path"])
            duplicate_path.unlink()
            duplicate_source = {
                "quelle": duplicate["source"],
                "source_id": duplicate["source_id"],
                "filename": duplicate["filename"],
            }
            duplicate_sources.append(duplicate_source)
            duplicates.append(
                {
                    "sha256": canonical["sha256"],
                    "behalten": canonical["filename"],
                    "entfernt": duplicate["filename"],
                    "quelle": duplicate["source"],
                    "source_id": duplicate["source_id"],
                }
            )
        canonical = dict(canonical)
        canonical["duplicate_sources"] = duplicate_sources
        unique_results.append(canonical)

    return unique_results, duplicates
