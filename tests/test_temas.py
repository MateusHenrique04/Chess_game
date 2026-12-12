import unittest

from tatica.banco import Banco
from tatica.temas import PARES_LEGIVEIS, TEMA_PADRAO, TEMAS, contraste, estilo


class TestTemas(unittest.TestCase):
    def test_contraste_minimo_aa_em_todos_os_temas(self):
        for nome, paleta in TEMAS.items():
            for texto, fundo in PARES_LEGIVEIS:
                with self.subTest(tema=nome, par=(texto, fundo)):
                    self.assertGreaterEqual(contraste(paleta[texto], paleta[fundo]), 4.5)

    def test_contraste_conhecido(self):
        self.assertAlmostEqual(21.0, contraste("#000000", "#FFFFFF"), places=1)

    def test_estilo_usa_as_cores_do_tema_e_tem_padrao(self):
        self.assertIn("#F7F8FC", estilo("claro"))
        self.assertIn("#121829", estilo("escuro"))
        self.assertEqual(estilo("claro"), estilo("inexistente"))
        for nome in TEMAS:
            self.assertNotIn("$", estilo(nome))

    def test_tema_claro_e_o_padrao(self):
        self.assertEqual("claro", TEMA_PADRAO)

    def test_temas_tem_as_mesmas_chaves(self):
        self.assertEqual(set(TEMAS["claro"]), set(TEMAS["escuro"]))

    def test_paleta_principal_do_redesign(self):
        claro = TEMAS["claro"]
        esperado = dict(fundo="#F7F8FC", painel="#FFFFFF", texto="#24324A",
                        azul="#4A6CF7", verde="#35C98A", amarelo="#FFC857",
                        rosa="#FF6B8A", roxo="#865DFF", bloqueado="#D7DCE8")
        for chave, cor in esperado.items():
            self.assertEqual(cor, claro[chave], chave)

    def test_estilo_cobre_componentes_do_redesign(self):
        qss = estilo("claro")
        for seletor in ("QFrame#card", 'QPushButton[variante="secundario"]',
                        "QPushButton#nav", "QLabel#badge", "QPushButton#licao",
                        "QFrame#feedback", "QProgressBar"):
            self.assertIn(seletor, qss)

    def test_preferencia_persiste_no_banco(self):
        banco = Banco(":memory:")
        self.assertEqual("escuro", banco.valor("tema", "escuro"))
        banco.definir("tema", "claro")
        self.assertEqual("claro", banco.valor("tema", "escuro"))
