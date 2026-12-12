"""XP, níveis, sequência de dias e conquistas. Sem Qt e sem SQL."""
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

from .curriculo import LICOES, UNIDADES

XP_PERFEITO, XP_COM_ERRO, XP_LICAO = 10, 4, 50


def _limiar(nivel: int) -> int:
    """XP total em que o nível começa: 0, 100, 300, 600, 1000..."""
    return 50 * nivel * (nivel - 1)


def progresso_nivel(xp: int) -> tuple[int, int, int]:
    """(nível, XP dentro do nível, XP que o nível exige)."""
    nivel = 1
    while xp >= _limiar(nivel + 1):
        nivel += 1
    return nivel, xp - _limiar(nivel), _limiar(nivel + 1) - _limiar(nivel)


def sequencia(dias: set[date], hoje: date) -> int:
    """Dias seguidos estudados; não zera enquanto hoje ainda não acabou."""
    dia = hoje if hoje in dias else hoje - timedelta(days=1)
    total = 0
    while dia in dias:
        total += 1
        dia -= timedelta(days=1)
    return total


@dataclass(frozen=True)
class Estatisticas:
    resolvidas: int
    sem_erro: int
    licoes: int
    unidades: int
    sequencia: int


@dataclass(frozen=True)
class Conquista:
    id: str  # vai para o banco: não renomear
    nome: str
    descricao: str
    regra: Callable[[Estatisticas], bool]


CONQUISTAS = (
    Conquista("primeiro-acerto", "Primeiro passo", "Resolva um exercício.",
              lambda e: e.resolvidas >= 1),
    Conquista("dez-sem-erro", "Mira afiada", "Resolva 10 exercícios sem errar.",
              lambda e: e.sem_erro >= 10),
    Conquista("primeira-licao", "Lição cumprida", "Conclua uma lição.",
              lambda e: e.licoes >= 1),
    Conquista("primeira-unidade", "Unidade completa", "Conclua todas as lições de uma unidade.",
              lambda e: e.unidades >= 1),
    Conquista("sequencia-3", "Constância", "Estude 3 dias seguidos.",
              lambda e: e.sequencia >= 3),
    Conquista("sequencia-7", "Semana inteira", "Estude 7 dias seguidos.",
              lambda e: e.sequencia >= 7),
)


def novas(estatisticas: Estatisticas, obtidas: set[str]) -> list[Conquista]:
    return [c for c in CONQUISTAS if c.id not in obtidas and c.regra(estatisticas)]


def coletar(banco, hoje: date) -> Estatisticas:
    _, resolvidas, sem_erro = banco.resumo()
    concluidas = banco.licoes_concluidas()
    unidades = sum(all(l.id in concluidas for l in ls) for ls in UNIDADES.values())
    feitas = sum(l.id in concluidas for l in LICOES)  # ignora ids de trilhas antigas
    return Estatisticas(resolvidas, sem_erro, feitas, unidades,
                        sequencia(banco.dias_estudados(), hoje))
