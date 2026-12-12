"""Regras da revisão espaçada: estados, intervalos e prioridade. Sem Qt e sem SQL.

Fluxo: erro, pulo ou "ver melhor lance" põem o puzzle no nível 1, para hoje. Cada
resolução limpa sobe um nível e adia a próxima revisão; ao chegar em NIVEL_MAXIMO
(com 3 acertos limpos seguidos) o puzzle está dominado e sai da fila.
"""
from dataclasses import dataclass, replace
from datetime import date, timedelta

LIMPO, ERRO, PULO, REVELOU = "limpo", "erro", "pulo", "revelou"

# Dias até a próxima revisão após a 1ª, 2ª, 3ª... resolução limpa.
INTERVALOS = (1, 3, 7, 14, 30, 60)
NIVEL_MAXIMO = 6
LIMPOS_PARA_DOMINAR = 3

NOVO, ATRASADO, HOJE, FUTURO, DOMINADO, SUSPENSO = (
    "novo", "atrasado", "hoje", "futuro", "dominado", "suspenso")

# Temas do Lichess que descrevem a fase ou o tamanho do puzzle, não a tática.
GENERICOS = frozenset({
    "advantage", "crushing", "equality", "short", "long", "veryLong", "oneMove",
    "opening", "middlegame", "endgame", "master", "masterVsMaster", "superGM"})

TEMAS_PT = {
    "fork": "Garfo", "pin": "Cravada", "skewer": "Espeto",
    "hangingPiece": "Peça indefesa", "discoveredAttack": "Ataque descoberto",
    "xRayAttack": "Raio X", "doubleCheck": "Xeque duplo", "sacrifice": "Sacrifício",
    "attraction": "Atração", "capturingDefender": "Remoção do defensor",
    "deflection": "Desvio", "interference": "Interferência", "clearance": "Liberação",
    "intermezzo": "Lance intermediário", "quietMove": "Lance quieto",
    "trappedPiece": "Peça presa", "zugzwang": "Zugzwang", "defensiveMove": "Defesa",
    "exposedKing": "Rei exposto", "kingsideAttack": "Ataque no lado do rei",
    "queensideAttack": "Ataque no lado da dama", "advancedPawn": "Peão avançado",
    "promotion": "Promoção", "underPromotion": "Subpromoção", "enPassant": "En passant",
    "castling": "Roque", "mate": "Mate", "mateIn1": "Mate em 1", "mateIn2": "Mate em 2",
    "mateIn3": "Mate em 3", "mateIn4": "Mate em 4", "mateIn5": "Mate em 5",
    "backRankMate": "Mate da última fileira", "smotheredMate": "Mate sufocado",
    "anastasiaMate": "Mate de Anastácia", "arabianMate": "Mate árabe",
    "bodenMate": "Mate de Boden", "doubleBishopMate": "Mate dos dois bispos",
    "dovetailMate": "Mate rabo de andorinha", "hookMate": "Mate do gancho",
    "attackingF2F7": "Ataque em f2/f7", "pawnEndgame": "Final de peões",
    "rookEndgame": "Final de torres", "bishopEndgame": "Final de bispos",
    "knightEndgame": "Final de cavalos", "queenEndgame": "Final de damas",
    "queenRookEndgame": "Final de dama e torre",
}


def temas_taticos(temas) -> list[str]:
    """Temas úteis para mostrar ou filtrar (sem vazios nem genéricos)."""
    return [t for t in temas if t and t not in GENERICOS]


def nome_tema(tema: str) -> str:
    return TEMAS_PT.get(tema, tema)


@dataclass(frozen=True)
class FiltroRevisao:
    """O que o usuário escolheu para a sessão. `faixa`: "qualquer" ou "atual" (±200)."""
    tema: str | None = None
    faixa: str = "qualquer"
    ordem: str = "fracos"        # "fracos" ou "atrasados"
    limite: int = 10
    antecipar: bool = False      # inclui revisões futuras depois das da fila


LARGURA_FAIXA = 200
SEGUNDOS_POR_PUZZLE = 30


