"""Conexão SQLite e migrações (versionadas via PRAGMA user_version)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from lsm.paths import data_dir, ensure_dirs

_V1 = """
CREATE TABLE trabalhos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    descricao   TEXT NOT NULL DEFAULT '',
    cor         TEXT NOT NULL DEFAULT '',
    arquivado   INTEGER NOT NULL DEFAULT 0 CHECK (arquivado IN (0, 1)),
    criado_em   TEXT NOT NULL
);

CREATE TABLE tarefas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    trabalho_id     INTEGER NOT NULL REFERENCES trabalhos(id) ON DELETE CASCADE,
    titulo          TEXT NOT NULL,
    notas           TEXT NOT NULL DEFAULT '',
    estimativa_min  INTEGER CHECK (estimativa_min IS NULL OR estimativa_min > 0),
    status          TEXT NOT NULL DEFAULT 'pendente'
                    CHECK (status IN ('pendente', 'concluida')),
    criado_em       TEXT NOT NULL,
    concluido_em    TEXT
);
CREATE INDEX idx_tarefas_trabalho ON tarefas(trabalho_id);

CREATE TABLE blocos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    tarefa_id       INTEGER NOT NULL REFERENCES tarefas(id) ON DELETE CASCADE,
    inicio          TEXT NOT NULL,
    fim             TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'planejado'
                    CHECK (status IN ('planejado', 'em_andamento', 'concluido', 'cancelado')),
    reagendamentos  INTEGER NOT NULL DEFAULT 0,
    motivo          TEXT NOT NULL DEFAULT '',
    criado_em       TEXT NOT NULL,
    iniciado_em     TEXT,
    encerrado_em    TEXT,
    CHECK (fim > inicio)
);
CREATE INDEX idx_blocos_inicio ON blocos(inicio);
CREATE INDEX idx_blocos_status ON blocos(status);
CREATE INDEX idx_blocos_tarefa ON blocos(tarefa_id);
"""

# Para evoluir o schema: acrescente um novo script no fim da lista.
MIGRACOES = [_V1]


def migrar(conn: sqlite3.Connection) -> None:
    versao = conn.execute("PRAGMA user_version").fetchone()[0]
    for numero, sql in enumerate(MIGRACOES[versao:], start=versao + 1):
        # Cada migração roda numa transação única, junto com a nova versão
        conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {numero};\nCOMMIT;")


def conectar(caminho: Path | str | None = None) -> sqlite3.Connection:
    """Abre (e migra) o banco. Sem argumento: ~/.local/share/lsm/lsm.db."""
    if caminho is None:
        ensure_dirs()
        caminho = data_dir() / "lsm.db"

    conn = sqlite3.connect(caminho)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if str(caminho) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    migrar(conn)
    return conn
