"""Janela principal do LSM."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDateEdit,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from lsm.core.agenda import Agenda
from lsm.core.errors import LSMError
from lsm.core.models import StatusBloco, StatusTarefa
from lsm.ui.dialogs import BlocoDialog, TarefaDialog, TrabalhoDialog

_ROTULO_STATUS = {
    StatusBloco.PLANEJADO: "Planejado",
    StatusBloco.EM_ANDAMENTO: "Em andamento",
    StatusBloco.CONCLUIDO: "Concluído",
    StatusBloco.CANCELADO: "Cancelado",
}
_COR_STATUS = {
    StatusBloco.EM_ANDAMENTO: QColor(152, 195, 121),
    StatusBloco.CONCLUIDO: QColor(130, 130, 138),
    StatusBloco.CANCELADO: QColor(130, 130, 138),
}
_CINZA = QColor(130, 130, 138)
_ID = Qt.ItemDataRole.UserRole


def _botao(texto: str, slot) -> QPushButton:
    b = QPushButton(texto)
    b.clicked.connect(slot)
    return b


def _linha_botoes(*botoes: QPushButton) -> QHBoxLayout:
    lay = QHBoxLayout()
    for b in botoes:
        lay.addWidget(b)
    return lay


def _id_sel(lista: QListWidget) -> int | None:
    item = lista.currentItem()
    return item.data(_ID) if item else None


class MainWindow(QMainWindow):
    def __init__(self, agenda: Agenda) -> None:
        super().__init__()
        self.agenda = agenda
        self.dia: date = date.today()

        self.setWindowTitle("LSM — Linux Schedule Manager")
        self.resize(1100, 680)
        self._montar_ui()
        self._recarregar_tudo()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tique)
        self.timer.start(1000)

    # ---------- construção da UI ----------

    def _montar_ui(self) -> None:
        central = QWidget()
        raiz = QVBoxLayout(central)

        # Banner do bloco ativo
        self.banner = QFrame()
        self.banner.setFrameShape(QFrame.Shape.StyledPanel)
        lay_banner = QVBoxLayout(self.banner)
        self.lbl_ativo = QLabel()
        fonte = QFont()
        fonte.setPointSize(13)
        fonte.setBold(True)
        self.lbl_ativo.setFont(fonte)
        self.barra = QProgressBar()
        self.barra.setRange(0, 1000)
        self.barra.setTextVisible(False)
        self.barra.setFixedHeight(8)
        lay_banner.addWidget(self.lbl_ativo)
        lay_banner.addWidget(self.barra)
        raiz.addWidget(self.banner)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._montar_painel_esquerdo())
        splitter.addWidget(self._montar_painel_agenda())
        splitter.setSizes([380, 720])
        splitter.setStretchFactor(1, 1)
        raiz.addWidget(splitter, 1)

        self.setCentralWidget(central)

    def _montar_painel_esquerdo(self) -> QWidget:
        painel = QWidget()
        lay = QVBoxLayout(painel)
        lay.setContentsMargins(0, 0, 0, 0)

        # Trabalhos
        grupo_trab = QGroupBox("Trabalhos")
        lt = QVBoxLayout(grupo_trab)
        self.lista_trab = QListWidget()
        self.lista_trab.currentItemChanged.connect(self._recarregar_tarefas)
        self.chk_arquivados = QCheckBox("Mostrar arquivados")
        self.chk_arquivados.stateChanged.connect(self._recarregar_trabalhos)
        lt.addWidget(self.lista_trab)
        lt.addWidget(self.chk_arquivados)
        lt.addLayout(
            _linha_botoes(
                _botao("Novo", self._novo_trabalho),
                _botao("Editar", self._editar_trabalho),
                _botao("Arquivar", self._arquivar_trabalho),
                _botao("Excluir", self._excluir_trabalho),
            )
        )
        lay.addWidget(grupo_trab)

        # Tarefas
        grupo_tar = QGroupBox("Tarefas do trabalho")
        ltar = QVBoxLayout(grupo_tar)
        self.lista_tar = QListWidget()
        ltar.addWidget(self.lista_tar)
        ltar.addLayout(
            _linha_botoes(
                _botao("Nova", self._nova_tarefa),
                _botao("Editar", self._editar_tarefa),
                _botao("Concluir", self._concluir_tarefa),
                _botao("Excluir", self._excluir_tarefa),
            )
        )
        ltar.addWidget(_botao("Agendar bloco para a tarefa…", self._agendar_tarefa))
        lay.addWidget(grupo_tar)
        return painel

    def _montar_painel_agenda(self) -> QWidget:
        painel = QGroupBox("Agenda")
        lay = QVBoxLayout(painel)

        # Navegação de dia
        nav = QHBoxLayout()
        self.data_edit = QDateEdit(QDate.currentDate())
        self.data_edit.setCalendarPopup(True)
        self.data_edit.setDisplayFormat("dddd, dd/MM/yyyy")
        self.data_edit.dateChanged.connect(self._mudou_data)
        nav.addWidget(_botao("◀", lambda: self._deslocar_dia(-1)))
        nav.addWidget(self.data_edit, 1)
        nav.addWidget(_botao("▶", lambda: self._deslocar_dia(1)))
        nav.addWidget(_botao("Hoje", lambda: self._ir_para(date.today())))
        lay.addLayout(nav)

        # Tabela de blocos
        self.tabela = QTableWidget(0, 5)
        self.tabela.setHorizontalHeaderLabels(
            ["Horário", "Tarefa", "Trabalho", "Duração", "Status"]
        )
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        cab = self.tabela.horizontalHeader()
        cab.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        cab.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela.itemSelectionChanged.connect(self._atualizar_botoes_bloco)
        lay.addWidget(self.tabela, 1)

        # Ações do bloco
        self.btn_novo = _botao("Novo bloco…", self._novo_bloco)
        self.btn_iniciar = _botao("▶ Iniciar", self._iniciar_bloco)
        self.btn_concluir = _botao("✔ Concluir", self._concluir_bloco)
        self.btn_cancelar = _botao("✖ Cancelar", self._cancelar_bloco)
        self.btn_reagendar = _botao("Reagendar…", self._reagendar_bloco)
        self.btn_excluir = _botao("Excluir", self._excluir_bloco)
        lay.addLayout(
            _linha_botoes(
                self.btn_novo,
                self.btn_iniciar,
                self.btn_concluir,
                self.btn_cancelar,
                self.btn_reagendar,
                self.btn_excluir,
            )
        )
        return painel

    # ---------- utilitários ----------

    def _tentar(self, fn, *args, **kwargs) -> bool:
        """Executa uma operação da Agenda; mostra popup se violar uma regra."""
        try:
            fn(*args, **kwargs)
            return True
        except LSMError as e:
            QMessageBox.warning(self, "LSM", str(e))
            return False

    def _confirmar(self, texto: str) -> bool:
        r = QMessageBox.question(
            self,
            "LSM",
            texto,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return r == QMessageBox.StandardButton.Yes

    def _inicio_padrao(self) -> datetime:
        agora = datetime.now()
        if self.dia == agora.date():
            # Próximo quarto de hora
            minutos = (agora.minute // 15 + 1) * 15
            base = agora.replace(minute=0, second=0, microsecond=0)
            return base + timedelta(minutes=minutos)
        return datetime.combine(self.dia, time(9, 0))

    def _opcoes_tarefas(self) -> list[tuple[int, str, int | None]]:
        opcoes = []
        for trab in self.agenda.listar_trabalhos():
            for tar in self.agenda.listar_tarefas(trab.id, StatusTarefa.PENDENTE):
                opcoes.append((tar.id, f"{trab.nome} › {tar.titulo}", tar.estimativa_min))
        return opcoes

    def _ir_para(self, dia: date) -> None:
        self.data_edit.setDate(QDate(dia.year, dia.month, dia.day))
        self._recarregar_agenda()  # cobre o caso de a data não ter mudado

    def _deslocar_dia(self, delta: int) -> None:
        self.data_edit.setDate(self.data_edit.date().addDays(delta))

    def _mudou_data(self, qdata: QDate) -> None:
        self.dia = qdata.toPython()
        self._recarregar_agenda()

    # ---------- recarga de dados ----------

    def _recarregar_tudo(self) -> None:
        self._recarregar_trabalhos()
        self._recarregar_agenda()
        self._tique()

    def _recarregar_trabalhos(self, *_) -> None:
        atual = _id_sel(self.lista_trab)
        self.lista_trab.blockSignals(True)
        self.lista_trab.clear()
        for t in self.agenda.listar_trabalhos(self.chk_arquivados.isChecked()):
            item = QListWidgetItem(t.nome + ("  (arquivado)" if t.arquivado else ""))
            item.setData(_ID, t.id)
            if t.arquivado:
                item.setForeground(_CINZA)
            self.lista_trab.addItem(item)
            if t.id == atual:
                self.lista_trab.setCurrentItem(item)
        self.lista_trab.blockSignals(False)
        self._recarregar_tarefas()

    def _recarregar_tarefas(self, *_) -> None:
        tid = _id_sel(self.lista_trab)
        atual = _id_sel(self.lista_tar)
        self.lista_tar.clear()
        if tid is None:
            return
        for t in self.agenda.listar_tarefas(trabalho_id=tid):
            feita = t.status is StatusTarefa.CONCLUIDA
            texto = ("☑ " if feita else "☐ ") + t.titulo
            if t.estimativa_min and not feita:
                texto += f"  · {t.estimativa_min} min"
            item = QListWidgetItem(texto)
            item.setData(_ID, t.id)
            if feita:
                item.setForeground(_CINZA)
            self.lista_tar.addItem(item)
            if t.id == atual:
                self.lista_tar.setCurrentItem(item)

    def _recarregar_agenda(self) -> None:
        sel = self._id_bloco_sel()
        blocos = self.agenda.agenda_do_dia(self.dia)
        self.tabela.clearSelection()
        self.tabela.setRowCount(len(blocos))
        for linha, b in enumerate(blocos):
            tarefa = self.agenda.obter_tarefa(b.tarefa_id)
            trab = self.agenda.obter_trabalho(tarefa.trabalho_id)
            textos = [
                f"{b.inicio:%H:%M} – {b.fim:%H:%M}",
                tarefa.titulo,
                trab.nome,
                f"{b.duracao_min} min",
                _ROTULO_STATUS[b.status],
            ]
            dica = f"Reagendado {b.reagendamentos}x" if b.reagendamentos else ""
            if b.motivo:
                dica = f"{dica}\nMotivo: {b.motivo}".strip()
            for col, texto in enumerate(textos):
                item = QTableWidgetItem(texto)
                item.setData(_ID, b.id)
                item.setToolTip(dica)
                cor = _COR_STATUS.get(b.status)
                if cor:
                    item.setForeground(cor)
                if b.status is StatusBloco.CANCELADO:
                    f = item.font()
                    f.setStrikeOut(True)
                    item.setFont(f)
                self.tabela.setItem(linha, col, item)
            if b.id == sel:
                self.tabela.selectRow(linha)
        self._atualizar_botoes_bloco()

    def _id_bloco_sel(self) -> int | None:
        linhas = self.tabela.selectionModel().selectedRows()
        return self.tabela.item(linhas[0].row(), 0).data(_ID) if linhas else None

    def _atualizar_botoes_bloco(self) -> None:
        bid = self._id_bloco_sel()
        status = self.agenda.obter_bloco(bid).status if bid else None
        self.btn_iniciar.setEnabled(status is StatusBloco.PLANEJADO)
        self.btn_concluir.setEnabled(status is StatusBloco.EM_ANDAMENTO)
        self.btn_cancelar.setEnabled(
            status in (StatusBloco.PLANEJADO, StatusBloco.EM_ANDAMENTO)
        )
        self.btn_reagendar.setEnabled(status is StatusBloco.PLANEJADO)
        self.btn_excluir.setEnabled(status is not None and status is not StatusBloco.EM_ANDAMENTO)

    # ---------- banner (1x por segundo) ----------

    def _tique(self) -> None:
        ativo = self.agenda.bloco_ativo()
        if ativo is None:
            self.lbl_ativo.setText("Nenhum bloco em andamento.")
            self.barra.setVisible(False)
            return

        tarefa = self.agenda.obter_tarefa(ativo.tarefa_id)
        agora = datetime.now()
        restante = (ativo.fim - agora).total_seconds()
        if restante > 0:
            h, resto = divmod(int(restante), 3600)
            m, s = divmod(resto, 60)
            texto = f"▶ {tarefa.titulo} — restam {h}:{m:02d}:{s:02d}"
        else:
            texto = f"⏰ {tarefa.titulo} — tempo esgotado, conclua o bloco"
        self.lbl_ativo.setText(texto)

        inicio_real = ativo.iniciado_em or ativo.inicio
        total = (ativo.fim - inicio_real).total_seconds()
        decorrido = (agora - inicio_real).total_seconds()
        frac = min(max(decorrido / total, 0.0), 1.0) if total > 0 else 1.0
        self.barra.setValue(int(frac * 1000))
        self.barra.setVisible(True)

    # ---------- ações: trabalhos ----------

    def _novo_trabalho(self) -> None:
        dlg = TrabalhoDialog(parent=self)
        if dlg.exec():
            if self._tentar(self.agenda.criar_trabalho, *dlg.valores()):
                self._recarregar_tudo()

    def _editar_trabalho(self) -> None:
        tid = _id_sel(self.lista_trab)
        if tid is None:
            return
        t = self.agenda.obter_trabalho(tid)
        dlg = TrabalhoDialog(t.nome, t.descricao, parent=self)
        if dlg.exec():
            t.nome, t.descricao = dlg.valores()
            if self._tentar(self.agenda.salvar_trabalho, t):
                self._recarregar_tudo()

    def _arquivar_trabalho(self) -> None:
        tid = _id_sel(self.lista_trab)
        if tid is None:
            return
        t = self.agenda.obter_trabalho(tid)
        if self._tentar(self.agenda.arquivar_trabalho, tid, not t.arquivado):
            self._recarregar_tudo()

    def _excluir_trabalho(self) -> None:
        tid = _id_sel(self.lista_trab)
        if tid is None:
            return
        if self._confirmar("Excluir o trabalho e todas as suas tarefas e blocos?"):
            if self._tentar(self.agenda.excluir_trabalho, tid):
                self._recarregar_tudo()

    # ---------- ações: tarefas ----------

    def _nova_tarefa(self) -> None:
        tid = _id_sel(self.lista_trab)
        if tid is None:
            QMessageBox.information(self, "LSM", "Selecione um trabalho primeiro.")
            return
        dlg = TarefaDialog(parent=self)
        if dlg.exec():
            if self._tentar(self.agenda.criar_tarefa, tid, *dlg.valores()):
                self._recarregar_tudo()

    def _editar_tarefa(self) -> None:
        id_ = _id_sel(self.lista_tar)
        if id_ is None:
            return
        t = self.agenda.obter_tarefa(id_)
        dlg = TarefaDialog(t.titulo, t.notas, t.estimativa_min, parent=self)
        if dlg.exec():
            t.titulo, t.notas, t.estimativa_min = dlg.valores()
            if self._tentar(self.agenda.salvar_tarefa, t):
                self._recarregar_tudo()

    def _concluir_tarefa(self) -> None:
        id_ = _id_sel(self.lista_tar)
        if id_ is not None and self._tentar(self.agenda.concluir_tarefa, id_):
            self._recarregar_tudo()

    def _excluir_tarefa(self) -> None:
        id_ = _id_sel(self.lista_tar)
        if id_ is None:
            return
        if self._confirmar("Excluir a tarefa e seus blocos?"):
            if self._tentar(self.agenda.excluir_tarefa, id_):
                self._recarregar_tudo()

    def _agendar_tarefa(self) -> None:
        self._abrir_dialogo_bloco(_id_sel(self.lista_tar))

    # ---------- ações: blocos ----------

    def _novo_bloco(self) -> None:
        self._abrir_dialogo_bloco(None)

    def _abrir_dialogo_bloco(self, tarefa_id: int | None) -> None:
        opcoes = self._opcoes_tarefas()
        if not opcoes:
            QMessageBox.information(
                self, "LSM", "Crie uma tarefa pendente antes de agendar um bloco."
            )
            return
        dlg = BlocoDialog(opcoes, tarefa_id, self._inicio_padrao(), parent=self)
        if dlg.exec():
            inicio, fim = dlg.janela()
            if self._tentar(self.agenda.criar_bloco, dlg.tarefa_id(), inicio, fim):
                self._ir_para(inicio.date())
                self._recarregar_tudo()

    def _reagendar_bloco(self) -> None:
        bid = self._id_bloco_sel()
        if bid is None:
            return
        b = self.agenda.obter_bloco(bid)
        tarefa = self.agenda.obter_tarefa(b.tarefa_id)
        trab = self.agenda.obter_trabalho(tarefa.trabalho_id)
        opcoes = [(tarefa.id, f"{trab.nome} › {tarefa.titulo}", tarefa.estimativa_min)]
        dlg = BlocoDialog(
            opcoes, tarefa.id, b.inicio, b.duracao_min,
            fixa=True, titulo="Reagendar bloco", parent=self,
        )
        if dlg.exec():
            inicio, fim = dlg.janela()
            if self._tentar(self.agenda.reagendar_bloco, bid, inicio, fim):
                self._ir_para(inicio.date())
                self._recarregar_tudo()

    def _iniciar_bloco(self) -> None:
        bid = self._id_bloco_sel()
        if bid is not None and self._tentar(self.agenda.iniciar_bloco, bid):
            self._recarregar_tudo()

    def _concluir_bloco(self) -> None:
        bid = self._id_bloco_sel()
        if bid is not None and self._tentar(self.agenda.concluir_bloco, bid):
            self._recarregar_tudo()

    def _cancelar_bloco(self) -> None:
        bid = self._id_bloco_sel()
        if bid is None:
            return
        motivo, ok = QInputDialog.getText(self, "Cancelar bloco", "Motivo (opcional):")
        if ok and self._tentar(self.agenda.cancelar_bloco, bid, motivo):
            self._recarregar_tudo()

    def _excluir_bloco(self) -> None:
        bid = self._id_bloco_sel()
        if bid is None:
            return
        if self._confirmar("Excluir este bloco?"):
            if self._tentar(self.agenda.excluir_bloco, bid):
                self._recarregar_tudo()
