"""Exceções de domínio do LSM."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from lsm.core.models import Bloco


class LSMError(Exception):
    """Base de todos os erros do LSM."""


class ValidacaoError(LSMError):
    """Dado inválido ou operação que viola uma regra."""


class NaoEncontradoError(LSMError):
    """Registro inexistente."""


class TransicaoInvalidaError(LSMError):
    """Mudança de status não permitida."""


class ConflitoHorarioError(LSMError):
    """O horário pedido colide com outro(s) bloco(s)."""

    def __init__(self, conflitantes: list[Bloco]) -> None:
        self.conflitantes = conflitantes
        ids = ", ".join(
            f"#{b.id} ({b.inicio:%H:%M}–{b.fim:%H:%M})" for b in conflitantes
        )
        super().__init__(f"Conflito de horário com: {ids}")
