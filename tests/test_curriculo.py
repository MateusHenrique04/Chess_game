import unittest

from tatica.curriculo import LICOES, UNIDADES, aprovado, liberada


class TestCurriculo(unittest.TestCase):
    def test_desbloqueio_sequencial(self):
        self.assertTrue(liberada(LICOES[0], set()))
        self.assertFalse(liberada(LICOES[1], set()))
        self.assertTrue(liberada(LICOES[1], {LICOES[0].id}))

    def test_aprovacao_com_80_por_cento(self):
        self.assertFalse(aprovado(7))
        self.assertTrue(aprovado(8))

    def test_ids_unicos_e_faixas_validas(self):
        ids = [l.id for l in LICOES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(l.rating_min < l.rating_max for l in LICOES))
        self.assertEqual(len(LICOES), sum(len(u) for u in UNIDADES.values()))

    def test_proxima_unidade_so_abre_com_a_anterior_concluida(self):
        primeira_da_2 = list(UNIDADES.values())[1][0]
        ultima_da_1 = list(UNIDADES.values())[0][-1]
        self.assertFalse(liberada(primeira_da_2, set()))
        self.assertTrue(liberada(primeira_da_2, {ultima_da_1.id}))
