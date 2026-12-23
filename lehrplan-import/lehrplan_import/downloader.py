from __future__ import annotations

import html
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests


LANDESPORTAL_BASE = "https://www.schulportal.sachsen.de"
KMK_DOWNLOAD_BASE = (
    "https://www.kmk.org/service/servicebereich-berufliche-schulen/"
    "downloadbereich-rahmenlehrplaene"
)


class DownloadError(RuntimeError):
    pass


def _check_pdf(response: requests.Response, source_id: int) -> bytes:
    content = response.content
    if not content.startswith(b"%PDF"):
        raise DownloadError(f"Quelle {source_id} lieferte kein PDF.")
    return content


def _retry_request(
    session: requests.Session,
    method: str,
    url: str,
    source_id: int,
    sleep=time.sleep,
    **kwargs: Any,
) -> requests.Response:
    for attempt in range(2):
        try:
            response = session.request(method, url, timeout=60, **kwargs)
            if response.status_code == 429 and attempt == 0:
                sleep(60)
                continue
            if response.status_code >= 500 and attempt == 0:
                sleep(5)
                continue
            response.raise_for_status()
            return response
        except requests.RequestException:
            if attempt == 0:
                sleep(5)
                continue
            raise DownloadError(f"Download der Quelle {source_id} fehlgeschlagen.") from None
    raise DownloadError(f"Download der Quelle {source_id} fehlgeschlagen.")


class KMKDownloader:
    def __init__(self, session: requests.Session | None = None, sleep=time.sleep) -> None:
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": "Mozilla/5.0 lehrplan-import"})
        self.sleep = sleep

    def download(self, entry: dict[str, Any], destination: Path) -> Path:
        source_id = int(entry["source_id"])
        response = _retry_request(
            self.session,
            "GET",
            KMK_DOWNLOAD_BASE,
            source_id,
            sleep=self.sleep,
            params={
                "tx_fedownloads_single[action]": "forceDownload",
                "tx_fedownloads_single[controller]": "Downloads",
                "tx_fedownloads_single[download]": str(source_id),
                "type": "150",
            },
        )
        destination.write_bytes(_check_pdf(response, source_id))
        return destination


class LandesportalDownloader:
    def __init__(self, session: requests.Session | None = None, sleep=time.sleep) -> None:
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": "Mozilla/5.0 lehrplan-import"})
        self.sleep = sleep
        self._token: str | None = None

    def _get_token(self) -> str:
        if self._token:
            return self._token
        response = _retry_request(
            self.session,
            "GET",
            urljoin(LANDESPORTAL_BASE, "/lplandb/index.php"),
            0,
            sleep=self.sleep,
        )
        match = re.search(
            r"LehrplansucheInitSearchField\(0,\s*0,\s*['\"]token=([^'\"]+)",
            response.text,
        )
        if not match:
            raise DownloadError("Die öffentliche Suche konnte nicht initialisiert werden.")
        self._token = match.group(1)
        return self._token

    def _search_queries(self, entry: dict[str, Any]) -> list[str]:
        titles = entry.get("search_titles", []) or [entry["title"]]
        stopwords = {
            "für", "und", "der", "die", "das", "mit", "im", "in", "des",
            "den", "dem", "ein", "eine", "eines", "von", "zu", "am", "auf",
            "nach", "bei", "oder", "sowie",
        }
        queries: list[str] = []
        seen: set[str] = set()
        for title in titles:
            words = re.findall(r"[\wÄÖÜäöüß-]+", title)
            candidates = [title]
            candidates.extend(part.strip() for part in title.split("/") if part.strip())
            candidates.extend(words)
            candidates.extend(" ".join(words[index:index + 2]) for index in range(min(4, max(0, len(words) - 1))))
            for candidate in candidates:
                candidate = candidate.strip()
                key = candidate.casefold()
                if len(candidate) < 3 or key in seen or candidate.casefold() in stopwords:
                    continue
                seen.add(key)
                queries.append(candidate)
        return queries[:20]

    def _detail_url(self, entry: dict[str, Any]) -> str | None:
        source_id = int(entry["source_id"])
        token = self._get_token()
        for title in self._search_queries(entry):
            response = _retry_request(
                self.session,
                "POST",
                urljoin(LANDESPORTAL_BASE, "/lplandb/index.php"),
                source_id,
                sleep=self.sleep,
                data={
                    "lplansearchfield": title,
                    "aktion": "searchText",
                    "sucharten": "2",
                    "token": token,
                },
            )
            links = [html.unescape(link) for link in re.findall(r"href=[\"']([^\"']+)[\"']", response.text)]
            for link in links:
                if re.search(rf"[?&]lplanid={source_id}(?:&|$)", link):
                    return urljoin(LANDESPORTAL_BASE, link)
        return None

    def download(self, entry: dict[str, Any], destination: Path) -> Path:
        source_id = int(entry["source_id"])
        detail_url = self._detail_url(entry)
        if not detail_url:
            raise DownloadError(f"Detailseite der Quelle {source_id} wurde nicht gefunden.")
        detail = _retry_request(
            self.session,
            "GET",
            detail_url,
            source_id,
            sleep=self.sleep,
        )
        if detail.content.startswith(b"%PDF"):
            destination.write_bytes(_check_pdf(detail, source_id))
            return destination
        links = [html.unescape(link) for link in re.findall(r"href=[\"']([^\"']+)[\"']", detail.text)]
        file_links = [
            link
            for link in links
            if f"/lplandb/lehrplan/file/{source_id}/" in link
        ]
        if not file_links:
            raise DownloadError(f"PDF-Link der Quelle {source_id} wurde nicht gefunden.")
        response = _retry_request(
            self.session,
            "GET",
            urljoin(LANDESPORTAL_BASE, file_links[0]),
            source_id,
            sleep=self.sleep,
        )
        destination.write_bytes(_check_pdf(response, source_id))
        return destination


def download_entry(
    entry: dict[str, Any], destination: Path, sleep=time.sleep
) -> Path:
    if entry["source"] == "kmk":
        return KMKDownloader(sleep=sleep).download(entry, destination)
    return LandesportalDownloader(sleep=sleep).download(entry, destination)
