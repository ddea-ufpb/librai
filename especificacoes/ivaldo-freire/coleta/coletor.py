"""Etapa 1: sinais da Suíte VLibras por campo semântico, com significado e exemplo (Wikcionário).

    python coletor.py            usa bruto/ e só baixa o que ainda não existe
    python coletor.py --offline  falha em vez de acessar a rede

Somente biblioteca padrão. Nenhum modelo é usado.
"""
import datetime
import gzip
import hashlib
import html
import json
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BRUTO = AQUI / "bruto"
OFFLINE = False
AGENTE = "librai-coletor-academico/1.0 (https://github.com/ddea-ufpb/librai) python-urllib"

VLIBRAS = "https://repositorio.vlibras.gov.br/api"
WIKILIBRAS = "https://wikiback.vlibras.gov.br/dictionary-published/1"
WIKT = "https://pt.wiktionary.org/w/api.php"
TERMOS_VLIBRAS = "https://www.vlibras.gov.br/privacy.html"
# segundos entre chamadas. Wikimedia aceita 200 req/min com contato no User-Agent (10 sem).
INTERVALO = {"repositorio.vlibras.gov.br": 1.0, "www.vlibras.gov.br": 1.0,
             "wikiback.vlibras.gov.br": 1.5, "pt.wiktionary.org": 1.0}

CAMPOS = ["ANIMAIS", "COMIDAS E BEBIDAS", "CORPO", "ESPORTE OU DIVERSÃO", "FAMÍLIA", "LUGARES",
          "NATUREZA", "PROFISSÃO OU TRABALHO", "SENTIMENTOS", "VESTUÁRIO E MODA"]
AMOSTRA = 90  # glosas elegíveis consultadas por campo, em ordem de SHA-1 da glosa
VERBETES_INSPECIONADOS = ["ABELHA", "GATO", "CACHORRO", "ARARA", "ABACATE", "ÁGUA", "BARRIGA",
                          "BRAÇO", "AVÔ", "IRMÃ", "AEROPORTO", "ÁRVORE", "ADVOGADO", "ALEGRIA",
                          "AMOR", "CAMISA", "ESCOLA", "FAMÍLIA", "FUTEBOL", "SAPATO"]
ROTULOS_EXCLUIDOS = ("figurad", "figurativ", "gíria", "giria", "coloquial", "informal", "popular",
                     "pejorativ", "depreciativ", "vulgar", "chulo", "antig", "arcai", "desusad",
                     "obsolet")
MAX_SENTIDO = 3  # sentidos mais distantes costumam não ser o do sinal
CLASSES = ("Substantivo", "Adjetivo", "Verbo", "Locução", "Numeral", "Pronome", "Advérbio",
           "Interjeição")
LICENCA = "CC BY-SA 4.0 (Wikcionário em português)"
# marcas de exemplo retirado do bruto
COM_PESSOA, NAO_REVISADO, INVALIDO = "\0pessoa", "\0outro", "\0invalido"


# ---------------------------------------------------------------- 1. OBTER

def sem_pessoas(dados):
    """O WikiLibras devolve o colaborador de cada tarefa; dado pessoal não entra no repositório."""
    resposta = json.loads(dados)
    for tarefa in resposta["data"]:
        for campo in ("creation_user", "current_user", "creation_user_id", "current_user_id"):
            tarefa.pop(campo, None)
    return json.dumps(resposta, ensure_ascii=False).encode("utf-8")


def assinatura(exemplo):
    texto = limpar_exemplo(limpar(exemplo, lambda regra: None))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def lista_revisada(nome):
    """Assinaturas (não o texto) de exemplos já lidos."""
    return set((AQUI / nome).read_text(encoding="utf-8").split())


