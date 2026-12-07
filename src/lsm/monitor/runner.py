"""Loop do monitor headless: `uv run lsm monitor`."""

from __future__ import annotations

import signal
import sys
import time

from lsm.core.agenda import Agenda
from lsm.data.db import conectar
from lsm.data.repo import Repositorio
from lsm.monitor.estado import limpar
from lsm.monitor.monitor import Monitor

INTERVALO_S = 2


def rodar() -> int:
    conn = conectar()
    monitor = Monitor(Agenda(Repositorio(conn)))

    parar = False

    def _sair(*_) -> None:
        nonlocal parar
        parar = True

    signal.signal(signal.SIGINT, _sair)
    signal.signal(signal.SIGTERM, _sair)

    print("[lsm] monitor ativo (Ctrl+C para sair)")
    while not parar:
        try:
            monitor.tick()
        except Exception as e:  # um daemon não pode morrer por um erro passageiro
            print(f"[lsm] erro no monitor: {e!r}", file=sys.stderr)
        time.sleep(INTERVALO_S)

    limpar()
    conn.close()
    print("[lsm] monitor encerrado")
    return 0
