"""Regras de apresentação da trilha. Sem Qt e sem SQL.

Decide o estado visual de cada lição, o texto do cabeçalho e o estado do card
da base do Lichess. Não altera nenhuma regra do currículo: o desbloqueio vem
de `curriculo.liberada`.
"""
from dataclasses import dataclass

from .curriculo import EXERCICIOS, LICOES, liberada

# Estados visuais de uma lição.
CONCLUIDA, ATUAL, ANDAMENTO = "concluida", "atual", "andamento"
DISPONIVEL, BLOQUEADA, SEM_EXERCICIOS = "disponivel", "bloqueada", "sem_exercicios"


@dataclass(frozen=True)
class EstadoLicao:
    estado: str
    destaque: bool = False  # a próxima lição a fazer (uma só na trilha)
    andamento: tuple[int, int] | None = None  # (feitos, total) se houver


def estados_trilha(concluidas: set[str], andamentos: dict[str, tuple[int, int]],
                   contagens: dict[str, int]) -> dict[str, EstadoLicao]:
    """Estado de cada lição. A ordem de decisão é a mesma de antes do redesign:
    concluída, sem exercícios suficientes, bloqueada, em andamento, disponível.
    A primeira lição jogável ainda não concluída vira o destaque."""
    estados, destaque_definido = {}, False
    for licao in LICOES:
        passo = andamentos.get(licao.id)
        if licao.id in concluidas:
            estado = CONCLUIDA
        elif contagens.get(licao.id, 0) < EXERCICIOS:
            estado = SEM_EXERCICIOS
        elif not liberada(licao, concluidas):
            estado = BLOQUEADA
        else:
            estado = ANDAMENTO if passo else DISPONIVEL
        destaque = estado in (ANDAMENTO, DISPONIVEL) and not destaque_definido
        if destaque:
            destaque_definido = True
            if estado == DISPONIVEL:
                estado = ATUAL
        estados[licao.id] = EstadoLicao(estado, destaque, passo)
    return estados


def percentual(andamento: tuple[int, int] | None) -> int:
    if not andamento or andamento[1] <= 0:
        return 0
    feitos, total = andamento
    return round(100 * min(feitos, total) / total)


def plural_dias(dias: int) -> str:
    return f"{dias} dia" if dias == 1 else f"{dias} dias"


def mensagem_inicio(sem_base: bool, trilha_completa: bool, sequencia: int,
                    estudou_hoje: bool) -> str:
    """Texto curto abaixo de "Vamos treinar?", conforme o estado do usuário."""
    if sem_base:
        return "Escolha a base do Lichess para liberar as lições."
    if trilha_completa:
        return "Você concluiu toda a trilha! Revise seus erros para manter a mão afiada."
    if sequencia > 0 and not estudou_hoje:
        return f"Continue hoje para manter sua sequência de {plural_dias(sequencia)}."
    if sequencia > 0:
        return f"Sequência de {plural_dias(sequencia)} garantida hoje. Que tal mais uma lição?"
    return "Resolva um exercício hoje para começar sua sequência."


@dataclass(frozen=True)
class EstadoBase:
    chave: str  # sem_base, incompleta, ok ou erro
    tom: str
    titulo: str
    texto: str
    botao: str
    primario: bool  # o botão é a ação principal da tela


def estado_base(grupos: dict, caminho: str | None, erro: str | None,
                nome_arquivo: str = "") -> EstadoBase:
    """Estado do card "Base Lichess". `erro` é a última falha ao abrir um arquivo."""
    total = sum(len(g) for g in grupos.values())
    if erro:
        resto = " A base anterior continua em uso." if total else ""
        return EstadoBase("erro", "rosa", "Não foi possível abrir a base",
                          f"{erro}{resto} Escolha outro arquivo.",
                          "Escolher outro arquivo", True)
    if not any(grupos.values()):
        return EstadoBase(
            "sem_base", "azul", "Comece por aqui",
            "Escolha o arquivo lichess_db_puzzle (.csv ou .zst) para liberar as lições.",
            "Escolher arquivo", True)
    faltam = [l.nome for l in LICOES if len(grupos.get(l.id, ())) < EXERCICIOS]
    if faltam:
        return EstadoBase(
            "incompleta", "amarelo", "Base incompleta",
            "Sem exercícios suficientes: " + ", ".join(faltam)
            + ". Escolha a base completa para importar de novo.",
            "Escolher base completa", False)
    origem = f" Arquivo: {nome_arquivo}." if nome_arquivo else ""
    return EstadoBase("ok", "verde", "Base importada",
                      f"{total} exercícios prontos.{origem}", "Trocar arquivo", False)
