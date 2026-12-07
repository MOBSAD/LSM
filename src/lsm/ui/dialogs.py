"""Diálogos de entrada: trabalho, tarefa e bloco."""

from __future__ import annotations

from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QTime
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QTimeEdit,
)


class _BaseDialog(QDialog):
    def __init__(self, titulo: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.setMinimumWidth(400)
        self.form = QFormLayout(self)

    def _finalizar(self) -> None:
        botoes = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        self.form.addRow(botoes)


class TrabalhoDialog(_BaseDialog):
    def __init__(self, nome: str = "", descricao: str = "", parent=None) -> None:
        super().__init__("Trabalho", parent)
        self.campo_nome = QLineEdit(nome)
        self.campo_nome.setMaxLength(100)
        self.campo_desc = QPlainTextEdit(descricao)
        self.campo_desc.setFixedHeight(80)
        self.form.addRow("Nome", self.campo_nome)
        self.form.addRow("Descrição", self.campo_desc)
        self._finalizar()

    def valores(self) -> tuple[str, str]:
        return self.campo_nome.text(), self.campo_desc.toPlainText()


class TarefaDialog(_BaseDialog):
    def __init__(
        self,
        titulo: str = "",
        notas: str = "",
        estimativa: int | None = None,
        parent=None,
    ) -> None:
        super().__init__("Tarefa", parent)
        self.campo_titulo = QLineEdit(titulo)
        self.campo_titulo.setMaxLength(200)
        self.campo_notas = QPlainTextEdit(notas)
        self.campo_notas.setFixedHeight(80)
        self.campo_est = QSpinBox()
        self.campo_est.setRange(0, 1440)
        self.campo_est.setSingleStep(5)
        self.campo_est.setSuffix(" min")
        self.campo_est.setSpecialValueText("sem estimativa")
        self.campo_est.setValue(estimativa or 0)
        self.form.addRow("Título", self.campo_titulo)
        self.form.addRow("Notas", self.campo_notas)
        self.form.addRow("Estimativa", self.campo_est)
        self._finalizar()

    def valores(self) -> tuple[str, str, int | None]:
        est = self.campo_est.value() or None
        return self.campo_titulo.text(), self.campo_notas.toPlainText(), est


class BlocoDialog(_BaseDialog):
    """Escolhe tarefa, início e duração. `opcoes` = [(tarefa_id, rótulo, estimativa)]."""

    def __init__(
        self,
        opcoes: list[tuple[int, str, int | None]],
        tarefa_id: int | None,
        inicio: datetime,
        duracao_min: int | None = None,
        fixa: bool = False,
        titulo: str = "Agendar bloco",
        parent=None,
    ) -> None:
        super().__init__(titulo, parent)
        self._est: dict[int, int | None] = {}

        self.combo = QComboBox()
        for id_, rotulo, est in opcoes:
            self.combo.addItem(rotulo, id_)
            self._est[id_] = est
        if tarefa_id is not None:
            idx = self.combo.findData(tarefa_id)
            if idx >= 0:
                self.combo.setCurrentIndex(idx)
        self.combo.setEnabled(not fixa)

        self.campo_data = QDateEdit(QDate(inicio.year, inicio.month, inicio.day))
        self.campo_data.setCalendarPopup(True)
        self.campo_data.setDisplayFormat("dd/MM/yyyy")

        self.campo_hora = QTimeEdit(QTime(inicio.hour, inicio.minute))
        self.campo_hora.setDisplayFormat("HH:mm")

        self.campo_dur = QSpinBox()
        self.campo_dur.setRange(5, 480)
        self.campo_dur.setSingleStep(5)
        self.campo_dur.setSuffix(" min")
        self._definir_duracao(duracao_min or self._est.get(self.tarefa_id()) or 30)

        if not fixa:
            self.combo.currentIndexChanged.connect(self._ao_trocar_tarefa)

        self.form.addRow("Tarefa", self.combo)
        self.form.addRow("Dia", self.campo_data)
        self.form.addRow("Início", self.campo_hora)
        self.form.addRow("Duração", self.campo_dur)
        self._finalizar()

    def _definir_duracao(self, minutos: int) -> None:
        self.campo_dur.setValue(max(5, min(480, minutos)))

    def _ao_trocar_tarefa(self) -> None:
        est = self._est.get(self.tarefa_id())
        if est:
            self._definir_duracao(est)

    def tarefa_id(self) -> int:
        return self.combo.currentData()

    def janela(self) -> tuple[datetime, datetime]:
        inicio = datetime.combine(
            self.campo_data.date().toPython(), self.campo_hora.time().toPython()
        )
        return inicio, inicio + timedelta(minutes=self.campo_dur.value())
