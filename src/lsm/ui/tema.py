"""Tema escuro simples sobre o estilo Fusion."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


def aplicar_tema(app: QApplication) -> None:
    app.setStyle("Fusion")

    fundo = QColor(30, 30, 36)
    base = QColor(24, 24, 29)
    texto = QColor(228, 228, 232)
    destaque = QColor(97, 175, 239)
    apagado = QColor(120, 120, 128)

    p = QPalette()
    R = QPalette.ColorRole
    p.setColor(R.Window, fundo)
    p.setColor(R.WindowText, texto)
    p.setColor(R.Base, base)
    p.setColor(R.AlternateBase, fundo)
    p.setColor(R.ToolTipBase, base)
    p.setColor(R.ToolTipText, texto)
    p.setColor(R.Text, texto)
    p.setColor(R.Button, QColor(45, 45, 54))
    p.setColor(R.ButtonText, texto)
    p.setColor(R.BrightText, QColor(255, 85, 85))
    p.setColor(R.Link, destaque)
    p.setColor(R.Highlight, destaque)
    p.setColor(R.HighlightedText, QColor(0, 0, 0))
    for papel in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, papel, apagado)
    app.setPalette(p)
