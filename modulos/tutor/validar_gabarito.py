"""Valida a amostra, preserva o corpus e grava o gabarito humano uma única vez."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from amostrar import sortear


def ler(path):
    return [json.loads(linha) for linha in path.read_text(encoding="utf-8").splitlines()]


def finalizar(pasta):
    fichas = ler(pasta / "amostra_para_rotular.jsonl")
    with TemporaryDirectory() as tmp:
        referencia = Path(tmp) / "sorteio.jsonl"
        sortear(pasta / "corpus.jsonl", referencia)
        originais = {i["id"]: i for i in ler(referencia)}
    if len(fichas) != 40 or {i["id"] for i in fichas} != set(originais):
        raise ValueError("Os 40 IDs precisam coincidir com o sorteio do corpus.")
    for item in fichas:
        for campo in ("texto", "fonte"):
            if item[campo] != originais[item["id"]][campo]:
                raise ValueError(f"{item['id']}: {campo} diverge do corpus.")
        for campo in ("configuracao_mao", "movimento"):
            valor = item.get(campo)
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"{item['id']}: falta rotular {campo}.")
    with (pasta / "gabarito.jsonl").open("x", encoding="utf-8", newline="\n") as saida:
        for item in fichas:
            saida.write(json.dumps(item, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    finalizar(Path(__file__).resolve().parent)
