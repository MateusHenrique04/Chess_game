"""Lógica de um exercício. Não depende de Qt."""
from dataclasses import dataclass

import chess


@dataclass(frozen=True)
class Puzzle:
    id: str
    fen: str
    moves: tuple[str, ...]  # UCI; o primeiro é o lance do adversário
    rating: int
    themes: tuple[str, ...] = ()


class Sessao:
    """Estado de uma tentativa de resolver um puzzle."""

    def __init__(self, puzzle: Puzzle):
        if len(puzzle.moves) < 2:
            raise ValueError("Puzzle sem solução")
        self.puzzle = puzzle
        self.board = chess.Board(puzzle.fen)
        self.indice = 0
        self.erros = 0
        self.mate_alternativo = False

    @property
    def cor_do_jogador(self) -> chess.Color:
        # Quem resolve é o lado oposto ao que joga na FEN original.
        return not chess.Board(self.puzzle.fen).turn

    @property
    def resolvido(self) -> bool:
        return self.mate_alternativo or self.indice >= len(self.puzzle.moves)

    @property
    def vez_do_jogador(self) -> bool:
        return not self.resolvido and self.board.turn == self.cor_do_jogador

    def jogar_adversario(self) -> chess.Move:
        if self.resolvido or self.vez_do_jogador:
            raise RuntimeError("Não é a vez do adversário")
        move = self.board.parse_uci(self.puzzle.moves[self.indice])
        self.board.push(move)
        self.indice += 1
        return move

    def revelar(self) -> chess.Move:
        """Devolve o melhor lance atual. Conta como erro: a tentativa deixa de ser limpa."""
        if not self.vez_do_jogador:
            raise RuntimeError("Não é a vez do jogador")
        self.erros = max(self.erros, 1)
        return self.board.parse_uci(self.puzzle.moves[self.indice])

    def tentar(self, move: chess.Move) -> bool:
        """Aplica o lance se estiver correto; senão, a posição não muda."""
        if not self.vez_do_jogador or move not in self.board.legal_moves:
            return False
        esperado = self.board.parse_uci(self.puzzle.moves[self.indice])
        self.board.push(move)
        if move != esperado:
            # Como no Lichess, qualquer lance que dê mate é aceito.
            if not self.board.is_checkmate():
                self.board.pop()
                self.erros += 1
                return False
            self.mate_alternativo = True
        self.indice += 1
        return True
