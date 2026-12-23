from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .metadata import parse_frontmatter, slugify, source_id, source_title, source_year, infer_school_types

OPERATOREN = [
    "Einblick gewinnen",
    "Kennen und Beherrschen",
    "Kennen",
    "Beherrschen",
    "Übertragen",
    "Anwenden",
    "Beurteilen",
    "Sich positionieren",
    "Gestalten",
]

OPERATOR_RE = re.compile(
    r"(?m)^\s*(Einblick gewinnen|Kennen und Beherrschen|Kennen|Beherrschen|Übertragen|Anwenden|Beurteilen|Sich positionieren|Gestalten)\s*/?\s*$"
)
LERNFELD_RE = re.compile(r"(?m)^Lernfeld\s+(\d+)\s*(?::\s*(.*))?$")
LERNBEREICH_RE = re.compile(r"(?m)^Lernbereich\s+(\d+)\s*:\s*(.+)$")
KLASSENSTUFE_RE = re.compile(r"(?m)^Klassenstufe\s+(\d+)\s*$")
MAJOR_HEADING_RE = re.compile(
    r"(?m)^\s*(Lernbereich\s+\d+|Klassenstufe\s+\d+|Lernfeld\s+\d+|Hauptschulbildungsgang|Realschulbildungsgang)\b"
)


@dataclass
class ConvertedSource:
    registry: dict
    data: dict
    warnings: list[str]


