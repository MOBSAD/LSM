"""Diálogo de fricção: cooldown + justificativa antes de sair do foco."""

from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)


class FriccaoDialog(QDialog):
    def __init__(
        self,
        acao: str,  # "concluir" | "cancelar"
        faltam_s: int,
        cooldown_s: int,
        min_chars: int,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._acao = acao
        self._min = min_chars
        self._restante = cooldown_s

        self.setWindowTitle("Antes de sair do foco")
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)

        m, s = divmod(faltam_s, 60)
        aviso = QLabel(f"Ainda faltam {m}:{s:02d} neste bloco.\nPor que você quer {acao} agora?")
        aviso.setWordWrap(True)
        lay.addWidget(aviso)

        self.texto = QPlainTextEdit()
        self.texto.setPlaceholderText(f"Escreva o motivo (mín. {min_chars} caracteres)")
        self.texto.setFixedHeight(90)
        self.texto.textChanged.connect(self._atualizar)
        lay.addWidget(self.texto)

        linha = QHBoxLayout()
        linha.addStretch(1)
        self.btn_ok = QPushButton()
        self.btn_ok.clicked.connect(self.accept)
        self.btn_voltar = QPushButton("Voltar ao bloco")
        self.btn_voltar.setObjectName("primario")
        self.btn_voltar.setDefault(True)
        self.btn_voltar.clicked.connect(self.reject)
        linha.addWidget(self.btn_ok)
        linha.addWidget(self.btn_voltar)
        lay.addLayout(linha)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tique)
        self.timer.start(1000)
        self._atualizar()
        self.texto.setFocus()

    def _tique(self) -> None:
        if self._restante > 0:
            self._restante -= 1
        self._atualizar()

    def _atualizar(self) -> None:
        n = len(self.texto.toPlainText().strip())
        if self._restante > 0:
            self.btn_ok.setText(f"Aguarde {self._restante}s…")
        elif n < self._min:
            self.btn_ok.setText(f"Escreva o motivo ({n}/{self._min})")
        else:
            self.btn_ok.setText(f"Confirmar e {self._acao}")
        self.btn_ok.setEnabled(self._restante <= 0 and n >= self._min)

    def justificativa(self) -> str:
        return self.texto.toPlainText().strip()
