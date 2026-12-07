"""Ponto de entrada: `uv run lsm` (janela) e subcomandos monitor, status e config."""

import argparse
import json
import sys
from datetime import datetime

from lsm import __version__
from lsm.paths import config_dir, data_dir, ensure_dirs, state_dir


def _status(como_json: bool) -> int:
    from lsm.core.agenda import Agenda
    from lsm.data.db import conectar
    from lsm.data.repo import Repositorio
    from lsm.monitor.estado import estado_atual

    conn = conectar()
    try:
        agora = datetime.now().replace(microsecond=0)
        estado = estado_atual(Agenda(Repositorio(conn)), agora)
    finally:
        conn.close()
    print(json.dumps(estado, ensure_ascii=False) if como_json else estado["texto"])
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="lsm", description="Linux Schedule Manager")
    parser.add_argument("--version", action="version", version=f"lsm {__version__}")
    parser.add_argument(
        "--paths", action="store_true", help="mostra os diretórios usados e sai"
    )
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("monitor", help="monitor headless: notificações, bloqueios e estado")
    p_status = sub.add_parser("status", help="mostra o bloco atual")
    p_status.add_argument("--json", action="store_true", help="saída em JSON")
    sub.add_parser("config", help="cria (se preciso) e mostra o arquivo de configuração")
    args = parser.parse_args()

    ensure_dirs()

    if args.paths:
        print(f"config: {config_dir()}")
        print(f"dados:  {data_dir()}")
        print(f"estado: {state_dir()}")
        return 0

    # Imports tardios: a CLI não precisa carregar o Qt
    if args.cmd == "monitor":
        from lsm.monitor.runner import rodar

        return rodar()
    if args.cmd == "status":
        return _status(args.json)
    if args.cmd == "config":
        from lsm.core.config import garantir_config

        print(garantir_config())
        return 0

    from lsm.app import run

    return run()


if __name__ == "__main__":
    sys.exit(main())
