"""Diálogos: novo bloco e reagendar."""

from __future__ import annotations

from datetime import datetime, time, timedelta

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
)

from lsm.ui.timepicker import TimeField


class _JanelaDialog(QDialog):
    """Base: campos de dia, início e fim."""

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

        ini_min = inicio.hour * 60 + inicio.minute
        self._dur = max(5, duracao_min)
        # Digitação livre (9, 930, 9h30, 09:30...), sem botão
        self.campo_hora = TimeField(ini_min, com_botao=False)
        self.campo_fim = TimeField(min(ini_min + self._dur, 1440), com_botao=False)
        self.campo_hora.changed.connect(self._ao_mudar_inicio)
        self.campo_fim.changed.connect(self._ao_mudar_fim)

    def _ao_mudar_inicio(self, minutos: int) -> None:
        # Mantém a duração: o fim acompanha o início
        self.campo_fim.set_minutes(minutos + self._dur)

    def _ao_mudar_fim(self, minutos: int) -> None:
        dur = minutos - self.campo_hora.minutes()
        if dur > 0:
            self._dur = dur

    def _linhas_horario(self) -> None:
        """Adiciona dia/início/fim e os botões (chamar por último)."""
        self.form.addRow("Dia", self.campo_data)
        self.form.addRow("Início", self.campo_hora)
        self.form.addRow("Fim", self.campo_fim)
        botoes = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        self.form.addRow(botoes)

    def janela(self) -> tuple[datetime, datetime]:
        self.campo_hora.commit()  # lê o texto que ainda estiver sendo digitado
        self.campo_fim.commit()
        meia_noite = datetime.combine(self.campo_data.date().toPython(), time(0, 0))
        inicio = meia_noite + timedelta(minutes=min(self.campo_hora.minutes(), 1439))
        fim = meia_noite + timedelta(minutes=self.campo_fim.minutes())
        return inicio, fim

    def accept(self) -> None:
        inicio, fim = self.janela()
        if fim <= inicio:
            QMessageBox.warning(
                self, "Horário inválido", "O horário final precisa ser depois do início."
            )
            return
        super().accept()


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
    """Reagendar: só dia, início e fim."""

    def __init__(self, inicio: datetime, duracao_min: int, parent=None) -> None:
        super().__init__("Reagendar bloco", inicio, duracao_min, parent)
        self._linhas_horario()
