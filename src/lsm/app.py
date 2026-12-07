"""Janela mínima, só para validar PySide6 + Wayland. A UI real vem no Módulo 4."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget

from lsm import __version__
from lsm.paths import config_dir, data_dir, state_dir


class JanelaBase(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"LSM {__version__}")
        self.resize(480, 240)

        texto = (
            f"<h2>LSM — Linux Schedule Manager</h2>"
            f"<p>Setup OK. Qt rodando na plataforma: <b>{QApplication.platformName()}</b></p>"
            f"<small>config: {config_dir()}<br>"
            f"dados: {data_dir()}<br>"
            f"estado: {state_dir()}</small>"
        )
        label = QLabel(texto)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setTextFormat(Qt.TextFormat.RichText)

        layout = QVBoxLayout()
        layout.addWidget(label)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("lsm")
    janela = JanelaBase()
    janela.show()
    return app.exec()
