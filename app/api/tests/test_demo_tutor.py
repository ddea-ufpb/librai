"""AC-5 do 02-03: demo do tutor no terminal, determinística, sobre SQLite."""

import io
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from librai_api.db import conectar
from librai_api.demo_tutor import main

ESPERADO = """\
LibrAI — demo do tutor (reconhecedor falso, SQLite temporário)
Sessão com 5 sinais: A B C D E · até 3 tentativas · limiar 0.80
[A] tentativa 1/3 · reconhecido A (0.95) → ADVANCE correct
     Isso! Você fez A.
[B] tentativa 1/3 · reconhecido B (0.55) → REPEAT low_confidence
     Quase lá — tente de novo com a mão bem no centro do quadro.
[B] tentativa 2/3 · reconhecido B (0.92) → ADVANCE correct
     Isso! Você fez B.
[C] tentativa 1/3 · reconhecido E (0.90) → REPEAT wrong_sign
     O sistema reconheceu E nesta tentativa. Quer rever o exemplo e tentar de novo?
[C] tentativa 2/3 · reconhecido D (0.88) → REPEAT wrong_sign
     O sistema reconheceu D nesta tentativa. Quer rever o exemplo e tentar de novo?
[C] tentativa 3/3 · reconhecido C (0.40) → ADVANCE max_attempts_reached
     Vamos seguir e voltar a C depois.
[D] tentativa 1/3 · reconhecido D (0.97) → ADVANCE correct
     Isso! Você fez D.
[E] tentativa 1/3 · reconhecido E (0.91) → ADVANCE correct
     Isso! Você fez E.
Sessão finished · dominados: 4 · não dominados: 1 · pulados: 0
"""

CONSULTA_INTEGRIDADE = (
    Path(__file__).resolve().parents[3] / "scripts/check_integrity.sql"
).read_text(encoding="utf-8")


def rodar(argv=()):
    saida = io.StringIO()
    codigo = main(list(argv), saida=saida)
    return codigo, saida.getvalue()


def test_saida_completa_e_deterministica():
    assert rodar() == (0, ESPERADO)
    assert rodar() == (0, ESPERADO)


def test_banco_mantido_com_sessao_finalizada_e_integra(tmp_path):
    caminho = tmp_path / "demo.db"
    assert rodar(["--banco", str(caminho)]) == (0, ESPERADO)
    with closing(conectar(caminho)) as conn:
        status = conn.execute("SELECT status, finished_at FROM practice_session").fetchall()
        assert len(status) == 1 and status[0]["status"] == "finished"
        assert status[0]["finished_at"] is not None
        saidas = conn.execute(
            "SELECT outcome, COUNT(*) FROM sign_outcome GROUP BY outcome ORDER BY outcome"
        ).fetchall()
        assert [tuple(s) for s in saidas] == [("mastered", 4), ("not_mastered", 1)]
        assert conn.execute("SELECT COUNT(*) FROM attempt").fetchone()[0] == 8
        assert list(conn.execute(CONSULTA_INTEGRIDADE)) == []
        creditos = conn.execute("SELECT DISTINCT regional_variant, source_credit FROM sign")
        assert [tuple(c) for c in creditos] == [("Nacional", "Equipe LibrAI (DINF00071/UFPB)")]


def test_banco_existente_e_recusado(tmp_path):
    caminho = tmp_path / "ja.db"
    caminho.write_bytes(b"")
    with pytest.raises(SystemExit) as erro:
        rodar(["--banco", str(caminho)])
    assert erro.value.code == 2


def test_modulo_executavel(tmp_path):
    processo = subprocess.run(
        [sys.executable, "-m", "librai_api.demo_tutor"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=tmp_path,
        timeout=120,
        check=False,
    )
    assert processo.returncode == 0, processo.stderr
    assert processo.stdout == ESPERADO
    assert list(tmp_path.iterdir()) == []
