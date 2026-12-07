"""Tema escuro: paleta Fusion + folha de estilo (QSS) enxuta."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

QSS = """
QWidget#raiz { background: #1c1d23; }

QLabel#titulo { font-size: 22px; font-weight: 700; }
QLabel#meta { color: #8b8d99; font-size: 12px; }
QLabel#hora { color: #8b8d99; font-weight: 600; }
QLabel#rowTitulo { font-size: 14px; font-weight: 600; }
QLabel#rowTitulo[apagado="true"] { color: #6b6d79; }
QLabel#tag { color: #98c379; font-weight: 600; }
QLabel#tag[apagado="true"] { color: #6b6d79; }

QFrame#row { background: #25262e; border: 1px solid #2f303a; border-radius: 10px; }
QFrame#row[estado="em_andamento"] { background: #1f2a26; border: 1px solid #3d5a45; }
QFrame#row[estado="concluido"], QFrame#row[estado="cancelado"] { background: #202128; }

QFrame#agora { background: #1f2a26; border: 1px solid #3d5a45; border-radius: 12px; }
QLabel#agoraTitulo { font-size: 18px; font-weight: 700; }
QLabel#agoraTempo { font-size: 28px; font-weight: 700; color: #98c379; }
QLabel#agoraTempo[alerta="true"] { color: #e06c75; }

QPushButton {
    background: #2d2f3a; border: 1px solid #3a3c48; border-radius: 8px; padding: 7px 14px;
}
QPushButton:hover { background: #353845; }
QPushButton#primario { background: #7aa2f7; color: #10121a; border: none; font-weight: 600; }
QPushButton#primario:hover { background: #8fb2ff; }

QToolButton#menuBtn {
    background: transparent; border: none; border-radius: 8px;
    padding: 4px 10px; font-size: 16px; color: #a0a2ae;
}
QToolButton#menuBtn:hover { background: #353845; }
QToolButton#menuBtn::menu-indicator { image: none; width: 0px; }

QListWidget { background: transparent; border: none; outline: none; }
QProgressBar { background: #1a1b21; border: none; border-radius: 5px; }
QProgressBar::chunk { background: #98c379; border-radius: 5px; }

QLineEdit, QPlainTextEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox {
    background: #25262e; border: 1px solid #3a3c48; border-radius: 6px; padding: 5px 8px;
}
QMenu { background: #25262e; border: 1px solid #3a3c48; padding: 6px; }
QMenu::item { padding: 7px 18px; border-radius: 6px; }
QMenu::item:selected { background: #353845; }
"""


def aplicar_tema(app: QApplication) -> None:
    app.setStyle("Fusion")

    fundo = QColor(30, 30, 36)
    base = QColor(24, 24, 29)
    texto = QColor(228, 228, 232)
    destaque = QColor(122, 162, 247)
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
    app.setStyleSheet(QSS)
