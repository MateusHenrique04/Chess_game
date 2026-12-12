import unittest

import chess

from tatica.historico import Navegador, posicoes
from tatica.movimento import pecas_em_movimento


class TestPosicoes(unittest.TestCase):
    def test_posicoes_da_partida(self):
        b = chess.Board()
        for uci in ("e2e4", "e7e5", "g1f3"):
            b.push_uci(uci)
        lista = posicoes(b)
        self.assertEqual(len(lista), 4)
        self.assertEqual(lista[0].fen(), chess.STARTING_FEN)
        self.assertEqual(lista[-1].fen(), b.fen())
        self.assertEqual(lista[2].peek().uci(), "e7e5")

    def test_a_partir_de_fen(self):
        b = chess.Board("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1")
        b.push_uci("e2e4")
        self.assertEqual(posicoes(b)[0].fen(), "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1")


class TestNavegador(unittest.TestCase):
    def test_comeca_ao_vivo_e_limita_nas_pontas(self):
        n = Navegador(3)
        self.assertTrue(n.ao_vivo)
        self.assertFalse(n.avancar())
        self.assertTrue(n.voltar())
        self.assertTrue(n.voltar())
        self.assertFalse(n.voltar())
        self.assertEqual(n.indice, 0)

    def test_inicio_e_fim(self):
        n = Navegador(4)
        self.assertTrue(n.inicio())
        self.assertFalse(n.inicio())
        self.assertTrue(n.fim())
        self.assertTrue(n.ao_vivo)

    def test_novo_lance_segue_quem_esta_no_presente(self):
        n = Navegador(2)
        n.atualizar_total(3)
        self.assertEqual(n.indice, 2)

    def test_novo_lance_nao_arrasta_quem_revisa(self):
        n = Navegador(3)
        n.voltar()
        n.atualizar_total(4)
        self.assertEqual(n.indice, 1)
        self.assertFalse(n.ao_vivo)


class TestPecasEmMovimento(unittest.TestCase):
    def test_lance_simples(self):
        mov, cap = pecas_em_movimento(chess.Board(), chess.Move.from_uci("e2e4"))
        self.assertEqual(mov, [("P", chess.E2, chess.E4)])
        self.assertIsNone(cap)

    def test_captura(self):
        b = chess.Board("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1")
        mov, cap = pecas_em_movimento(b, chess.Move.from_uci("e4d5"))
        self.assertEqual(cap, ("p", chess.D5))

    def test_roque_move_a_torre(self):
        b = chess.Board("4k3/8/8/8/8/8/8/R3K2R w KQ - 0 1")
        mov, _ = pecas_em_movimento(b, chess.Move.from_uci("e1g1"))
        self.assertIn(("R", chess.H1, chess.F1), mov)
        mov, _ = pecas_em_movimento(b, chess.Move.from_uci("e1c1"))
        self.assertIn(("R", chess.A1, chess.D1), mov)

    def test_en_passant_captura_o_peao_certo(self):
        b = chess.Board("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
        _, cap = pecas_em_movimento(b, chess.Move.from_uci("e5d6"))
        self.assertEqual(cap, ("p", chess.D5))


if __name__ == "__main__":
    unittest.main()