def reduzir(dados):
    """Dado pessoal não entra no repositório: do verbete só ficam os títulos de seção, as definições
    em português e os exemplos revisados que não citam ninguém."""
    resposta = json.loads(dados)
    if "error" in resposta:
        return dados
    aprovados = lista_revisada("exemplos_aprovados.txt")
    com_pessoa = lista_revisada("exemplos_com_pessoa.txt")

    def serializar(no):
        if isinstance(no, str):
            return html.escape(no, quote=False)
        if no.tag in ("style", "sup", "link", "ul", "ol", "dl"):
            return ""
        if no.tag in Arvore.VAZIAS:
            return f"<{no.tag}>"
        atributos = "".join(f' {a}="{html.escape(no.atr[a] or "")}"' for a in ("id", "class") if a in no.atr)
        return f"<{no.tag}{atributos}>" + "".join(map(serializar, no.filhos)) + f"</{no.tag}>"

    def exemplo(texto):
        if not texto.startswith("\0"):
            marca = assinatura(texto)
            if marca in aprovados:
                return f"<li><i>{html.escape(texto, quote=False)}</i></li>"
            if marca in com_pessoa:
                texto = COM_PESSOA
            else:
                texto = NAO_REVISADO if exemplo_valido(texto, titulo(resposta["parse"]["title"])) else INVALIDO
        return f'<li data-removido="{texto[1:]}"></li>'

    pagina, partes = resposta["parse"], []
    for tipo, no, _ in percorrer(pagina["text"]):
        if tipo == "titulo":
            partes.append(serializar(no))
            continue
        partes.append("<ol>")
        for li in (f for f in no.filhos if isinstance(f, No) and f.tag == "li"):
            conteudo = "".join(map(serializar, li.filhos))
            exemplos = "".join(dict.fromkeys(map(exemplo, exemplos_de(li))))
            partes.append(f"<li>{conteudo}" + (f"<ul>{exemplos}</ul>" if exemplos else "") + "</li>")
        partes.append("</ol>")
    reduzida = {"title": pagina["title"], "revid": pagina["revid"], "text": "".join(partes)}
    return json.dumps({"parse": reduzida}, ensure_ascii=False).encode("utf-8")


def obter(origem):
    """origem = (nome, url). Devolve o caminho do bruto; só baixa se não houver cópia datada."""
    nome, url = origem
    achados = sorted(BRUTO.glob(f"????-??-??_{nome}.gz"))
    if achados:
        return achados[0]
    if OFFLINE:
        raise SystemExit(f"--offline: falta o bruto de {nome} ({url})")
    espera = INTERVALO[urllib.parse.urlsplit(url).hostname]
    for tentativa in range(8):
        time.sleep(espera)
        try:
            pedido = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(pedido, timeout=60) as resposta:
                dados = resposta.read()
        except urllib.error.HTTPError as erro:
            if erro.code not in (429, 500, 502, 503, 504):
                raise
            pausa = int(erro.headers.get("Retry-After") or 5 * 2 ** tentativa)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            pausa = 5 * 2 ** tentativa
        else:
            # a API do MediaWiki devolve atraso de réplica com HTTP 200: não é dado, não grava
            if b'"code":"maxlag"' not in dados and b'"code":"ratelimited"' not in dados:
                destino = BRUTO / f"{datetime.date.today().isoformat()}_{nome}.gz"
                destino.parent.mkdir(parents=True, exist_ok=True)
                temporario = destino.with_suffix(".tmp")
                if nome.startswith("wikilibras_"):
                    dados = sem_pessoas(dados)
                elif nome.startswith("wiktionary_"):
                    dados = reduzir(dados)
                temporario.write_bytes(gzip.compress(dados, mtime=0))
                temporario.replace(destino)
                print("baixado", destino.name, flush=True)
                return destino
            pausa = 10
        print(f"aguardando {pausa}s para repetir {nome}", flush=True)
        time.sleep(pausa)
    raise SystemExit(f"desisti de {url}; rode de novo para continuar de onde parou")


def ler(caminho):
    return gzip.decompress(caminho.read_bytes()).decode("utf-8")


def origem_campo(campo):
    return (f"vlibras_campo_{campo.replace(' ', '-')}.json",
            f"{VLIBRAS}/tagsigns?" + urllib.parse.urlencode({"tag": campo}))


def titulo(glosa):
    return unicodedata.normalize("NFC", glosa).lower()


