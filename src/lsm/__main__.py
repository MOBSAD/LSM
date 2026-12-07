"""Ponto de entrada: `uv run lsm` ou `uv run python -m lsm`."""

import argparse
import sys

from lsm import __version__
from lsm.paths import config_dir, data_dir, ensure_dirs, state_dir


def main() -> int:
    parser = argparse.ArgumentParser(prog="lsm", description="Linux Schedule Manager")
    parser.add_argument("--version", action="version", version=f"lsm {__version__}")
    parser.add_argument(
        "--paths", action="store_true", help="mostra os diretórios usados e sai"
    )
    args = parser.parse_args()

    ensure_dirs()

    if args.paths:
        print(f"config: {config_dir()}")
        print(f"dados:  {data_dir()}")
        print(f"estado: {state_dir()}")
        return 0

    # Import tardio: CLI (--version/--paths) não precisa carregar o Qt
    from lsm.app import run

    return run()


if __name__ == "__main__":
    sys.exit(main())
