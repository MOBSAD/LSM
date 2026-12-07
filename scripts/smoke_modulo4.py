"""Smoke test do Módulo 4: fricção, eventos do monitor, bloqueios e config."""

import os
import tempfile
from datetime import datetime
from pathlib import Path
from unittest import mock

from lsm.core.agenda import Agenda
from lsm.core.config import Bloqueios, Config, carregar_config
from lsm.core.errors import ValidacaoError
from lsm.core.models import StatusBloco
from lsm.data.db import conectar
from lsm.data.repo import Repositorio
from lsm.monitor.monitor import Monitor


class Relogio:
    def __init__(self, t: datetime) -> None:
        self.t = t

    def __call__(self) -> datetime:
        return self.t


def h(hora: int, minuto: int = 0) -> datetime:
    return datetime(2026, 12, 7, hora, minuto)


def esperar(excecao, fn, *args, **kwargs) -> None:
    try:
        fn(*args, **kwargs)
    except excecao:
        return
    raise AssertionError(f"esperava {excecao.__name__}")


def testar_config() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
            assert carregar_config() == Config()  # sem arquivo: padrões

            pasta = Path(tmp) / "lsm"
            pasta.mkdir()
            arquivo = pasta / "config.json"

            arquivo.write_text("{ quebrado")
            assert carregar_config() == Config()  # JSON quebrado: padrões

            arquivo.write_text(
                '{"cooldown_s": 3, "aviso_min": "x", '
                '"bloqueios": {"ativo": true, "modo": "fechar", "apps": ["steam", 5, " "]}}'
            )
            cfg = carregar_config()
            assert cfg.cooldown_s == 3
            assert cfg.aviso_min == 5  # valor inválido cai no padrão
            assert cfg.bloqueios.ativo and cfg.bloqueios.modo == "fechar"
            assert cfg.bloqueios.apps == ["steam"]


def main() -> None:
    testar_config()

    with tempfile.TemporaryDirectory() as tmp:
        conn = conectar(Path(tmp) / "teste.db")
        rel = Relogio(h(9))
        ag = Agenda(Repositorio(conn), agora=rel)

        trab = ag.criar_trabalho("Estudos")
        t1 = ag.criar_tarefa(trab.id, "Ler capítulo")
        b1 = ag.criar_bloco(t1.id, h(10), h(10, 30))

        notificacoes: list[str] = []
        estados: list[dict] = []
        mortos: list[int] = []
        processos = {"discord": [111], "steam": [222]}
        cfg = Config(
            aviso_min=5,
            lembrete_estouro_min=5,
            bloqueios=Bloqueios(ativo=True, modo="avisar", apps=["discord"]),
        )
        mon = Monitor(
            ag,
            carregar=lambda: cfg,
            notificar=lambda titulo, corpo="", urgencia="normal": notificacoes.append(titulo),
            publicar=estados.append,
            listar_processos=lambda: processos,
            encerrar_processo=mortos.append,
            agora=rel,
        )

        # hora de começar: avisa uma vez só
        rel.t = h(10)
        mon.tick()
        mon.tick()
        assert notificacoes.count("Hora de começar") == 1

        ag.iniciar_bloco(b1.id)

        # bloqueio em modo "avisar": uma notificação por bloco/app
        rel.t = h(10, 1)
        mon.tick()
        mon.tick()
        assert notificacoes.count("Distração aberta") == 1
        assert mortos == []

        # fricção: cedo exige justificativa
        rel.t = h(10, 10)
        assert ag.exige_friccao(b1.id)
        esperar(ValidacaoError, ag.encerrar_bloco, b1.id, True, "")
        esperar(ValidacaoError, ag.encerrar_bloco, b1.id, False, "ok")  # curta demais
        assert ag.repo.obter_bloco(b1.id).status is StatusBloco.EM_ANDAMENTO

        # aviso, fim e lembretes de estouro
        rel.t = h(10, 25)
        mon.tick()
        mon.tick()
        assert notificacoes.count("Faltam 5 min") == 1
        rel.t = h(10, 30)
        mon.tick()
        assert notificacoes.count("Tempo esgotado") == 1
        rel.t = h(10, 35)
        mon.tick()
        rel.t = h(10, 40)
        mon.tick()
        assert "Bloco estourado há 5 min" in notificacoes
        assert "Bloco estourado há 10 min" in notificacoes
        assert estados[-1]["estado"] == "ativo" and estados[-1]["estourado"] is True

        # bloqueio em modo "fechar"
        cfg.bloqueios = Bloqueios(ativo=True, modo="fechar", apps=["discord", "steam"])
        mon.tick()
        assert set(mortos) == {111, 222}

        # depois do fim, concluir não exige justificativa
        assert not ag.exige_friccao(b1.id)
        b1 = ag.encerrar_bloco(b1.id, True)
        assert b1.status is StatusBloco.CONCLUIDO and b1.motivo == ""

        # cancelar cedo, com justificativa
        b2 = ag.criar_bloco(t1.id, h(10, 45), h(11, 15))
        rel.t = h(10, 45)
        ag.iniciar_bloco(b2.id)
        rel.t = h(10, 50)
        b2 = ag.encerrar_bloco(b2.id, False, "preciso resolver outra coisa")
        assert b2.status is StatusBloco.CANCELADO and "outra coisa" in b2.motivo

        # concluir cedo, com justificativa
        b3 = ag.criar_bloco(t1.id, h(11, 20), h(11, 50))
        rel.t = h(11, 20)
        ag.iniciar_bloco(b3.id)
        rel.t = h(11, 25)
        b3 = ag.encerrar_bloco(b3.id, True, "terminei antes do previsto")
        assert b3.status is StatusBloco.CONCLUIDO
        assert b3.motivo.startswith("encerrado cedo")

        # sem bloco ativo e sem nada planejado: livre
        rel.t = h(12)
        mon.tick()
        assert estados[-1]["estado"] == "livre" and estados[-1]["texto"] == "Livre"

        conn.close()

    print("Módulo 4: tudo OK")


if __name__ == "__main__":
    main()
