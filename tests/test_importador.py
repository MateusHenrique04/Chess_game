import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from tatica.curriculo import LICOES
from tatica.importador import assinatura, carregar_por_licao

CABECALHO = "PuzzleId,FEN,Moves,Rating,RatingDeviation,Popularity,NbPlays,Themes,GameUrl,OpeningTags\n"
FEN = "r2r2k1/1p2qppp/2n1p3/5n2/p2P4/P2Q1N2/BP3PPP/2R1R1K1 w - - 4 20"


def linha(pid, rating, pop, temas):
    return f"{pid},{FEN},d3f5 e6f5,{rating},75,{pop},100,{temas},url,\n"


class TestImportador(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.arquivo = Path(self.pasta.name) / "base.csv"
        self.arquivo.write_text(
            CABECALHO + linha("a", 700, 95, "fork short") + linha("b", 700, 10, "fork short")
            + linha("c", 3000, 95, "fork short") + linha("d", 700, 95, "pin short"),
            encoding="utf-8")

    def tearDown(self):
        self.pasta.cleanup()

    def test_filtra_por_tema_rating_e_popularidade(self):
        garfo, cravada = LICOES[1], LICOES[2]
        grupos = carregar_por_licao(self.arquivo, [garfo, cravada])
        self.assertEqual(["a"], [p.id for p in grupos[garfo.id]])
        self.assertEqual(["d"], [p.id for p in grupos[cravada.id]])

    def test_assinatura_muda_com_curriculo_ou_arquivo(self):
        base = assinatura(self.arquivo, LICOES)
        self.assertEqual(base, assinatura(self.arquivo, LICOES))
        alterada = [replace(LICOES[0], rating_max=1100)] + list(LICOES[1:])
        self.assertNotEqual(base, assinatura(self.arquivo, alterada))
        self.arquivo.write_text(self.arquivo.read_text(encoding="utf-8") * 2, encoding="utf-8")
        self.assertNotEqual(base, assinatura(self.arquivo, LICOES))


if __name__ == "__main__":
    unittest.main()
