"""Leitura da base do Lichess (.csv ou .csv.zst), sem carregar tudo na memória."""
import csv
import hashlib
import io
import json
import random
from pathlib import Path

from .puzzle import Puzzle

LIMITE_POR_LICAO = 1000  # puzzles guardados por lição (cada lição sorteia 10 deles)


def _abrir(caminho: Path):
    if caminho.suffix != ".zst":
        return caminho.open(encoding="utf-8", newline="")
    import zstandard

    fluxo = zstandard.ZstdDecompressor().stream_reader(caminho.open("rb"), closefd=True)
    return io.TextIOWrapper(fluxo, encoding="utf-8", newline="")


def carregar(caminho, rating_min=600, rating_max=2000, limite=2000) -> list[Puzzle]:
    """Pega os primeiros `limite` puzzles na faixa de rating e embaralha."""
    puzzles = []
    with _abrir(Path(caminho)) as arquivo:
        for linha in csv.DictReader(arquivo):
            if not rating_min <= int(linha["Rating"]) <= rating_max:
                continue
            puzzles.append(Puzzle(
                linha["PuzzleId"], linha["FEN"], tuple(linha["Moves"].split()),
                int(linha["Rating"]), tuple(linha["Themes"].split()),
            ))
            if len(puzzles) >= limite:
                break
    random.shuffle(puzzles)
    return puzzles


def carregar_por_licao(caminho, licoes, limite=LIMITE_POR_LICAO, popularidade_min=80) -> dict:
    """Uma única passada pela base, separando puzzles de cada lição (faixa de
    rating; tema só se a lição definir um)."""
    grupos = {licao.id: [] for licao in licoes}
    with _abrir(Path(caminho)) as arquivo:
        for linha in csv.DictReader(arquivo):
            if int(linha.get("Popularity") or 100) < popularidade_min:
                continue
            rating, temas = int(linha["Rating"]), linha["Themes"].split()
            for licao in licoes:
                grupo = grupos[licao.id]
                if (len(grupo) < limite and (licao.tema is None or licao.tema in temas)
                        and licao.rating_min <= rating <= licao.rating_max):
                    grupo.append(Puzzle(
                        linha["PuzzleId"], linha["FEN"], tuple(linha["Moves"].split()),
                        rating, tuple(temas)))
                    break  # um puzzle pertence a uma lição só
            if all(len(g) >= limite for g in grupos.values()):
                break
    return grupos


def assinatura(caminho, licoes, limite=LIMITE_POR_LICAO, popularidade_min=80) -> str:
    """Identifica "esta base + este currículo + estes filtros".

    Se mudar (outro arquivo, lição nova, faixa de rating alterada), o cache
    no banco fica velho e a base precisa ser importada de novo.
    """
    arquivo = Path(caminho)
    dados = [arquivo.name, arquivo.stat().st_size, limite, popularidade_min,
             [(l.id, l.tema, l.rating_min, l.rating_max) for l in licoes]]
    return hashlib.sha1(json.dumps(dados).encode()).hexdigest()
