"""python -m unittest -v"""
import unittest

import gabarito


class Gabarito(unittest.TestCase):
    def test_reproduz_o_sorteio(self):
        linhas = gabarito.ler(gabarito.GABARITO)
        sorteio = gabarito.sortear(gabarito.ler(gabarito.CORPUS))
        self.assertEqual([l["chave"] for l in linhas], [l["chave"] for l in sorteio])
        self.assertEqual(len({l["chave"] for l in linhas}), 40)

    def test_validacao_de_pre_requisitos(self):
        glosas = {"CÃO", "GATO"}
        self.assertEqual(gabarito.interpretar_pre("cão", "GATO", glosas), ["CÃO"])
        for ruim in ("gato", "leão"):
            with self.assertRaises(ValueError):
                gabarito.interpretar_pre(ruim, "GATO", glosas)


if __name__ == "__main__":
    unittest.main()
