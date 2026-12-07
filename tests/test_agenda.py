from datetime import timedelta, timezone

import pytest

from lsm.core.errors import (
    ConflitoHorarioError,
    NaoEncontradoError,
    TransicaoInvalidaError,
    ValidacaoError,
)
from lsm.core.models import StatusBloco, StatusTarefa


# ---------- trabalhos e tarefas ----------


def test_nome_de_trabalho_duplicado_ignora_caixa(agenda):
    agenda.criar_trabalho("Estudos")
    with pytest.raises(ValidacaoError):
        agenda.criar_trabalho("estudos")


def test_nome_vazio_e_rejeitado(agenda):
    with pytest.raises(ValidacaoError):
        agenda.criar_trabalho("   ")


def test_estimativa_invalida(agenda, tarefa):
    with pytest.raises(ValidacaoError):
        agenda.criar_tarefa(tarefa.trabalho_id, "x", estimativa_min=0)


def test_arquivar_bloqueia_novas_tarefas_e_some_da_listagem(agenda):
    trabalho = agenda.criar_trabalho("Velho")
    agenda.arquivar_trabalho(trabalho.id)
    with pytest.raises(ValidacaoError):
        agenda.criar_tarefa(trabalho.id, "nova")
    assert agenda.listar_trabalhos() == []
    assert len(agenda.listar_trabalhos(incluir_arquivados=True)) == 1


def test_concluir_tarefa_cancela_blocos_planejados(agenda, tarefa, h):
    bloco = agenda.criar_bloco(tarefa.id, h(11), h(12))
    agenda.concluir_tarefa(tarefa.id)
    assert agenda.obter_bloco(bloco.id).status is StatusBloco.CANCELADO
    assert agenda.obter_tarefa(tarefa.id).status is StatusTarefa.CONCLUIDA
    with pytest.raises(ValidacaoError):  # tarefa concluída não aceita bloco novo
        agenda.criar_bloco(tarefa.id, h(16), h(17))


def test_concluir_tarefa_com_bloco_ativo_e_bloqueado(agenda, tarefa, h):
    bloco = agenda.criar_bloco(tarefa.id, h(10), h(11))
    agenda.iniciar_bloco(bloco.id)
    with pytest.raises(ValidacaoError):
        agenda.concluir_tarefa(tarefa.id)


# ---------- blocos: validação e conflitos ----------


def test_conflito_e_blocos_colados(agenda, tarefa, h):
    agenda.criar_bloco(tarefa.id, h(10), h(11))
    with pytest.raises(ConflitoHorarioError):
        agenda.criar_bloco(tarefa.id, h(10, 30), h(11, 30))
    agenda.criar_bloco(tarefa.id, h(11), h(12))  # colado: permitido


@pytest.mark.parametrize(
    ("ini", "fim"),
    [((8, 0), (8, 30)), ((14, 0), (14, 2)), ((14, 0), (23, 0))],
    ids=["passado", "curto_demais", "longo_demais"],
)
def test_janelas_invalidas(agenda, tarefa, h, ini, fim):
    with pytest.raises(ValidacaoError):
        agenda.criar_bloco(tarefa.id, h(*ini), h(*fim))


def test_datetime_com_fuso_e_rejeitado(agenda, tarefa, h):
    ini = h(10).replace(tzinfo=timezone.utc)
    fim = h(11).replace(tzinfo=timezone.utc)
    with pytest.raises(ValidacaoError):
        agenda.criar_bloco(tarefa.id, ini, fim)


def test_reagendar_ignora_o_proprio_bloco_e_conta(agenda, tarefa, h):
    bloco = agenda.criar_bloco(tarefa.id, h(10), h(11))
    bloco = agenda.reagendar_bloco(bloco.id, h(10, 15), h(11))
    assert bloco.reagendamentos == 1

    agenda.criar_bloco(tarefa.id, h(11), h(12))
    with pytest.raises(ConflitoHorarioError):
        agenda.reagendar_bloco(bloco.id, h(11), h(12, 30))


# ---------- blocos: ciclo de vida ----------


def test_ciclo_de_vida(agenda, tarefa, h):
    b1 = agenda.criar_bloco(tarefa.id, h(10), h(11))
    b2 = agenda.criar_bloco(tarefa.id, h(11), h(12))

    agenda.iniciar_bloco(b1.id)
    assert agenda.bloco_ativo().id == b1.id
    with pytest.raises(ValidacaoError):  # só um ativo por vez
        agenda.iniciar_bloco(b2.id)
    with pytest.raises(TransicaoInvalidaError):  # em andamento não reagenda
        agenda.reagendar_bloco(b1.id, h(15), h(16))

    agenda.concluir_bloco(b1.id)
    assert agenda.bloco_ativo() is None
    with pytest.raises(TransicaoInvalidaError):  # estado final
        agenda.cancelar_bloco(b1.id)


def test_bloco_concluido_libera_o_horario(agenda, tarefa, h):
    bloco = agenda.criar_bloco(tarefa.id, h(10), h(11))
    agenda.iniciar_bloco(bloco.id)
    agenda.concluir_bloco(bloco.id)
    agenda.criar_bloco(tarefa.id, h(10, 15), h(10, 45))  # não conflita


def test_excluir_inexistente(agenda):
    with pytest.raises(NaoEncontradoError):
        agenda.excluir_bloco(999)


# ---------- consultas ----------


def test_agenda_do_dia(agenda, tarefa, h):
    agenda.criar_bloco(tarefa.id, h(10), h(11))
    assert len(agenda.agenda_do_dia(h(0).date())) == 1
    assert agenda.agenda_do_dia((h(0) + timedelta(days=1)).date()) == []


def test_proximo_bloco_e_blocos_planejados(agenda, tarefa, h):
    assert agenda.proximo_bloco() is None
    assert agenda.tarefa_sem_blocos_planejados(tarefa.id)

    b1 = agenda.criar_bloco(tarefa.id, h(10), h(11))
    agenda.criar_bloco(tarefa.id, h(12), h(13))
    assert agenda.proximo_bloco().id == b1.id
    assert not agenda.tarefa_sem_blocos_planejados(tarefa.id)


# ---------- agendar_rapido (fluxo da UI) ----------


def test_agendar_rapido_cria_e_reaproveita(agenda, h):
    b1 = agenda.agendar_rapido("Estudos", "Estudar Go", h(10), h(11))
    b2 = agenda.agendar_rapido("estudos", "estudar go", h(12), h(13))
    assert b1.tarefa_id == b2.tarefa_id
    assert len(agenda.listar_trabalhos()) == 1


def test_agendar_rapido_nao_deixa_lixo_em_conflito(agenda, h):
    agenda.agendar_rapido("A", "t1", h(10), h(11))
    with pytest.raises(ConflitoHorarioError):
        agenda.agendar_rapido("Novo", "t2", h(10, 30), h(11, 30))
    assert [t.nome for t in agenda.listar_trabalhos()] == ["A"]


def test_agendar_rapido_recusa_trabalho_arquivado(agenda, h):
    trabalho = agenda.criar_trabalho("Velho")
    agenda.arquivar_trabalho(trabalho.id)
    with pytest.raises(ValidacaoError):
        agenda.agendar_rapido("velho", "x", h(10), h(11))
