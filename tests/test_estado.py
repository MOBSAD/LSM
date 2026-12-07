import json

from lsm.monitor.estado import caminho_estado, estado_atual, limpar, publicar


def test_estado_livre(agenda, h):
    estado = estado_atual(agenda, h(9))
    assert estado["estado"] == "livre"
    assert estado["text"] == "Livre"
    assert estado["class"] == "livre"


def test_estado_com_proximo_bloco(agenda, tarefa, h):
    agenda.criar_bloco(tarefa.id, h(10), h(11))
    estado = estado_atual(agenda, h(9))
    assert estado["texto"] == "Próximo 10:00 · Ler capítulo"
    assert estado["class"] == "livre"


def test_estado_ativo(agenda, tarefa, h, relogio):
    bloco = agenda.criar_bloco(tarefa.id, h(10), h(10, 30))
    relogio.t = h(10)
    agenda.iniciar_bloco(bloco.id)

    estado = estado_atual(agenda, h(10, 10))
    assert estado["texto"] == "▶ Ler capítulo 20:00"
    assert estado["class"] == "ativo"
    assert estado["restante_s"] == 1200
    assert "Estudos" in estado["tooltip"]


def test_estado_estourado(agenda, tarefa, h, relogio):
    bloco = agenda.criar_bloco(tarefa.id, h(10), h(10, 30))
    relogio.t = h(10)
    agenda.iniciar_bloco(bloco.id)

    estado = estado_atual(agenda, h(10, 35))
    assert estado["texto"] == "⏰ Ler capítulo +05:00"
    assert estado["class"] == "estourado"
    assert estado["estourado"] is True


def test_publicar_e_limpar(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    publicar({"a": 1})
    assert json.loads(caminho_estado().read_text()) == {"a": 1}
    assert not list(caminho_estado().parent.glob("*.tmp"))  # escrita atômica

    limpar()
    assert not caminho_estado().exists()
    limpar()  # idempotente