def minutos_estimados(quantidade: int) -> int:
    return max(1, round(quantidade * SEGUNDOS_POR_PUZZLE / 60))


def faixa_de_rating(filtro: FiltroRevisao, rating_foco: int | None):
    """(rating_min, rating_max) pedido pelo filtro; (None, None) se não restringe."""
    if filtro.faixa != "atual" or rating_foco is None:
        return None, None
    return rating_foco - LARGURA_FAIXA, rating_foco + LARGURA_FAIXA


@dataclass(frozen=True)
class EstadoRevisao:
    puzzle_id: str
    rating: int = 0
    temas: tuple[str, ...] = ()
    nivel: int = 1
    intervalo_dias: int = 0
    proxima_em: date | None = None
    ultima_revisao: date | None = None
    acertos: int = 0
    erros: int = 0
    pulos: int = 0
    suspenso: bool = False
    acertos_seguidos: int = 0
    erros_seguidos: int = 0
    ultimo_resultado: str = ""
    atualizada_em: str = ""   # quando a última tentativa foi registrada (desempate)


def resultado_da_tentativa(resolvido: bool, erros: int, pulou: bool = False,
                           revelou_lance: bool = False) -> str | None:
    """Classifica o fim de uma tentativa; None se ainda não há o que registrar."""
    if pulou:
        return PULO
    if revelou_lance:
        return REVELOU
    if erros > 0:
        return ERRO
    return LIMPO if resolvido else None


def atraso_em_dias(estado: EstadoRevisao, hoje: date) -> int:
    return max(0, (hoje - estado.proxima_em).days) if estado.proxima_em else 0


def classificar(estado: EstadoRevisao, hoje: date) -> str:
    if estado.suspenso:
        return SUSPENSO
    if estado.nivel >= NIVEL_MAXIMO and estado.acertos_seguidos >= LIMPOS_PARA_DOMINAR:
        return DOMINADO
    if estado.nivel <= 1 and estado.acertos == 0:
        return NOVO
    if estado.proxima_em is None or estado.proxima_em < hoje:
        return ATRASADO
    return HOJE if estado.proxima_em == hoje else FUTURO


def vence(estado: EstadoRevisao, hoje: date) -> bool:
    """Está na fila de hoje: novo, atrasado ou com a data chegada."""
    return classificar(estado, hoje) in (NOVO, ATRASADO, HOJE)


def proximo_estado(atual: EstadoRevisao | None, resultado: str, hoje: date,
                   puzzle_id: str = "") -> EstadoRevisao | None:
    """Novo estado depois de UMA tentativa. None = nada a registrar (limpo sem histórico)."""
    if atual is None:
        if resultado == LIMPO:
            return None  # só entra na revisão quem errou, pulou ou espiou
        atual = EstadoRevisao(puzzle_id, nivel=0)
    if atual.suspenso:
        return atual
    if resultado == LIMPO:
        return _limpo(atual, hoje)
    nivel = max(1, atual.nivel - 1) if resultado == REVELOU and atual.nivel else 1
    return replace(
        atual, nivel=nivel, intervalo_dias=0, proxima_em=hoje,
        erros=atual.erros + 1, pulos=atual.pulos + (resultado == PULO),
        erros_seguidos=atual.erros_seguidos + 1, acertos_seguidos=0,
        ultimo_resultado=resultado)


def _limpo(atual: EstadoRevisao, hoje: date) -> EstadoRevisao:
    base = replace(atual, acertos=atual.acertos + 1,
                   acertos_seguidos=atual.acertos_seguidos + 1, erros_seguidos=0,
                   ultimo_resultado=LIMPO, ultima_revisao=hoje)
    if atual.proxima_em is not None and atual.proxima_em > hoje:
        # Antecipada: conta o acerto, mas nunca encurta o intervalo já decidido.
        return base
    nivel = min(atual.nivel + 1, NIVEL_MAXIMO)
    intervalo = INTERVALOS[min(max(nivel - 2, 0), len(INTERVALOS) - 1)]
    return replace(base, nivel=nivel, intervalo_dias=intervalo,
                   proxima_em=hoje + timedelta(days=intervalo))


