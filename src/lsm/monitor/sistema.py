"""Interações com o sistema: notify-send e processos do usuário (via /proc)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path


def notificar(titulo: str, corpo: str = "", urgencia: str = "normal") -> None:
    try:
        subprocess.run(
            ["notify-send", "-a", "LSM", "-u", urgencia, titulo, corpo],
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        print(f"[lsm] notify-send indisponível: {titulo} — {corpo}", file=sys.stderr)


def listar_processos() -> dict[str, list[int]]:
    """Processos do próprio usuário: nome (comm, até 15 chars) -> lista de PIDs."""
    uid = os.getuid()
    achados: dict[str, list[int]] = {}
    for entrada in Path("/proc").iterdir():
        if not entrada.name.isdigit():
            continue
        try:
            if entrada.stat().st_uid != uid:
                continue
            nome = (entrada / "comm").read_text().strip()
        except OSError:
            continue
        achados.setdefault(nome, []).append(int(entrada.name))
    return achados


def encerrar_processo(pid: int) -> None:
    """SIGTERM: pede para o app fechar (ele pode salvar o que precisa)."""
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass
