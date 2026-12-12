"""Revisão espaçada: regras puras (sem Qt) e persistência no Banco."""
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from tatica import revisao as rev
from tatica.banco import Banco
from tatica.puzzle import Puzzle

H = date(2026, 12, 12)


def p(id, rating=1000, temas=("fork", "short")):
    return Puzzle(id, "fen", ("a2a3", "a7a6"), rating, temas)


def estado(id="x", **campos):
    return rev.EstadoRevisao(id, **campos)


class TestRegras(unittest.TestCase):
    def test_primeiro_erro_cria_estado_novo_para_hoje(self):
        e = rev.proximo_estado(None, rev.ERRO, H, "x")
        self.assertEqual((1, 0, H, 1), (e.nivel, e.intervalo_dias, e.proxima_em, e.erros))
        self.assertEqual(rev.NOVO, rev.classificar(e, H))

    def test_limpo_sem_historico_nao_entra(self):
        self.assertIsNone(rev.proximo_estado(None, rev.LIMPO, H, "x"))

    def test_intervalos_crescem_conforme_a_tabela(self):
        e = rev.proximo_estado(None, rev.ERRO, H, "x")
        dia, vistos = H, []
        for _ in range(5):
            e = rev.proximo_estado(e, rev.LIMPO, dia)
            vistos.append(e.intervalo_dias)
            dia = e.proxima_em
        self.assertEqual([1, 3, 7, 14, 30], vistos)

    def test_dominio_exige_nivel_maximo_e_tres_limpos_seguidos(self):
        e = rev.proximo_estado(None, rev.ERRO, H, "x")
        dia = H
        for _ in range(rev.NIVEL_MAXIMO - 1):
            self.assertNotEqual(rev.DOMINADO, rev.classificar(e, dia))
            e = rev.proximo_estado(e, rev.LIMPO, dia)
            dia = e.proxima_em
        self.assertEqual(rev.DOMINADO, rev.classificar(e, dia))
        self.assertGreaterEqual(e.acertos_seguidos, rev.LIMPOS_PARA_DOMINAR)
        # nível máximo sem 3 limpos seguidos não basta
        self.assertNotEqual(rev.DOMINADO, rev.classificar(
            estado(nivel=rev.NIVEL_MAXIMO, acertos=1, acertos_seguidos=1, proxima_em=H), H))

    def test_erro_volta_ao_nivel_1_e_zera_a_sequencia(self):
        e = estado(nivel=4, acertos=3, acertos_seguidos=3, proxima_em=H)
        e = rev.proximo_estado(e, rev.ERRO, H)
        self.assertEqual((1, 0, H, 0, 1), (e.nivel, e.intervalo_dias, e.proxima_em,
                                            e.acertos_seguidos, e.erros_seguidos))

    def test_pulo_conta_como_erro_e_registra_o_pulo(self):
        e = rev.proximo_estado(None, rev.PULO, H, "x")
        self.assertEqual((1, 1, rev.PULO), (e.erros, e.pulos, e.ultimo_resultado))

    def test_revelar_reduz_um_nivel_e_agenda_hoje(self):
        e = estado(nivel=4, acertos=3, acertos_seguidos=3, proxima_em=H)
        e = rev.proximo_estado(e, rev.REVELOU, H)
        self.assertEqual((3, 0, H, 0), (e.nivel, e.intervalo_dias, e.proxima_em, e.acertos_seguidos))

    def test_antecipar_nao_encurta_o_intervalo(self):
        e = estado(nivel=4, intervalo_dias=7, acertos=3, acertos_seguidos=3,
                   proxima_em=H + timedelta(days=5))
        novo = rev.proximo_estado(e, rev.LIMPO, H)
        self.assertEqual((4, 7, H + timedelta(days=5)),
                         (novo.nivel, novo.intervalo_dias, novo.proxima_em))
        self.assertEqual(4, novo.acertos)

    def test_suspenso_nao_muda(self):
        e = estado(suspenso=True, nivel=2)
        self.assertIs(e, rev.proximo_estado(e, rev.ERRO, H))

    def test_resultado_da_tentativa(self):
        r = rev.resultado_da_tentativa
        self.assertEqual(rev.PULO, r(False, 1, pulou=True))
        self.assertEqual(rev.REVELOU, r(True, 1, revelou_lance=True))
        self.assertEqual(rev.ERRO, r(True, 2))
        self.assertEqual(rev.LIMPO, r(True, 0))
        self.assertIsNone(r(False, 0))


