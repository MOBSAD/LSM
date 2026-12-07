"""Janela principal do LSM: uma tela só, a agenda do dia."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QDate, QLocale, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from lsm.core.agenda import Agenda
from lsm.core.errors import LSMError
from lsm.core.config import carregar_config
from lsm.core.models import StatusBloco, StatusTarefa
from lsm.ui.dialogs import BlocoDialog, HorarioDialog
from lsm.ui.friccao import FriccaoDialog
from lsm.ui.widgets import BlocoRow

_PT_BR = QLocale(QLocale.Language.Portuguese, QLocale.Country.Brazil)


def _label(texto: str, nome: str) -> QLabel:
    lbl = QLabel(texto)
    lbl.setObjectName(nome)
    return lbl


def _botao(texto: str, slot, nome: str = "") -> QPushButton:
    b = QPushButton(texto)
    if nome:
        b.setObjectName(nome)
    b.clicked.connect(slot)
    return b


def _repolir(w: QWidget) -> None:
    """Reaplica o QSS depois de mudar uma propriedade dinâmica."""
    w.style().unpolish(w)
    w.style().polish(w)


class MainWindow(QMainWindow):
    def __init__(self, agenda: Agenda) -> None:
        super().__init__()
        self.agenda = agenda
        self.dia: date = date.today()
        self._ativo_id: int | None = None
        self._esgotado = False

        self.setWindowTitle("LSM — Linux Schedule Manager")
        self.resize(820, 700)
        self._montar_ui()
        self._recarregar_agenda()
        self._tique()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tique)
        self.timer.start(1000)

        atalho = QShortcut(QKeySequence("Ctrl+N"), self)
        atalho.activated.connect(self._novo_bloco)

    # ---------- construção da UI ----------

    def _montar_ui(self) -> None:
        raiz = QWidget()
        raiz.setObjectName("raiz")
        lay = QVBoxLayout(raiz)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(14)

        # Cabeçalho: dia + navegação + novo bloco
        cab = QHBoxLayout()
        titulos = QVBoxLayout()
        titulos.setSpacing(0)
        self.lbl_dia = _label("", "titulo")
        self.lbl_sub = _label("", "meta")
        titulos.addWidget(self.lbl_dia)
        titulos.addWidget(self.lbl_sub)
        cab.addLayout(titulos)
        cab.addStretch(1)
        cab.addWidget(_botao("‹", lambda: self._deslocar_dia(-1)))
        cab.addWidget(_botao("Hoje", lambda: self._ir_para(date.today())))
        cab.addWidget(_botao("›", lambda: self._deslocar_dia(1)))
        cab.addSpacing(10)
        cab.addWidget(_botao("+ Novo bloco", self._novo_bloco, "primario"))
        lay.addLayout(cab)

        # Banner "Agora" (só aparece com bloco ativo)
        self.agora = QFrame()
        self.agora.setObjectName("agora")
        la = QVBoxLayout(self.agora)
        la.setContentsMargins(18, 14, 18, 14)
        la.setSpacing(8)
        topo = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(0)
        self.lbl_agora_titulo = _label("", "agoraTitulo")
        self.lbl_agora_sub = _label("", "meta")
        col.addWidget(self.lbl_agora_titulo)
        col.addWidget(self.lbl_agora_sub)
        topo.addLayout(col, 1)
        self.lbl_agora_tempo = _label("", "agoraTempo")
        topo.addWidget(self.lbl_agora_tempo)
        topo.addSpacing(8)
        topo.addWidget(_botao("✔ Concluir", self._concluir_ativo, "primario"))
        la.addLayout(topo)
        self.barra = QProgressBar()
        self.barra.setRange(0, 1000)
        self.barra.setTextVisible(False)
        self.barra.setFixedHeight(8)
        la.addWidget(self.barra)
        lay.addWidget(self.agora)

        # Lista de blocos do dia
        self.lista = QListWidget()
        self.lista.setSpacing(6)
        self.lista.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.lista.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.lista.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lbl_vazio = _label("Nada agendado para este dia.\nClique em “+ Novo bloco”.", "meta")
        self.lbl_vazio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.lista, 1)
        lay.addWidget(self.lbl_vazio, 1)

        self.setCentralWidget(raiz)

    # ---------- utilitários ----------

    def _atualizar(self) -> None:
        """Recarrega depois que o slot atual terminar (não destrói o widget emissor)."""
        QTimer.singleShot(0, self._recarregar_agenda)
        QTimer.singleShot(0, self._tique)

    def _tentar(self, fn, *args, **kwargs) -> bool:
        """Executa uma operação da Agenda; popup se violar uma regra."""
        try:
            fn(*args, **kwargs)
            return True
        except LSMError as e:
            QMessageBox.warning(self, "LSM", str(e))
            return False

    def _confirmar(self, texto: str, padrao_sim: bool = False) -> bool:
        sim, nao = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No
        r = QMessageBox.question(self, "LSM", texto, sim | nao, sim if padrao_sim else nao)
        return r == sim

    def _inicio_padrao(self) -> datetime:
        agora = datetime.now()
        if self.dia == agora.date():
            minutos = (agora.minute // 15 + 1) * 15  # próximo quarto de hora
            return agora.replace(minute=0, second=0, microsecond=0) + timedelta(minutes=minutos)
        return datetime.combine(self.dia, time(9, 0))

    def _ir_para(self, dia: date) -> None:
        self.dia = dia
        self._recarregar_agenda()

    def _deslocar_dia(self, delta: int) -> None:
        self._ir_para(self.dia + timedelta(days=delta))

    # ---------- agenda ----------

    def _recarregar_agenda(self) -> None:
        qd = QDate(self.dia.year, self.dia.month, self.dia.day)
        extenso = _PT_BR.toString(qd, "dddd, d 'de' MMMM")
        self.lbl_dia.setText(extenso[:1].upper() + extenso[1:])
        delta = (self.dia - date.today()).days
        sub = {0: "Hoje", 1: "Amanhã", -1: "Ontem"}.get(delta, "")
        self.lbl_sub.setText(sub)
        self.lbl_sub.setVisible(bool(sub))

        self.lista.clear()
        blocos = self.agenda.agenda_do_dia(self.dia)
        for b in blocos:
            tarefa = self.agenda.obter_tarefa(b.tarefa_id)
            trab = self.agenda.obter_trabalho(tarefa.trabalho_id)
            row = BlocoRow(b, tarefa.titulo, trab.nome)
            row.iniciar.connect(self._iniciar_bloco)
            row.reagendar.connect(self._reagendar_bloco)
            row.cancelar.connect(self._cancelar_bloco)
            row.excluir.connect(self._excluir_bloco)
            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self.lista.addItem(item)
            self.lista.setItemWidget(item, row)

        self.lista.setVisible(bool(blocos))
        self.lbl_vazio.setVisible(not blocos)

    # ---------- banner "Agora" (1x por segundo) ----------

    def _tique(self) -> None:
        ativo = self.agenda.bloco_ativo()
        self._ativo_id = ativo.id if ativo else None
        self.agora.setVisible(ativo is not None)
        if ativo is None:
            return

        tarefa = self.agenda.obter_tarefa(ativo.tarefa_id)
        trab = self.agenda.obter_trabalho(tarefa.trabalho_id)
        self.lbl_agora_titulo.setText(tarefa.titulo)
        self.lbl_agora_sub.setText(f"{trab.nome} · {ativo.inicio:%H:%M} – {ativo.fim:%H:%M}")

        agora = datetime.now()
        restante = (ativo.fim - agora).total_seconds()
        esgotado = restante <= 0
        if esgotado:
            self.lbl_agora_tempo.setText("Tempo esgotado")
        else:
            h, resto = divmod(int(restante), 3600)
            m, s = divmod(resto, 60)
            self.lbl_agora_tempo.setText(f"{h}:{m:02d}:{s:02d}")
        if esgotado != self._esgotado:
            self._esgotado = esgotado
            self.lbl_agora_tempo.setProperty("alerta", esgotado)
            _repolir(self.lbl_agora_tempo)

        inicio_real = ativo.iniciado_em or ativo.inicio
        total = (ativo.fim - inicio_real).total_seconds()
        decorrido = (agora - inicio_real).total_seconds()
        frac = min(max(decorrido / total, 0.0), 1.0) if total > 0 else 1.0
        self.barra.setValue(int(frac * 1000))

    # ---------- ações ----------

    def _novo_bloco(self) -> None:
        trabalhos = self.agenda.listar_trabalhos()
        sugestoes = {
            t.titulo: trab.nome
            for trab in trabalhos
            for t in self.agenda.listar_tarefas(trab.id, StatusTarefa.PENDENTE)
        }
        dlg = BlocoDialog([t.nome for t in trabalhos], sugestoes, self._inicio_padrao(), self)
        if dlg.exec():
            trabalho, titulo, inicio, fim = dlg.valores()
            if self._tentar(self.agenda.agendar_rapido, trabalho, titulo, inicio, fim):
                self._ir_para(inicio.date())
                self._atualizar()

    def _iniciar_bloco(self, bid: int) -> None:
        if self._tentar(self.agenda.iniciar_bloco, bid):
            self._atualizar()

    def _concluir_ativo(self) -> None:
        bid = self._ativo_id
        if bid is None:
            return
        tarefa_id = self.agenda.obter_bloco(bid).tarefa_id
        if not self._encerrar(bid, concluido=True):
            return
        # Sem mais blocos planejados: pergunta se a tarefa acabou
        if self.agenda.tarefa_sem_blocos_planejados(tarefa_id):
            tarefa = self.agenda.obter_tarefa(tarefa_id)
            if self._confirmar(f"A tarefa “{tarefa.titulo}” está finalizada?", padrao_sim=True):
                self._tentar(self.agenda.concluir_tarefa, tarefa_id)
        self._atualizar()

    def _cancelar_bloco(self, bid: int) -> None:
        if self.agenda.obter_bloco(bid).status is StatusBloco.EM_ANDAMENTO:
            if self._encerrar(bid, concluido=False):
                self._atualizar()
            return
        motivo, ok = QInputDialog.getText(self, "Cancelar bloco", "Motivo (opcional):")
        if ok and self._tentar(self.agenda.cancelar_bloco, bid, motivo):
            self._atualizar()

    def _reagendar_bloco(self, bid: int) -> None:
        b = self.agenda.obter_bloco(bid)
        dlg = HorarioDialog(b.inicio, b.duracao_min, self)
        if dlg.exec():
            inicio, fim = dlg.janela()
            if self._tentar(self.agenda.reagendar_bloco, bid, inicio, fim):
                self._ir_para(inicio.date())
                self._atualizar()

    def _excluir_bloco(self, bid: int) -> None:
        if self._confirmar("Excluir este bloco?") and self._tentar(
            self.agenda.excluir_bloco, bid
        ):
            self._atualizar()

    def _encerrar(self, bid: int, concluido: bool) -> bool:
        """Encerra o bloco ativo; antes do fim passa pela fricção (cooldown + justificativa)."""
        cfg = carregar_config()
        justificativa = ""
        if self.agenda.exige_friccao(bid):
            faltam = int((self.agenda.obter_bloco(bid).fim - datetime.now()).total_seconds())
            dlg = FriccaoDialog(
                "concluir" if concluido else "cancelar",
                max(0, faltam),
                cfg.cooldown_s,
                cfg.justificativa_min,
                self,
            )
            if not dlg.exec():
                return False
            justificativa = dlg.justificativa()
        return self._tentar(
            self.agenda.encerrar_bloco, bid, concluido, justificativa, cfg.justificativa_min
        )
