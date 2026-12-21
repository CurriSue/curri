import base64

import pytest

from pipeline import nextcloud


class FakeResponse:
    def __init__(self, status=201):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b""


class FakeOpener:
    def __init__(self):
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        return FakeResponse()


def valid_material(**overrides):
    entry = {
        "id": "material-1",
        "blockId": "kl7-lb1-ziel",
        "typ": "pdf",
        "titel": "Arbeitsblatt",
        "url": "material/arbeitsblatt.pdf",
    }
    entry.update(overrides)
    return entry


def test_remote_paths_cannot_contain_parent_traversal():
    with pytest.raises(ValueError):
        nextcloud.normalise_remote_path("Lernpfad/../privat")


def test_material_validation_accepts_nextcloud_relative_paths():
    assert nextcloud.validate_materialien([valid_material()]) == [valid_material()]


@pytest.mark.parametrize("url", ["javascript:alert(1)", "//example.test/datei.pdf", "datei.pdf"])
def test_material_validation_rejects_unsafe_urls(url):
    with pytest.raises(ValueError):
        nextcloud.validate_materialien([valid_material(url=url)])


def test_school_html_embeds_materials_without_script_breakout():
    html = '<html><body><div id="app"></div><script>var app = true;</script></body></html>'
    materials = [valid_material(titel="</script><script>alert(1)</script>")]

    result = nextcloud.school_html(html, materials)

    assert "window.SCHULVERSION = true" in result
    assert "window.SCHULMATERIALIEN" in result
    assert "</script><script>alert(1)</script>" not in result
    assert "\\u003c/script\\u003e" in result


def test_webdav_upload_uses_configured_root_and_basic_auth():
    opener = FakeOpener()
    client = nextcloud.NextcloudClient(
        "https://cloud.example.test/",
        "teacher",
        "app-password",
        root="/Schule/Lernpfad",
        opener=opener,
    )

    client.upload_bytes("material/datei.pdf", b"pdf", "application/pdf")

    put = next(request for request in opener.requests if request.get_method() == "PUT")
    assert put.full_url == (
        "https://cloud.example.test/remote.php/dav/files/teacher/"
        "Schule/Lernpfad/material/datei.pdf"
    )
    expected = base64.b64encode(b"teacher:app-password").decode()
    assert put.get_header("Authorization") == "Basic " + expected
    assert put.data == b"pdf"


def test_nextcloud_requires_https():
    with pytest.raises(ValueError):
        nextcloud.NextcloudClient("http://cloud.example.test", "teacher", "secret")
