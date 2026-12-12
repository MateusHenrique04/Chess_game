import unittest
from datetime import date

from tatica.banco import Banco
from tatica.gamificacao import Estatisticas, novas, progresso_nivel, sequencia


class TestGamificacao(unittest.TestCase):
    def test_niveis(self):
        self.assertEqual((1, 0, 100), progresso_nivel(0))
        self.assertEqual((2, 0, 200), progresso_nivel(100))
        self.assertEqual((2, 199, 200), progresso_nivel(299))
        self.assertEqual(3, progresso_nivel(300)[0])

    def test_sequencia(self):
        hoje = date(2026, 12, 11)
        dias = {date(2026, 12, d) for d in (8, 9, 10)}
        self.assertEqual(3, sequencia(dias, hoje))  # hoje ainda não estudou
        self.assertEqual(4, sequencia(dias | {hoje}, hoje))
        self.assertEqual(0, sequencia({date(2026, 12, 8)}, hoje))  # quebrou

    def test_xp_so_uma_vez_por_exercicio(self):
        banco = Banco(":memory:")
        self.assertTrue(banco.dar_xp(10, "exercicio", "a"))
        self.assertFalse(banco.dar_xp(10, "exercicio", "a"))
        self.assertTrue(banco.dar_xp(50, "licao", "a"))
        self.assertEqual(60, banco.xp_total())

    def test_conquistas_novas(self):
        e = Estatisticas(1, 0, 0, 0, 0)
        self.assertEqual(["primeiro-acerto"], [c.id for c in novas(e, set())])
        self.assertEqual([], novas(e, {"primeiro-acerto"}))


if __name__ == "__main__":
    unittest.main()
