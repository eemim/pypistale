import httpx
import pytest

from pypistale.checker import fetch_newest_release, run_check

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


# ── run_check (offline, mocked HTTP) ──────────────────────────────────────────


def fake_pypi(request: httpx.Request) -> httpx.Response:
    """Serve 'requests' as a known package; every other package is a 404."""
    if request.url.path == "/pypi/requests/json":
        releases = {"2.32.0": [{"upload_time": "2024-05-20T00:00:00"}]}
        return httpx.Response(200, json={"releases": releases})
    return httpx.Response(404, json={"message": "Not Found"})


@pytest.fixture
def requirements_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "requirements.txt").write_text(
        "requests==2.28.0\nnot-a-real-package\n"
    )
    return tmp_path


@pytest.mark.asyncio
async def test_run_check_json_output_offline(requirements_dir):
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake_pypi)) as client:
        result = await run_check(json_output=True, client=client)

    # The unknown package is reported on stderr and left out of the results
    assert result is not None
    assert len(result) == 1
    assert result[0]["name"] == "requests"
    assert result[0]["latest_pypi_version"] == "2.32.0"
    assert result[0]["project_version"] == "==2.28.0"
    assert isinstance(result[0]["days_since_pypi_update"], int)


@pytest.mark.asyncio
async def test_run_check_prints_without_json(requirements_dir, capsys):
    async with httpx.AsyncClient(transport=httpx.MockTransport(fake_pypi)) as client:
        result = await run_check(client=client)

    assert result is None
    out = capsys.readouterr().out
    assert "requests: ==2.28.0 -> 2.32.0" in out
