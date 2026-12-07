"""Modelos de domínio (dataclasses simples, sem persistência)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class StatusTarefa(StrEnum):
    PENDENTE = "pendente"
    CONCLUIDA = "concluida"


class StatusBloco(StrEnum):
    PLANEJADO = "planejado"
    EM_ANDAMENTO = "em_andamento"
    CONCLUIDO = "concluido"
    CANCELADO = "cancelado"

    @property
    def ocupa_horario(self) -> bool:
        """Só blocos ativos bloqueiam o horário; concluído/cancelado libera."""
        return self in (StatusBloco.PLANEJADO, StatusBloco.EM_ANDAMENTO)


@dataclass
class Trabalho:
    nome: str
    descricao: str = ""
    cor: str = ""
    arquivado: bool = False
    criado_em: datetime = field(default_factory=datetime.now)
    id: int | None = None


@dataclass
class Tarefa:
    trabalho_id: int
    titulo: str
    notas: str = ""
    estimativa_min: int | None = None
    status: StatusTarefa = StatusTarefa.PENDENTE
    criado_em: datetime = field(default_factory=datetime.now)
    concluido_em: datetime | None = None
    id: int | None = None


@dataclass
class Bloco:
    tarefa_id: int
    inicio: datetime
    fim: datetime
    status: StatusBloco = StatusBloco.PLANEJADO
    reagendamentos: int = 0
    motivo: str = ""
    criado_em: datetime = field(default_factory=datetime.now)
    iniciado_em: datetime | None = None
    encerrado_em: datetime | None = None
    id: int | None = None

    @property
    def duracao_min(self) -> int:
        return int((self.fim - self.inicio).total_seconds() // 60)
