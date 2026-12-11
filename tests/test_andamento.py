import tempfile
import unittest
from pathlib import Path

from tatica.banco import Banco
from tatica.puzzle import Puzzle

P = Puzzle("x", "fen", ("a2a3", "a7a6"), 600, ("fork",))


class TestAndamento(unittest.TestCase):
    def test_guarda_retoma_e_limpa(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "p.db"
            banco = Banco(arquivo)
            self.assertIsNone(banco.andamento("l1"))
            banco.salvar_andamento("l1", ["a", "b", "c"], 2, 1)
            banco.fechar()
            banco = Banco(arquivo)  # sobrevive a fechar o app
            self.assertEqual((["a", "b", "c"], 2, 1), banco.andamento("l1"))
            self.assertEqual({"l1": (2, 3)}, banco.andamentos())
            banco.salvar_andamento("l1", ["a", "b", "c"], 3, 2)  # atualiza
            self.assertEqual(3, banco.andamento("l1")[1])
            banco.limpar_andamento("l1")
            self.assertIsNone(banco.andamento("l1"))
            banco.fechar()

    def test_reimportar_base_descarta_andamento(self):
        banco = Banco(":memory:")
        banco.salvar_andamento("l1", ["x"], 1, 1)
        banco.guardar_grupos({"l1": [P]}, "nova")
        self.assertIsNone(banco.andamento("l1"))


if __name__ == "__main__":
    unittest.main()
