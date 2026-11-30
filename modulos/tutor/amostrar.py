"""Sorteia a ficha para rotulagem humana. Execute na pasta deste script."""
import json
import random
from pathlib import Path


def sortear(corpus, destino):
    itens = [json.loads(linha) for linha in corpus.read_text(encoding="utf-8").splitlines()]
    if len(itens) < 40 or len({i["id"] for i in itens}) != len(itens):
        raise ValueError("O corpus precisa de pelo menos 40 itens para o sorteio com IDs únicos.")
    if len({i["chave"] for i in itens}) != len(itens):
        raise ValueError("O corpus contém chaves repetidas.")
    amostra = random.Random(26112026).sample(sorted(itens, key=lambda i: i["id"]), 40)
    # Modo exclusivo protege a ficha que o aluno já começou a preencher.
    with destino.open("x", encoding="utf-8") as saida:
        for item in amostra:
            ficha = {k: item[k] for k in ("id", "texto", "fonte")}
            ficha.update(configuracao_mao=None, movimento=None)
            saida.write(json.dumps(ficha, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    pasta = Path(__file__).resolve().parent
    sortear(pasta / "corpus.jsonl", pasta / "amostra_para_rotular.jsonl")

