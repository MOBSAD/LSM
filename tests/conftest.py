"""Fixtures compartilhadas: banco em memória, relógio fixo e agenda pronta."""

from __future__ import annotations

from datetime import datetime

import pytest

from lsm.core.agenda import Agenda
from lsm.data.db import conectar
from lsm.data.repo import Repositorio

DIA = datetime(2026, 12, 7)


class Relogio:
    """Relógio controlável: mude `.t` para avançar o tempo."""

    def __init__(self, t: datetime) -> None:
        self.t = t

    def __call__(self) -> datetime:
        return self.t


@pytest.fixture
def h():
    """h(10, 30) -> 2026-12-07 10:30."""
    return lambda hora, minuto=0: DIA.replace(hour=hora, minute=minuto)


@pytest.fixture
def relogio(h):
    return Relogio(h(9))


@pytest.fixture
def conn():
    c = conectar(":memory:")
    yield c
    c.close()


@pytest.fixture
def agenda(conn, relogio):
    return Agenda(Repositorio(conn), agora=relogio)


@pytest.fixture
def tarefa(agenda):
    trabalho = agenda.criar_trabalho("Estudos")
    return agenda.criar_tarefa(trabalho.id, "Ler capítulo")