class TestPrioridade(unittest.TestCase):
    def ordem(self, estados, **kw):
        return [e.puzzle_id for e in rev.ordenar(estados, H, **kw)]

    def test_atraso_maior_aparece_primeiro(self):
        a = estado("a", nivel=2, acertos=1, proxima_em=H - timedelta(days=1))
        b = estado("b", nivel=2, acertos=1, proxima_em=H - timedelta(days=9))
        self.assertEqual(["b", "a"], self.ordem([a, b]))

    def test_novo_erro_vem_antes_de_revisao_antiga_limpa(self):
        velha = estado("velha", nivel=3, acertos=2, acertos_seguidos=2, proxima_em=H)
        nova = estado("nova", nivel=1, erros=1, erros_seguidos=1, proxima_em=H)
        self.assertEqual(["nova", "velha"], self.ordem([velha, nova]))

    def test_mais_erros_seguidos_aumenta_a_prioridade(self):
        a = estado("a", nivel=1, acertos=1, erros=2, erros_seguidos=1, proxima_em=H)
        b = estado("b", nivel=1, acertos=1, erros=2, erros_seguidos=3, proxima_em=H)
        self.assertEqual(["b", "a"], self.ordem([a, b]))

    def test_empate_usa_tentativa_mais_antiga_e_depois_o_id(self):
        a = estado("a", erros=1, proxima_em=H, atualizada_em="2026-12-12T10")
        b = estado("b", erros=1, proxima_em=H, atualizada_em="2026-12-12T09")
        c = estado("c", erros=1, proxima_em=H, atualizada_em="2026-12-12T09")
        self.assertEqual(["b", "c", "a"], self.ordem([a, b, c]))
        self.assertEqual(["b", "c", "a"], self.ordem([c, a, b]))  # estável

    def test_rating_proximo_do_foco_pesa_um_pouco(self):
        perto = estado("perto", rating=1000, erros=1, proxima_em=H)
        longe = estado("longe", rating=2000, erros=1, proxima_em=H)
        self.assertEqual(["perto", "longe"], self.ordem([longe, perto], rating_foco=1000))

    def test_ordem_por_atraso(self):
        a = estado("a", erros=9, erros_seguidos=5, proxima_em=H)
        b = estado("b", nivel=2, acertos=1, proxima_em=H - timedelta(days=2))
        self.assertEqual(["a", "b"], self.ordem([a, b]))
        self.assertEqual(["b", "a"], self.ordem([a, b], ordem="atrasados"))

    def test_filtros(self):
        a = estado("a", rating=900, temas=("fork",))
        b = estado("b", rating=1500, temas=("pin",))
        self.assertEqual(["a"], [e.puzzle_id for e in rev.filtrar([a, b], tema="fork")])
        self.assertEqual(["b"], [e.puzzle_id for e in rev.filtrar([a, b], rating_min=1000)])
        self.assertEqual(["a"], [e.puzzle_id for e in rev.filtrar([a, b], rating_max=1000)])

    def test_temas_genericos_somem(self):
        self.assertEqual(["fork"], rev.temas_taticos(["fork", "short", "", "middlegame"]))


