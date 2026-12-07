"""Configuração do LSM em ~/.config/lsm/config.json (leitura tolerante, com padrões)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from lsm.paths import config_dir, ensure_dirs


@dataclass
class Bloqueios:
    ativo: bool = False
    modo: str = "avisar"  # "avisar" | "fechar"
    apps: list[str] = field(default_factory=list)  # nome do processo, como no `ps -e`


@dataclass
class Config:
    cooldown_s: int = 10  # espera antes de poder confirmar um encerramento cedo
    justificativa_min: int = 5  # mínimo de caracteres da justificativa
    aviso_min: int = 5  # avisa N min antes do fim do bloco (0 desliga)
    lembrete_estouro_min: int = 5  # repete o aviso a cada N min após o fim (0 desliga)
    bloqueios: Bloqueios = field(default_factory=Bloqueios)


def caminho_config() -> Path:
    return config_dir() / "config.json"


def _int(dados: dict, chave: str, padrao: int) -> int:
    v = dados.get(chave, padrao)
    ok = isinstance(v, int) and not isinstance(v, bool) and v >= 0
    return v if ok else padrao


def _de_dict(dados: dict) -> Config:
    padrao = Config()
    bl = dados.get("bloqueios")
    bl = bl if isinstance(bl, dict) else {}
    apps = bl.get("apps", [])
    modo = bl.get("modo", "avisar")
    return Config(
        cooldown_s=_int(dados, "cooldown_s", padrao.cooldown_s),
        justificativa_min=_int(dados, "justificativa_min", padrao.justificativa_min),
        aviso_min=_int(dados, "aviso_min", padrao.aviso_min),
        lembrete_estouro_min=_int(dados, "lembrete_estouro_min", padrao.lembrete_estouro_min),
        bloqueios=Bloqueios(
            ativo=bl.get("ativo") is True,
            modo=modo if modo in ("avisar", "fechar") else "avisar",
            apps=(
                [a.strip() for a in apps if isinstance(a, str) and a.strip()]
                if isinstance(apps, list)
                else []
            ),
        ),
    )


def carregar_config() -> Config:
    """Lê o arquivo a cada chamada (editar o JSON vale sem reiniciar nada)."""
    try:
        dados = json.loads(caminho_config().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Config()
    return _de_dict(dados) if isinstance(dados, dict) else Config()


def salvar_config(cfg: Config) -> None:
    ensure_dirs()
    texto = json.dumps(asdict(cfg), indent=2, ensure_ascii=False) + "\n"
    caminho_config().write_text(texto, encoding="utf-8")


def garantir_config() -> Path:
    """Cria o arquivo com os padrões, se ainda não existir."""
    if not caminho_config().exists():
        salvar_config(Config())
    return caminho_config()
