import pytest
import httpx
from packaging.version import parse

from pypistale.checker import fetch_newest_release, run_check

# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def setup_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "requirements.txt").write_text("requests==2.28.0\n")

    (tmp_path / "uv.lock").write_text(
        "[[package]]\n" 'name = "click"\n' 'version = "8.0.0"\n'
    )
    return tmp_path


# ── fetch_newest_release ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_fetch_newest_release_valid_package():
    async with httpx.AsyncClient() as client:
        result = await fetch_newest_release("requests", client)
        assert result is not None
        assert "release" in result
        assert "date" in result


@pytest.mark.asyncio
async def test_fetch_newest_release_nonexistent_package():
    async with httpx.AsyncClient() as client:
        result = await fetch_newest_release("thispackagedoesnotexistonpypi", client)
        assert result is None


@pytest.mark.asyncio
async def test_fetch_newest_release_returns_newest_release():
    async with httpx.AsyncClient() as client:
        result = await fetch_newest_release("requests", client)
        assert result is not None
        # requests 2.0.0 was released in 2013, any current version will be newer
        assert parse(result["release"]) > parse("2.0.0")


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

# ── run_check ───────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_run_check(setup_files):
    # smoke test: just check it completes without raising exceptions
    await run_check(transitive=False)


@pytest.mark.asyncio
async def test_run_check_json_output(setup_files):
    result = await run_check(transitive=False, json_output=True)

    assert isinstance(result, list)
    assert len(result) > 0

    assert "latest_pypi_version" in result[0]
    assert "project_version" in result[0]

    assert result[0]["name"] == "requests"
    assert isinstance(result[0]["days_since_pypi_update"], int)


@pytest.mark.asyncio
async def test_run_check_json_returns_none_without_flag(setup_files):
    result = await run_check(transitive=False, json_output=False)
    assert result is None


@pytest.mark.asyncio
async def test_run_check_transitive_json_output(setup_files):
    result = await run_check(transitive=True, json_output=True)

    assert isinstance(result, list)
    assert len(result) > 0

    assert "latest_pypi_version" in result[0]
    assert "project_version" in result[0]

    assert result[0]["name"] == "click"
    assert isinstance(result[0]["days_since_pypi_update"], int)
