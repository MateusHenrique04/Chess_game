"""Trilha, lições e regras de desbloqueio. Sem Qt e sem SQL."""
from dataclasses import dataclass

EXERCICIOS = 10
MINIMO = 8  # 80%


@dataclass(frozen=True)
class Licao:
    id: str  # vai para o banco: não renomear
    nome: str
    tema: str | None  # tema da base do Lichess; None = qualquer tema (mistura)
    explicacao: str
    rating_min: int = 600
    rating_max: int = 1000


# A trilha é ordenada por dificuldade, não por tema: o rating sobe de lição em lição
# e os temas vêm misturados, então o aluno precisa descobrir o padrão sozinho.
RATING_INICIAL, RATING_FINAL = 600, 2400
LARGURA_UNIDADE = 200        # pontos de rating por unidade
LICOES_POR_UNIDADE = 5       # cada lição cobre LARGURA_UNIDADE / LICOES_POR_UNIDADE pontos


def _gerar_trilha() -> dict[str, tuple[Licao, ...]]:
    unidades = {}
    passo = LARGURA_UNIDADE // LICOES_POR_UNIDADE
    for n, inicio in enumerate(range(RATING_INICIAL, RATING_FINAL, LARGURA_UNIDADE), 1):
        licoes = []
        for k in range(LICOES_POR_UNIDADE):
            a = inicio + k * passo
            b = inicio + LARGURA_UNIDADE if k == LICOES_POR_UNIDADE - 1 else a + passo
            licoes.append(Licao(
                f"r{a:04d}-{b:04d}", f"Rating {a}–{b}", None,
                f"Exercícios variados de rating {a} a {b}. O tema não é informado: "
                "identifique o padrão tático você mesmo.", a, b))
        unidades[f"Unidade {n}: rating {inicio}–{inicio + LARGURA_UNIDADE}"] = tuple(licoes)
    return unidades


UNIDADES = _gerar_trilha()
LICOES = tuple(licao for unidade in UNIDADES.values() for licao in unidade)
DESCRICOES = {nome: f"Puzzles de rating {l[0].rating_min} a {l[-1].rating_max}, "
                    "do mais fácil ao mais difícil."
              for nome, l in UNIDADES.items()}


def liberada(licao: Licao, concluidas: set[str]) -> bool:
    """A primeira é livre; as demais exigem a anterior concluída."""
    i = LICOES.index(licao)
    return i == 0 or LICOES[i - 1].id in concluidas


def aprovado(acertos: int) -> bool:
    return acertos >= MINIMO