def clean_text(value: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", value.replace("\r", "")).strip()


def first_line(value: str) -> str:
    for line in value.splitlines():
        if line.strip():
            title = re.sub(r"[\uf000-\uf0ff]", "", line)
            title = title.replace("**", "").replace("```", "")
            title = re.sub(r"^[-*•]\s*", "", title).strip()
            return title[:180].rstrip()
    return ""


def label_text(section: str, label: str, stop_labels: list[str]) -> str:
    lines = section.splitlines()
    start = None
    initial: list[str] = []
    pattern = re.compile(rf"^\s*{re.escape(label)}\s*:\s*(.*)$", re.IGNORECASE)
    for index, line in enumerate(lines):
        match = pattern.match(line)
        if match:
            start = index + 1
            if match.group(1).strip():
                initial.append(match.group(1).strip())
            break
    if start is None:
        return ""

    collected = initial[:]
    stop_patterns = [re.compile(rf"^\s*{re.escape(stop)}\s*:", re.IGNORECASE) for stop in stop_labels]
    for line in lines[start:]:
        if re.match(r"^\s*---\s*$", line):
            break
        if any(pattern.match(line) for pattern in stop_patterns):
            break
        collected.append(line)
    return clean_text("\n".join(collected))


def stage_from_context(body: str, position: int) -> tuple[str, str, dict | None, bool]:
    current_class: int | None = None
    current_track: str | None = None
    current_area: dict | None = None
    current_wahl = False

    for line in body[:position].splitlines():
        if re.match(r"^\s*Hauptschulbildungsgang\s*$", line):
            current_track = "hs"
            current_area = None
            current_wahl = False
            continue
        if re.match(r"^\s*Realschulbildungsgang\s*$", line):
            current_track = "rs"
            current_area = None
            current_wahl = False
            continue
        class_match = re.match(r"^\s*Klassenstufe\s+(\d+)\s*$", line)
        if class_match:
            current_class = int(class_match.group(1))
            current_area = None
            current_wahl = False
            continue
        if re.match(r"^\s*Lernbereiche mit Wahlcharakter", line):
            current_wahl = True
            continue
        area_match = re.match(r"^\s*Lernbereich\s+(\d+)\s*:\s*(.+)$", line)
        if area_match:
            number = int(area_match.group(1))
            title = area_match.group(2).strip() or f"Lernbereich {number}"
            ustd_match = re.search(r"(\d+)\s*Ustd\.?", title)
            ustd = int(ustd_match.group(1)) if ustd_match else None
            if ustd_match:
                title = title[: ustd_match.start()].strip(" :")
            current_area = {"number": number, "title": title, "ustd": ustd}

    if current_class is None:
        return "lehrplan", "Lehrplan", current_area, current_wahl
    if current_track:
        return (
            f"{current_track}-{current_class}",
            f"Klasse {current_class} ({current_track.upper()})",
            current_area,
            current_wahl,
        )
    return f"kl-{current_class}", f"Klasse {current_class}", current_area, current_wahl


def make_goal(
    fach_id: str,
    stage_id: str,
    area_number: int,
    title: str,
    text: str,
    operator: str = "",
    contents: str = "",
) -> dict:
    slug = slugify(f"{operator} {title}".strip(), 50)
    base = f"{fach_id}-{stage_id}-lb{area_number}-{slug}"
    goal: dict = {
        "id": base,
        "titel": title or operator or "Lernziel",
        "text": text,
        "unterziele": [],
    }
    if operator:
        goal["operator"] = operator
    if contents:
        goal["unterziele"].append(
            {
                "id": f"{base}-u1",
                "titel": "Inhalte",
                "text": contents,
                "unterunterziele": [],
            }
        )
    return goal


def make_competency(fach_id: str, stage_id: str, position: int, title: str, text: str) -> dict:
    return {
        "id": f"{fach_id}-{stage_id}-kompetenzen-{position}",
        "stufe": stage_id,
        "position": position,
        "titel": title,
        "text": text,
        "nachweis": {},
    }


def make_area(
    fach_id: str,
    stage_id: str,
    number: int,
    title: str,
    ustd: int | None,
    wahl: bool,
    goals: list[dict],
) -> dict:
    return {
        "id": f"{fach_id}-{stage_id}-lb{number}",
        "nummer": number,
        "stufe": stage_id,
        "titel": title,
        "ustd": ustd,
        "wahl": wahl,
        "lernziele": goals,
    }


def convert_lernfelder(fach_id: str, body: str) -> tuple[list[dict], list[dict], list[dict], list[str]]:
    matches = list(LERNFELD_RE.finditer(body))
    candidates: dict[tuple[int, str], dict] = {}
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        section = body[match.start() : end]
        number = int(match.group(1))
        year_match = re.search(r"(\d+)\.\s*Ausbildungsjahr", section)
        year = year_match.group(1) if year_match else "lehrplan"
        key = (number, year)
        if key not in candidates or len(section) > len(candidates[key]["section"]):
            candidates[key] = {
                "number": number,
                "year": year,
                "title": (match.group(2) or "").strip(),
                "section": section,
            }

    if not candidates:
        return [], [], [], []

    stages: dict[str, dict] = {}
    areas: list[dict] = []
    competencies: list[dict] = []
    warnings: list[str] = []
    area_numbers: dict[str, int] = {}
    missing_ziel = 0

    for item in sorted(candidates.values(), key=lambda entry: (entry["year"] == "lehrplan", entry["year"], entry["number"])):
        section = item["section"]
        year = item["year"]
        stage_id = f"aj-{year}" if year != "lehrplan" else "lehrplan"
        stage_title = f"{year}. Ausbildungsjahr" if year != "lehrplan" else "Lehrplan"
        stages[stage_id] = {"id": stage_id, "titel": stage_title}
        area_numbers[stage_id] = area_numbers.get(stage_id, 0) + 1
        area_number = area_numbers[stage_id]

        title = item["title"] or first_line(section)
        if not title:
            title = f"Lernfeld {item['number']}"
        full_title = f"Lernfeld {item['number']}: {title}" if item["title"] else f"Lernfeld {item['number']}"
        ziel = label_text(section, "Ziel", ["Inhalte"])
        inhalt = label_text(section, "Inhalte", [])
        if not ziel:
            ziel = clean_text(section)
            missing_ziel += 1
        ustd_match = re.search(r"Zeitrichtwert\s*:\s*(\d+)\s*Stunden", section)
        ustd = int(ustd_match.group(1)) if ustd_match else None
        goal = make_goal(fach_id, stage_id, area_number, full_title, ziel, contents=inhalt)
        areas.append(make_area(fach_id, stage_id, area_number, full_title, ustd, False, [goal]))
        competencies.append(make_competency(fach_id, stage_id, len(competencies) + 1, full_title, ziel))

    if missing_ziel:
        warnings.append(f"{missing_ziel} Lernfelder ohne erkennbaren Zielabschnitt; Volltext verwendet")
    return list(stages.values()), competencies, areas, warnings


def convert_operatoren(fach_id: str, body: str) -> tuple[list[dict], list[dict], list[dict], list[str]]:
    major_starts = [match.start() for match in MAJOR_HEADING_RE.finditer(body)]
    content_start = min(major_starts) if major_starts else 0
    matches = [match for match in OPERATOR_RE.finditer(body) if match.start() >= content_start]
    if not matches:
        return [], [], [], []

    stages: dict[str, dict] = {}
    areas: list[dict] = []
    competencies: list[dict] = []
    area_goals: dict[tuple[str, int], list[dict]] = {}
    area_meta: dict[tuple[str, int], dict] = {}
    used_area_numbers: dict[str, set[int]] = {}
    warnings: list[str] = []

    for index, match in enumerate(matches):
        next_operator = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        next_major = min((start for start in major_starts if start > match.start()), default=len(body))
        end = min(next_operator, next_major)
        block = clean_text(body[match.end() : end])
        if not block:
            continue

        stage_id, stage_title, current_area, current_wahl = stage_from_context(body, match.start())
        stages[stage_id] = {"id": stage_id, "titel": stage_title}
        operator = match.group(1)
        title = first_line(block) or operator
        contents = label_text(block, "Inhalte", [])

        if current_area is None:
            area_key = (stage_id, 1)
            area_title = "Lernziele"
            ustd = None
        else:
            area_key = (stage_id, current_area["number"])
            area_title = current_area["title"] or f"Lernbereich {current_area['number']}"
            ustd = current_area["ustd"]

        used = used_area_numbers.setdefault(stage_id, set())
        if area_key in area_meta:
            area_number = area_key[1]
        else:
            area_number = area_key[1]
            while area_number in used:
                area_number += 1
            area_key = (stage_id, area_number)
            used.add(area_number)
            area_meta[area_key] = {"title": area_title, "ustd": ustd, "wahl": current_wahl}

        goal = make_goal(fach_id, stage_id, area_number, title, block, operator=operator, contents=contents)
        area_goals.setdefault(area_key, []).append(goal)
        competencies.append(make_competency(fach_id, stage_id, len(competencies) + 1, title, block))

    for (stage_id, area_number), goals in area_goals.items():
        meta = area_meta[(stage_id, area_number)]
        areas.append(
            make_area(
                fach_id,
                stage_id,
                area_number,
                meta["title"],
                meta["ustd"],
                meta["wahl"],
                goals,
            )
        )

    if not areas:
        return [], [], [], warnings
    return list(stages.values()), competencies, areas, warnings


def convert_lernbereiche(fach_id: str, body: str) -> tuple[list[dict], list[dict], list[dict], list[str]]:
    matches = list(LERNBEREICH_RE.finditer(body))
    if not matches:
        return [], [], [], []

    stages: dict[str, dict] = {}
    areas: list[dict] = []
    competencies: list[dict] = []
    warnings: list[str] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        section = clean_text(body[match.start() : end])
        stage_id, stage_title, _, current_wahl = stage_from_context(body, match.start())
        stages[stage_id] = {"id": stage_id, "titel": stage_title}
        number = int(match.group(1))
        title = match.group(2).strip()
        ustd_match = re.search(r"(\d+)\s*Ustd\.?", title)
        ustd = int(ustd_match.group(1)) if ustd_match else None
        if ustd_match:
            title = title[: ustd_match.start()].strip(" :")
        text = clean_text(body[match.end() : end]) or title
        contents = label_text(section, "Inhalte", [])
        goal = make_goal(fach_id, stage_id, number, title, text, contents=contents)
        areas.append(make_area(fach_id, stage_id, number, title, ustd, current_wahl, [goal]))
        competencies.append(make_competency(fach_id, stage_id, len(competencies) + 1, title, text))

    return list(stages.values()), competencies, areas, warnings


def convert_generic(fach_id: str, body: str, title: str) -> tuple[list[dict], list[dict], list[dict], list[str]]:
    matches = list(KLASSENSTUFE_RE.finditer(body))
    if not matches:
        stage = {"id": "lehrplan", "titel": "Lehrplan"}
        text = clean_text(body)
        goal = make_goal(fach_id, "lehrplan", 1, title, text)
        area = make_area(fach_id, "lehrplan", 1, "Lehrplan", None, False, [goal])
        competency = make_competency(fach_id, "lehrplan", 1, title, text)
        return [stage], [competency], [area], ["Keine strukturierten Lernziele erkannt; vollständiger Quelltext übernommen"]

    stages: list[dict] = []
    areas: list[dict] = []
    competencies: list[dict] = []
    warnings: list[str] = []
    missing_ziele = 0
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        number = int(match.group(1))
        stage_id, stage_title, _, _ = stage_from_context(body, match.end())
        stages.append({"id": stage_id, "titel": stage_title})
        text = clean_text(body[match.start() : end])
        goal_title = first_line(text) or f"Klasse {number}"
        goal = make_goal(fach_id, stage_id, 1, goal_title, text)
        areas.append(make_area(fach_id, stage_id, 1, "Lernziele", None, False, [goal]))
        competencies.append(make_competency(fach_id, stage_id, len(competencies) + 1, goal_title, text))
        missing_ziele += 1
    if missing_ziele:
        warnings.append(f"{missing_ziele} Klassenstufen ohne erkannte Lernziele; Volltext verwendet")
    return stages, competencies, areas, warnings


def normalize_data(data: dict) -> dict:
    seen_ids: set[str] = set()

    def unique_id(value: str) -> str:
        if value not in seen_ids:
            seen_ids.add(value)
            return value
        counter = 2
        while f"{value}-{counter}" in seen_ids:
            counter += 1
        new_value = f"{value}-{counter}"
        seen_ids.add(new_value)
        return new_value

    stages: list[dict] = []
    seen_stages: set[str] = set()
    for stage in data.get("stufen", []):
        if stage["id"] not in seen_stages:
            seen_stages.add(stage["id"])
            stages.append(stage)
    data["stufen"] = stages

    used_area_numbers: dict[str, set[int]] = {}
    for area in data.get("lernbereiche", []):
        stage_id = area["stufe"]
        used = used_area_numbers.setdefault(stage_id, set())
        number = area["nummer"]
        while number in used:
            number += 1
        used.add(number)
        area["nummer"] = number
        area["id"] = unique_id(area["id"])
        for goal in area.get("lernziele", []):
            goal["id"] = unique_id(goal["id"])
            for unterziel in goal.get("unterziele", []):
                unterziel["id"] = unique_id(unterziel["id"])
                for unterunterziel in unterziel.get("unterunterziele", []):
                    unterunterziel["id"] = unique_id(unterunterziel["id"])

    positions: dict[str, int] = {}
    for competency in data.get("kompetenzen", []):
        stage_id = competency["stufe"]
        positions[stage_id] = positions.get(stage_id, 0) + 1
        competency["position"] = positions[stage_id]
        competency["id"] = unique_id(competency["id"])
    return data


def convert_source(path: Path) -> list[ConvertedSource]:
    text = path.read_text(encoding="utf-8", errors="replace")
    metadata, body = parse_frontmatter(text)
    school_types = infer_school_types(metadata, body, path.name) or ["Sonstige"]
    title = source_title(metadata, body, path)
    year = source_year(metadata)
    base_id = source_id(path)
    has_lernfelder = bool(LERNFELD_RE.search(body))
    has_operatoren = bool(OPERATOR_RE.search(body))
    has_lernbereiche = bool(LERNBEREICH_RE.search(body))

    converted: list[ConvertedSource] = []
    for school_type in school_types:
        fach_id = base_id if len(school_types) == 1 else f"{base_id}-{slugify(school_type, 30)}"
        if has_lernfelder:
            stufen, kompetenzen, lernbereiche, warnings = convert_lernfelder(fach_id, body)
        elif has_operatoren:
            stufen, kompetenzen, lernbereiche, warnings = convert_operatoren(fach_id, body)
            if not lernbereiche and has_lernbereiche:
                stufen, kompetenzen, lernbereiche, warnings = convert_lernbereiche(fach_id, body)
        elif has_lernbereiche:
            stufen, kompetenzen, lernbereiche, warnings = convert_lernbereiche(fach_id, body)
        else:
            stufen, kompetenzen, lernbereiche, warnings = convert_generic(fach_id, body, title)

        if not lernbereiche:
            stufen, kompetenzen, lernbereiche, warnings = convert_generic(fach_id, body, title)

        context = (metadata.get("kontexte") or [{}])[0]
        registry = {
            "id": fach_id,
            "titel": title,
            "schulart": school_type,
            "icon": "book",
            "aktiv": True,
            "quelle": f"sources/{path.name}",
            "lehrplanjahr": year,
            "kontext": context,
        }
        data = normalize_data({
            "stufen": stufen,
            "kompetenzen": kompetenzen,
            "lernbereiche": lernbereiche,
            "metadaten": {
                "quelle": f"sources/{path.name}",
                "sha256": metadata.get("sha256"),
                "detail_id": metadata.get("detail_id"),
                "kmk_download_id": metadata.get("kmk_download_id"),
                "kontexte": metadata.get("kontexte") or [],
            },
        })
        converted.append(ConvertedSource(registry=registry, data=data, warnings=warnings))
    return converted
