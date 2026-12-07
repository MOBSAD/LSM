import pytest

from lsm.core.config import (
    Bloqueios,
    Config,
    caminho_config,
    carregar_config,
    garantir_config,
    salvar_config,
)
from lsm.core.errors import TransicaoInvalidaError, ValidacaoError
from lsm.core.models import StatusBloco
from lsm.monitor.monitor import Monitor


# ---------- config ----------


@pytest.fixture
def xdg_config(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    return tmp_path


def test_config_sem_arquivo_usa_padroes(xdg_config):
    assert carregar_config() == Config()


def test_config_json_quebrado_usa_padroes(xdg_config):
    caminho_config().parent.mkdir(parents=True)
    caminho_config().write_text("{ quebrado")
    assert carregar_config() == Config()


def test_config_valores_invalidos_caem_no_padrao(xdg_config):
    caminho_config().parent.mkdir(parents=True)
    caminho_config().write_text(
        '{"cooldown_s": 3, "aviso_min": "x", "lembrete_estouro_min": true,'
        ' "bloqueios": {"ativo": true, "modo": "fechar", "apps": ["steam", 5, " "]}}'
    )
    cfg = carregar_config()
    assert cfg.cooldown_s == 3
    assert cfg.aviso_min == Config().aviso_min  # texto
    assert cfg.lembrete_estouro_min == Config().lembrete_estouro_min  # bool
    assert cfg.bloqueios == Bloqueios(ativo=True, modo="fechar", apps=["steam"])


def test_config_ida_e_volta_e_garantir_nao_sobrescreve(xdg_config):
    cfg = Config(cooldown_s=3, bloqueios=Bloqueios(True, "fechar", ["steam"]))
    salvar_config(cfg)
    assert carregar_config() == cfg

    garantir_config()  # já existe: não pode sobrescrever
    assert carregar_config() == cfg


def test_bloqueios_vem_desligados_por_padrao():
    assert Config().bloqueios.ativo is False


# ---------- fricção ----------


def _ativo(agenda, tarefa, h, relogio, ini=(10, 0), fim=(10, 30)):
    bloco = agenda.criar_bloco(tarefa.id, h(*ini), h(*fim))
    relogio.t = h(*ini)
    agenda.iniciar_bloco(bloco.id)
    return bloco


def test_friccao_so_antes_do_fim(agenda, tarefa, h, relogio):
    bloco = _ativo(agenda, tarefa, h, relogio)
    relogio.t = h(10, 10)
    assert agenda.exige_friccao(bloco.id)
    relogio.t = h(10, 30)
    assert not agenda.exige_friccao(bloco.id)


def test_friccao_nao_se_aplica_a_bloco_nao_ativo(agenda, tarefa, h):
    bloco = agenda.criar_bloco(tarefa.id, h(10), h(11))
    assert not agenda.exige_friccao(bloco.id)


@pytest.mark.parametrize("concluido", [True, False])
def test_encerrar_cedo_exige_justificativa(agenda, tarefa, h, relogio, concluido):
    bloco = _ativo(agenda, tarefa, h, relogio)
    relogio.t = h(10, 10)
    for curta in ("", "   ", "ok"):
        with pytest.raises(ValidacaoError):
            agenda.encerrar_bloco(bloco.id, concluido, curta)
    assert agenda.obter_bloco(bloco.id).status is StatusBloco.EM_ANDAMENTO


def test_concluir_cedo_registra_o_motivo(agenda, tarefa, h, relogio):
    bloco = _ativo(agenda, tarefa, h, relogio)
    relogio.t = h(10, 10)
    bloco = agenda.encerrar_bloco(bloco.id, True, "terminei antes do previsto")
    assert bloco.status is StatusBloco.CONCLUIDO
    assert bloco.motivo == "encerrado cedo: terminei antes do previsto"


def test_cancelar_cedo_registra_o_motivo(agenda, tarefa, h, relogio):
    bloco = _ativo(agenda, tarefa, h, relogio)
    relogio.t = h(10, 10)
    bloco = agenda.encerrar_bloco(bloco.id, False, "preciso resolver outra coisa")
    assert bloco.status is StatusBloco.CANCELADO
    assert "outra coisa" in bloco.motivo


def test_depois_do_fim_nao_exige_justificativa(agenda, tarefa, h, relogio):
    bloco = _ativo(agenda, tarefa, h, relogio)
    relogio.t = h(10, 30)
    bloco = agenda.encerrar_bloco(bloco.id, True)
    assert bloco.status is StatusBloco.CONCLUIDO
    assert bloco.motivo == ""


def test_encerrar_bloco_nao_ativo(agenda, tarefa, h):
    bloco = agenda.criar_bloco(tarefa.id, h(10), h(11))
    with pytest.raises(TransicaoInvalidaError):
        agenda.encerrar_bloco(bloco.id, True, "qualquer motivo")


# ---------- monitor ----------


class Sistema:
    """Substitui notify-send e /proc: só registra o que o monitor pediu."""

    def __init__(self) -> None:
        self.notificacoes: list[str] = []
        self.estados: list[dict] = []
        self.mortos: list[int] = []
        self.processos: dict[str, list[int]] = {}

    def notificar(self, titulo, corpo="", urgencia="normal"):
        self.notificacoes.append(titulo)


@pytest.fixture
def sistema():
    return Sistema()


@pytest.fixture
def cfg():
    return Config(aviso_min=5, lembrete_estouro_min=5)


@pytest.fixture
def monitor(agenda, relogio, sistema, cfg):
    return Monitor(
        agenda,
        carregar=lambda: cfg,
        notificar=sistema.notificar,
        publicar=sistema.estados.append,
        listar_processos=lambda: sistema.processos,
        encerrar_processo=sistema.mortos.append,
        agora=relogio,
    )


def test_hora_de_comecar_avisa_uma_vez(monitor, agenda, tarefa, h, relogio, sistema):
    agenda.criar_bloco(tarefa.id, h(10), h(10, 30))
    relogio.t = h(10)
    monitor.tick()
    monitor.tick()
    assert sistema.notificacoes == ["Hora de começar"]


def test_aviso_antes_do_fim_uma_vez(monitor, agenda, tarefa, h, relogio, sistema):
    _ativo(agenda, tarefa, h, relogio)
    relogio.t = h(10, 25)
    monitor.tick()
    monitor.tick()
    assert sistema.notificacoes.count("Faltam 5 min") == 1


def test_aviso_desligado(monitor, agenda, tarefa, h, relogio, sistema, cfg):
    cfg.aviso_min = 0
    _ativo(agenda, tarefa, h, relogio)
    relogio.t = h(10, 25)
    monitor.tick()
    assert "Faltam 5 min" not in sistema.notificacoes


def test_tempo_esgotado_e_lembretes_de_estouro(monitor, agenda, tarefa, h, relogio, sistema):
    _ativo(agenda, tarefa, h, relogio)
    for minuto in (30, 35, 40):
        relogio.t = h(10, minuto)
        monitor.tick()
    assert sistema.notificacoes.count("Tempo esgotado") == 1
    assert "Bloco estourado há 5 min" in sistema.notificacoes
    assert "Bloco estourado há 10 min" in sistema.notificacoes
    assert sistema.estados[-1]["estourado"] is True


def test_bloqueios_desligados_por_padrao(monitor, agenda, tarefa, h, relogio, sistema):
    sistema.processos = {"discord": [111]}
    _ativo(agenda, tarefa, h, relogio)
    monitor.tick()
    assert sistema.mortos == []
    assert "Distração aberta" not in sistema.notificacoes


def test_bloqueio_modo_avisar(monitor, agenda, tarefa, h, relogio, sistema, cfg):
    cfg.bloqueios = Bloqueios(ativo=True, modo="avisar", apps=["discord"])
    sistema.processos = {"discord": [111]}
    _ativo(agenda, tarefa, h, relogio)
    monitor.tick()
    monitor.tick()
    assert sistema.notificacoes.count("Distração aberta") == 1
    assert sistema.mortos == []


def test_bloqueio_modo_fechar(monitor, agenda, tarefa, h, relogio, sistema, cfg):
    cfg.bloqueios = Bloqueios(ativo=True, modo="fechar", apps=["discord", "steam"])
    sistema.processos = {"discord": [111], "steam": [222], "firefox": [333]}
    _ativo(agenda, tarefa, h, relogio)
    monitor.tick()
    assert set(sistema.mortos) == {111, 222}  # só os listados


def test_bloqueio_so_vale_com_bloco_ativo(monitor, sistema, cfg):
    cfg.bloqueios = Bloqueios(ativo=True, modo="fechar", apps=["discord"])
    sistema.processos = {"discord": [111]}
    monitor.tick()  # nenhum bloco ativo
    assert sistema.mortos == []
