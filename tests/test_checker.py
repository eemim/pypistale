import httpx
import pytest

from pypistale.checker import fetch_newest_release

# ── fetch_newest_release (offline, mocked HTTP) ───────────────────────────────


def mock_client(status_code: int = 200, **response_kwargs) -> httpx.AsyncClient:

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, **response_kwargs)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_fetch_newest_release_skips_versions_without_files():
    releases = {
        "1.0.0": [{"upload_time": "2020-01-01T00:00:00"}],
        "2.0.0": [],  # newest version has no files, should be skipped
    }
    async with mock_client(json={"releases": releases}) as client:
        result = await fetch_newest_release("pkg", client)
    assert result == {"release": "1.0.0", "date": "2020-01-01T00:00:00"}


@pytest.mark.asyncio
async def test_fetch_newest_release_not_found():
    async with mock_client(404, json={"message": "Not Found"}) as client:
        assert await fetch_newest_release("pkg", client) is None


@pytest.mark.asyncio
async def test_fetch_newest_release_server_error():
    async with mock_client(503, text="Service Unavailable") as client:
        assert await fetch_newest_release("pkg", client) is None


@pytest.mark.asyncio
async def test_fetch_newest_release_invalid_json():
    async with mock_client(text="<html>not json</html>") as client:
        assert await fetch_newest_release("pkg", client) is None
