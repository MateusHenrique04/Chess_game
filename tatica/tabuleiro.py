"""Desenho e cliques do tabuleiro. Não decide se o lance está certo."""
import chess
import chess.svg
from PySide6.QtCore import QByteArray, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QInputDialog, QWidget


class Tabuleiro(QWidget):
    lance = Signal(object)  # chess.Move legal escolhido pelo usuário

    def __init__(self):
        super().__init__()
        self.setMinimumSize(400, 400)
        self.board = chess.Board()
        self.orientacao = chess.WHITE
        self.ultimo = None
        self.selecionada = None
        self.ativo = False
        self._pecas = {
            s: QSvgRenderer(QByteArray(chess.svg.piece(chess.Piece.from_symbol(s)).encode()))
            for s in "PNBRQKpnbrqk"
        }

    def mostrar(self, board, ultimo=None, ativo=False):
        self.board, self.ultimo, self.ativo = board, ultimo, ativo
        self.selecionada = None
        self.update()

    def _geometria(self):
        lado = min(self.width(), self.height()) / 8
        return lado, (self.width() - 8 * lado) / 2, (self.height() - 8 * lado) / 2

    def _retangulo(self, casa):
        lado, x0, y0 = self._geometria()
        col, lin = chess.square_file(casa), 7 - chess.square_rank(casa)
        if self.orientacao == chess.BLACK:
            col, lin = 7 - col, 7 - lin
        return QRectF(x0 + col * lado, y0 + lin * lado, lado, lado)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        destinos = {m.to_square for m in self.board.legal_moves
                    if m.from_square == self.selecionada}
        for casa in chess.SQUARES:
            r = self._retangulo(casa)
            clara = (chess.square_file(casa) + chess.square_rank(casa)) % 2
            p.fillRect(r, QColor("#C9D1C5" if clara else "#6F8A78"))
            if self.ultimo and casa in (self.ultimo.from_square, self.ultimo.to_square):
                p.fillRect(r, QColor(222, 196, 90, 110))
            if casa == self.selecionada:
                p.fillRect(r, QColor(222, 196, 90, 180))
            if peca := self.board.piece_at(casa):
                self._pecas[peca.symbol()].render(p, r)
            if casa in destinos:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(32, 35, 34, 110))
                p.drawEllipse(r.center(), r.width() * 0.13, r.width() * 0.13)

    def mousePressEvent(self, evento):
        if not self.ativo or evento.button() != Qt.LeftButton:
            return
        casa = next((c for c in chess.SQUARES
                     if self._retangulo(c).contains(evento.position())), None)
        if casa is None:
            return
        candidatos = [m for m in self.board.legal_moves
                      if m.from_square == self.selecionada and m.to_square == casa]
        if not candidatos:
            peca = self.board.piece_at(casa)
            self.selecionada = casa if peca and peca.color == self.board.turn else None
            self.update()
            return
        move = candidatos[0]
        if move.promotion:
            opcoes = {"Dama": chess.QUEEN, "Torre": chess.ROOK,
                      "Bispo": chess.BISHOP, "Cavalo": chess.KNIGHT}
            nome, ok = QInputDialog.getItem(self, "Promoção", "Promover para:",
                                            list(opcoes), 0, False)
            if not ok:
                return
            move = chess.Move(move.from_square, casa, promotion=opcoes[nome])
        self.selecionada = None
        self.update()
        self.lance.emit(move)
