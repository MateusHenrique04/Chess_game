"""Trilha, lições e regras de desbloqueio. Sem Qt e sem SQL."""
from dataclasses import dataclass

EXERCICIOS = 10
MINIMO = 8  # 80%


@dataclass(frozen=True)
class Licao:
    id: str  # vai para o banco: não renomear
    nome: str
    tema: str  # nome do tema na base do Lichess
    explicacao: str
    rating_min: int = 600
    rating_max: int = 1000


UNIDADES = {
    "Unidade 1: Fundamentos táticos": (
        Licao("u1-indefesas", "Peças indefesas", "hangingPiece",
              "Procure peças sem defesa, ou com menos defensores que atacantes."),
        Licao("u1-garfo", "Garfos", "fork",
              "Uma peça ameaça dois ou mais alvos ao mesmo tempo."),
        Licao("u1-cravada", "Cravadas", "pin",
              "Uma peça não pode ou não deve sair: atrás dela há algo mais valioso."),
        Licao("u1-espeto", "Espetos", "skewer",
              "Ataque a peça valiosa; quando ela sair, capture a que estava atrás."),
    ),
    "Unidade 2: Combinações": (
        Licao("u2-descoberto", "Ataque descoberto", "discoveredAttack",
              "Ao mover uma peça, você libera o ataque de outra que estava atrás.",
              800, 1200),
        Licao("u2-raio-x", "Raio X", "xRayAttack",
              "Ataque ou defesa através de uma peça adversária, ao longo de uma linha.",
              800, 1200),
        Licao("u2-xeque-duplo", "Xeque duplo", "doubleCheck",
              "Duas peças dão xeque ao mesmo tempo: o rei é obrigado a mover.",
              800, 1300),
    ),
    "Unidade 3: Sacrifícios": (
        Licao("u3-sacrificio", "Sacrifícios táticos", "sacrifice",
              "Entregar material agora para ganhar mais depois, de forma forçada.",
              900, 1300),
        Licao("u3-atracao", "Atração", "attraction",
              "Force uma peça adversária a ir para uma casa onde sofrerá o golpe seguinte.",
              900, 1300),
        Licao("u3-defensor", "Remoção do defensor", "capturingDefender",
              "Capture ou afaste o defensor para que a peça defendida caia.",
              900, 1300),
    ),
    "Unidade 4: Xeque-mate": (
        Licao("u4-mate1", "Mate em 1", "mateIn1",
              "Encontre o lance que dá xeque-mate imediatamente."),
        Licao("u4-mate2", "Mate em 2", "mateIn2",
              "Mate em dois lances: o primeiro costuma ser forçante.", 800, 1200),
        Licao("u4-mate3", "Mate em 3", "mateIn3",
              "Calcule a sequência forçada até o mate em três lances.", 1000, 1500),
    ),
}
LICOES = tuple(licao for unidade in UNIDADES.values() for licao in unidade)


def liberada(licao: Licao, concluidas: set[str]) -> bool:
    """A primeira é livre; as demais exigem a anterior concluída."""
    i = LICOES.index(licao)
    return i == 0 or LICOES[i - 1].id in concluidas


def aprovado(acertos: int) -> bool:
    return acertos >= MINIMO