def origem_verbete(glosa):
    consulta = {"action": "parse", "page": titulo(glosa), "prop": "text|revid", "format": "json",
                "formatversion": 2, "disablelimitreport": 1, "disableeditsection": 1, "maxlag": 5}
    return (f"wiktionary_{titulo(glosa)}.json", f"{WIKT}?" + urllib.parse.urlencode(consulta))


def origem_wikilibras(glosa):
    return (f"wikilibras_{titulo(glosa)}.json",
            f"{WIKILIBRAS}?" + urllib.parse.urlencode({"code": glosa}))


# ---------------------------------------------------------------- 2. EXTRAIR

class No:
    def __init__(self, tag, atributos=()):
        self.tag, self.atr, self.filhos = tag, dict(atributos), []

    def todos(self, *tags):
        for f in self.filhos:
            if isinstance(f, No):
                if f.tag in tags:
                    yield f
                yield from f.todos(*tags)

    def texto(self, pular=()):
        partes = []
        for f in self.filhos:
            if isinstance(f, str):
                partes.append(f)
            elif f.tag == "br":
                partes.append(" ")
            elif f.tag not in ("style", "sup", "link") + tuple(pular):
                partes.append(f.texto(pular))
        return "".join(partes)


class Arvore(HTMLParser):
    VAZIAS = {"br", "img", "link", "meta", "hr", "input", "wbr", "source", "area", "col"}

    def __init__(self, html):
        super().__init__()
        self.raiz = No("raiz")
        self.pilha = [self.raiz]
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, atributos):
        no = No(tag, atributos)
        self.pilha[-1].filhos.append(no)
        if tag not in self.VAZIAS:
            self.pilha.append(no)

    def handle_startendtag(self, tag, atributos):
        self.pilha[-1].filhos.append(No(tag, atributos))

    def handle_endtag(self, tag):
        for i in range(len(self.pilha) - 1, 0, -1):
            if self.pilha[i].tag == tag:
                del self.pilha[i:]
                return

    def handle_data(self, dados):
        self.pilha[-1].filhos.append(dados)


def percorrer(pagina):
    """Na ordem do verbete: cada título de seção e cada lista de definições em português."""
    estado = {"portugues": False, "classe": None, "sub": False}

    def andar(no):
        for f in no.filhos:
            if not isinstance(f, No):
                continue
            if f.tag in ("h1", "h2", "h3", "h4"):
                cabecalho = " ".join(f.texto().split())
                if f.tag == "h1":
                    estado.update(portugues=f.atr.get("id") == "Português", classe=None, sub=False)
                else:
                    if cabecalho.startswith(CLASSES):
                        estado["classe"] = cabecalho
                    elif f.tag == "h2":
                        estado["classe"] = None
                    estado["sub"] = f.tag != "h2" and not cabecalho.startswith(CLASSES)
                yield "titulo", f, None
            elif f.tag == "ol":
                if estado["portugues"] and estado["classe"] and not estado["sub"]:
                    yield "lista", f, estado["classe"]
            else:
                yield from andar(f)

    yield from andar(Arvore(pagina).raiz)


def exemplos_de(li):
    """Itálicos das sublistas de uma definição; exemplo retirado do bruto vira marca."""
    exemplos = []
    for bloco in li.todos("ul", "dl", "ol"):
        for item in bloco.filhos:
            if isinstance(item, No) and item.tag in ("li", "dd"):
                if "data-removido" in item.atr:
                    exemplos.append("\0" + item.atr["data-removido"])
                    continue
                for alvo in list(item.todos("dd")) or [item]:
                    italicos = [i.texto() for i in alvo.todos("i")]
                    if italicos:
                        exemplos.append(max(italicos, key=len))
    return list(dict.fromkeys(exemplos))


