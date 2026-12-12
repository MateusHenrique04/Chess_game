import unittest

from tatica.banco import Banco
from tatica.curriculo import LICOES
from tatica.estatisticas import linhas_estatisticas, percentual
from tatica.puzzle import Puzzle

A = Puzzle("a", "fen", ("a2a3", "a7a6"), 600, ("fork",))
B = Puzzle("b", "fen", ("a2a3", "a7a6"), 600, ("fork",))


class TestRevisao(unittest.TestCase):
    def test_erro_entra_na_revisao_e_acerto_limpo_tira(self):
        banco = Banco(":memory:")
        banco.registrar(A, True, 1, 3.0)   # resolvido com erro
        banco.registrar_revisao("a", True, 1)
        banco.registrar(B, True, 0, 3.0)   # limpo
        banco.registrar_revisao("b", True, 0)
        self.assertEqual(["a"], [p.id for p in banco.para_revisar()])
        self.assertEqual(1, banco.total_para_revisar())
        banco.registrar(A, True, 0, 2.0)   # refez sem erro: sai da fila de hoje
        banco.registrar_revisao("a", True, 0)
        self.assertEqual(0, banco.total_para_revisar())

    def test_pulo_registrado_entra_na_revisao(self):
        banco = Banco(":memory:")
        banco.registrar(A, False, 1, 1.0)
        banco.registrar_revisao("a", False, 1, pulou=True)
        self.assertEqual(1, banco.total_para_revisar())

    def test_desempenho_por_licao(self):
        banco = Banco(":memory:")
        banco.guardar_grupos({LICOES[1].id: [A, B]}, "x")
        banco.registrar(A, True, 0, 1.0)
        banco.registrar(B, True, 2, 1.0)
        self.assertEqual({LICOES[1].id: (2, 1)}, banco.desempenho_por_licao())

    def test_zerar_progresso_mantem_cache_de_puzzles(self):
        banco = Banco(":memory:")
        banco.guardar_grupos({"l1": [A]}, "x")
        banco.registrar(A, True, 0, 1.0)
        banco.concluir_licao("l1")
        banco.dar_xp(10, "exercicio", "a")
        banco.registrar_conquista("primeiro-acerto")
        banco.zerar_progresso()
        self.assertEqual((0, 0, 0), banco.resumo())
        self.assertEqual((set(), 0, set()),
                         (banco.licoes_concluidas(), banco.xp_total(), banco.conquistas()))
        self.assertEqual({"l1": [A]}, banco.carregar_grupos())

    def test_texto_das_estatisticas(self):
        self.assertEqual("—", percentual(0, 0))
        self.assertEqual("50%", percentual(1, 2))
        linhas = linhas_estatisticas((2, 2, 1), {LICOES[1].id: (2, 1)}, LICOES, 0)
        self.assertIn(f"{LICOES[1].nome}: 50%  (1/2)", linhas)


if __name__ == "__main__":
    unittest.main()
