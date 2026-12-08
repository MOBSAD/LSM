"""Campo de horário com digitação livre e seletor flutuante."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QToolButton, QVBoxLayout, QWidget)

from ..timeparse import fmt_hm, parse_time_loose


class _Edit(QLineEdit):
    stepped = Signal(int)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            big = bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            step = 60 if big else 5
            self.stepped.emit(step if e.key() == Qt.Key.Key_Up else -step)
            return
        super().keyPressEvent(e)


class TimePopup(QFrame):
    """Janelinha flutuante: grade de horas e de minutos."""

    picked = Signal(int)

    def __init__(self, minutes: int, parent=None):
        super().__init__(parent, Qt.WindowType.Popup)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.h, self.m = (minutes // 60) % 24, minutes % 60
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("<b>Hora</b>"))
        hg = QGridLayout()
        self.hbtns: list[QPushButton] = []
        for i in range(24):
            b = self._btn(f"{i:02d}", lambda _=False, i=i: self._pick_hour(i))
            self.hbtns.append(b)
            hg.addWidget(b, i // 6, i % 6)
        lay.addLayout(hg)
        lay.addWidget(QLabel("<b>Minuto</b>"))
        mg = QGridLayout()
        self.mbtns: list[QPushButton] = []
        for j in range(12):
            b = self._btn(f"{j * 5:02d}", lambda _=False, j=j: self._pick_minute(j * 5))
            self.mbtns.append(b)
            mg.addWidget(b, j // 6, j % 6)
        lay.addLayout(mg)
        row = QHBoxLayout()
        now_btn = QPushButton("Agora")
        now_btn.clicked.connect(self._now)
        row.addWidget(now_btn)
        row.addStretch()
        lay.addLayout(row)
        self._refresh()

    @staticmethod
    def _btn(text, fn) -> QPushButton:
        b = QPushButton(text)
        b.setCheckable(True)
        b.setFixedSize(36, 28)
        b.clicked.connect(fn)
        return b

    def _refresh(self):
        for i, b in enumerate(self.hbtns):
            b.setChecked(i == self.h)
        for j, b in enumerate(self.mbtns):
            b.setChecked(j * 5 == self.m)

    def _emit(self):
        self.picked.emit(self.h * 60 + self.m)

    def _pick_hour(self, h: int):
        self.h = h
        self._refresh()
        self._emit()            # atualiza o campo ao vivo; segue aberto p/ escolher o minuto

    def _pick_minute(self, m: int):
        self.m = m
        self._refresh()
        self._emit()
        self.close()

    def _now(self):
        n = datetime.now()
        self.h, self.m = n.hour, (n.minute // 5) * 5
        self._refresh()
        self._emit()
        self.close()


class TimeField(QWidget):
    """Horário em minutos desde 00:00 (0..1440)."""

    changed = Signal(int)

    def __init__(self, minutes: int = 540, parent=None, com_botao: bool = True):
        super().__init__(parent)
        self._m = max(0, min(1440, minutes))
        self.edit = _Edit()
        self.edit.setMaxLength(5)
        self.edit.setFixedWidth(72)
        self.edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.edit.setPlaceholderText("HH:MM")
        self.btn = QToolButton()
        self.btn.setText("🕒")
        self.btn.setToolTip("Escolher horário")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.edit)
        lay.addWidget(self.btn)
        lay.addStretch()
        self.edit.editingFinished.connect(self.commit)
        self.edit.textEdited.connect(self._live)
        self.edit.stepped.connect(lambda d: self.set_minutes(self._m + d, emit=True))
        self.btn.clicked.connect(self._open_popup)
        self.btn.setVisible(com_botao)
        self.set_minutes(self._m)

    def minutes(self) -> int:
        return self._m

    def set_minutes(self, m: int, emit: bool = False) -> None:
        m = max(0, min(1440, m))
        changed = m != self._m
        self._m = m
        self.edit.setText(fmt_hm(m))
        self.edit.setStyleSheet("")
        if emit and changed:
            self.changed.emit(m)

    def commit(self) -> None:
        """Interpreta o texto digitado; se inválido, volta ao último valor bom."""
        v = parse_time_loose(self.edit.text())
        self.set_minutes(self._m if v is None else v, emit=v is not None)

    def _live(self, text: str):
        bad = bool(text.strip()) and parse_time_loose(text) is None
        self.edit.setStyleSheet("border: 1px solid #d33;" if bad else "")

    def _open_popup(self):
        self.commit()
        pop = TimePopup(self._m, self)
        pop.picked.connect(lambda v: self.set_minutes(v, emit=True))
        pop.move(self.mapToGlobal(QPoint(0, self.height())))
        pop.show()
