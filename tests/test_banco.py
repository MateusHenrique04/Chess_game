import tempfile
import unittest
from pathlib import Path

from tatica.banco import Banco
from tatica.puzzle import Puzzle

P = Puzzle("x", "fen", ("a2a3", "a7a6"), 600, ("fork",))


class TestBanco(unittest.TestCase):
    def test_atualiza_a_mesma_tentativa_e_persiste(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "p.db"
            banco = Banco(arquivo)
            t = banco.registrar(P, False, 1, 2.0)
            self.assertEqual(set(), banco.resolvidos())
            banco.registrar(P, True, 1, 5.0, t)
            banco.fechar()
            banco = Banco(arquivo)
            self.assertEqual((1, 1, 0), banco.resumo())
            self.assertEqual({"x"}, banco.resolvidos())
            banco.fechar()

    def test_cache_de_licoes_persiste_e_guarda_assinatura(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "p.db"
            banco = Banco(arquivo)
            self.assertIsNone(banco.assinatura())
            banco.guardar_grupos({"l1": [P], "l2": []}, "abc")
            banco.fechar()
            banco = Banco(arquivo)
            self.assertEqual("abc", banco.assinatura())
            self.assertEqual({"l1": [P]}, banco.carregar_grupos())
            banco.guardar_grupos({"l2": [P]}, "def")  # substitui, não acumula
            self.assertEqual({"l2": [P]}, banco.carregar_grupos())
            banco.fechar()


if __name__ == "__main__":
    unittest.main()