def sentidos(pagina):
    """Definições da seção em português, na ordem do verbete."""
    saida, tem_portugues = [], False
    for tipo, no, classe in percorrer(pagina):
        if tipo == "titulo":
            tem_portugues |= no.tag == "h1" and no.atr.get("id") == "Português"
            continue
        for li in (f for f in no.filhos if isinstance(f, No) and f.tag == "li"):
            definicao = li.texto(pular=("ul", "ol", "dl"))
            if definicao.strip():
                saida.append({
                    "classe": classe,
                    "definicao": definicao,
                    "rotulos": [x.texto() for x in li.todos("span") if x.atr.get("class") == "escopo"],
                    "exemplos": exemplos_de(li),
                })
    return tem_portugues, saida


def extrair(bruto):
    """bruto = caminho de um .gz em bruto/. Devolve a lista de registros daquele arquivo."""
    dados = json.loads(ler(bruto))
    arquivo = f"bruto/{bruto.name}"
    if "_vlibras_campo_" in bruto.name:
        campo = dados["tags"]
        return [{"glosa": g, "campo": campo, "arquivo_vlibras": arquivo} for g in dados["signs"]]
    registro = {"arquivo": arquivo, "coletado_em": bruto.name[:10], "erro": None}
    if "error" in dados:
        registro["erro"] = dados["error"]["code"]
        return [registro]
    pagina = dados["parse"]
    registro["titulo"], registro["revisao"] = pagina["title"], pagina["revid"]
    registro["tem_portugues"], registro["sentidos"] = sentidos(pagina["text"])
    return [registro]


# ---------------------------------------------------------------- 3. NORMALIZAR

class Descarte:
    def __init__(self, regra, motivo):
        self.regra, self.motivo = regra, motivo


def triar(glosa):
    """Regras que olham só a glosa; rodam antes de qualquer consulta ao Wikcionário."""
    if "&" in glosa:
        return Descarte("R01", "glosa com desambiguador '&': o verbete não identifica o sentido")
    if "(" in glosa:
        return Descarte("R02", "glosa com marcador de intensidade '(+)' ou '(-)'")
    if "_" in glosa:
        return Descarte("R03", "glosa composta com '_': sem título de verbete determinístico")
    if not glosa.replace("-", "").isalpha():
        return Descarte("R04", "glosa com número ou símbolo")
    if len(glosa) > 60:
        return Descarte("R05", "glosa maior que 60 caracteres (limite de sign.gloss no contrato)")
    return None


def limpar(texto, contar, regra="R11"):
    novo = " ".join(unicodedata.normalize("NFC", texto).split())
    novo = novo.replace(" ,", ",").replace(" .", ".").replace("( ", "(").replace(" )", ")")
    if novo != texto:
        contar(regra)
    return novo


def sem_rotulo(definicao, rotulos, contar):
    """Remove o '(zoologia)' inicial; os rótulos ficam em campo próprio."""
    if rotulos and definicao.startswith("(") and ")" in definicao:
        contar("R12")
        definicao = definicao[definicao.index(")") + 1:]
    return definicao.strip(" :;,")


def limpar_exemplo(texto):
    return texto.strip().strip('"“”«»\'').strip()


def contem_palavra(exemplo, palavra):
    raiz = palavra[:-1] if len(palavra) > 3 else palavra  # cobre plural e flexão de gênero
    return any(p.strip('.,;:!?"“”()').startswith(raiz) for p in exemplo.casefold().split())


def exemplo_valido(bruto, palavra):
    exemplo = limpar_exemplo(limpar(bruto, lambda regra: None))
    return len(exemplo.split()) >= 3 and contem_palavra(exemplo, palavra)