class TestBanco(unittest.TestCase):
    def setUp(self):
        self.b = Banco(":memory:")

    def errar(self, puzzle, dia=H, **kw):
        self.b.registrar(puzzle, kw.pop("resolvido", True), 1, 1.0)
        self.b.registrar_revisao(puzzle.id, kw.pop("resolvido", True), 1, hoje=dia, **kw)

    def limpo(self, puzzle, dia):
        self.b.registrar(puzzle, True, 0, 2.0)
        self.b.registrar_revisao(puzzle.id, True, 0, hoje=dia)

    def ids(self, **kw):
        return [x.id for x in self.b.listar_revisoes(hoje=kw.pop("hoje", H), **kw)]

    def test_primeiro_erro_cria_revisao_para_hoje(self):
        self.errar(p("a"))
        e = self.b.estado_revisao("a", H)
        self.assertEqual((rev.NOVO, 1, 0, H), (e["situacao"], e["nivel"], e["intervalo_dias"], e["proxima_em"]))
        self.assertEqual(["a"], self.ids())

    def test_acerto_limpo_avanca_e_tira_da_fila(self):
        self.errar(p("a"))
        self.limpo(p("a"), H)
        e = self.b.estado_revisao("a", H)
        self.assertEqual((2, 1, H + timedelta(days=1)), (e["nivel"], e["intervalo_dias"], e["proxima_em"]))
        self.assertEqual([], self.ids())

    def test_segundo_acerto_limpo_avanca_de_novo(self):
        self.errar(p("a"))
        self.limpo(p("a"), H)
        self.limpo(p("a"), H + timedelta(days=1))
        e = self.b.estado_revisao("a", H)
        self.assertEqual((3, 3), (e["nivel"], e["intervalo_dias"]))

    def test_erro_volta_para_hoje(self):
        self.errar(p("a"))
        self.limpo(p("a"), H)
        dia = H + timedelta(days=1)
        self.errar(p("a"), dia)
        e = self.b.estado_revisao("a", dia)
        self.assertEqual((1, dia, 2), (e["nivel"], e["proxima_em"], e["erros"]))
        self.assertEqual(["a"], self.ids(hoje=dia))

    def test_pulo_agenda_para_hoje(self):
        self.b.registrar(p("a"), False, 1, 1.0)
        self.b.registrar_revisao("a", False, 1, pulou=True, hoje=H)
        e = self.b.estado_revisao("a", H)
        self.assertEqual((1, 1, H), (e["pulos"], e["erros"], e["proxima_em"]))

    def test_revelar_nao_conta_como_limpo(self):
        self.errar(p("a"))
        self.limpo(p("a"), H)
        self.b.registrar_revisao("a", True, 0, revelou_lance=True, hoje=H + timedelta(days=1))
        e = self.b.estado_revisao("a", H)
        self.assertEqual((rev.REVELOU, 1), (e["ultimo_resultado"], e["nivel"]))
        self.assertEqual(0, e["acertos_seguidos"])

    def test_dominado_sai_da_fila_mas_fica_no_historico(self):
        self.errar(p("a"))
        dia = H
        for _ in range(rev.NIVEL_MAXIMO - 1):
            self.limpo(p("a"), dia)
            dia = self.b.estado_revisao("a", dia)["proxima_em"]
        self.assertEqual(rev.DOMINADO, self.b.estado_revisao("a", dia)["situacao"])
        self.assertEqual([], self.ids(hoje=dia + timedelta(days=400), antecipar=True))
        self.assertEqual(1, self.b.obter_resumo_revisao(dia)["dominados"])

    def test_atrasada_recebe_prioridade(self):
        self.errar(p("velho"), H - timedelta(days=10))
        self.limpo(p("velho"), H - timedelta(days=10))      # vence em H-9
        self.errar(p("recente"), H)
        self.assertEqual(["velho", "recente"], self.ids())

    def test_filtro_por_tema_e_rating(self):
        self.errar(p("g", 800, ("fork",)))
        self.errar(p("c", 1600, ("pin",)))
        self.assertEqual(["g"], self.ids(tema="fork"))
        self.assertEqual(["c"], self.ids(rating_min=1200))
        self.assertEqual(["g"], self.ids(rating_max=1200))
        self.assertEqual([], self.ids(tema="fork", rating_min=1200))

    def test_limite_5_10_20(self):
        for i in range(25):
            self.errar(p(f"p{i:02d}"))
        self.assertEqual([5, 10, 20, 25], [len(self.ids(limite=n)) for n in (5, 10, 20, 99)])

    def test_futuras_so_entram_ao_antecipar_e_depois_das_da_fila(self):
        self.errar(p("futura"))
        self.limpo(p("futura"), H)           # volta amanhã
        self.errar(p("hoje"))
        self.assertEqual(["hoje"], self.ids())
        self.assertEqual(["hoje", "futura"], self.ids(antecipar=True))

    def test_zerar_limpa_agendamentos_e_mantem_cache(self):
        self.b.guardar_grupos({"l": [p("a")]}, "x")
        self.errar(p("a"))
        self.b.zerar_progresso()
        self.assertEqual(0, self.b.total_para_revisar())
        self.assertIsNone(self.b.estado_revisao("a"))
        self.assertEqual({"l": [p("a")]}, self.b.carregar_grupos())

    def test_tentativas_antigas_continuam_como_historico(self):
        self.errar(p("a"))
        self.limpo(p("a"), H)
        self.assertEqual(2, self.b.conexao.execute("SELECT COUNT(*) FROM tentativas").fetchone()[0])

    def test_dois_updates_nao_duplicam_o_estado(self):
        self.errar(p("a"))
        self.b.registrar_revisao("a", True, 1, hoje=H)
        n = self.b.conexao.execute("SELECT COUNT(*) FROM revisao_puzzles").fetchone()[0]
        self.assertEqual(1, n)

    def test_resumo(self):
        self.errar(p("velho"), H - timedelta(days=10))
        self.limpo(p("velho"), H - timedelta(days=10))
        self.errar(p("novo"))
        self.errar(p("fut"), H)
        self.limpo(p("fut"), H)
        r = self.b.obter_resumo_revisao(H)
        self.assertEqual((1, 1, 1), (r["atrasados"], r["novos"], r["futuros"]))
        self.assertEqual(2, r["pendentes"])
        self.assertEqual(H + timedelta(days=1), r["proxima"])
        self.assertEqual("fork", r["foco"])

    def test_migra_erros_de_antes_da_revisao_nova(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = Path(d) / "x.db"
            b = Banco(caminho)
            b.registrar(p("a"), True, 1, 1.0)      # só a tentativa antiga existe
            b.registrar(p("b"), True, 0, 1.0)
            b.conexao.execute("DELETE FROM meta WHERE chave = 'revisao_migrada'")
            b.conexao.execute("DELETE FROM revisao_puzzles")
            b.conexao.commit()
            b.conexao.close()
            novo = Banco(caminho)
            self.assertEqual(["a"], [x.id for x in novo.para_revisar()])

    def test_resumo_da_sessao_diz_quando_voltam(self):
        e1 = estado("a", nivel=2, acertos=1, proxima_em=H + timedelta(days=1))
        e2 = estado("b", nivel=1, proxima_em=H)
        self.assertEqual(["Ainda hoje: 1 puzzle(s)", "Amanhã: 1 puzzle(s)"],
                         rev.resumo_da_sessao([e1, e2], H))


if __name__ == "__main__":
    unittest.main()
