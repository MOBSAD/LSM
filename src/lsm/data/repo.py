"""Persistência SQLite: só CRUD e consultas. Regras ficam em core/agenda.py."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from lsm.core.errors import NaoEncontradoError, ValidacaoError
from lsm.core.models import Bloco, StatusBloco, StatusTarefa, Tarefa, Trabalho

_OCUPAM = tuple(s.value for s in StatusBloco if s.ocupa_horario)
_MARCAS_OCUPAM = ",".join("?" * len(_OCUPAM))


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat(timespec="seconds") if dt else None


def _dt(texto: str | None) -> datetime | None:
    return datetime.fromisoformat(texto) if texto else None


def _trabalho(r: sqlite3.Row) -> Trabalho:
    return Trabalho(
        id=r["id"],
        nome=r["nome"],
        descricao=r["descricao"],
        cor=r["cor"],
        arquivado=bool(r["arquivado"]),
        criado_em=_dt(r["criado_em"]),
    )


def _tarefa(r: sqlite3.Row) -> Tarefa:
    return Tarefa(
        id=r["id"],
        trabalho_id=r["trabalho_id"],
        titulo=r["titulo"],
        notas=r["notas"],
        estimativa_min=r["estimativa_min"],
        status=StatusTarefa(r["status"]),
        criado_em=_dt(r["criado_em"]),
        concluido_em=_dt(r["concluido_em"]),
    )


def _bloco(r: sqlite3.Row) -> Bloco:
    return Bloco(
        id=r["id"],
        tarefa_id=r["tarefa_id"],
        inicio=_dt(r["inicio"]),
        fim=_dt(r["fim"]),
        status=StatusBloco(r["status"]),
        reagendamentos=r["reagendamentos"],
        motivo=r["motivo"],
        criado_em=_dt(r["criado_em"]),
        iniciado_em=_dt(r["iniciado_em"]),
        encerrado_em=_dt(r["encerrado_em"]),
    )


class Repositorio:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    # ---------- utilitários internos ----------

    def _obter(self, tabela: str, id_: int, mapa, rotulo: str):
        row = self.conn.execute(
            f"SELECT * FROM {tabela} WHERE id = ?", (id_,)
        ).fetchone()
        if row is None:
            raise NaoEncontradoError(f"{rotulo} #{id_} não existe.")
        return mapa(row)

    @staticmethod
    def _exigir(cur: sqlite3.Cursor, rotulo: str, id_: int | None) -> None:
        if cur.rowcount == 0:
            raise NaoEncontradoError(f"{rotulo} #{id_} não existe.")

    def _excluir(self, tabela: str, id_: int, rotulo: str) -> None:
        with self.conn:
            cur = self.conn.execute(f"DELETE FROM {tabela} WHERE id = ?", (id_,))
        self._exigir(cur, rotulo, id_)

    # ---------- trabalhos ----------

    def criar_trabalho(self, t: Trabalho) -> Trabalho:
        try:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO trabalhos (nome, descricao, cor, arquivado, criado_em)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (t.nome, t.descricao, t.cor, int(t.arquivado), _iso(t.criado_em)),
                )
        except sqlite3.IntegrityError as e:
            raise ValidacaoError(f"Já existe um trabalho chamado '{t.nome}'.") from e
        t.id = cur.lastrowid
        return t

    def obter_trabalho(self, id_: int) -> Trabalho:
        return self._obter("trabalhos", id_, _trabalho, "Trabalho")

    def listar_trabalhos(self, incluir_arquivados: bool = False) -> list[Trabalho]:
        where = "" if incluir_arquivados else "WHERE arquivado = 0"
        rows = self.conn.execute(
            f"SELECT * FROM trabalhos {where} ORDER BY nome COLLATE NOCASE"
        ).fetchall()
        return [_trabalho(r) for r in rows]

    def atualizar_trabalho(self, t: Trabalho) -> Trabalho:
        try:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE trabalhos SET nome = ?, descricao = ?, cor = ?, arquivado = ?"
                    " WHERE id = ?",
                    (t.nome, t.descricao, t.cor, int(t.arquivado), t.id),
                )
        except sqlite3.IntegrityError as e:
            raise ValidacaoError(f"Já existe um trabalho chamado '{t.nome}'.") from e
        self._exigir(cur, "Trabalho", t.id)
        return t

    def excluir_trabalho(self, id_: int) -> None:
        self._excluir("trabalhos", id_, "Trabalho")

    # ---------- tarefas ----------

    def criar_tarefa(self, t: Tarefa) -> Tarefa:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO tarefas (trabalho_id, titulo, notas, estimativa_min,"
                " status, criado_em, concluido_em) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    t.trabalho_id,
                    t.titulo,
                    t.notas,
                    t.estimativa_min,
                    t.status.value,
                    _iso(t.criado_em),
                    _iso(t.concluido_em),
                ),
            )
        t.id = cur.lastrowid
        return t

    def obter_tarefa(self, id_: int) -> Tarefa:
        return self._obter("tarefas", id_, _tarefa, "Tarefa")

    def listar_tarefas(
        self, trabalho_id: int | None = None, status: StatusTarefa | None = None
    ) -> list[Tarefa]:
        filtros: list[str] = []
        params: list = []
        if trabalho_id is not None:
            filtros.append("trabalho_id = ?")
            params.append(trabalho_id)
        if status is not None:
            filtros.append("status = ?")
            params.append(status.value)
        where = f"WHERE {' AND '.join(filtros)}" if filtros else ""
        rows = self.conn.execute(
            f"SELECT * FROM tarefas {where} ORDER BY criado_em, id", params
        ).fetchall()
        return [_tarefa(r) for r in rows]

    def atualizar_tarefa(self, t: Tarefa) -> Tarefa:
        with self.conn:
            cur = self.conn.execute(
                "UPDATE tarefas SET titulo = ?, notas = ?, estimativa_min = ?,"
                " status = ?, concluido_em = ? WHERE id = ?",
                (
                    t.titulo,
                    t.notas,
                    t.estimativa_min,
                    t.status.value,
                    _iso(t.concluido_em),
                    t.id,
                ),
            )
        self._exigir(cur, "Tarefa", t.id)
        return t

    def excluir_tarefa(self, id_: int) -> None:
        self._excluir("tarefas", id_, "Tarefa")

    # ---------- blocos ----------

    def criar_bloco(self, b: Bloco) -> Bloco:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO blocos (tarefa_id, inicio, fim, status, reagendamentos,"
                " motivo, criado_em, iniciado_em, encerrado_em)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    b.tarefa_id,
                    _iso(b.inicio),
                    _iso(b.fim),
                    b.status.value,
                    b.reagendamentos,
                    b.motivo,
                    _iso(b.criado_em),
                    _iso(b.iniciado_em),
                    _iso(b.encerrado_em),
                ),
            )
        b.id = cur.lastrowid
        return b

    def obter_bloco(self, id_: int) -> Bloco:
        return self._obter("blocos", id_, _bloco, "Bloco")

    def listar_blocos(
        self,
        de: datetime | None = None,
        ate: datetime | None = None,
        status: StatusBloco | None = None,
        tarefa_id: int | None = None,
    ) -> list[Bloco]:
        """Lista blocos que se sobrepõem à janela [de, ate) e batem nos filtros."""
        filtros: list[str] = []
        params: list = []
        if de is not None:
            filtros.append("fim > ?")
            params.append(_iso(de))
        if ate is not None:
            filtros.append("inicio < ?")
            params.append(_iso(ate))
        if status is not None:
            filtros.append("status = ?")
            params.append(status.value)
        if tarefa_id is not None:
            filtros.append("tarefa_id = ?")
            params.append(tarefa_id)
        where = f"WHERE {' AND '.join(filtros)}" if filtros else ""
        rows = self.conn.execute(
            f"SELECT * FROM blocos {where} ORDER BY inicio, id", params
        ).fetchall()
        return [_bloco(r) for r in rows]

    def obter_bloco_ativo(self) -> Bloco | None:
        row = self.conn.execute(
            "SELECT * FROM blocos WHERE status = ? LIMIT 1",
            (StatusBloco.EM_ANDAMENTO.value,),
        ).fetchone()
        return _bloco(row) if row else None

    def buscar_conflitos(
        self, inicio: datetime, fim: datetime, ignorar_id: int | None = None
    ) -> list[Bloco]:
        """Blocos ativos que se sobrepõem a [inicio, fim). Colados não conflitam."""
        sql = (
            f"SELECT * FROM blocos WHERE status IN ({_MARCAS_OCUPAM})"
            " AND inicio < ? AND fim > ?"
        )
        params: list = [*_OCUPAM, _iso(fim), _iso(inicio)]
        if ignorar_id is not None:
            sql += " AND id != ?"
            params.append(ignorar_id)
        rows = self.conn.execute(sql + " ORDER BY inicio", params).fetchall()
        return [_bloco(r) for r in rows]

    def atualizar_bloco(self, b: Bloco) -> Bloco:
        with self.conn:
            cur = self.conn.execute(
                "UPDATE blocos SET inicio = ?, fim = ?, status = ?, reagendamentos = ?,"
                " motivo = ?, iniciado_em = ?, encerrado_em = ? WHERE id = ?",
                (
                    _iso(b.inicio),
                    _iso(b.fim),
                    b.status.value,
                    b.reagendamentos,
                    b.motivo,
                    _iso(b.iniciado_em),
                    _iso(b.encerrado_em),
                    b.id,
                ),
            )
        self._exigir(cur, "Bloco", b.id)
        return b

    def excluir_bloco(self, id_: int) -> None:
        self._excluir("blocos", id_, "Bloco")
