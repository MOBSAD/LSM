"""Smoke test do Módulo 2: relógio fixo, banco temporário, regras principais."""

import tempfile
from datetime import datetime
from pathlib import Path

from lsm.core.agenda import Agenda
from lsm.core.errors import (
    ConflitoHorarioError,
    TransicaoInvalidaError,
    ValidacaoError,
)
from lsm.core.models import StatusBloco, StatusTarefa
from lsm.data.db import conectar
from lsm.data.repo import Repositorio

AGORA = datetime(2026, 12, 7, 9, 0, 0)  # relógio fixo


def h(hora: int, minuto: int = 0) -> datetime:
    return AGORA.replace(hour=hora, minute=minuto)


def esperar(excecao, fn, *args, **kwargs) -> None:
    try:
        fn(*args, **kwargs)
    except excecao:
        return
    raise AssertionError(f"esperava {excecao.__name__}")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        caminho = Path(tmp) / "teste.db"
        conn = conectar(caminho)
        ag = Agenda(Repositorio(conn), agora=lambda: AGORA)

        # trabalhos e tarefas
        trab = ag.criar_trabalho("Estudos")
        esperar(ValidacaoError, ag.criar_trabalho, "estudos")  # nome duplicado (NOCASE)
        esperar(ValidacaoError, ag.criar_trabalho, "   ")
        t1 = ag.criar_tarefa(trab.id, "Ler capítulo 3", estimativa_min=60)
        t2 = ag.criar_tarefa(trab.id, "Exercícios")
        esperar(ValidacaoError, ag.criar_tarefa, trab.id, "x", estimativa_min=0)

        # blocos e conflitos
        b1 = ag.criar_bloco(t1.id, h(10), h(11))
        esperar(ConflitoHorarioError, ag.criar_bloco, t2.id, h(10, 30), h(11, 30))
        b2 = ag.criar_bloco(t2.id, h(11), h(12))  # colado: permitido
        esperar(ValidacaoError, ag.criar_bloco, t2.id, h(8), h(8, 30))  # passado
        esperar(ValidacaoError, ag.criar_bloco, t2.id, h(14), h(14, 2))  # curto demais
        esperar(ValidacaoError, ag.criar_bloco, t2.id, h(14), h(23))  # > 8h

        # reagendar (ignora o próprio bloco no conflito)
        b1 = ag.reagendar_bloco(b1.id, h(10, 15), h(11))
        assert b1.reagendamentos == 1
        esperar(ConflitoHorarioError, ag.reagendar_bloco, b1.id, h(11), h(12, 30))

        # ciclo de vida
        ag.iniciar_bloco(b1.id)
        assert ag.bloco_ativo().id == b1.id
        esperar(ValidacaoError, ag.iniciar_bloco, b2.id)  # só um ativo por vez
        esperar(TransicaoInvalidaError, ag.reagendar_bloco, b1.id, h(15), h(16))
        ag.concluir_bloco(b1.id)
        assert ag.bloco_ativo() is None
        esperar(TransicaoInvalidaError, ag.cancelar_bloco, b1.id)  # estado final

        # bloco concluído libera o horário
        # (b1 foi concluído, então o slot 10:15–10:45 está livre de novo)
        b3 = ag.criar_bloco(t1.id, h(10, 15), h(10, 45))
        assert b3.id is not None

        # concluir tarefa cancela blocos planejados
        ag.concluir_tarefa(t2.id)
        assert ag.repo.obter_bloco(b2.id).status is StatusBloco.CANCELADO
        assert ag.repo.obter_tarefa(t2.id).status is StatusTarefa.CONCLUIDA
        esperar(ValidacaoError, ag.criar_bloco, t2.id, h(16), h(17))

        # arquivar bloqueia novas tarefas
        ag.arquivar_trabalho(trab.id)
        esperar(ValidacaoError, ag.criar_tarefa, trab.id, "Nova")
        assert ag.repo.listar_trabalhos() == []

        # persistência: fecha e reabre o arquivo
        conn.close()
        conn2 = conectar(caminho)
        ag2 = Agenda(Repositorio(conn2), agora=lambda: AGORA)
        assert len(ag2.agenda_do_dia(AGORA.date())) == 3
        conn2.close()

    print("Módulo 2: tudo OK")


if __name__ == "__main__":
    main()
