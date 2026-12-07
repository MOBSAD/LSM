"""Diretórios do LSM seguindo a especificação XDG."""

import os
from pathlib import Path

APP_NAME = "lsm"


def _xdg(var: str, padrao: str) -> Path:
    # Usa a variável XDG se estiver definida e for absoluta; senão, o padrão
    valor = os.environ.get(var, "")
    base = Path(valor) if valor and os.path.isabs(valor) else Path.home() / padrao
    return base / APP_NAME


def config_dir() -> Path:
    """Configurações (ex: ~/.config/lsm)."""
    return _xdg("XDG_CONFIG_HOME", ".config")


def data_dir() -> Path:
    """Dados persistentes, como o banco (ex: ~/.local/share/lsm)."""
    return _xdg("XDG_DATA_HOME", ".local/share")


def state_dir() -> Path:
    """Estado volátil, como o bloco ativo (ex: ~/.local/state/lsm)."""
    return _xdg("XDG_STATE_HOME", ".local/state")


def ensure_dirs() -> None:
    """Cria todos os diretórios do app, se ainda não existirem."""
    for d in (config_dir(), data_dir(), state_dir()):
        d.mkdir(parents=True, exist_ok=True)
