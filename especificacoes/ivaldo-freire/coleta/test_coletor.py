"""python -m unittest -v   (sem rede: usa bruto/)"""
import hashlib
import json
import subprocess
import sys
import unittest

import coletor


def ler_jsonl(nome):
    with (coletor.AQUI / nome).open(encoding="utf-8") as f:
        return [json.loads(linha) for linha in f]


HTML = """<div><h1 id="Português">Português</h1><div><h2>Substantivo</h2></div><ol>
<li>(<span class="escopo">figurado</span>) pessoa esperta<ul><li><i>Ele é um gato mesmo.</i></li></ul></li>
<li>(<span class="escopo">zoologia</span>) <a>animal</a>
 doméstico<ul><li><b>1900</b> <i>Obra</i><dl><dd>"<i>O <b>gato</b> dorme muito.</i>"</dd></dl></li></ul></li>
</ol><h3>Anagramas</h3><ol><li>toga</li></ol>
<h1 id="Galego">Galego</h1><h2>Substantivo</h2><ol><li>gato</li></ol></div>"""


def normalizar(html, glosa="GATO"):
    portugues, sentidos = coletor.sentidos(html)
    return coletor.normalizar({"glosa": glosa, "campos_semanticos": ["ANIMAIS"], "arquivo_vlibras": "x",
                               "verbete": {"erro": None, "tem_portugues": portugues, "sentidos": sentidos,
                                           "titulo": glosa.lower(), "revisao": 1}})


class Regras(unittest.TestCase):
    def test_extrai_so_portugues_e_ignora_figurado(self):
        self.assertEqual(len(coletor.sentidos(HTML)[1]), 2)
        item = normalizar(HTML)
        self.assertEqual(item["significado"], "animal doméstico")
        self.assertEqual(item["exemplo_uso"], "O gato dorme muito.")
        self.assertEqual((item["sentido_indice"], item["rotulos"]), (2, ["zoologia"]))

    def test_descartes(self):
        for glosa, regra in [("BURRO&TOLO", "R01"), ("ÁGUA(+)", "R02"), ("ARARA_AZUL", "R03"),
                             ("3D", "R04"), ("A" * 61, "R05")]:
            self.assertEqual(coletor.triar(glosa).regra, regra)
        self.assertIsNone(coletor.triar("GATO"))
        sem_exemplo = '<h1 id="Português">P</h1><h2>Substantivo</h2><ol><li>animal</li></ol>'
        self.assertEqual(normalizar(sem_exemplo).regra, "R17")

    def test_figurado_escrito_na_definicao(self):
        html = ('<h1 id="Português">P</h1><h2>Substantivo</h2><ol><li>(Derivação: sentido figurado) '
                'ímpeto<ul><li><i>uma avalanche de lágrimas</i></li></ul></li></ol>')
        self.assertEqual(normalizar(html, "AVALANCHE").regra, "R17")

    def test_bruto_so_tem_exemplo_revisado(self):
        aprovados = coletor.lista_revisada("exemplos_aprovados.txt")
        self.assertFalse(aprovados & coletor.lista_revisada("exemplos_com_pessoa.txt"))
        for p in coletor.BRUTO.glob("*_wiktionary_*.gz"):
            for s in coletor.extrair(p)[0].get("sentidos", []):
                for e in s["exemplos"]:
                    self.assertTrue(e.startswith("\0") or coletor.assinatura(e) in aprovados, p.name)

    def test_reducao_retira_exemplo_nao_revisado(self):
        bruto = json.dumps({"parse": {"title": "gato", "revid": 1, "text":
                '<h1 id="Português">P</h1><h2>Substantivo</h2><ol><li>animal<ul><li><i>O gato de Fulano '
                'de Tal</i></li></ul></li></ol>'}}).encode()
        self.assertNotIn(b"Fulano", coletor.reduzir(bruto))

    def test_chave_ignora_caixa_e_composicao_unicode(self):
        self.assertEqual(coletor.chave({"glosa": "ÁGUA"}), coletor.chave({"gloss": "água"}))


class Entrega(unittest.TestCase):
    def test_corpus_no_esquema(self):
        corpus = ler_jsonl("corpus.jsonl")
        self.assertGreaterEqual(len(corpus), 150)
        for campo in ("id", "chave"):
            self.assertEqual(len({i[campo] for i in corpus}), len(corpus))
        for i in corpus:
            self.assertEqual(set(i), {"id", "texto", "campos", "fonte", "coletado_em", "chave"})
            c = i["campos"]
            self.assertTrue(c["significado"] and c["exemplo_uso"] and c["license"] and c["url_verbete"])
            self.assertEqual(c["gloss"], c["gloss"].upper())
            self.assertLessEqual(len(c["source_credit"]), 200)
            self.assertTrue((coletor.AQUI / i["fonte"].split("#")[0].removeprefix("wiktionary/")).exists())

    def test_todo_item_recebido_entra_ou_e_descartado(self):
        corpus = ler_jsonl("corpus.jsonl")
        descartes = ler_jsonl("descartes.jsonl")
        recebidos = {(r["glosa"], c) for c in coletor.CAMPOS
                     for r in coletor.extrair(coletor.obter(coletor.origem_campo(c)))}
        no_corpus = {(i["campos"]["gloss"], c) for i in corpus for c in i["campos"]["campos_semanticos"]}
        descartados = {(d["gloss"], d["campo_semantico"]) for d in descartes}
        self.assertEqual(recebidos - no_corpus - descartados, set())
        self.assertTrue(all(d["motivo"] and d["fonte"] for d in descartes))

    def test_reproduz_offline_e_nao_duplica(self):
        nomes = ("corpus.jsonl", "descartes.jsonl", "REGRAS.md")
        def resumo():
            return [hashlib.sha256((coletor.AQUI / n).read_bytes()).hexdigest() for n in nomes]
        antes = resumo()
        for n in nomes:
            (coletor.AQUI / n).unlink()
        for _ in range(2):
            subprocess.run([sys.executable, str(coletor.AQUI / "coletor.py"), "--offline"], check=True,
                           capture_output=True)
            self.assertEqual(resumo(), antes)


if __name__ == "__main__":
    unittest.main()
