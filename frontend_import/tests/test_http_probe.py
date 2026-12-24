import asyncio

from curriculum.http_probe import (
    LehrplanFrontendHttpProbe,
    github_connector,
    read_repository,
)


class FakeResponse:
    status_code = 200

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"full_name": "CurriSue/curri", "private": False}


class FakeHttpClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *args) -> None:
        return None

    async def get(self, path: str) -> FakeResponse:
        assert path == "/repos/CurriSue/curri"
        return FakeResponse()


class FakeGitHub:
    def http_client(self):
        return FakeHttpClient()


def test_probe_is_read_only_and_uses_http_connector() -> None:
    assert github_connector.connector_name == "github_http"
    assert github_connector.run_as.value == "deployment"
    assert github_connector.auto_auth is False
    assert LehrplanFrontendHttpProbe.__name__ == "LehrplanFrontendHttpProbe"


def test_probe_returns_repository_metadata() -> None:
    result = asyncio.run(read_repository.__original_func__(github=FakeGitHub()))

    assert result == {
        "status": 200,
        "full_name": "CurriSue/curri",
        "private": False,
    }
