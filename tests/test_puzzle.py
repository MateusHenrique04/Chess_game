import unittest
from pathlib import Path

import chess

from tatica.importador import carregar
from tatica.puzzle import Puzzle, Sessao

BASE = Path(__file__).parent.parent / "dados" / "exemplo.csv"


class TestPuzzle(unittest.TestCase):
    def test_exemplos_podem_ser_resolvidos(self):
        for puzzle in carregar(BASE):
            s = Sessao(puzzle)
            while not s.resolvido:
                if s.vez_do_jogador:
                    self.assertTrue(s.tentar(chess.Move.from_uci(puzzle.moves[s.indice])))
                else:
                    s.jogar_adversario()

    def test_lance_errado_nao_altera_posicao(self):
        s = Sessao(carregar(BASE)[0])
        s.jogar_adversario()
        antes = s.board.fen()
        errado = next(m for m in s.board.legal_moves if m.uci() != s.puzzle.moves[1])
        if not s.tentar(errado):
            self.assertEqual(antes, s.board.fen())
            self.assertEqual(1, s.erros)

    def test_mate_alternativo_e_aceito(self):
        s = Sessao(Puzzle("x", "7k/5ppp/8/8/8/8/8/RR4K1 b - - 0 1", ("h8g8", "a1a8"), 600))
        s.jogar_adversario()
        self.assertTrue(s.tentar(chess.Move.from_uci("b1b8")))
        self.assertTrue(s.resolvido)

    def test_revelar_devolve_o_lance_certo_e_conta_como_erro(self):
        s = Sessao(carregar(BASE)[0])
        with self.assertRaises(RuntimeError):  # ainda é a vez do adversário
            s.revelar()
        s.jogar_adversario()
        antes = s.board.fen()
        self.assertEqual(s.puzzle.moves[1], s.revelar().uci())
        self.assertEqual(antes, s.board.fen())  # só mostra, não joga
        self.assertEqual(1, s.erros)
        self.assertTrue(s.tentar(chess.Move.from_uci(s.puzzle.moves[1])))
        self.assertEqual(1, s.erros)  # revelar não acumula erros


if __name__ == "__main__":
    unittest.main()
