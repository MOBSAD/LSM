"""Inicialização do app gráfico."""

import sys

from PySide6.QtWidgets import QApplication

from lsm.core.agenda import Agenda
from lsm.data.db import conectar
from lsm.data.repo import Repositorio
from lsm.ui.main_window import MainWindow
from lsm.ui.tema import aplicar_tema


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("lsm")
    app.setDesktopFileName("lsm")  # app_id no Wayland (útil para window rules)
    aplicar_tema(app)

    conn = conectar()
    janela = MainWindow(Agenda(Repositorio(conn)))
    janela.show()

    codigo = app.exec()
    conn.close()
    return codigo
