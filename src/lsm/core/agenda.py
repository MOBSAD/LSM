"""Regras de negócio do LSM: validação, conflitos e transições de status.

A UI (e o monitor, no Módulo 3) conversa com a Agenda, nunca direto com o repositório.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from lsm.core.errors import (
    ConflitoHorarioError,
    TransicaoInvalidaError,
    ValidacaoError,
)
from lsm.core.models import Bloco, StatusBloco, StatusTarefa, Tarefa, Trabalho
from lsm.data.repo import Repositorio

DURACAO_MIN_BLOCO = timedelta(minutes=5)
DURACAO_MAX_BLOCO = timedelta(hours=8)
TOLERANCIA_PASSADO = timedelta(minutes=5)

_TRANSICOES: dict[StatusBloco, set[StatusBloco]] = {
    StatusBloco.PLANEJADO: {StatusBloco.EM_ANDAMENTO, StatusBloco.CANCELADO},
    StatusBloco.EM_ANDAMENTO: {StatusBloco.CONCLUIDO, StatusBloco.CANCELADO},
    StatusBloco.CONCLUIDO: set(),
    StatusBloco.CANCELADO: set(),
}


def _texto(valor: str, rotulo: str, limite: int) -> str:
    valor = (valor or "").strip()
    if not valor:
        raise ValidacaoError(f"{rotulo} não pode ficar vazio.")
    if len(valor) > limite:
        raise ValidacaoError(f"{rotulo} passa de {limite} caracteres.")
    return valor


def _estimativa(minutos: int | None) -> int | None:
    if minutos is not None and minutos <= 0:
        raise ValidacaoError("A estimativa deve ser maior que zero.")
    return minutos


class Agenda:
    def __init__(
        self,
        repo: Repositorio,
        agora: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.repo = repo
        self._relogio = agora  # injetável para testes

    def _agora(self) -> datetime:
        return self._relogio().replace(microsecond=0)

    # ---------- trabalhos ----------

    def criar_trabalho(self, nome: str, descricao: str = "", cor: str = "") -> Trabalho:
        return self.repo.criar_trabalho(
            Trabalho(
                nome=_texto(nome, "O nome", 100),
                descricao=descricao.strip(),
                cor=cor.strip(),
                criado_em=self._agora(),
            )
        )

    def salvar_trabalho(self, t: Trabalho) -> Trabalho:
        t.nome = _texto(t.nome, "O nome", 100)
        return self.repo.atualizar_trabalho(t)

    def arquivar_trabalho(self, id_: int, arquivado: bool = True) -> Trabalho:
        t = self.repo.obter_trabalho(id_)
        t.arquivado = arquivado
        return self.repo.atualizar_trabalho(t)

    def excluir_trabalho(self, id_: int) -> None:
        """Apaga o trabalho e, em cascata, suas tarefas e blocos."""
        if any(
            b.status is StatusBloco.EM_ANDAMENTO
            for tarefa in self.repo.listar_tarefas(trabalho_id=id_)
            for b in self.repo.listar_blocos(tarefa_id=tarefa.id)
        ):
            raise ValidacaoError("Há um bloco em andamento neste trabalho.")
        self.repo.excluir_trabalho(id_)

    # ---------- tarefas ----------

    def criar_tarefa(
        self,
        trabalho_id: int,
        titulo: str,
        notas: str = "",
        estimativa_min: int | None = None,
    ) -> Tarefa:
        trabalho = self.repo.obter_trabalho(trabalho_id)
        if trabalho.arquivado:
            raise ValidacaoError("Trabalho arquivado não aceita novas tarefas.")
        return self.repo.criar_tarefa(
            Tarefa(
                trabalho_id=trabalho_id,
                titulo=_texto(titulo, "O título", 200),
                notas=notas.strip(),
                estimativa_min=_estimativa(estimativa_min),
                criado_em=self._agora(),
            )
        )

    def salvar_tarefa(self, t: Tarefa) -> Tarefa:
        t.titulo = _texto(t.titulo, "O título", 200)
        t.estimativa_min = _estimativa(t.estimativa_min)
        return self.repo.atualizar_tarefa(t)

    def concluir_tarefa(self, id_: int) -> Tarefa:
        """Conclui a tarefa e cancela seus blocos planejados (libera a agenda)."""
        tarefa = self.repo.obter_tarefa(id_)
        if tarefa.status is StatusTarefa.CONCLUIDA:
            return tarefa

        blocos = self.repo.listar_blocos(tarefa_id=id_)
        if any(b.status is StatusBloco.EM_ANDAMENTO for b in blocos):
            raise ValidacaoError("Encerre o bloco em andamento antes de concluir a tarefa.")

        agora = self._agora()
        for b in blocos:
            if b.status is StatusBloco.PLANEJADO:
                b.status = StatusBloco.CANCELADO
                b.motivo = "tarefa concluída"
                b.encerrado_em = agora
                self.repo.atualizar_bloco(b)

        tarefa.status = StatusTarefa.CONCLUIDA
        tarefa.concluido_em = agora
        return self.repo.atualizar_tarefa(tarefa)

    def excluir_tarefa(self, id_: int) -> None:
        if any(
            b.status is StatusBloco.EM_ANDAMENTO
            for b in self.repo.listar_blocos(tarefa_id=id_)
        ):
            raise ValidacaoError("Há um bloco em andamento nesta tarefa.")
        self.repo.excluir_tarefa(id_)

    # ---------- validações de blocos ----------

    def _validar_janela(self, inicio: datetime, fim: datetime) -> None:
        if inicio.tzinfo is not None or fim.tzinfo is not None:
            raise ValidacaoError("Use horário local, sem fuso (datetime naive).")
        if fim <= inicio:
            raise ValidacaoError("O fim deve ser depois do início.")
        duracao = fim - inicio
        if duracao < DURACAO_MIN_BLOCO:
            raise ValidacaoError("O bloco deve ter pelo menos 5 minutos.")
        if duracao > DURACAO_MAX_BLOCO:
            raise ValidacaoError("O bloco não pode passar de 8 horas.")
        if inicio < self._agora() - TOLERANCIA_PASSADO:
            raise ValidacaoError("Não dá para agendar um bloco no passado.")

    def _validar_conflito(
        self, inicio: datetime, fim: datetime, ignorar_id: int | None = None
    ) -> None:
        conflitos = self.repo.buscar_conflitos(inicio, fim, ignorar_id)
        if conflitos:
            raise ConflitoHorarioError(conflitos)

    # ---------- blocos ----------

    def criar_bloco(self, tarefa_id: int, inicio: datetime, fim: datetime) -> Bloco:
        tarefa = self.repo.obter_tarefa(tarefa_id)
        if tarefa.status is not StatusTarefa.PENDENTE:
            raise ValidacaoError("Esta tarefa já foi concluída.")
        if self.repo.obter_trabalho(tarefa.trabalho_id).arquivado:
            raise ValidacaoError("O trabalho desta tarefa está arquivado.")

        self._validar_janela(inicio, fim)
        self._validar_conflito(inicio, fim)
        return self.repo.criar_bloco(
            Bloco(
                tarefa_id=tarefa_id,
                inicio=inicio,
                fim=fim,
                criado_em=self._agora(),
            )
        )

    def reagendar_bloco(
        self, bloco_id: int, novo_inicio: datetime, novo_fim: datetime
    ) -> Bloco:
        bloco = self.repo.obter_bloco(bloco_id)
        if bloco.status is not StatusBloco.PLANEJADO:
            raise TransicaoInvalidaError("Só blocos planejados podem ser reagendados.")

        self._validar_janela(novo_inicio, novo_fim)
        self._validar_conflito(novo_inicio, novo_fim, ignorar_id=bloco_id)

        bloco.inicio = novo_inicio
        bloco.fim = novo_fim
        bloco.reagendamentos += 1
        return self.repo.atualizar_bloco(bloco)

    def _transicionar(self, bloco_id: int, destino: StatusBloco) -> Bloco:
        bloco = self.repo.obter_bloco(bloco_id)
        if destino not in _TRANSICOES[bloco.status]:
            raise TransicaoInvalidaError(
                f"Bloco #{bloco_id}: {bloco.status.value} → {destino.value} não é permitido."
            )
        return bloco

    def iniciar_bloco(self, bloco_id: int) -> Bloco:
        bloco = self._transicionar(bloco_id, StatusBloco.EM_ANDAMENTO)
        ativo = self.repo.obter_bloco_ativo()
        if ativo is not None:
            raise ValidacaoError(f"Já existe um bloco em andamento (#{ativo.id}).")
        bloco.status = StatusBloco.EM_ANDAMENTO
        bloco.iniciado_em = self._agora()
        return self.repo.atualizar_bloco(bloco)

    def concluir_bloco(self, bloco_id: int) -> Bloco:
        # Módulo 3: a fricção (justificativa/cooldown) entra aqui, no encerramento cedo
        bloco = self._transicionar(bloco_id, StatusBloco.CONCLUIDO)
        bloco.status = StatusBloco.CONCLUIDO
        bloco.encerrado_em = self._agora()
        return self.repo.atualizar_bloco(bloco)

    def cancelar_bloco(self, bloco_id: int, motivo: str = "") -> Bloco:
        bloco = self._transicionar(bloco_id, StatusBloco.CANCELADO)
        bloco.status = StatusBloco.CANCELADO
        bloco.motivo = motivo.strip()
        bloco.encerrado_em = self._agora()
        return self.repo.atualizar_bloco(bloco)

    def excluir_bloco(self, bloco_id: int) -> None:
        if self.repo.obter_bloco(bloco_id).status is StatusBloco.EM_ANDAMENTO:
            raise ValidacaoError("Não dá para excluir um bloco em andamento.")
        self.repo.excluir_bloco(bloco_id)

    # ---------- consultas ----------

    def bloco_ativo(self) -> Bloco | None:
        return self.repo.obter_bloco_ativo()

    def agenda_do_dia(self, dia: date) -> list[Bloco]:
        """Todos os blocos (qualquer status) que tocam o dia, ordenados por início."""
        de = datetime.combine(dia, time.min)
        return self.repo.listar_blocos(de=de, ate=de + timedelta(days=1))

    def listar_trabalhos(self, incluir_arquivados: bool = False) -> list[Trabalho]:
        return self.repo.listar_trabalhos(incluir_arquivados)

    def listar_tarefas(
        self, trabalho_id: int | None = None, status: StatusTarefa | None = None
    ) -> list[Tarefa]:
        return self.repo.listar_tarefas(trabalho_id, status)

    def obter_trabalho(self, id_: int) -> Trabalho:
        return self.repo.obter_trabalho(id_)

    def obter_tarefa(self, id_: int) -> Tarefa:
        return self.repo.obter_tarefa(id_)

    def obter_bloco(self, id_: int) -> Bloco:
        return self.repo.obter_bloco(id_)

    def agendar_rapido(
        self, trabalho_nome: str, titulo: str, inicio: datetime, fim: datetime
    ) -> Bloco:
        """Fluxo da UI: acha ou cria o trabalho e a tarefa, e agenda o bloco."""
        nome = _texto(trabalho_nome, "O trabalho", 100)
        titulo = _texto(titulo, "O título", 200)

        # Valida antes de criar qualquer coisa, para não deixar registro órfão
        self._validar_janela(inicio, fim)
        self._validar_conflito(inicio, fim)

        trabalho = next(
            (
                t
                for t in self.repo.listar_trabalhos(incluir_arquivados=True)
                if t.nome.casefold() == nome.casefold()
            ),
            None,
        )
        if trabalho is None:
            trabalho = self.criar_trabalho(nome)
        elif trabalho.arquivado:
            raise ValidacaoError(f"O trabalho '{trabalho.nome}' está arquivado.")

        tarefa = next(
            (
                t
                for t in self.repo.listar_tarefas(trabalho.id, StatusTarefa.PENDENTE)
                if t.titulo.casefold() == titulo.casefold()
            ),
            None,
        )
        if tarefa is None:
            tarefa = self.criar_tarefa(trabalho.id, titulo)

        return self.criar_bloco(tarefa.id, inicio, fim)

    def tarefa_sem_blocos_planejados(self, tarefa_id: int) -> bool:
        return not self.repo.listar_blocos(
            status=StatusBloco.PLANEJADO, tarefa_id=tarefa_id
        )

    def proximo_bloco(self) -> Bloco | None:
        """Primeiro bloco planejado que ainda não terminou."""
        blocos = self.repo.listar_blocos(de=self._agora(), status=StatusBloco.PLANEJADO)
        return blocos[0] if blocos else None

    def exige_friccao(self, bloco_id: int) -> bool:
        """Sair de um bloco em andamento antes do fim é um possível impulso."""
        b = self.repo.obter_bloco(bloco_id)
        return b.status is StatusBloco.EM_ANDAMENTO and self._agora() < b.fim

    def encerrar_bloco(
        self,
        bloco_id: int,
        concluido: bool,
        justificativa: str = "",
        min_chars: int = 5,
    ) -> Bloco:
        """Encerra o bloco em andamento. Antes do fim, exige justificativa."""
        bloco = self.repo.obter_bloco(bloco_id)
        if bloco.status is not StatusBloco.EM_ANDAMENTO:
            raise TransicaoInvalidaError("Só um bloco em andamento pode ser encerrado aqui.")

        justificativa = justificativa.strip()
        cedo = self._agora() < bloco.fim
        if cedo and len(justificativa) < min_chars:
            raise ValidacaoError(
                f"Encerrar antes do fim exige uma justificativa (mínimo {min_chars} caracteres)."
            )

        if not concluido:
            return self.cancelar_bloco(bloco_id, justificativa)

        bloco = self.concluir_bloco(bloco_id)
        if cedo:
            bloco.motivo = f"encerrado cedo: {justificativa}"
            self.repo.atualizar_bloco(bloco)
        return bloco
