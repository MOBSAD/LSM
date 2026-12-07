"""Tema escuro: paleta Fusion + folha de estilo (QSS)."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

QSS = """
QWidget#raiz { background: #1c1d23; }

/* ---------- sidebar ---------- */
QFrame#sidebar { background: #16171c; border-right: 1px solid #2a2b33; }
QLabel#logo { font-size: 20px; font-weight: 700; color: #7aa2f7; }
QPushButton#nav {
    text-align: left; padding: 10px 14px; border: none; border-radius: 8px;
    background: transparent; color: #a0a2ae;
}
QPushButton#nav:hover { background: #22232b; }
QPushButton#nav:checked { background: #2a2c3a; color: #ffffff; font-weight: 600; }

/* ---------- textos ---------- */
QLabel#titulo { font-size: 22px; font-weight: 700; }
QLabel#subtitulo { font-size: 15px; font-weight: 600; }
QLabel#meta { color: #8b8d99; font-size: 12px; }
QLabel#hora { color: #8b8d99; font-weight: 600; min-width: 42px; }
QLabel#cardTitulo { font-size: 14px; font-weight: 600; }
QLabel[apagado="true"] { color: #6b6d79; }

/* ---------- cartões ---------- */
QFrame#card {
    background: #25262e; border: 1px solid #2f303a; border-radius: 10px;
}
QFrame#card[estado="planejado"] { border-left: 4px solid #7aa2f7; }
QFrame#card[estado="em_andamento"] { border-left: 4px solid #98c379; }
QFrame#card[estado="concluido"],
QFrame#card[estado="cancelado"],
QFrame#card[estado="concluida"] { border-left: 4px solid #3a3b46; }

QFrame#painel {
    background: #202128; border: 1px solid #2a2b33; border-radius: 12px;
}

/* ---------- cartão "Agora" ---------- */
QFrame#agora { border-radius: 12px; }
QFrame#agora[estado="ocioso"] { background: #25262e; border: 1px solid #2f303a; }
QFrame#agora[estado="ativo"] { background: #1f2a26; border: 1px solid #3d5a45; }
QLabel#agoraTitulo { font-size: 18px; font-weight: 700; }
QLabel#agoraTempo { font-size: 30px; font-weight: 700; color: #98c379; }
QLabel#agoraTempo[alerta="true"] { color: #e06c75; }

/* ---------- botões ---------- */
QPushButton {
    background: #2d2f3a; border: 1px solid #3a3c48; border-radius: 8px; padding: 7px 14px;
}
QPushButton:hover { background: #353845; }
QPushButton:disabled { color: #5f616d; background: #26272f; }
QPushButton#primario { background: #7aa2f7; color: #10121a; border: none; font-weight: 600; }
QPushButton#primario:hover { background: #8fb2ff; }
QPushButton#perigo { color: #e06c75; }

QToolButton#menuBtn {
    background: transparent; border: none; border-radius: 8px;
    padding: 4px 10px; font-size: 16px; color: #a0a2ae;
}
QToolButton#menuBtn:hover { background: #353845; }
QToolButton#menuBtn::menu-indicator { image: none; width: 0px; }

QToolButton#check {
    border: 2px solid #4a4c5a; border-radius: 13px; background: transparent;
    min-width: 22px; max-width: 22px; min-height: 22px; max-height: 22px;
    color: #98c379; font-weight: 700;
}
QToolButton#check:hover { border-color: #98c379; }
QToolButton#check:disabled { border-color: #98c379; }

/* ---------- listas ---------- */
QListWidget { background: transparent; border: none; outline: none; }
QListWidget#lista::item { padding: 10px 12px; border-radius: 8px; }
QListWidget#lista::item:hover { background: #26272f; }
QListWidget#lista::item:selected { background: #2a2c3a; color: #ffffff; }
QListWidget#cards::item { background: transparent; }
QListWidget#cards::item:selected { background: transparent; }

QProgressBar { background: #1a1b21; border: none; border-radius: 5px; }
QProgressBar::chunk { background: #98c379; border-radius: 5px; }

QLineEdit, QPlainTextEdit {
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
