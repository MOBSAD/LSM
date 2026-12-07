"""Monitor: notifica eventos do bloco, aplica bloqueios opt-in e publica o estado.

Tudo é injetável (relógio, notificação, processos) para dar para testar sem sistema.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from lsm.core.agenda import Agenda
from lsm.core.config import Config, carregar_config
from lsm.core.models import Bloco, StatusBloco
from lsm.monitor.estado import estado_atual, publicar
from lsm.monitor.sistema import encerrar_processo, listar_processos, notificar

JANELA_COMECO = timedelta(minutes=2)  # só avisa "hora de começar" nesse intervalo


class Monitor:
    def __init__(
        self,
        agenda: Agenda,
        *,
        carregar: Callable[[], Config] = carregar_config,
        notificar: Callable[..., None] = notificar,
        publicar: Callable[[dict], None] = publicar,
        listar_processos: Callable[[], dict[str, list[int]]] = listar_processos,
        encerrar_processo: Callable[[int], None] = encerrar_processo,
        agora: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.agenda = agenda
        self._carregar = carregar
        self._notificar = notificar
        self._publicar = publicar
        self._listar_processos = listar_processos
        self._encerrar_processo = encerrar_processo
        self._agora = agora
        self._enviados: set[tuple] = set()

    def _uma_vez(self, chave: tuple) -> bool:
        """True só na primeira vez que a chave aparece (evita notificação repetida)."""
        if chave in self._enviados:
            return False
        self._enviados.add(chave)
        return True

    def _titulo(self, bloco: Bloco) -> str:
        return self.agenda.obter_tarefa(bloco.tarefa_id).titulo

    def tick(self) -> None:
        agora = self._agora().replace(microsecond=0)
        cfg = self._carregar()
        self._publicar(estado_atual(self.agenda, agora))

        ativo = self.agenda.bloco_ativo()
        if ativo is None:
            self._hora_de_comecar(agora)
            return
        self._acompanhar(ativo, agora, cfg)
        self._aplicar_bloqueios(ativo, cfg)

    # ---------- eventos ----------

    def _hora_de_comecar(self, agora: datetime) -> None:
        for b in self.agenda.agenda_do_dia(agora.date()):
            if (
                b.status is StatusBloco.PLANEJADO
                and b.inicio <= agora < b.inicio + JANELA_COMECO
                and self._uma_vez(("comeco", b.id))
            ):
                self._notificar("Hora de começar", self._titulo(b))

    def _acompanhar(self, b: Bloco, agora: datetime, cfg: Config) -> None:
        titulo = self._titulo(b)
        restante = int((b.fim - agora).total_seconds())

        aviso = cfg.aviso_min * 60
        if aviso > 0 and 0 < restante <= aviso and self._uma_vez(("aviso", b.id)):
            self._notificar(f"Faltam {max(1, round(restante / 60))} min", titulo)

        if restante <= 0 and self._uma_vez(("fim", b.id)):
            self._notificar("Tempo esgotado", f"{titulo}\nConclua o bloco quando terminar.")

        passo = cfg.lembrete_estouro_min * 60
        if passo > 0 and restante <= -passo:
            n = int(-restante // passo)
            if self._uma_vez(("estouro", b.id, n)):
                self._notificar(f"Bloco estourado há {n * cfg.lembrete_estouro_min} min", titulo)

    # ---------- bloqueios (opt-in) ----------

    def _aplicar_bloqueios(self, b: Bloco, cfg: Config) -> None:
        bl = cfg.bloqueios
        if not bl.ativo or not bl.apps:
            return

        rodando = self._listar_processos()
        for app in bl.apps:
            pids = rodando.get(app[:15], [])  # o kernel trunca comm em 15 caracteres
            if not pids:
                continue
            if bl.modo == "fechar":
                for pid in pids:
                    self._encerrar_processo(pid)
                if self._uma_vez(("bloqueio", "fechar", b.id, app)):
                    self._notificar("Bloqueio ativo", f"Fechei {app} durante o bloco.")
            elif self._uma_vez(("bloqueio", "avisar", b.id, app)):
                self._notificar("Distração aberta", f"{app} está aberto durante o bloco.")
