from click.testing import CliRunner

from pypistale.cli import main

# ── main ──────────────────────────────────────────────────────────────────────


def test_main_no_dependency_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, [])
    assert result.exit_code == 1
    assert "Error: No supported dependency file found." in result.output
    assert isinstance(result.exception, SystemExit)  # clean exit, not a crash


def test_main_transitive_no_lock_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["--transitive"])
    assert result.exit_code == 1
    assert "Error: No uv.lock, poetry.lock or pdm.lock file found." in result.output
