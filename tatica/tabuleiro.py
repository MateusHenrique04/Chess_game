"""Desenho e cliques do tabuleiro. Não decide se o lance está certo."""
import math

import chess
import chess.svg
from PySide6.QtCore import (QByteArray, QEasingCurve, QPointF, QRectF, Qt, QTimer,
                            QVariantAnimation, Signal)
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QInputDialog, QWidget

from .movimento import pecas_em_movimento


CLARA, ESCURA = QColor("#EEF1FA"), QColor("#7088CC")  # casas
ULTIMO = QColor(255, 200, 87, 150)    # amarelo suave: última jogada
SELECAO = QColor(255, 200, 87, 210)
ERRO = QColor(255, 107, 138, 190)     # rosa
DICA = QColor(53, 201, 138, 140)      # verde
DESTINO = QColor(36, 50, 74, 120)
MARGEM, RAIO = 10, 18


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
        self.erro = None  # lance errado destacado por instantes
        self.dica = None  # melhor lance mostrado como seta
        # Animação: peças que deslizam, peça capturada ainda visível e casas
        # cujas peças reais não são desenhadas enquanto a animação roda.
        self._movendo = []       # [(símbolo, origem, destino)]
        self._fantasma = None    # (símbolo, casa)
        self._ocultas = set()
        self._ida_volta = False  # lance errado: vai até a casa clicada e volta
        self._progresso = 1.0
        self._curva = QEasingCurve(QEasingCurve.OutCubic)
        self._animacao = QVariantAnimation(self, startValue=0.0, endValue=1.0)
        self._animacao.valueChanged.connect(self._passo_animacao)
        self._animacao.finished.connect(self._parar_animacao)
        self._pecas = {
            s: QSvgRenderer(QByteArray(chess.svg.piece(chess.Piece.from_symbol(s)).encode()))
            for s in "PNBRQKpnbrqk"
        }

    def mostrar(self, board, ultimo=None, ativo=False, animar=True, desfazendo=None):
        """Exibe a posição. `ultimo` é destacado e, se for o último lance de `board`,
        a peça desliza até o destino. `desfazendo` anima um lance voltando atrás."""
        self.board, self.ultimo, self.ativo = board, ultimo, ativo
        self.selecionada, self.erro, self.dica = None, None, None
        self._parar_animacao()
        if animar and desfazendo is not None:
            movimentos, _ = pecas_em_movimento(board, desfazendo)
            self._animar([(s, d, o) for s, o, d in movimentos], None, False)
        elif animar and ultimo is not None and board.move_stack and board.peek() == ultimo:
            antes = board.copy()
            antes.pop()
            movimentos, capturada = pecas_em_movimento(antes, ultimo)
            self._animar(movimentos, capturada, False)
        self.update()

    def _animar(self, movimentos, capturada, ida_volta):
        self._movendo, self._fantasma, self._ida_volta = movimentos, capturada, ida_volta
        # Ida e volta oculta a casa de repouso; o resto, o destino final.
        self._ocultas = {o if ida_volta else d for _, o, d in movimentos}
        distancia = max(max(abs(chess.square_file(o) - chess.square_file(d)),
                            abs(chess.square_rank(o) - chess.square_rank(d)))
                        for _, o, d in movimentos)
        duracao = 120 + 30 * distancia          # lances longos levam um pouco mais
        self._curva.setType(QEasingCurve.InOutQuad if ida_volta else QEasingCurve.OutCubic)
        self._animacao.setDuration(duracao * (2 if ida_volta else 1))
        self._progresso = 0.0
        self._animacao.start()

    def _passo_animacao(self, valor):
        self._progresso = float(valor)
        self.update()

    def _parar_animacao(self):
        self._animacao.stop()
        self._movendo, self._fantasma, self._ocultas = [], None, set()
        self._ida_volta, self._progresso = False, 1.0
        self.update()

    def _fator(self):
        t = self._progresso
        if self._ida_volta:
            t = 1 - abs(2 * t - 1)
        return self._curva.valueForProgress(t)

    def marcar_erro(self, move):
        """A peça vai até a casa clicada e volta; as casas ficam vermelhas por instantes."""
        self.erro = move
        peca = self.board.piece_at(move.from_square)
        if peca:
            self._parar_animacao()
            self._animar([(peca.symbol(), move.from_square, move.to_square)], None, True)
        self.update()
        QTimer.singleShot(900, self._limpar_erro)

    def _limpar_erro(self):
        self.erro = None
        self.update()

    def mostrar_dica(self, move):
        self.dica, self.erro = move, None
        self.update()

    def _seta(self, p, move):
        lado = self._geometria()[0]
        a = self._retangulo(move.from_square).center()
        b = self._retangulo(move.to_square).center()
        dx, dy = b.x() - a.x(), b.y() - a.y()
        comprimento = math.hypot(dx, dy)
        if not comprimento:
            return
        ux, uy = dx / comprimento, dy / comprimento
        base = QPointF(b.x() - ux * lado * 0.3, b.y() - uy * lado * 0.3)
        cor = QColor(40, 120, 70, 220)
        p.setPen(QPen(cor, lado * 0.12, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(a, base)
        p.setPen(Qt.NoPen)
        p.setBrush(cor)
        lx, ly = -uy * lado * 0.2, ux * lado * 0.2
        p.drawPolygon(QPolygonF([b, QPointF(base.x() + lx, base.y() + ly),
                                 QPointF(base.x() - lx, base.y() - ly)]))

    def _geometria(self):
        lado = (min(self.width(), self.height()) - 2 * MARGEM) / 8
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
        lado, x0, y0 = self._geometria()
        area = QRectF(x0, y0, 8 * lado, 8 * lado)
        # Sombra leve atrás do tabuleiro.
        p.setPen(Qt.NoPen)
        for i, alfa in enumerate((14, 10, 6)):
            p.setBrush(QColor(36, 50, 74, alfa))
            p.drawRoundedRect(area.adjusted(-i * 2, -i * 2 + 3, i * 2, i * 2 + 3),
                              RAIO + i, RAIO + i)
        recorte = QPainterPath()
        recorte.addRoundedRect(area, RAIO, RAIO)
        p.save()
        p.setClipPath(recorte)
        destinos = {m.to_square for m in self.board.legal_moves
                    if m.from_square == self.selecionada}
        for casa in chess.SQUARES:
            r = self._retangulo(casa)
            clara = (chess.square_file(casa) + chess.square_rank(casa)) % 2
            p.fillRect(r, CLARA if clara else ESCURA)
            if self.ultimo and casa in (self.ultimo.from_square, self.ultimo.to_square):
                p.fillRect(r, ULTIMO)
            if casa == self.selecionada:
                p.fillRect(r, SELECAO)
            if self.erro and casa in (self.erro.from_square, self.erro.to_square):
                p.fillRect(r, ERRO)
            if self.dica and casa in (self.dica.from_square, self.dica.to_square):
                p.fillRect(r, DICA)
        for casa in chess.SQUARES:
            r = self._retangulo(casa)
            if (peca := self.board.piece_at(casa)) and casa not in self._ocultas:
                self._pecas[peca.symbol()].render(p, r)
            if casa in destinos:
                if self.board.piece_at(casa):  # captura: anel em vez de ponto
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(DESTINO, lado * 0.07))
                    p.drawEllipse(r.center(), lado * 0.42, lado * 0.42)
                else:
                    p.setPen(Qt.NoPen)
                    p.setBrush(DESTINO)
                    p.drawEllipse(r.center(), lado * 0.15, lado * 0.15)
        if self._fantasma:  # peça capturada fica sob a que chega
            simbolo, casa = self._fantasma
            self._pecas[simbolo].render(p, self._retangulo(casa))
        f = self._fator()
        for simbolo, de, para in self._movendo:
            origem, destino = self._retangulo(de), self._retangulo(para)
            r = origem.translated((destino.x() - origem.x()) * f,
                                  (destino.y() - origem.y()) * f)
            self._pecas[simbolo].render(p, r)
        p.restore()
        if self.dica:
            self._seta(p, self.dica)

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