def normalizar(registro, contar=lambda regra: None):
    """registro = {glosa, campos_semanticos, verbete}. Devolve o item do corpus ou Descarte."""
    glosa, v = registro["glosa"], registro["verbete"]
    if v["erro"] == "missingtitle":
        return Descarte("R08", "não há verbete com esse título no Wikcionário")
    if v["erro"]:
        return Descarte("R08", f"a API do Wikcionário devolveu o erro {v['erro']}")
    if not v["tem_portugues"]:
        return Descarte("R09", "verbete sem seção em português")
    if not v["sentidos"]:
        return Descarte("R10", "seção em português sem definição em lista")

    palavra = titulo(glosa)
    # se há substantivo, só ele vale; a posição é contada dentro da classe
    substantivos = [x for x in v["sentidos"] if x["classe"].startswith("Substantivo")]
    if substantivos and len(substantivos) < len(v["sentidos"]):
        contar("R14")
    marcados, achado, posicao, citava = 0, None, {}, False
    for s in substantivos or v["sentidos"]:
        classe = s["classe"].rstrip(" _0123456789¹²³")
        indice = posicao[s["classe"]] = posicao.get(s["classe"], 0) + 1
        if indice > MAX_SENTIDO:
            contar("R18")
            continue
        rotulos = [limpar(r, contar) for r in s["rotulos"]]
        # alguns verbetes escrevem o rótulo no próprio texto: "(Derivação: sentido figurado)"
        texto = s["definicao"].strip()
        nota = texto[1:texto.index(")")] if texto.startswith("(") and ")" in texto else ""
        if any(x in r.casefold() for r in rotulos + [nota] for x in ROTULOS_EXCLUIDOS):
            marcados += 1
            contar("R13")
            continue
        significado = sem_rotulo(limpar(s["definicao"], contar), rotulos, contar)
        for bruto in s["exemplos"]:
            if bruto == COM_PESSOA:
                citava = True
                continue
            if bruto == NAO_REVISADO:
                continue
            if bruto == INVALIDO:
                contar("R16")
                continue
            colapsado = limpar(bruto, contar)
            exemplo = limpar_exemplo(colapsado)
            if exemplo != colapsado:
                contar("R15")
            if not exemplo_valido(bruto, palavra):
                contar("R16")
                continue
            if significado and not achado:
                if classe != s["classe"]:
                    contar("R19")
                achado = (indice, significado, exemplo, classe, rotulos)
        if achado:
            break
    if not achado and citava:
        return Descarte("R20", "o exemplo de uso citava uma pessoa e não há outro revisado que o substitua")
    if not achado:
        return Descarte("R17", f"nenhum dos {MAX_SENTIDO} primeiros sentidos não marcados tem definição e exemplo"
                        + (f" ({marcados} excluído(s) por rótulo)" if marcados else ""))
    indice, significado, exemplo, classe, rotulos = achado
    if citava:
        contar("R20")

    url = ("https://pt.wiktionary.org/w/index.php?"
           + urllib.parse.urlencode({"title": v["titulo"], "oldid": v["revisao"]}))
    return {
        "gloss": unicodedata.normalize("NFC", glosa).upper(),
        "campos_semanticos": registro["campos_semanticos"],
        "significado": significado,
        "exemplo_uso": exemplo,
        "classe_gramatical": classe,
        "rotulos": rotulos,
        "sentido_indice": indice,
        "source_credit": "Glosa: Suíte VLibras (LAVID/UFPB). Significado e exemplo: "
                         "colaboradores do Wikcionário",
        "license": LICENCA,
        "url_verbete": url,
        "url_glosa": origem_campo(registro["campos_semanticos"][0])[1],
        "arquivo_vlibras": registro["arquivo_vlibras"],
    }


# ---------------------------------------------------------------- 4. DEDUPLICAR

def chave(registro):
    """O sinal é identificado pela glosa, não pelo campo semântico nem pela posição."""
    base = unicodedata.normalize("NFC", registro.get("gloss") or registro["glosa"]).casefold()
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- 5. GRAVAR

def gravar(caminho, linhas):
    """Reescreve o arquivo inteiro, uma linha por chave: rodar de novo não duplica."""
    temporario = caminho.with_suffix(".tmp")
    with temporario.open("w", encoding="utf-8", newline="\n") as saida:
        for linha in linhas:
            saida.write(json.dumps(linha, ensure_ascii=False, sort_keys=True) + "\n")
    temporario.replace(caminho)


# ---------------------------------------------------------------- relatório

