"""Reconstrói o corpus offline. --pdf ARQUIVO refaz também o extrato bruto."""
import argparse
import hashlib
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
BRUTO = BASE / "bruto" / "2026-11-30-ifb-volume-1.json"
URL = "https://editora.ifb.edu.br/documents/88/146-82-PB.pdf"
TITULO = re.compile(r"^\s*(\d+)\.\s+([A-ZÀ-Ü].*)$")
CAMPO = re.compile(r"^\s*(CM|M)\s*:")
FIM = re.compile(r"^\s*(?:P\s*A\s*:|O\s*/\s*D\s*:|EF\s*/\s*C\s*:|Registros|Descrição|Conceito|t\x01)", re.I)


def extrair_pdf(arquivo):
    from pypdf import PdfReader
    leitor = PdfReader(arquivo)
    registros = []
    for indice in range(20, 206):
        ativo = None
        for linha in leitor.pages[indice].extract_text().splitlines():
            titulo = TITULO.match(linha)
            if titulo:
                registro = dict(numero=int(titulo[1]), titulo=titulo[2], pagina=indice, trechos=[])
                registros.append(registro)
                ativo = None
            elif CAMPO.match(linha):
                ativo = dict(pagina=indice, linhas=[linha])
                registro["trechos"].append(ativo)
            elif FIM.match(linha) or not linha.strip():
                ativo = None
            elif ativo is not None:
                ativo["linhas"].append(linha)
    if [r["numero"] for r in registros] != list(range(1, 97)):
        raise ValueError("Numeração inesperada para a edição de 2022.")
    return registros


def obter():
    return json.loads(BRUTO.read_text(encoding="utf-8"))


def normalizar(registro):
    titulo = registro["titulo"].strip()
    for antes, depois in (("AV ALIA", "AVALIA"), ("P ATRIM", "PATRIM"), ("DEP ART", "DEPART")):
        titulo = titulo.replace(antes, depois)
    textos = [" ".join(" ".join(t["linhas"]).replace("/f_i", "fi").replace("/f_l", "fl").split())
              for t in registro["trechos"]]
    if not all(any(re.match(rf"^{campo}\s*:", s) for s in textos) for campo in ("CM", "M")):
        raise ValueError("sem configuração de mão ou movimento")
    return titulo, " ".join(textos)


def chave(numero):
    return hashlib.sha256(f"IFB:978-65-64124-85-1:{numero}".encode()).hexdigest()


def gravar(nome, linhas):
    with (BASE / nome).open("w", encoding="utf-8", newline="\n") as f:
        for linha in linhas:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def executar():
    corpus, descartes, vistos = [], [], set()
    for pos, registro in enumerate(obter()):
        num = registro["numero"]
        origem = f"{BRUTO.relative_to(BASE).as_posix()}#/{pos}"
        try:
            titulo, texto = normalizar(registro)
            k = chave(num)
            if k in vistos:
                raise ValueError("verbete duplicado")
            vistos.add(k)
        except ValueError as exc:
            descartes.append(dict(fonte=origem, motivo=str(exc)))
            continue
        paginas = sorted({t["pagina"] for t in registro["trechos"]})
        corpus.append(dict(id=f"ifb-v1-{num:03}", texto=texto,
                           campos=dict(verbete=titulo, numero=num, paginas_impressas=paginas,
                                       url=URL+f"#page={registro['pagina']+1}"),
                           fonte=origem, coletado_em="2026-11-30", chave=k))
    gravar("corpus.jsonl", corpus)
    gravar("descartes.jsonl", descartes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    args = parser.parse_args()
    if args.pdf:
        bruto = extrair_pdf(args.pdf)
        BRUTO.parent.mkdir(exist_ok=True)
        BRUTO.write_text(json.dumps(bruto, ensure_ascii=False, indent=2), encoding="utf-8")
    executar()
