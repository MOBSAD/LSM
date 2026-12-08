"""Diálogos PySide6 do LSM."""
from __future__ import annotations

import time
from dataclasses import asdict, fields
from datetime import date, datetime

from PySide6.QtCore import QDate, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDateEdit, QDialog,
                               QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPlainTextEdit, QPushButton, QSpinBox,
                               QVBoxLayout)

from ..config import Config, save_config
from ..impulse import FrictionPolicy, remaining
from ..models import LSMError, ValidationError
from .timepicker import TimeField


def _dur_text(d: int) -> str:
    h, m = divmod(d, 60)
    return f"{h}h{m:02d}" if h and m else (f"{h}h" if h else f"{m}min")


class ProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Novo projeto")
        self.color = "#4f8cff"
        self.name_edit = QLineEdit()
        self.btn_color = QPushButton("Escolher cor…")
        self._paint()
        self.btn_color.clicked.connect(self._pick)
        form = QFormLayout(self)
        form.addRow("Nome", self.name_edit)
        form.addRow("Cor", self.btn_color)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._validate)
        bb.rejected.connect(self.reject)
        form.addRow(bb)

    def _paint(self):
        self.btn_color.setStyleSheet(f"background-color: {self.color}; color: white;")

    def _pick(self):
        c = QColorDialog.getColor(QColor(self.color), self, "Cor do projeto")
        if c.isValid():
            self.color = c.name()
            self._paint()

    def _validate(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "LSM", "Informe o nome do projeto.")
            return
        self.accept()

    def values(self) -> tuple[str, str]:
        return self.name_edit.text().strip(), self.color


class TaskDialog(QDialog):
    def __init__(self, projects, preset_project_id: int | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nova tarefa")
        self.setMinimumWidth(380)
        self.project = QComboBox()
        self.project.addItem("(sem projeto)", None)
        for p in projects:
            self.project.addItem(p.name, p.id)
        if preset_project_id is not None:
            self.project.setCurrentIndex(max(0, self.project.findData(preset_project_id)))
        self.title_edit = QLineEdit()
        self.estimate = QSpinBox()
        self.estimate.setRange(5, 720)
        self.estimate.setSingleStep(5)
        self.estimate.setValue(30)
        self.estimate.setSuffix(" min")
        self.notes = QPlainTextEdit()
        self.notes.setFixedHeight(70)
        form = QFormLayout(self)
        form.addRow("Projeto", self.project)
        form.addRow("Título", self.title_edit)
        form.addRow("Estimativa", self.estimate)
        form.addRow("Notas", self.notes)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._validate)
        bb.rejected.connect(self.reject)
        form.addRow(bb)

    def _validate(self):
        if not self.title_edit.text().strip():
            QMessageBox.warning(self, "LSM", "Informe o título da tarefa.")
            return
        self.accept()

    def values(self) -> dict:
        return {"title": self.title_edit.text().strip(),
                "project_id": self.project.currentData(),
                "estimate_min": self.estimate.value(),
                "notes": self.notes.toPlainText().strip()}


