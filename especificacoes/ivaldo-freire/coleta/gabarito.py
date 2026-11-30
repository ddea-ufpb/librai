"""Sorteio e rotulagem HUMANA do gabarito da Etapa 2. Critérios em CRITERIOS.md.

    python gabarito.py sortear    cria gabarito.jsonl com 40 itens em branco
    python gabarito.py rotular    interface de rotulagem (pode parar e continuar)
    python gabarito.py conferir   valida; só termina com sucesso quando os 40 estão rotulados
"""
import datetime
import json
import random
import sys
import unicodedata
from pathlib import Path

from coletor import gravar

AQUI = Path(__file__).resolve().parent
CORPUS = AQUI / "corpus.jsonl"
GABARITO = AQUI / "gabarito.jsonl"
SEMENTE = 20261129
TAMANHO = 40
MAX_PRE = 3
# sorteio de 30/11 (commit b3a12b3): quem continua no corpus fica na mesma posição
SORTEIO_ANTERIOR = (
    "MELANINA PELE MÚSCULO MANDIOCA GALINHA CABEÇA ESTRADA DESERTO CÔNJUGE HORMÔNIO TRISTEZA FOTÓGRAFO "
    "FLORESTA TUCANO MARIPOSA GINÁSTICA BRINCADEIRA GENEROSIDADE JOELHO GARGANTA HABITAT EDITOR BIOMA ROCHA "
    "JOGO ARMAZÉM ADMIRAÇÃO BOLO PREOCUPAÇÃO TERREMOTO CORAÇÃO PEIXE MUSEU LÍNGUA REGATA ENTRETENIMENTO "
    "CERVEJA MERCADO ROSTO PEDRA").split()
ROTULOS = ("designa_concreto", "entende_sem_especialista", "nivel_dificuldade", "pre_requisitos",
           "rotulado_em")


def ler(caminho):
    with caminho.open(encoding="utf-8") as f:
        return [json.loads(linha) for linha in f]


def nivel(concreto, sem_especialista):
    return ("avancado", "intermediario", "basico")[concreto + sem_especialista]


def sortear(corpus):
    por_glosa = {i["campos"]["gloss"]: i for i in corpus}
    fora = sorted((i for g, i in por_glosa.items() if g not in SORTEIO_ANTERIOR), key=lambda i: i["chave"])
    vagas = sum(g not in por_glosa for g in SORTEIO_ANTERIOR)
    novos = iter(random.Random(SEMENTE).sample(fora, vagas))
    escolhidos = [por_glosa.get(g) or next(novos) for g in SORTEIO_ANTERIOR]
    return [{"id": i["id"], "chave": i["chave"], "gloss": i["campos"]["gloss"], "texto": i["texto"],
             "campos_semanticos": i["campos"]["campos_semanticos"], **dict.fromkeys(ROTULOS)}
            for i in escolhidos]


def interpretar_pre(resposta, gloss, glosas):
    """'gato, cão' -> ['CÃO', 'GATO'] ou ValueError com o motivo."""
    itens = sorted({unicodedata.normalize("NFC", p.strip()).upper()
                    for p in resposta.split(",") if p.strip()})
    if len(itens) > MAX_PRE:
        raise ValueError(f"no máximo {MAX_PRE}")
    if gloss in itens:
        raise ValueError("o sinal não é pré-requisito dele mesmo")
    fora = [p for p in itens if p not in glosas]
    if fora:
        raise ValueError(f"não está no corpus: {', '.join(fora)}")
    return itens


def sim_nao(pergunta):
    while True:
        r = input(f"{pergunta} [s/n, q sai] ").strip().lower()
        if r == "q":
            raise KeyboardInterrupt
        if r in ("s", "n"):
            return r == "s"


def rotular():
    linhas = ler(GABARITO)
    glosas = {i["campos"]["gloss"] for i in ler(CORPUS)}
    pendentes = [l for l in linhas if l["rotulado_em"] is None]
    print(f"{len(linhas) - len(pendentes)} de {len(linhas)} rotulados. Critérios: CRITERIOS.md")
    for n, linha in enumerate(pendentes, 1):
        print(f"\n--- {n}/{len(pendentes)} · {', '.join(linha['campos_semanticos'])}\n{linha['texto']}\n")
        concreto = sim_nao("1) Designa algo que se pode ver ou tocar?")
        simples = sim_nao("2) Dá para entender sem nenhum conceito especializado?")
        print("   nível:", nivel(concreto, simples))
        while True:
            r = input(f"3) Pré-requisitos (até {MAX_PRE} glosas, vírgula; vazio = nenhum; "
                      "?trecho busca; q sai) ").strip()
            if r.lower() == "q":
                raise KeyboardInterrupt
            if r.startswith("?"):
                print("  ", ", ".join(sorted(g for g in glosas if r[1:].strip().upper() in g)) or "nada")
                continue
            try:
                pre = interpretar_pre(r, linha["gloss"], glosas)
                break
            except ValueError as erro:
                print("  ", erro)
        if input("Enter grava, r refaz depois: ").strip().lower() == "r":
            continue
        linha.update(designa_concreto=concreto, entende_sem_especialista=simples,
                     nivel_dificuldade=nivel(concreto, simples), pre_requisitos=pre,
                     rotulado_em=datetime.date.today().isoformat())
        gravar(GABARITO, linhas)


def conferir(linhas, corpus):
    """Lista de problemas; vazia quando o gabarito está completo e coerente."""
    por_chave = {i["chave"]: i for i in corpus}
    glosas = {i["campos"]["gloss"] for i in corpus}
    erros = [] if len(linhas) == TAMANHO else [f"{len(linhas)} linhas, esperadas {TAMANHO}"]
    for l in linhas:
        if por_chave.get(l["chave"], {}).get("texto") != l["texto"]:
            erros.append(f"{l['gloss']}: não corresponde ao corpus")
        if l["rotulado_em"] is None:
            erros.append(f"{l['gloss']}: sem rótulo")
            continue
        if l["nivel_dificuldade"] != nivel(l["designa_concreto"], l["entende_sem_especialista"]):
            erros.append(f"{l['gloss']}: nível incoerente com as respostas")
        try:
            interpretar_pre(",".join(l["pre_requisitos"]), l["gloss"], glosas)
        except ValueError as erro:
            erros.append(f"{l['gloss']}: {erro}")
    return erros


def main(argv):
    comando = argv[0] if argv else ""
    if comando == "sortear":
        if GABARITO.exists() and any(l["rotulado_em"] for l in ler(GABARITO)):
            raise SystemExit("gabarito.jsonl já tem rótulos; não vou sobrescrever")
        gravar(GABARITO, sortear(ler(CORPUS)))
        print(f"{TAMANHO} itens sorteados (semente {SEMENTE})")
    elif comando == "rotular":
        try:
            rotular()
        except (KeyboardInterrupt, EOFError):
            print("\nparado; o que foi confirmado está salvo")
    elif comando == "conferir":
        erros = conferir(ler(GABARITO), ler(CORPUS))
        print("\n".join(erros) or "gabarito completo e válido")
        raise SystemExit(bool(erros))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
