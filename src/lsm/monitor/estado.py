"""Estado atual do LSM, para barras (waybar etc.) e scripts."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from lsm.core.agenda import Agenda
from lsm.paths import ensure_dirs, state_dir


def caminho_estado() -> Path:
    return state_dir() / "estado.json"


def _fmt(segundos: int) -> str:
    m, s = divmod(abs(segundos), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _calcular(agenda: Agenda, agora: datetime) -> dict:
    base = {"atualizado_em": _iso(agora)}

    ativo = agenda.bloco_ativo()
    if ativo is not None:
        tarefa = agenda.obter_tarefa(ativo.tarefa_id)
        trab = agenda.obter_trabalho(tarefa.trabalho_id)
        restante = int((ativo.fim - agora).total_seconds())
        estourado = restante <= 0
        texto = (
            f"⏰ {tarefa.titulo} +{_fmt(restante)}"
            if estourado
            else f"▶ {tarefa.titulo} {_fmt(restante)}"
        )
        return {
            **base,
            "estado": "ativo",
            "texto": texto,
            "bloco_id": ativo.id,
            "titulo": tarefa.titulo,
            "trabalho": trab.nome,
            "inicio": _iso(ativo.inicio),
            "fim": _iso(ativo.fim),
            "restante_s": restante,
            "estourado": estourado,
        }

    proximo = agenda.proximo_bloco()
    if proximo is not None:
        tarefa = agenda.obter_tarefa(proximo.tarefa_id)
        return {
            **base,
            "estado": "livre",
            "texto": f"Próximo {proximo.inicio:%H:%M} · {tarefa.titulo}",
            "proximo": {"titulo": tarefa.titulo, "inicio": _iso(proximo.inicio)},
        }

    return {**base, "estado": "livre", "texto": "Livre"}


def publicar(estado: dict) -> None:
    """Grava o estado de forma atômica (quem lê nunca vê arquivo pela metade)."""
    ensure_dirs()
    destino = caminho_estado()
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, destino)


def limpar() -> None:
    caminho_estado().unlink(missing_ok=True)


def estado_atual(agenda: Agenda, agora: datetime) -> dict:
    """Estado completo, já com os campos que o Waybar espera (text, class, tooltip)."""
    estado = _calcular(agenda, agora)
    estado["text"] = estado["texto"]
    estado["class"] = "estourado" if estado.get("estourado") else estado["estado"]

    if estado["estado"] == "ativo":
        estado["tooltip"] = (
            f"{estado['trabalho']}\n{estado['inicio'][11:16]} – {estado['fim'][11:16]}"
        )
    elif "proximo" in estado:
        estado["tooltip"] = f"Próximo bloco: {estado['proximo']['titulo']}"
    else:
        estado["tooltip"] = "Nenhum bloco planejado"
    return estado
