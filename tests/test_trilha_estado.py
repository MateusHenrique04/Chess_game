import unittest

from tatica.curriculo import EXERCICIOS, LICOES
from tatica.trilha_estado import (ANDAMENTO, ATUAL, BLOQUEADA, CONCLUIDA,
                                  DISPONIVEL, SEM_EXERCICIOS, estados_das_licoes,
                                  mensagem_inicial, texto_base)

CHEIO = {l.id: EXERCICIOS for l in LICOES}


class TestEstadosDasLicoes(unittest.TestCase):
    def estados(self, concluidas=(), andamentos=None, contagens=CHEIO):
        r = estados_das_licoes(LICOES, set(concluidas), andamentos or {}, contagens)
        return {k: v.estado for k, v in r.items()}

    def test_comeco_tem_primeira_atual_e_resto_bloqueado(self):
        e = self.estados()
        self.assertEqual(ATUAL, e[LICOES[0].id])
        self.assertTrue(all(e[l.id] == BLOQUEADA for l in LICOES[1:]))

    def test_atual_avanca_com_conclusao(self):
        e = self.estados([LICOES[0].id])
        self.assertEqual(CONCLUIDA, e[LICOES[0].id])
        self.assertEqual(ATUAL, e[LICOES[1].id])
        self.assertEqual(BLOQUEADA, e[LICOES[2].id])

    def test_so_existe_uma_atual(self):
        e = self.estados([LICOES[0].id, LICOES[1].id])
        self.assertEqual(1, sum(v == ATUAL for v in e.values()))

    def test_concluidas_antigas_continuam_clicaveis(self):
        r = estados_das_licoes(LICOES, {LICOES[0].id}, {}, CHEIO)
        self.assertTrue(r[LICOES[0].id].clicavel)
        self.assertFalse(r[LICOES[2].id].clicavel)

    def test_andamento_traz_percentual(self):
        r = estados_das_licoes(LICOES, {LICOES[0].id},
                               {LICOES[1].id: (4, 10)}, CHEIO)
        self.assertEqual(40, r[LICOES[1].id].percentual)
        self.assertEqual(ATUAL, r[LICOES[1].id].estado)

    def test_andamento_fora_da_atual(self):
        # Lição liberada que não é a primeira pendente (ex.: progresso zerado depois).
        e = self.estados([LICOES[0].id, LICOES[1].id],
                         andamentos={LICOES[3].id: (2, 10)})
        self.assertEqual(ATUAL, e[LICOES[2].id])

    def test_sem_exercicios_suficientes(self):
        contagens = dict(CHEIO, **{LICOES[0].id: EXERCICIOS - 1})
        r = estados_das_licoes(LICOES, set(), {}, contagens)
        self.assertEqual(SEM_EXERCICIOS, r[LICOES[0].id].estado)
        self.assertFalse(r[LICOES[0].id].clicavel)

    def test_sem_base_nenhuma_atual(self):
        e = self.estados(contagens={})
        self.assertTrue(all(v == SEM_EXERCICIOS for v in e.values()))

    def test_textos_nao_dependem_so_de_cor(self):
        r = estados_das_licoes(LICOES, set(), {}, CHEIO)
        self.assertEqual("Continuar", r[LICOES[0].id].texto)

    def test_mensagens(self):
        self.assertIn("base", mensagem_inicial(False, 0))
        self.assertIn("5 dia", mensagem_inicial(True, 5))
        self.assertIn("começar", mensagem_inicial(True, 0))
        self.assertEqual("azul", texto_base(False, 0, [])[1])
        self.assertEqual("amarelo", texto_base(True, 50, ["Rating 600–640"])[1])
        self.assertEqual("verde", texto_base(True, 500, [])[1])
