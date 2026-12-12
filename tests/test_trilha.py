import unittest

from tatica.curriculo import EXERCICIOS, LICOES
from tatica.puzzle import Puzzle
from tatica.trilha import (ANDAMENTO, ATUAL, BLOQUEADA, CONCLUIDA, DISPONIVEL,
                           SEM_EXERCICIOS, estado_base, estados_trilha,
                           mensagem_inicio, percentual)

TUDO = {l.id: EXERCICIOS for l in LICOES}
P = Puzzle("x", "fen", ("a2a3", "a7a6"), 600, ("fork",))


def estados(concluidas=(), andamentos=None, contagens=None):
    e = estados_trilha(set(concluidas), andamentos or {}, TUDO if contagens is None else contagens)
    return {i: x.estado for i, x in e.items()}


class TestEstadosTrilha(unittest.TestCase):
    def test_comeco_tem_uma_atual_e_o_resto_bloqueado(self):
        e = estados()
        self.assertEqual(ATUAL, e[LICOES[0].id])
        self.assertTrue(all(e[l.id] == BLOQUEADA for l in LICOES[1:]))

    def test_concluida_libera_a_proxima_que_vira_atual(self):
        e = estados({LICOES[0].id})
        self.assertEqual(CONCLUIDA, e[LICOES[0].id])
        self.assertEqual(ATUAL, e[LICOES[1].id])
        self.assertEqual(BLOQUEADA, e[LICOES[2].id])

    def test_so_uma_licao_fica_em_destaque(self):
        r = estados_trilha({LICOES[0].id}, {}, TUDO)
        self.assertEqual(1, sum(x.destaque for x in r.values()))

    def test_em_andamento_e_o_destaque_com_progresso(self):
        r = estados_trilha(set(), {LICOES[0].id: (4, 10)}, TUDO)
        x = r[LICOES[0].id]
        self.assertEqual((ANDAMENTO, True, (4, 10)), (x.estado, x.destaque, x.andamento))

    def test_sem_exercicios_suficientes_nao_libera_nem_da_destaque(self):
        e = estados(contagens={**TUDO, LICOES[0].id: EXERCICIOS - 1})
        self.assertEqual(SEM_EXERCICIOS, e[LICOES[0].id])
        self.assertTrue(all(e[l.id] == BLOQUEADA for l in LICOES[1:]))
        r = estados_trilha(set(), {}, {})
        self.assertFalse(any(x.destaque for x in r.values()))

    def test_concluida_mantem_estado_mesmo_refazendo(self):
        r = estados_trilha({LICOES[0].id}, {LICOES[0].id: (3, 10)}, TUDO)
        self.assertEqual(CONCLUIDA, r[LICOES[0].id].estado)
        self.assertEqual((3, 10), r[LICOES[0].id].andamento)

    def test_trilha_inteira_concluida_nao_tem_destaque(self):
        r = estados_trilha({l.id for l in LICOES}, {}, TUDO)
        self.assertTrue(all(x.estado == CONCLUIDA and not x.destaque for x in r.values()))

    def test_disponivel_e_licao_jogavel_depois_do_destaque(self):
        # Só ocorre se o banco tiver uma lição concluída "fora de ordem": a lição 2
        # fica em destaque e a 4 (liberada pela 3 concluída) fica disponível.
        r = estados_trilha({LICOES[0].id, LICOES[2].id}, {}, TUDO)
        self.assertEqual(ATUAL, r[LICOES[1].id].estado)
        self.assertEqual(CONCLUIDA, r[LICOES[2].id].estado)
        self.assertEqual(DISPONIVEL, r[LICOES[3].id].estado)
        self.assertFalse(r[LICOES[3].id].destaque)


class TestTextos(unittest.TestCase):
    def test_percentual(self):
        self.assertEqual(0, percentual(None))
        self.assertEqual(40, percentual((4, 10)))
        self.assertEqual(100, percentual((12, 10)))

    def test_mensagem_inicio(self):
        self.assertIn("base", mensagem_inicio(True, False, 0, False))
        self.assertIn("toda a trilha", mensagem_inicio(False, True, 3, True))
        self.assertEqual("Continue hoje para manter sua sequência de 5 dias.",
                         mensagem_inicio(False, False, 5, False))
        self.assertIn("1 dia ", mensagem_inicio(False, False, 1, True) + " ")
        self.assertIn("garantida", mensagem_inicio(False, False, 2, True))
        self.assertIn("começar sua sequência", mensagem_inicio(False, False, 0, False))


class TestEstadoBase(unittest.TestCase):
    def test_sem_base_e_a_acao_principal(self):
        e = estado_base({}, None, None)
        self.assertEqual(("sem_base", True), (e.chave, e.primario))

    def test_incompleta_lista_as_licoes_que_faltam(self):
        grupos = {l.id: [P] * EXERCICIOS for l in LICOES[1:]}
        e = estado_base(grupos, "a.csv", None)
        self.assertEqual("incompleta", e.chave)
        self.assertIn(LICOES[0].nome, e.texto)
        self.assertFalse(e.primario)

    def test_ok_mostra_total_e_arquivo(self):
        grupos = {l.id: [P] * EXERCICIOS for l in LICOES}
        e = estado_base(grupos, "/x/base.csv", None, "base.csv")
        self.assertEqual("ok", e.chave)
        self.assertIn(str(EXERCICIOS * len(LICOES)), e.texto)
        self.assertIn("base.csv", e.texto)

    def test_erro_tem_texto_e_acao_de_recuperacao(self):
        e = estado_base({}, None, "Arquivo corrompido.")
        self.assertEqual(("erro", "rosa", True), (e.chave, e.tom, e.primario))
        self.assertIn("Arquivo corrompido.", e.texto)
        self.assertIn("Escolher outro", e.botao)
        com_base = estado_base({LICOES[0].id: [P]}, "a", "falhou")
        self.assertIn("anterior continua", com_base.texto)


if __name__ == "__main__":
    unittest.main()
