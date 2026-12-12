"""Decide o estado visual de cada lição e os textos da tela inicial.

Só apresentação: usa as regras de `curriculo` sem alterá-las. Sem Qt e sem SQL.
"""
from dataclasses import dataclass

from .curriculo import DESCRICOES, EXERCICIOS, liberada  # noqa: F401

CONCLUIDA, ATUAL, DISPONIVEL = "concluida", "atual", "disponivel"
ANDAMENTO, BLOQUEADA, SEM_EXERCICIOS = "andamento", "bloqueada", "sem_exercicios"


@dataclass(frozen=True)
class EstadoLicao:
    estado: str          # um dos estados acima
    clicavel: bool       # mesma regra de antes: liberada e com exercícios
    percentual: int | None = None   # só quando há andamento salvo

    @property
    def texto(self) -> str:
        return {CONCLUIDA: "Concluída", ATUAL: "Continuar", DISPONIVEL: "Disponível",
                ANDAMENTO: "Em andamento", BLOQUEADA: "Bloqueada",
                SEM_EXERCICIOS: "Sem exercícios suficientes"}[self.estado]


def estados_das_licoes(licoes, concluidas, andamentos, contagens) -> dict[str, EstadoLicao]:
    """{licao_id: EstadoLicao}.

    `andamentos`: {id: (feitos, total)}; `contagens`: {id: exercícios na base}.
    A lição "atual" é a primeira, na ordem da trilha, que pode ser feita agora
    e ainda não foi concluída.
    """
    resultado, atual_definida = {}, False
    for licao in licoes:
        suficientes = contagens.get(licao.id, 0) >= EXERCICIOS
        livre = liberada(licao, concluidas)
        clicavel = livre and suficientes
        pct = None
        if licao.id in andamentos:
            feitos, total = andamentos[licao.id]
            pct = min(100, feitos * 100 // total) if total else 0
        if licao.id in concluidas:
            estado = CONCLUIDA
        elif not suficientes:
            estado = SEM_EXERCICIOS
        elif not livre:
            estado = BLOQUEADA
        elif not atual_definida:
            estado, atual_definida = ATUAL, True
        else:
            estado = ANDAMENTO if pct is not None else DISPONIVEL
        resultado[licao.id] = EstadoLicao(estado, clicavel, pct)
    return resultado


def mensagem_inicial(tem_base: bool, dias: int) -> str:
    """Texto curto sob "Vamos treinar?" conforme o estado do usuário."""
    if not tem_base:
        return "Escolha a base de puzzles do Lichess para começar."
    if dias > 0:
        return f"Continue hoje para manter sua sequência de {dias} dia(s)."
    return "Resolva uma lição hoje para começar sua sequência."


def texto_base(tem_base: bool, total: int, faltam: list[str],
               erro: str | None = None) -> tuple[str, str]:
    """(texto, tom) do card Base Lichess. `erro`: falha ao abrir o arquivo."""
    if erro:
        return (f"Não foi possível abrir a base: {erro}. "
                "Escolha outro arquivo (.csv ou .csv.zst) do Lichess."), "rosa"
    if not tem_base:
        return "Nenhuma base escolhida. Escolha o arquivo lichess_db_puzzle.", "azul"
    if faltam:
        nomes = ", ".join(faltam[:3]) + (f" e mais {len(faltam) - 3}" if len(faltam) > 3 else "")
        return ("Sem exercícios suficientes: " + nomes
                + ". Escolha a base completa para importar de novo."), "amarelo"
    return f"Base pronta com {total} exercícios.", "verde"