# código: (nome, o que faz, item do bruto que motivou)
REGRAS = {
    "R01": ("glosa_desambiguada", "descarta glosa com '&'", "BURRO&TOLO (campo ANIMAIS)"),
    "R02": ("glosa_intensidade", "descarta glosa com '(+)'/'(-)'", "ÁGUA(+) (campo COMIDAS E BEBIDAS)"),
    "R03": ("glosa_composta", "descarta glosa com '_'", "CACHORRO_QUENTE (campo ANIMAIS)"),
    "R04": ("glosa_nao_alfabetica", "descarta glosa com número ou símbolo", "nenhum item nos 10 campos"),
    "R05": ("glosa_longa", "descarta glosa > 60 caracteres", "contrato sign.gloss (modelo-dados.md)"),
    "R06": ("fora_da_amostra", f"consulta no máximo {AMOSTRA} glosas elegíveis por campo (ordem SHA-1)",
            "campo LUGARES (centenas de glosas) frente ao custo de uma requisição por verbete no Wikcionário"),
    "R07": ("deduplica_glosa", "mesma glosa em vários campos vira um item com todos os campos",
            "nenhum item nos 10 campos; protege a exigência de não duplicar"),
    "R08": ("verbete_ausente", "descarta glosa sem verbete", "HIPOTÁLAMO (campo CORPO)"),
    "R09": ("sem_portugues", "descarta verbete sem seção em português", "RESORT (campo LUGARES)"),
    "R10": ("sem_definicao", "descarta seção em português sem lista de definições",
            "RINS (campo CORPO)"),
    "R11": ("texto_colapsado", "Unicode NFC, espaços e quebras colapsados, espaço antes de pontuação removido",
            "abelha: a definição vem partida em vários elementos HTML"),
    "R12": ("rotulo_separado", "tira o rótulo entre parênteses da definição e guarda em campos.rotulos",
            "abelha: '(entomologia) designação genérica...'"),
    "R13": ("exclui_sentido_marcado", "ignora sentidos figurados, gíria, coloquiais, pejorativos ou antigos",
            "cachorro: '(Pejorativo) indigno ou de mau caráter'; barriga: '(figurado) gravidez'; "
            "AVALANCHE: '(Derivação: sentido figurado)' escrito dentro da definição"),
    "R14": ("somente_substantivo", "se o verbete tem sentidos de substantivo, só eles valem",
            "cachorro: o adjetivo 'bastante intenso' (frio pra cachorro) vinha antes do animal"),
    "R15": ("exemplo_sem_aspas", "remove aspas externas do exemplo",
            "braço: exemplo entre aspas no próprio itálico"),
    "R16": ("exemplo_invalido", "ignora exemplo com menos de 3 palavras ou sem a palavra do verbete",
            "amor: o primeiro itálico da citação é o título da obra"),
    "R17": ("sem_significado_e_exemplo", "descarta glosa sem sentido não marcado com definição e exemplo",
            "abelha: duas definições e nenhum exemplo"),
    "R18": ("sentido_distante", f"ignora sentidos depois do {MAX_SENTIDO}º de cada classe",
            "água: o único exemplo literal estava no 20º sentido (transparência de pedras); braço: 4º (de móvel)"),
    "R19": ("classe_sem_numero", "tira o número de homônimo do nome da classe gramatical",
            "MOLHO: 'Substantivo¹'; PRODUTOR: 'Substantivo2'"),
    "R20": ("exemplo_cita_pessoa", "recusa exemplo que nomeia ou identifica uma pessoa (lista revisada); "
            "usa outro exemplo revisado ou descarta o item",
            "ABOBRINHA e TERREMOTO: o exemplo citava criança, com nome e idade"),
}
UNIDADE = {"R11": "transformações", "R12": "definições", "R13": "definições", "R14": "verbetes", "R18": "definições",
           "R15": "exemplos", "R16": "exemplos"}
