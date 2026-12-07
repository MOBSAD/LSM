"""Diálogos: novo bloco e reagendar."""

from __future__ import annotations

from datetime import datetime, timedelta

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QTimeEdit,
)


class _JanelaDialog(QDialog):
    """Base: campos de dia, início e duração."""

    def __init__(
        self, titulo: str, inicio: datetime, duracao_min: int, parent=None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.setMinimumWidth(400)
        self.form = QFormLayout(self)

        self.campo_data = QDateEdit(QDate(inicio.year, inicio.month, inicio.day))
        self.campo_data.setCalendarPopup(True)
        self.campo_data.setDisplayFormat("dd/MM/yyyy")

        self.campo_hora = QTimeEdit(QTime(inicio.hour, inicio.minute))
        self.campo_hora.setDisplayFormat("HH:mm")

        self.campo_dur = QSpinBox()
        self.campo_dur.setRange(5, 480)
        self.campo_dur.setSingleStep(5)
        self.campo_dur.setSuffix(" min")
        self.campo_dur.setValue(max(5, min(480, duracao_min)))

    def _linhas_horario(self) -> None:
        """Adiciona dia/início/duração e os botões (chamar por último)."""
        self.form.addRow("Dia", self.campo_data)
        self.form.addRow("Início", self.campo_hora)
        self.form.addRow("Duração", self.campo_dur)
        botoes = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        self.form.addRow(botoes)

    def janela(self) -> tuple[datetime, datetime]:
        inicio = datetime.combine(
            self.campo_data.date().toPython(), self.campo_hora.time().toPython()
        )
        return inicio, inicio + timedelta(minutes=self.campo_dur.value())


class BlocoDialog(_JanelaDialog):
    """O que vai fazer + trabalho + quando. Trabalho novo é criado ao salvar."""

    def __init__(
        self,
        trabalhos: list[str],
        sugestoes: dict[str, str],  # título de tarefa pendente -> nome do trabalho
        inicio: datetime,
        parent=None,
    ) -> None:
        super().__init__("Novo bloco", inicio, 30, parent)
        self._sugestoes = {t.casefold(): trab for t, trab in sugestoes.items()}

        self.campo_titulo = QLineEdit()
        self.campo_titulo.setPlaceholderText("ex: Estudar capítulo 3")
        self.campo_titulo.setMaxLength(200)
        completer = QCompleter(list(sugestoes), self.campo_titulo)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.campo_titulo.setCompleter(completer)
        self.campo_titulo.textChanged.connect(self._ao_digitar)

        self.campo_trab = QComboBox()
        self.campo_trab.setEditable(True)
        self.campo_trab.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.campo_trab.addItems(trabalhos)
        self.campo_trab.setCurrentIndex(-1)
        self.campo_trab.lineEdit().setPlaceholderText("escolha ou digite um novo")

        self.form.addRow("O que vai fazer?", self.campo_titulo)
        self.form.addRow("Trabalho", self.campo_trab)
        self._linhas_horario()
        self.campo_titulo.setFocus()

    def _ao_digitar(self, texto: str) -> None:
        # Título de uma tarefa já conhecida: preenche o trabalho dela
        trab = self._sugestoes.get(texto.strip().casefold())
        if trab:
            self.campo_trab.setCurrentText(trab)

    def valores(self) -> tuple[str, str, datetime, datetime]:
        inicio, fim = self.janela()
        return self.campo_trab.currentText(), self.campo_titulo.text(), inicio, fim


class HorarioDialog(_JanelaDialog):
    """Reagendar: só dia, início e duração."""

    def __init__(self, inicio: datetime, duracao_min: int, parent=None) -> None:
        super().__init__("Reagendar bloco", inicio, duracao_min, parent)
        self._linhas_horario()
