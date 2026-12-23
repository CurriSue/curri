from pathlib import Path

from lehrplan_import.downloader import KMKDownloader, LandesportalDownloader


class FakeResponse:
    status_code = 200
    content = b"%PDF-test"

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return FakeResponse()


def test_kmk_downloader_uses_public_download_id(tmp_path: Path):
    session = FakeSession()
    downloader = KMKDownloader(session=session)
    destination = tmp_path / "kmk.pdf"

    downloader.download({"source_id": 12605}, destination)

    assert destination.read_bytes() == b"%PDF-test"
    params = session.calls[0][2]["params"]
    assert params["tx_fedownloads_single[download]"] == "12605"
    assert params["type"] == "150"


def test_landesportal_search_has_short_fallbacks():
    downloader = LandesportalDownloader(session=FakeSession())
    entry = {
        "source_id": 857,
        "title": "Ökologischer Landbau",
        "search_titles": ["Ökologischer Landbau"],
    }

    queries = downloader._search_queries(entry)

    assert "Ökologischer Landbau" in queries
    assert "Landbau" in queries