def pontuacao(estado: EstadoRevisao, hoje: date, rating_foco: int | None = None) -> float:
    atraso = atraso_em_dias(estado, hoje)
    pts = atraso * 100 + (500 if atraso > 0 else 0)
    pts += estado.erros * 30 + estado.erros_seguidos * 80 - estado.acertos_seguidos * 40
    if classificar(estado, hoje) == NOVO:
        pts += 250
    if estado.ultimo_resultado == PULO:
        pts += 100
    if rating_foco is not None:
        pts -= abs(estado.rating - rating_foco) / 20
    return pts


def ordenar(estados, hoje: date, rating_foco: int | None = None,
            ordem: str = "fracos") -> list[EstadoRevisao]:
    """Determinística, sem sorteio. Empate: tentativa mais antiga, depois o id.

    ordem "fracos": maior pontuação primeiro; "atrasados": maior atraso primeiro.
    """
    def chave(e):
        pts = pontuacao(e, hoje, rating_foco)
        primeiro = (-atraso_em_dias(e, hoje), -pts) if ordem == "atrasados" else (-pts,)
        return (*primeiro, e.atualizada_em, e.puzzle_id)
    return sorted(estados, key=chave)


def filtrar(estados, tema: str | None = None, rating_min: int | None = None,
            rating_max: int | None = None):
    return [e for e in estados
            if (tema is None or tema in e.temas)
            and (rating_min is None or e.rating >= rating_min)
            and (rating_max is None or e.rating <= rating_max)]


def contar(estados, hoje: date) -> dict[str, int]:
    """{estado: quantidade} para todos os estados."""
    total = dict.fromkeys((NOVO, ATRASADO, HOJE, FUTURO, DOMINADO, SUSPENSO), 0)
    for e in estados:
        total[classificar(e, hoje)] += 1
    return total


def proxima_data(estados, hoje: date) -> date | None:
    """Menor data futura entre os puzzles que ainda vão voltar."""
    datas = [e.proxima_em for e in estados
             if classificar(e, hoje) == FUTURO and e.proxima_em]
    return min(datas) if datas else None


def descrever_data(dia: date | None, hoje: date) -> str:
    if dia is None:
        return "—"
    dias = (dia - hoje).days
    if dias <= 0:
        return "Hoje"
    if dias == 1:
        return "Amanhã"
    return f"Em {dias} dias ({dia.strftime('%d/%m')})"


def motivo(estado: EstadoRevisao, hoje: date) -> str:
    """Por que este puzzle está na frente da fila (texto curto)."""
    situacao = classificar(estado, hoje)
    if situacao == NOVO:
        return {PULO: "Você pulou este exercício.",
                REVELOU: "Você precisou ver o melhor lance."}.get(
                    estado.ultimo_resultado, "Você errou este exercício.")
    if situacao == ATRASADO:
        dias = atraso_em_dias(estado, hoje)
        return f"Atrasado há {dias} dia(s)." if dias else "Revisão pendente."
    if estado.erros_seguidos:
        return f"Errou {estado.erros_seguidos} vez(es) seguida(s)."
    return "Revisão de hoje."


def resumo_da_sessao(estados, hoje: date) -> list[str]:
    """Quando os puzzles da sessão voltam. Só os que ainda estão na rotina."""
    contagem: dict[int, int] = {}
    dominados = 0
    for e in estados:
        if classificar(e, hoje) == DOMINADO:
            dominados += 1
        elif e.proxima_em is not None:
            dias = max(0, (e.proxima_em - hoje).days)
            contagem[dias] = contagem.get(dias, 0) + 1
    linhas = []
    for dias in sorted(contagem):
        quando = ("Ainda hoje" if dias == 0 else "Amanhã" if dias == 1
                  else f"Em {dias} dias")
        linhas.append(f"{quando}: {contagem[dias]} puzzle(s)")
    if dominados:
        linhas.append(f"Dominados: {dominados} puzzle(s)")
    return linhas
