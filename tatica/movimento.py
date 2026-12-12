"""Quais peças se mexem em um lance (para animar). Não depende de Qt."""
import chess


def pecas_em_movimento(antes: chess.Board, move: chess.Move):
    """Devolve (movimentos, capturada) para o lance jogado a partir de `antes`.

    movimentos: lista de (símbolo, origem, destino); roque e en passant incluídos.
    capturada: (símbolo, casa) da peça que sai do tabuleiro, ou None.
    """
    peca = antes.piece_at(move.from_square)
    movimentos = [(peca.symbol(), move.from_square, move.to_square)]
    capturada = None
    if antes.is_castling(move):
        linha = chess.square_rank(move.from_square)
        if antes.is_kingside_castling(move):
            de, para = chess.square(7, linha), chess.square(5, linha)
        else:
            de, para = chess.square(0, linha), chess.square(3, linha)
        torre = antes.piece_at(de)
        if torre:
            movimentos.append((torre.symbol(), de, para))
    elif antes.is_en_passant(move):
        casa = chess.square(chess.square_file(move.to_square),
                            chess.square_rank(move.from_square))
        capturada = (antes.piece_at(casa).symbol(), casa)
    elif alvo := antes.piece_at(move.to_square):
        capturada = (alvo.symbol(), move.to_square)
    return movimentos, capturada