INICIO_AUTO = "<!-- gerado pelo coletor.py: não editar -->"
LIMITES = [
    "## Limitações conhecidas", "",
    "- O Wikcionário descreve a palavra em português, não o sinal. Em homônimos o sentido escolhido pode "
    "não ser o do campo semântico (BOTÃO como flor em vestuário, SERRA como ferramenta em natureza). "
    "Nenhuma regra decide isso com certeza; `campos.sentido_indice` e `campos.campos_semanticos` permitem revisar.",
    "- Glosas com `&` ou `_` ficam de fora, o que elimina muitos sinais compostos.",
    "- Só entram verbetes com exemplo de uso, e só as primeiras glosas de cada campo em ordem SHA-1.",
    "- A revisão de dados pessoais (R20) foi feita por leitura, com um assistente de IA; vale conferir. "
    "Exemplo ainda não revisado fica de fora.",
    "- Os commits anteriores a essa revisão continuam no histórico do Git com os textos antigos.",
    "- Os termos da Suíte VLibras não declaram licença de reuso para a lista de glosas.", "",
]


def relatorio(corpus, descartes, contagem, exploracao, campos):
    linhas = [
        "# Regras de normalização", "", INICIO_AUTO, "",
        "## Como reproduzir", "", "```", "python coletor.py --offline", "python -m unittest -v", "```", "",
        "## Fontes e proveniência", "",
        f"| Fonte | URL | Coletado em | Licença ou termos |", "|---|---|---|---|",
    ]
    datas = lambda parte: ", ".join(sorted({p.name[:10] for p in BRUTO.glob(f"*_{parte}*.gz")}))
    linhas += [
        f"| Repositório VLibras (glosas por campo) | {VLIBRAS}/tagsigns | {datas('vlibras_campo')} | "
        f"[Termos da Suíte VLibras]({TERMOS_VLIBRAS}); não declaram licença de reuso para a lista de glosas |",
        f"| WikiLibras (inspeção) | {WIKILIBRAS} | {datas('wikilibras')} | mesmos termos |",
        f"| Wikcionário em português | {WIKT} (`action=parse`) | {datas('wiktionary')} | {LICENCA}; "
        "`campos.url_verbete` aponta a revisão exata, com autoria no histórico |",
        "", f"Intervalo entre chamadas, em segundos: `{json.dumps(INTERVALO)}`. HTTP 429 respeita "
        "`Retry-After`.", "", "Os arquivos de `bruto/` **não são cópia integral** das respostas, para não "
        "publicar dado pessoal. Wikcionário: ficam o título, a revisão, os títulos de seção, as definições em "
        "português e só os exemplos revisados (`exemplos_aprovados.txt`, por assinatura SHA-256); os demais "
        "viram uma marca vazia. WikiLibras: sem os campos de usuário. O original de cada verbete está na "
        "revisão apontada por `url_verbete`.",
        "", "## Números", "",
        f"- Itens recebidos (glosa × campo): {sum(campos.values())}",
        f"- Itens no corpus: {len(corpus)}",
        f"- Linhas em descartes.jsonl: {len(descartes)} (inclui duplicatas fundidas)",
        "", "| Campo semântico | Glosas recebidas | No corpus |", "|---|---|---|",
    ]
    for c, n in campos.items():
        linhas.append(f"| {c} | {n} | {sum(c in i['campos']['campos_semanticos'] for i in corpus)} |")
    linhas += ["", "## Regras (uma por linha)", "",
               "| Regra | Nome | O que faz | Item do bruto que motivou | Afetados |", "|---|---|---|---|---|"]
    for cod, (nome, faz, motivo) in REGRAS.items():
        linhas.append(f"| {cod} | `{nome}` | {faz} | {motivo} | "
                      f"{contagem.get(cod, 0)} {UNIDADE.get(cod, 'itens')} |")
    linhas += ["", "## Exploração dos 20 verbetes (antes de automatizar)", "",
               "| Glosa | WikiLibras: significado / exemplo preenchidos | Wikcionário: definições | com exemplo |",
               "|---|---|---|---|"] + exploracao
    wl = sum(" 0 / 0 " in l for l in exploracao)
    sem = sum("sem entrada exata" in l for l in exploracao)
    linhas += ["", f"Dos {len(exploracao)} verbetes, o WikiLibras trouxe significado e exemplo vazios "
               f"(`task_description` e `example` nulos) em {wl} e não tem entrada exata em {sem}. "
               "Por isso esses dois campos vêm do Wikcionário.", "", *LIMITES]
    return "\n".join(linhas)


