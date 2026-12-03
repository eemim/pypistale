import pytest
from pypistale.parsers import get_dependency_file

# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def setup_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        "[project]\n"
        'name = "myproject"\n'
        'version = "0.1.0"\n'
        'description = "A sample project"\n'
        "dependencies = [\n"
        '        "requests==2.28.0"\n'
        "]\n"
    )
    (tmp_path / "uv.lock").write_text(
        "[[package]]\n" 'name = "click"\n' 'version = "8.0.0"\n'
    )
    return tmp_path


# ── get_dependency_file ───────────────────────────────────────────────────────


def test_get_dependency_file_no_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(FileNotFoundError):
        get_dependency_file()


def test_get_dependency_file_transitive_false(setup_files):
    result = get_dependency_file(transitive=False)
    assert "requests" in result
    assert "click" not in result


def test_get_dependency_file_transitive_uses_lockfile(setup_files):
    result = get_dependency_file(transitive=True)
    assert "click" in result
    assert "requests" not in result


def test_transitive_ignores_pipfile_lock(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "Pipfile.lock").write_text('{"default": {"requests": {}}}')
    with pytest.raises(FileNotFoundError):
        get_dependency_file(transitive=True)


def test_transitive_uses_poetry_lock(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "poetry.lock").write_text(
        "[[package]]\n" 'name = "click"\n' 'version = "8.0.0"\n'
    )
    assert get_dependency_file(transitive=True) == {"click": "8.0.0"}


def test_transitive_uses_pdm_lock(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pdm.lock").write_text(
        "[metadata]\n"
        'groups = ["default"]\n'
        "\n"
        "[[package]]\n"
        'name = "click"\n'
        'version = "8.0.0"\n'
        'requires_python = ">=3.7"\n'
        'dependencies = ["colorama; platform_system == \\"Windows\\""]\n'
        "files = [\n"
        '    {file = "click-8.0.0-py3-none-any.whl", hash = "sha256:abc"},\n'
        "]\n"
    )
    assert get_dependency_file(transitive=True) == {"click": "8.0.0"}


def test_pyproject_toml_preferred_over_requirements(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        "[project]\n" "dependencies = [\n" '    "requests==2.28.0"\n' "]\n"
    )
    (tmp_path / "requirements.txt").write_text("click>=8.0.0\n")
    result = get_dependency_file(transitive=False)
    assert "requests" in result
    assert "click" not in result

def test_empty_pyproject_falls_back_to_requirements(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        "[project]\n"
        'name = "myproject"\n'
    )  # no dependencies defined
    (tmp_path / "requirements.txt").write_text("requests==2.28.0\n")
    result = get_dependency_file(transitive=False)
    assert "requests" in result


def test_merges_requirements_and_requirements_dev(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "requirements.txt").write_text("requests==2.28.0\n")
    (tmp_path / "requirements-dev.txt").write_text("pytest>=8.0.0\n")
    result = get_dependency_file(transitive=False)
    assert "requests" in result
    assert "pytest" in result


def test_requirements_dev_ignored_when_toml_present(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        "[project]\n"
        "dependencies = [\n"
        '    "requests==2.28.0"\n'
        "]\n"
    )
    (tmp_path / "requirements-dev.txt").write_text("pytest>=8.0.0\n")
    result = get_dependency_file(transitive=False)
    assert "requests" in result
    assert "pytest" not in result
