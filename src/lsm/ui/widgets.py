"""Linha de bloco da agenda."""

from __future__ import annotations

from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QToolButton,
    QVBoxLayout,
)

from lsm.core.models import Bloco, StatusBloco


def _menu(pai: QFrame, acoes: list[tuple[str, callable]]) -> QToolButton:
    btn = QToolButton(pai)
    btn.setObjectName("menuBtn")
    btn.setText("⋯")
    btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    menu = QMenu(btn)
    for texto, fn in acoes:
        menu.addAction(texto).triggered.connect(fn)
    btn.setMenu(menu)
    return btn


class BlocoRow(QFrame):
    iniciar = Signal(int)
    reagendar = Signal(int)
    cancelar = Signal(int)
    excluir = Signal(int)

    def __init__(self, b: Bloco, titulo: str, trabalho: str, parent=None) -> None:
        super().__init__(parent)
        bid = b.id
        encerrado = b.status in (StatusBloco.CONCLUIDO, StatusBloco.CANCELADO)
        self.setObjectName("row")
        self.setProperty("estado", b.status.value)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 12, 10, 12)
        lay.setSpacing(16)

        hora = QLabel(f"{b.inicio:%H:%M} – {b.fim:%H:%M}")
        hora.setObjectName("hora")
        hora.setMinimumWidth(100)
        lay.addWidget(hora)

        centro = QVBoxLayout()
        centro.setSpacing(2)
        lbl = QLabel()
        lbl.setObjectName("rowTitulo")
        lbl.setProperty("apagado", encerrado)
        if b.status is StatusBloco.CANCELADO:
            lbl.setTextFormat(Qt.TextFormat.RichText)
            lbl.setText(f"<s>{escape(titulo)}</s>")
        else:
            lbl.setTextFormat(Qt.TextFormat.PlainText)
            lbl.setText(titulo)
        centro.addWidget(lbl)

        meta_txt = f"{trabalho} · {b.duracao_min} min"
        if b.reagendamentos:
            meta_txt += f" · reagendado {b.reagendamentos}x"
        if b.motivo:
            meta_txt += f" · {b.motivo}"
        meta = QLabel(meta_txt)
        meta.setObjectName("meta")
        meta.setTextFormat(Qt.TextFormat.PlainText)
        centro.addWidget(meta)
        lay.addLayout(centro, 1)

        if b.status is StatusBloco.PLANEJADO:
            btn = QPushButton("▶ Iniciar")
            btn.setObjectName("primario")
            btn.clicked.connect(lambda: self.iniciar.emit(bid))
            lay.addWidget(btn)
            acoes = [
                ("Reagendar…", lambda: self.reagendar.emit(bid)),
                ("Cancelar…", lambda: self.cancelar.emit(bid)),
                ("Excluir", lambda: self.excluir.emit(bid)),
            ]
        elif b.status is StatusBloco.EM_ANDAMENTO:
            tag = QLabel("● em andamento")
            tag.setObjectName("tag")
            lay.addWidget(tag)
            acoes = [("Cancelar…", lambda: self.cancelar.emit(bid))]
        else:
            tag = QLabel("✔ concluído" if b.status is StatusBloco.CONCLUIDO else "cancelado")
            tag.setObjectName("tag")
            tag.setProperty("apagado", True)
            lay.addWidget(tag)
            acoes = [("Excluir", lambda: self.excluir.emit(bid))]
        lay.addWidget(_menu(self, acoes))
