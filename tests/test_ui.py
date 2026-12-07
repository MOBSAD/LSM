import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # antes de importar o Qt

from datetime import datetime, timedelta  # noqa: E402

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from lsm.core.agenda import Agenda  # noqa: E402
from lsm.data.repo import Repositorio  # noqa: E402
from lsm.ui.friccao import FriccaoDialog  # noqa: E402
from lsm.ui.main_window import MainWindow  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_friccao_exige_cooldown_e_texto(qapp):
    dlg = FriccaoDialog("concluir", faltam_s=600, cooldown_s=10, min_chars=5)
    assert not dlg.btn_ok.isEnabled()

    dlg.texto.setPlainText("motivo válido")
    assert not dlg.btn_ok.isEnabled()  # o cooldown ainda está rodando

    for _ in range(10):
        dlg._tique()
    assert dlg.btn_ok.isEnabled()

    dlg.texto.setPlainText("abc")
    assert not dlg.btn_ok.isEnabled()  # justificativa curta demais
    dlg.timer.stop()


def test_banner_so_aparece_com_bloco_ativo(qapp, conn):
    agenda = Agenda(Repositorio(conn))  # relógio real: a janela usa datetime.now()
    janela = MainWindow(agenda)
    janela.timer.stop()

    janela._tique()
    assert janela.agora.isHidden()
    assert not janela.lbl_vazio.isHidden()  # dia vazio mostra a orientação

    trabalho = agenda.criar_trabalho("Estudos")
    tarefa = agenda.criar_tarefa(trabalho.id, "Teste de UI")
    inicio = datetime.now().replace(second=0, microsecond=0) + timedelta(minutes=10)
    bloco = agenda.criar_bloco(tarefa.id, inicio, inicio + timedelta(minutes=30))
    agenda.iniciar_bloco(bloco.id)

    janela._tique()
    assert not janela.agora.isHidden()
    assert janela.lbl_agora_titulo.text() == "Teste de UI"