class BoxDialog(QDialog):
    """Cria um bloco de horário; valida conflitos ao confirmar."""

    def __init__(self, storage, day: date, cfg: Config, preset_task_id: int | None = None,
                 parent=None):
        super().__init__(parent)
        self.storage, self.created = storage, None
        self.setWindowTitle("Novo bloco de horário")
        self.setMinimumWidth(460)
        self.date = QDateEdit(QDate(day.year, day.month, day.day))
        self.date.setCalendarPopup(True)
        now = datetime.now()
        if day == now.date():
            s = min(max(((now.hour * 60 + now.minute + 14) // 15) * 15, cfg.day_start_min), 1380)
        else:
            s = cfg.day_start_min
        self._dur = 60
        self.start = TimeField(s)
        self.end = TimeField(min(s + self._dur, 1440))
        self.start.changed.connect(self._on_start)
        self.end.changed.connect(self._on_end)

        chips = QHBoxLayout()
        for n in (15, 30, 45, 60, 90):
            b = QPushButton(f"{n}")
            b.setFixedWidth(44)
            b.setToolTip(f"Duração de {n} min")
            b.clicked.connect(lambda _=False, n=n: self._set_duration(n))
            chips.addWidget(b)
        self.lbl_dur = QLabel()
        chips.addWidget(self.lbl_dur)
        chips.addStretch()

        self.title = QLineEdit()
        self.project = QComboBox()
        self.project.addItem("(sem projeto)", None)
        for p in storage.list_projects():
            self.project.addItem(p.name, p.id)
        self.task = QComboBox()
        self.note = QLineEdit()
        self._fill_tasks()
        self.project.currentIndexChanged.connect(self._fill_tasks)
        self.task.currentIndexChanged.connect(self._on_task)

        form = QFormLayout(self)
        form.addRow("Dia", self.date)
        form.addRow("Início", self.start)
        form.addRow("Fim", self.end)
        form.addRow("Duração (min)", chips)
        form.addRow("Título", self.title)
        form.addRow("Projeto", self.project)
        form.addRow("Tarefa", self.task)
        form.addRow("Nota", self.note)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        form.addRow(bb)
        self._update_dur()
        if preset_task_id is not None:
            try:
                t = storage.get_task(preset_task_id)
                self.project.setCurrentIndex(max(0, self.project.findData(t.project_id)))
                self._fill_tasks()
                self.task.setCurrentIndex(max(0, self.task.findData(t.id)))
            except LSMError:
                pass

    # -- horário/duração
    def _update_dur(self):
        d = self.end.minutes() - self.start.minutes()
        self.lbl_dur.setText(f"= {_dur_text(d)}" if d > 0 else "⚠ fim antes do início")

    def _set_duration(self, n: int):
        self._dur = n
        self.end.set_minutes(self.start.minutes() + n)
        self._update_dur()

    def _on_start(self, m: int):
        self.end.set_minutes(m + self._dur)      # mantém a duração ao mover o início
        self._update_dur()

    def _on_end(self, m: int):
        d = m - self.start.minutes()
        if d > 0:
            self._dur = d
        self._update_dur()

    # -- tarefas
    def _fill_tasks(self, *_):
        pid = self.project.currentData()
        self.task.blockSignals(True)
        self.task.clear()
        self.task.addItem("(nenhuma)", None)
        for t in self.storage.list_tasks(include_done=False):
            if pid is None or t.project_id == pid:
                self.task.addItem(f"{t.title} · {t.estimate_min} min", t.id)
        self.task.blockSignals(False)

    def _on_task(self, *_):
        tid = self.task.currentData()
        if tid is None:
            return
        t = self.storage.get_task(tid)
        if not self.title.text().strip():
            self.title.setText(t.title)
        self._dur = t.estimate_min
        self.end.set_minutes(self.start.minutes() + t.estimate_min)
        self._update_dur()
        if t.project_id is not None and self.project.currentData() != t.project_id:
            self.project.blockSignals(True)
            self.project.setCurrentIndex(max(0, self.project.findData(t.project_id)))
            self.project.blockSignals(False)

    def accept(self):
        self.start.commit()      # garante que o texto ainda em edição seja lido
        self.end.commit()
        qd = self.date.date()
        try:
            self.created = self.storage.add_box(
                date(qd.year(), qd.month(), qd.day()), self.start.minutes(),
                self.end.minutes(), self.title.text(), self.project.currentData(),
                self.task.currentData(), self.note.text())
        except LSMError as exc:
            QMessageBox.warning(self, "Não foi possível criar o bloco", str(exc))
            return
        super().accept()


class FrictionDialog(QDialog):
    """Justificativa + espera (cooldown) antes de permitir sair do foco."""

    def __init__(self, policy: FrictionPolicy, action_label: str, cooldown_s: int, parent=None):
        super().__init__(parent)
        self.policy, self.cooldown, self._t0 = policy, cooldown_s, time.monotonic()
        self.setWindowTitle("Um momento…")
        self.setModal(True)
        self.setMinimumWidth(480)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"<h3>{action_label}</h3>"))
        lay.addWidget(QLabel("Impulsos passam. Escreva com honestidade por que você precisa "
                             "fazer isso <i>agora</i>:"))
        self.reason = QPlainTextEdit()
        self.reason.setPlaceholderText("Ex.: preciso responder um e-mail urgente do cliente…")
        self.reason.setFixedHeight(90)
        lay.addWidget(self.reason)
        self.lbl = QLabel()
        self.lbl.setWordWrap(True)
        lay.addWidget(self.lbl)
        row = QHBoxLayout()
        self.btn_back = QPushButton("Voltar ao foco")
        self.btn_back.setDefault(True)
        self.btn_ok = QPushButton("Confirmar mesmo assim")
        self.btn_back.clicked.connect(self.reject)
        self.btn_ok.clicked.connect(self.accept)
        row.addStretch()
        row.addWidget(self.btn_ok)
        row.addWidget(self.btn_back)
        lay.addLayout(row)
        self.reason.textChanged.connect(self._tick)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(250)
        self._tick()

    def _tick(self):
        left = remaining(self._t0, self.cooldown, time.monotonic())
        try:
            self.policy.validate_reason(self.reason.toPlainText())
            ok, msg = True, ""
        except ValidationError as exc:
            ok, msg = False, str(exc)
        parts = ([f"Aguarde {left}s"] if left > 0 else []) + ([msg] if msg else [])
        self.lbl.setText(" · ".join(parts) or "Pronto. Tem certeza?")
        self.btn_ok.setEnabled(left == 0 and ok)

    def reason_text(self) -> str:
        return self.policy.validate_reason(self.reason.toPlainText())


def ask_friction(parent, storage, cfg: Config, action_label: str) -> str | None:
    policy = FrictionPolicy.from_config(cfg)
    cooldown = policy.cooldown_for(storage.count_impulses(date.today()))
    dlg = FrictionDialog(policy, action_label, cooldown, parent)
    return dlg.reason_text() if dlg.exec() else None


class SettingsDialog(QDialog):
    def __init__(self, cfg: Config, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle("Configurações")
        self.setMinimumWidth(440)

        def spin(lo, hi, val, suffix=""):
            s = QSpinBox()
            s.setRange(lo, hi)
            s.setValue(val)
            s.setSuffix(suffix)
            return s

        self.day_start, self.day_end = TimeField(cfg.day_start_min), TimeField(cfg.day_end_min)
        self.before_end = spin(0, 60, cfg.notify_before_end_min, " min")
        self.before_start = spin(0, 60, cfg.notify_before_start_min, " min")
        self.cooldown = spin(0, 3600, cfg.cooldown_seconds, " s")
        self.escalation = spin(0, 600, cfg.escalation_seconds, " s")
        self.min_chars = spin(0, 200, cfg.min_reason_chars, " caracteres")
        self.bypass = spin(1, 120, cfg.bypass_minutes, " min")
        self.notify_start = QCheckBox("Notificar início dos blocos"); self.notify_start.setChecked(cfg.notify_start)
        self.notify_end = QCheckBox("Notificar fim dos blocos"); self.notify_end.setChecked(cfg.notify_end)
        self.confirm_exit = QCheckBox("Pedir justificativa ao sair do app durante um bloco com bloqueio")
        self.confirm_exit.setChecked(cfg.confirm_exit)
        self.blocking = QCheckBox("Pausar processos de distração durante o bloco ativo")
        self.blocking.setChecked(cfg.blocking_enabled)
        self.blocklist = QPlainTextEdit("\n".join(cfg.blocked_processes))
        self.blocklist.setPlaceholderText("Um nome de processo por linha (veja: ps -eo comm)")
        self.blocklist.setFixedHeight(90)

        form = QFormLayout(self)
        form.addRow("Início do dia", self.day_start)
        form.addRow("Fim do dia", self.day_end)
        form.addRow("Avisar antes do fim", self.before_end)
        form.addRow("Avisar antes do início", self.before_start)
        form.addRow("Espera mínima (cooldown)", self.cooldown)
        form.addRow("Aumento por impulso no dia", self.escalation)
        form.addRow("Justificativa mínima", self.min_chars)
        form.addRow("Duração da pausa", self.bypass)
        form.addRow(self.notify_start)
        form.addRow(self.notify_end)
        form.addRow(self.confirm_exit)
        form.addRow(self.blocking)
        form.addRow("Processos a pausar", self.blocklist)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        form.addRow(bb)

    def accept(self):
        self.day_start.commit()
        self.day_end.commit()
        data = asdict(self.cfg)
        data.update(
            day_start_min=self.day_start.minutes(), day_end_min=self.day_end.minutes(),
            notify_before_end_min=self.before_end.value(), notify_before_start_min=self.before_start.value(),
            cooldown_seconds=self.cooldown.value(), escalation_seconds=self.escalation.value(),
            min_reason_chars=self.min_chars.value(), bypass_minutes=self.bypass.value(),
            notify_start=self.notify_start.isChecked(), notify_end=self.notify_end.isChecked(),
            confirm_exit=self.confirm_exit.isChecked(), blocking_enabled=self.blocking.isChecked(),
            blocked_processes=[l.strip().lower() for l in self.blocklist.toPlainText().splitlines() if l.strip()])
        new = Config(**data)
        try:
            save_config(new)
        except (LSMError, OSError) as exc:
            QMessageBox.warning(self, "Configurações inválidas", str(exc))
            return
        for f in fields(Config):
            setattr(self.cfg, f.name, getattr(new, f.name))
        super().accept()
