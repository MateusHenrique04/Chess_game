"""Rever os lances já jogados (setas do teclado). Não depende de Qt."""
import chess


def posicoes(board: chess.Board) -> list[chess.Board]:
    """Todas as posições da partida: [0] é a inicial, [-1] é a atual."""
    atual = board.root()
    lista = [atual.copy()]
    for move in board.move_stack:
        atual.push(move)
        lista.append(atual.copy())
    return lista


class Navegador:
    """Qual posição está sendo exibida. `ao_vivo` = a última (a que se joga)."""

    def __init__(self, total: int = 1):
        self.total = max(1, total)
        self.indice = self.total - 1

    @property
    def ao_vivo(self) -> bool:
        return self.indice == self.total - 1

    def atualizar_total(self, total: int):
        """A partida ganhou lances: quem olhava o presente continua nele."""
        acompanhava = self.ao_vivo
        self.total = max(1, total)
        self.indice = self.total - 1 if acompanhava else min(self.indice, self.total - 1)

    def _ir(self, novo: int) -> bool:
        novo = max(0, min(self.total - 1, novo))
        mudou = novo != self.indice
        self.indice = novo
        return mudou

    def voltar(self) -> bool:
        return self._ir(self.indice - 1)

    def avancar(self) -> bool:
        return self._ir(self.indice + 1)

    def inicio(self) -> bool:
        return self._ir(0)

    def fim(self) -> bool:
        return self._ir(self.total - 1)
