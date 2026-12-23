from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime
from typing import Any


IDENTITY_FIELDS = (
    "school_type",
    "bildungsgang",
    "bereich",
    "fach",
    "fachbereich",
    "fachrichtung",
    "schwerpunkt",
)


def normalise(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKD", str(value)).casefold()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def parse_kmk_date(value: str) -> date | None:
    try:
        return datetime.strptime(value, "%d.%m.%Y").date()
    except (TypeError, ValueError):
        return None


def valid_landesschulportal(entry: dict[str, Any], today: date) -> bool:
    year = entry.get("year")
    revision = entry.get("revision")
    return not (
        (year is not None and year > today.year)
        or (revision is not None and revision > today.year)
    )


def context_key(context: dict[str, Any]) -> str:
    return json.dumps(context, ensure_ascii=False, sort_keys=True)


def identity_for_context(context: dict[str, Any]) -> tuple[str, ...]:
    return tuple(normalise(context.get(field)) for field in IDENTITY_FIELDS)


def select_landesschulportal(
    entries: list[dict[str, Any]], today: date
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    candidates: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    skipped_future = 0
    for entry in entries:
        if not valid_landesschulportal(entry, today):
            skipped_future += 1
            continue
        for context in entry.get("contexts", []):
            identity = identity_for_context(context)
            candidates.setdefault(identity, []).append({"entry": entry, "context": context})

    selected: dict[int, dict[str, Any]] = {}
    skipped_older = 0
    for identity_candidates in candidates.values():
        ordered = sorted(
            identity_candidates,
            key=lambda item: (
                item["entry"].get("year") or 0,
                item["entry"].get("revision") or 0,
                item["entry"]["detail_id"],
            ),
            reverse=True,
        )
        chosen = ordered[0]
        skipped_older += len(ordered) - 1
        entry = chosen["entry"]
        detail_id = entry["detail_id"]
        if detail_id not in selected:
            selected[detail_id] = {
                "source": "landesschulportal",
                "source_id": detail_id,
                "titles": list(entry.get("titles", [])),
                "year": entry.get("year"),
                "revision": entry.get("revision"),
                "contexts": [],
                "context_keys": set(),
            }
        target = selected[detail_id]
        key = context_key(chosen["context"])
        if key not in target["context_keys"]:
            target["contexts"].append(chosen["context"])
            target["context_keys"].add(key)
        for title in [chosen["context"].get("fach"), *entry.get("titles", [])]:
            if title and title not in target["titles"]:
                target["titles"].append(title)

    result = []
    for item in selected.values():
        item["contexts"].sort(key=context_key)
        item["titles"].sort()
        item["title"] = " / ".join(item["titles"]) or "Lehrplan"
        item["search_titles"] = list(item["titles"])
        del item["context_keys"]
        result.append(item)
    result.sort(key=lambda item: item["source_id"])
    report = {
        "candidates": len(entries),
        "selected": len(result),
        "skipped_future": skipped_future,
        "skipped_older_contexts": skipped_older,
    }
    return result, report


def select_kmk(entries: list[dict[str, Any]], today: date) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    skipped_future = 0
    skipped_invalid_date = 0
    for entry in entries:
        parsed = parse_kmk_date(entry.get("date", ""))
        if parsed is None:
            skipped_invalid_date += 1
            continue
        if parsed > today:
            skipped_future += 1
            continue
        key = normalise(entry.get("landesliste_label") or entry.get("title"))
        groups.setdefault(key, []).append({"entry": entry, "date": parsed})

    selected = []
    skipped_older = 0
    for group in groups.values():
        ordered = sorted(
            group,
            key=lambda item: (item["date"], -item["entry"]["download_id"]),
            reverse=True,
        )
        chosen = ordered[0]
        skipped_older += len(ordered) - 1
        entry = chosen["entry"]
        selected.append(
            {
                "source": "kmk",
                "source_id": entry["download_id"],
                "title": entry["title"],
                "search_titles": [entry["title"]],
                "date": entry["date"],
                "year": chosen["date"].year,
                "revision": None,
                "landesliste_label": entry.get("landesliste_label"),
                "landesliste_page": entry.get("landesliste_page"),
                "contexts": [],
            }
        )
    selected.sort(key=lambda item: item["source_id"])
    report = {
        "candidates": len(entries),
        "selected": len(selected),
        "skipped_future": skipped_future,
        "skipped_invalid_date": skipped_invalid_date,
        "skipped_older_versions": skipped_older,
    }
    return selected, report


def select_entries(
    manifest: dict[str, Any], today: date | None = None
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    today = today or date.today()
    landesschulportal, lp_report = select_landesschulportal(
        manifest.get("landesschulportal", []), today
    )
    kmk, kmk_report = select_kmk(manifest.get("kmk", []), today)
    selected = landesschulportal + kmk
    selected.sort(key=lambda item: (item["source"], item["source_id"]))
    return selected, {
        "today": today.isoformat(),
        "landesschulportal": lp_report,
        "kmk": kmk_report,
        "selected_total": len(selected),
    }


def slugify(value: str, max_length: int = 90) -> str:
    replacements = {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "Ä": "Ae",
        "Ö": "Oe",
        "Ü": "Ue",
        "ß": "ss",
    }
    for source, target in replacements.items():
        value = value.replace(source, target)
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_").lower()
    return (value or "lehrplan")[:max_length].rstrip("_")


def school_code(entry: dict[str, Any]) -> str:
    if entry["source"] == "kmk":
        return "kmk"
    contexts = entry.get("contexts", [])
    school_types = {context.get("school_type") for context in contexts}
    codes = {
        "Berufsschule": "bs",
        "Fachschule": "fs",
        "Berufliches Gymnasium": "gy",
        "Berufsfachschule": "bfs",
        "Fachoberschule": "fos",
        "DUBAS": "dubas",
    }
    if len(school_types) == 1:
        return codes.get(next(iter(school_types)), "lp")
    if school_types == {"Berufliches Gymnasium", "Berufsschule"}:
        return "gy_bs"
    return "lp"


def filename_for(entry: dict[str, Any]) -> str:
    year = entry.get("year") or "ohne_jahr"
    return (
        f"lp_{school_code(entry)}_{slugify(entry['title'])}_{year}_"
        f"{entry['source']}_{entry['source_id']}.md"
    )
