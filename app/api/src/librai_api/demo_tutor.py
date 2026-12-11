"""Demo do tutor no terminal (C-04): uma sessão de 5 letras num SQLite temporário.

    uv run python -m librai_api.demo_tutor [--banco CAMINHO]

Sem câmera, LLM nem HTTP: um `RoteiroRecognizer` faz o papel do reconhecedor com um roteiro
fixo, e o grafo do tutor decide, redige e grava cada tentativa. A saída não tem ids, datas
nem tempos, então é igual em toda execução. Com `--banco`, o arquivo (novo) é mantido.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import tempfile
import uuid
from collections.abc import Sequence
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from librai_api.db import aplicar_schema, conectar
from librai_api.repositorios import RepositorioSessaoSqlite
from librai_tutor import RecognitionResult, iniciar_sessao
from librai_tutor.duplos import RoteiroRecognizer
from librai_tutor.grafo import EntradaTentativa, processar_tentativa

LETRAS = "ABCDE"
CREDITO = "Equipe LibrAI (DINF00071/UFPB)"
AGORA = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
LANDMARKS_FALSOS = {"frames": []}  # o RoteiroRecognizer não olha os pontos

# (letra reconhecida, confiança) por tentativa, na ordem da sessão A B C D E.
ROTEIRO: list[tuple[str | None, float]] = [
    ("A", 0.95),  # A: acerto na primeira
    ("B", 0.55),  # B: confiança baixa → repete
    ("B", 0.92),  # B: acerto
    ("E", 0.90),  # C: outra letra → repete
    ("D", 0.88),  # C: outra letra → repete
    ("C", 0.40),  # C: terceira tentativa → avança sem dominar
    ("D", 0.97),  # D: acerto
    ("E", 0.91),  # E: acerto → sessão termina
]


def _semear(conn) -> str:
    """Cria um admin, um aluno e as letras A–E publicadas; devolve o id do aluno."""
    admin, aluno = str(uuid.uuid4()), str(uuid.uuid4())
    criado = AGORA.isoformat()
    for uid, email, nome, papel in (
        (admin, "admin@demo.librai", "Curadoria Demo", "admin"),
        (aluno, "aluno@demo.librai", "Aluno Demo", "student"),
    ):
        conn.execute(
            "INSERT INTO user_account (id, email, password_hash, display_name, role, created_at)"
            " VALUES (?, ?, 'demo-sem-login', ?, ?, ?)",
            (uid, email, nome, papel, criado),
        )
    for ordem, letra in enumerate(LETRAS, start=1):
        conn.execute(
            "INSERT INTO sign (id, gloss, regional_variant, recognizer_label, curriculum_order,"
            " source_credit, status, created_by, updated_at)"
            " VALUES (?, ?, 'Nacional', ?, ?, ?, 'published', ?, ?)",
            (str(uuid.uuid4()), letra, letra, ordem, CREDITO, admin, criado),
        )
    return aluno


async def _rodar(conn, saida) -> int:
    repo = RepositorioSessaoSqlite(conn)
    aluno = _semear(conn)
    estado = iniciar_sessao(repo, aluno, AGORA).estado
    glosses = {s.id: s.gloss for s in repo.sinais_publicados()}
    sessao = estado.sessao
    print("LibrAI — demo do tutor (reconhecedor falso, SQLite temporário)", file=saida)
    print(
        f"Sessão com {len(sessao.sign_ids)} sinais: "
        + " ".join(glosses[i] for i in sessao.sign_ids)
        + f" · até {sessao.max_attempts_per_sign} tentativas"
        + f" · limiar {sessao.confidence_threshold:.2f}",
        file=saida,
    )
    reconhecedor = RoteiroRecognizer(
        [RecognitionResult(label, conf, "roteiro-demo", 0) for label, conf in ROTEIRO]
    )
    for numero in range(1, len(ROTEIRO) + 1):
        atual = estado.sinal_atual
        resultado = await processar_tentativa(
            repo,
            reconhecedor,
            EntradaTentativa(sessao.id, atual.id, f"demo-{numero}", LANDMARKS_FALSOS),
            relogio=lambda: 0.0,
            agora=lambda: AGORA,
        )
        t = resultado.tentativa
        print(
            f"[{atual.gloss}] tentativa {t.attempt_number}/{sessao.max_attempts_per_sign}"
            f" · reconhecido {t.recognized_label or '—'} ({t.confidence:.2f})"
            f" → {t.decision} {t.decision_reason}",
            file=saida,
        )
        print(f"     {t.feedback_text}", file=saida)
        estado = resultado.estado
        if estado.sessao.status != "active":
            break

    contagem = dict(
        conn.execute(
            "SELECT outcome, COUNT(*) FROM sign_outcome WHERE session_id = ? GROUP BY outcome",
            (sessao.id,),
        ).fetchall()
    )
    print(
        f"Sessão {estado.sessao.status} · dominados: {contagem.get('mastered', 0)}"
        f" · não dominados: {contagem.get('not_mastered', 0)}"
        f" · pulados: {contagem.get('skipped', 0)}",
        file=saida,
    )
    return 0 if estado.sessao.status == "finished" else 1


def main(argv: Sequence[str] | None = None, saida=None) -> int:
    saida = saida or sys.stdout
    parser = argparse.ArgumentParser(prog="python -m librai_api.demo_tutor")
    parser.add_argument("--banco", type=Path, help="arquivo novo para manter o banco da demo")
    args = parser.parse_args(argv)

    if args.banco is not None:
        if args.banco.exists():
            parser.error(f"{args.banco} já existe; use um caminho novo")
        return _executar(args.banco, saida)
    with tempfile.TemporaryDirectory(prefix="librai-demo-") as pasta:
        return _executar(Path(pasta) / "demo.db", saida)


def _executar(caminho: Path, saida) -> int:
    with closing(conectar(caminho)) as conn:
        aplicar_schema(conn)
        return asyncio.run(_rodar(conn, saida))


if __name__ == "__main__":
    raise SystemExit(main())