def main(argv):
    global OFFLINE
    OFFLINE = "--offline" in argv

    obter(("vlibras_campos.json", f"{VLIBRAS}/tags"))
    obter(("vlibras_termos.html", TERMOS_VLIBRAS))
    obter(("wiktionary-licenca.json", f"{WIKT}?" + urllib.parse.urlencode(
        {"action": "query", "meta": "siteinfo", "siprop": "rightsinfo", "format": "json"})))

    contagem, descartes = {}, []

    def contar(regra):
        contagem[regra] = contagem.get(regra, 0) + 1

    def descartar(registro, d):
        contar(d.regra)
        descartes.append({"gloss": registro["glosa"], "campo_semantico": registro["campo"],
                          "regra": d.regra, "motivo": d.motivo,
                          "fonte": registro.get("fonte") or registro["arquivo_vlibras"]})

    vistos, selecionados, campos = {}, [], {}
    for campo in CAMPOS:
        itens = extrair(obter(origem_campo(campo)))
        campos[campo] = len(itens)
        elegiveis = []
        for r in itens:
            d = triar(r["glosa"])
            if d:
                descartar(r, d)
            else:
                elegiveis.append(r)
        elegiveis.sort(key=lambda r: hashlib.sha1(r["glosa"].encode("utf-8")).hexdigest())
        for posicao, r in enumerate(elegiveis):
            k = chave(r)
            if k in vistos:
                vistos[k]["campos_semanticos"].append(campo)
                descartar(r, Descarte("R07", "duplicata: glosa já recebida em "
                                      + vistos[k]["campo"] + "; campo agregado ao mesmo item"))
            elif posicao < AMOSTRA:
                vistos[k] = {**r, "campos_semanticos": [campo]}
                selecionados.append(vistos[k])
            else:
                descartar(r, Descarte("R06", f"além das {AMOSTRA} glosas consultadas neste campo"))

    corpus = []
    for r in selecionados:
        verbete = extrair(obter(origem_verbete(r["glosa"])))[0]
        item = normalizar({**r, "verbete": verbete}, contar)
        if isinstance(item, Descarte):
            descartar({**r, "fonte": verbete["arquivo"]}, item)
            continue
        k = chave(item)
        corpus.append({
            "id": f"librai-2026-{k[:12]}",
            "texto": f"{item['gloss']}: {item['significado']}. Exemplo: {item['exemplo_uso']}"
                     .replace("..", "."),
            "campos": item,
            "fonte": f"wiktionary/{verbete['arquivo']}#sentido={item['sentido_indice']}",
            "coletado_em": verbete["coletado_em"],
            "chave": k,
        })

    exploracao = []
    for glosa in VERBETES_INSPECIONADOS:
        wl = json.loads(ler(obter(origem_wikilibras(glosa))))["data"]
        exatos = [x for x in wl if x["code"] == glosa]
        preenchidos = (f"{sum(bool(x.get('task_description')) for x in exatos)} / "
                       f"{sum(bool(x.get('example')) for x in exatos)}") if exatos else "sem entrada exata"
        v = extrair(obter(origem_verbete(glosa)))[0]
        s = v.get("sentidos", [])
        exploracao.append(f"| {glosa} | {preenchidos} | {len(s)} | {sum(bool(x['exemplos']) for x in s)} |")

    corpus.sort(key=lambda i: i["campos"]["gloss"])
    descartes.sort(key=lambda d: (d["regra"], d["gloss"], d["campo_semantico"]))
    gravar(AQUI / "corpus.jsonl", corpus)
    gravar(AQUI / "descartes.jsonl", descartes)
    (AQUI / "REGRAS.md").write_text(relatorio(corpus, descartes, contagem, exploracao, campos),
                                    encoding="utf-8", newline="\n")
    print(f"corpus: {len(corpus)} itens | descartes: {len(descartes)} | consultados: {len(selecionados)}")


if __name__ == "__main__":
    main(sys.argv[1:])
