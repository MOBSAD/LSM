from lsm.core.agenda import Agenda
from lsm.data.db import MIGRACOES, conectar
from lsm.data.repo import Repositorio


def test_dados_persistem_ao_reabrir(tmp_path, relogio, h):
    caminho = tmp_path / "teste.db"

    conn = conectar(caminho)
    Agenda(Repositorio(conn), agora=relogio).agendar_rapido("A", "tarefa", h(10), h(11))
    conn.close()

    conn2 = conectar(caminho)  # reabrir não pode refazer migração nem perder dados
    assert conn2.execute("PRAGMA user_version").fetchone()[0] == len(MIGRACOES)
    agenda2 = Agenda(Repositorio(conn2), agora=relogio)
    assert len(agenda2.agenda_do_dia(h(0).date())) == 1
    conn2.close()
