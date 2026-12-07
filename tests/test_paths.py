from pathlib import Path

from lsm import paths


def test_respeita_variaveis_xdg(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "c"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "d"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "s"))
    assert paths.config_dir() == tmp_path / "c" / "lsm"
    assert paths.data_dir() == tmp_path / "d" / "lsm"
    assert paths.state_dir() == tmp_path / "s" / "lsm"


def test_variavel_relativa_cai_no_padrao(monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", "relativo")
    assert paths.data_dir() == Path.home() / ".local/share/lsm"


def test_ensure_dirs_cria_tudo(monkeypatch, tmp_path):
    for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME"):
        monkeypatch.setenv(var, str(tmp_path / var))
    paths.ensure_dirs()
    assert paths.config_dir().is_dir()
    assert paths.data_dir().is_dir()
    assert paths.state_dir().is_dir()
