"""Ambientes do teste de contrato: o mesmo cenário contra o duplo em memória e o SQLite."""

from contextlib import closing

import pytest
from fabricas_db import sinal, usuario

from librai_api.db import aplicar_schema, conectar
from librai_api.repositorios import RepositorioSessaoSqlite
from librai_tutor.duplos import RepositorioSessaoEmMemoria


class AmbienteMemoria:
    nome = "memoria"

    def __init__(self):
        self.repo = RepositorioSessaoEmMemoria()
        self._alunos = 0

    def aluno(self) -> str:
        self._alunos += 1
        return f"aluno-{self._alunos}"

    def sinal(self, gloss, ordem, status="published") -> str:
        return self.repo.adicionar_sinal(gloss, ordem, status=status)

    def mudar_status(self, sinal_id, status):
        self.repo.mudar_status_sinal(sinal_id, status)

    def resultado(self, session_id, sign_id):
        r = self.repo._resultados.get((session_id, sign_id))
        return None if r is None else (r.outcome, r.attempts_count, r.best_confidence)

    def contagens(self):
        return len(self.repo._tentativas), len(self.repo._resultados)


class AmbienteSqlite:
    nome = "sqlite"

    def __init__(self, caminho):
        self.caminho = caminho
        self.conn = conectar(caminho)
        aplicar_schema(self.conn)
        self.repo = RepositorioSessaoSqlite(self.conn)
        self._admin = usuario(self.conn, role="admin")["id"]

    def aluno(self) -> str:
        return usuario(self.conn)["id"]

    def sinal(self, gloss, ordem, status="published") -> str:
        return sinal(
            self.conn,
            self._admin,
            gloss=gloss,
            recognizer_label=gloss,
            curriculum_order=ordem,
            status=status,
        )["id"]

    def mudar_status(self, sinal_id, status):
        self.conn.execute("UPDATE sign SET status = ? WHERE id = ?", (status, sinal_id))

    def resultado(self, session_id, sign_id):
        linha = self.conn.execute(
            "SELECT outcome, attempts_count, best_confidence FROM sign_outcome "
            "WHERE session_id = ? AND sign_id = ?",
            (session_id, sign_id),
        ).fetchone()
        return None if linha is None else tuple(linha)

    def contagens(self):
        tentativas = self.conn.execute("SELECT COUNT(*) FROM attempt").fetchone()[0]
        resultados = self.conn.execute("SELECT COUNT(*) FROM sign_outcome").fetchone()[0]
        return tentativas, resultados


@pytest.fixture(params=["memoria", "sqlite"])
def amb(request, tmp_path):
    if request.param == "memoria":
        yield AmbienteMemoria()
        return
    ambiente = AmbienteSqlite(tmp_path / "librai.db")
    with closing(ambiente.conn):
        yield ambiente


@pytest.fixture
def sqlite_amb(tmp_path):
    ambiente = AmbienteSqlite(tmp_path / "librai.db")
    with closing(ambiente.conn):
        yield ambiente
