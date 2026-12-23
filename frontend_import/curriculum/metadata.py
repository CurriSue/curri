from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path


def _value(raw: str):
    value = raw.strip()
    if value in {"null", "~"}:
        return None
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[dict, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end = next((index for index in range(1, len(lines)) if lines[index].strip() == "---"), None)
    if end is None:
        return {}, text

    metadata: dict = {}
    contexts: list[dict] = []
    current_context: dict | None = None
    in_contexts = False

    for line in lines[1:end]:
        if not line.strip():
            continue
        if line.strip() == "kontexte:":
            in_contexts = True
            current_context = None
            continue

        if in_contexts:
            if line.startswith("- "):
                current_context = {}
                contexts.append(current_context)
                item = line[2:]
                if ":" in item:
                    key, value = item.split(":", 1)
                    current_context[key.strip()] = _value(value)
                continue
            if line.startswith(" ") and current_context is not None and ":" in line:
                key, value = line.strip().split(":", 1)
                current_context[key.strip()] = _value(value)
                continue
            if not line.startswith(" "):
                in_contexts = False
                current_context = None

        if not in_contexts and not line.startswith(" ") and ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = _value(value)

    metadata["kontexte"] = contexts
    return metadata, "\n".join(lines[end + 1 :])


def slugify(value: str, max_length: int = 60) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    return slug[:max_length].rstrip("-") or "eintrag"


def source_id(path: Path) -> str:
    digest = hashlib.sha1(path.name.encode("utf-8")).hexdigest()[:8]
    return f"{slugify(path.stem, 70)}-{digest}"


def normalize_school_type(value) -> list[str]:
    if not isinstance(value, str) or not value.strip():
        return []
    value = value.strip()
    if "Berufliches Gymnasium/Berufsschule" in value:
        return ["Berufliches Gymnasium", "Berufsschule"]
    mapping = {
        "Berufsfachschule": "Berufsfachschule",
        "Fachoberschule": "Fachoberschule",
        "Fachschule": "Fachschule",
        "Berufliches Gymnasium": "Berufliches Gymnasium",
        "Berufsschule": "Berufsschule",
        "Grundschule": "Grundschule",
        "Oberschule": "Oberschule Sachsen",
        "Oberschule Sachsen": "Oberschule Sachsen",
        "Gymnasium": "Gymnasium",
        "Kindergarten": "Kindergarten",
        "Förderschule": "Förderschule Lernen",
        "Förderschule Lernen": "Förderschule Lernen",
    }
    return [mapping[value]] if value in mapping else []


def infer_school_types(metadata: dict, body: str, filename: str) -> list[str]:
    result: list[str] = []
    for context in metadata.get("kontexte") or []:
        for school_type in normalize_school_type(context.get("school_type")):
            if school_type not in result:
                result.append(school_type)
    if result:
        return result

    lower_name = filename.lower()
    prefix_rules = [
        ("lp_os_", "Oberschule Sachsen"),
        ("lp_gs_", "Grundschule"),
        ("lp_gy_", "Gymnasium"),
        ("lp_bs_", "Berufsschule"),
        ("lp_kmk_", "Berufsschule"),
        ("lp_bfs_", "Berufsfachschule"),
        ("lp_fos_", "Fachoberschule"),
        ("lp_fs_", "Fachschule"),
        ("lp_lp_", "Berufliches Gymnasium"),
        ("lp_daz_", "Oberschule Sachsen"),
        ("lp_ms_", "Gymnasium"),
        ("rahmenplan_gs_", "Grundschule"),
    ]
    if not metadata.get("title"):
        for prefix, school_type in prefix_rules:
            if lower_name.startswith(prefix):
                return [school_type]

    haystack = body[:30000]
    known = [
        "Berufliches Gymnasium/Berufsschule",
        "Berufsfachschule",
        "Fachoberschule",
        "Fachschule",
        "Berufliches Gymnasium",
        "Berufsschule",
        "Grundschule",
        "Oberschule",
        "Gymnasium",
        "Kindergarten",
        "Förderschule",
    ]
    for name in known:
        if name == "Berufliches Gymnasium/Berufsschule":
            if name in haystack:
                return ["Berufliches Gymnasium", "Berufsschule"]
            continue
        if name in haystack:
            return normalize_school_type(name) or [name]

    for prefix, school_type in prefix_rules:
        if lower_name.startswith(prefix):
            return [school_type]
    return []


def source_title(metadata: dict, body: str, path: Path) -> str:
    if metadata.get("title"):
        return str(metadata["title"])
    heading = re.search(r"(?m)^#\s+(.+)$", body)
    if heading:
        return heading.group(1).strip()
    return path.stem


def source_year(metadata: dict) -> str | None:
    for key in ("lehrplanjahr", "ueberarbeitung", "datum"):
        value = metadata.get(key)
        if value is not None:
            return str(value)
    return None
