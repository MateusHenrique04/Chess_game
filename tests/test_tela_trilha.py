import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from tatica.banco import Banco
from tatica.componentes import CartaoLicao
from tatica.curriculo import EXERCICIOS, LICOES, UNIDADES
from tatica.janela import Janela
from tatica.puzzle import Puzzle
from tatica.temas import estilo
from tatica.trilha import ANDAMENTO, ATUAL, BLOQUEADA, CONCLUIDA, SEM_EXERCICIOS

app = QApplication.instance() or QApplication([])


def grupos():
    return {l.id: [Puzzle(f"{l.id}-{i}", "8/8/8/8/8/8/8/K6k w - - 0 1",
                          ("a1a2", "h1h2"), 700, ()) for i in range(EXERCICIOS)]
            for l in LICOES}


def janela(com_base=True, concluidas=0, andamento=None):
    banco = Banco(":memory:")
    if com_base:
        banco.guardar_grupos(grupos(), "s")
    for l in LICOES[:concluidas]:
        banco.concluir_licao(l.id)
    if andamento is not None:
        alvo = LICOES[concluidas]
        banco.salvar_andamento(alvo.id, [p.id for p in grupos()[alvo.id]], andamento, andamento)
    j = Janela(banco)
    j.setStyleSheet(estilo("claro"))
    return j


class TestCartaoLicao(unittest.TestCase):
    def setUp(self):
        self.c = CartaoLicao(LICOES[0])

    def test_cada_estado_tem_icone_e_texto_proprios(self):
        vistos = set()
        for estado in (CONCLUIDA, ATUAL, ANDAMENTO, BLOQUEADA, SEM_EXERCICIOS):
            self.c.definir(estado, andamento=(3, 10) if estado == ANDAMENTO else None)
            vistos.add((self.c.botao.text(), self.c.situacao.text()))
        self.assertEqual(5, len(vistos))

    def test_andamento_mostra_percentual(self):
        self.c.definir(ANDAMENTO, True, (4, 10))
        self.assertEqual("40%", self.c.botao.text())
        self.assertIn("4/10", self.c.situacao.text())

    def test_bloqueada_fica_desabilitada_e_concluida_nao(self):
        self.c.definir(BLOQUEADA)
        self.assertFalse(self.c.botao.isEnabled())
        self.c.definir(CONCLUIDA)
        self.assertTrue(self.c.botao.isEnabled())

    def test_destaque_mostra_continuar_e_aumenta_o_circulo(self):
        self.c.definir(ATUAL, True)
        self.assertFalse(self.c.etiqueta.isHidden())
        self.assertEqual("CONTINUAR", self.c.etiqueta.text())
        self.assertEqual(CartaoLicao.LADO_DESTAQUE, self.c.botao.width())
        self.c.definir(CONCLUIDA, False)
        self.assertTrue(self.c.etiqueta.isHidden())
        self.assertEqual(CartaoLicao.LADO, self.c.botao.width())

    def test_pulso_so_no_destaque(self):
        self.c.definir(ATUAL, True)
        self.assertIsNotNone(self.c._animacao)
        self.c.definir(ATUAL, False)
        self.assertIsNone(self.c._animacao)

    def test_clique_emite_a_licao(self):
        recebidas = []
        self.c.clicada.connect(recebidas.append)
        self.c.definir(ATUAL, True)
        self.c.botao.click()
        self.assertEqual([LICOES[0]], recebidas)

    def test_nome_acessivel_inclui_a_situacao(self):
        self.c.definir(BLOQUEADA)
        self.assertIn("Bloqueada", self.c.botao.accessibleName())


class TestTelaTrilha(unittest.TestCase):
    def test_uma_lição_por_cartao_e_uma_unidade_por_bloco(self):
        t = janela().trilha
        self.assertEqual({l.id for l in LICOES}, set(t.cartoes))
        self.assertEqual(set(UNIDADES), set(t.unidades))

    def test_progresso_de_unidade_e_selos(self):
        j = janela(concluidas=len(list(UNIDADES.values())[0]))  # unidade 1 completa
        u1, u2 = list(j.trilha.unidades.values())[:2]
        primeira = list(UNIDADES.values())[0]
        self.assertEqual(f"{len(primeira)}/{len(primeira)}", u1["contagem"].text())
        self.assertEqual("COMPLETA", u1["selo"].text())
        self.assertEqual("UNIDADE ATUAL", u2["selo"].text())
        self.assertEqual("roxo", u2["card"].property("tom"))
        self.assertEqual("verde", u1["card"].property("tom"))

    def test_conector_fica_verde_depois_de_concluida(self):
        j = janela(concluidas=1)
        feitos = [c.property("feito") for c, _ in j.trilha.conectores]
        self.assertTrue(feitos[0])
        self.assertFalse(feitos[1])

    def test_clicar_na_lição_atual_inicia_o_exercicio(self):
        j = janela()
        j.trilha.cartoes[LICOES[0].id].botao.click()
        self.assertEqual(j.TELA_EXERCICIO, j.telas.currentIndex())
        self.assertEqual(LICOES[0], j.licao)

    def test_licao_bloqueada_nao_inicia(self):
        j = janela()
        botao = j.trilha.cartoes[LICOES[2].id].botao
        self.assertFalse(botao.isEnabled())

    def test_em_andamento_retoma_com_percentual(self):
        j = janela(andamento=3)
        cartao = j.trilha.cartoes[LICOES[0].id]
        self.assertEqual(ANDAMENTO, cartao.estado)
        self.assertEqual("30%", cartao.botao.text())
        cartao.botao.click()
        self.assertEqual(3, j.posicao)

    def test_revisao_desabilitada_sem_pendencias(self):
        t = janela().trilha
        self.assertFalse(t.botao_revisao.isEnabled())
        self.assertIn("Nenhum erro", t.revisao_texto.text())

    def test_revisao_habilitada_com_pendencia_e_inicia(self):
        j = janela()
        p = grupos()[LICOES[0].id][0]
        j.banco.registrar(p, False, 1, 3.0, None)
        j.mostrar_trilha()
        self.assertTrue(j.trilha.botao_revisao.isEnabled())
        self.assertIn("1", j.trilha.revisao_numero.text())
        j.trilha.botao_revisao.click()
        self.assertTrue(j.revisao)

    def test_sem_base_destaca_o_card_da_base_primeiro(self):
        j = janela(com_base=False)
        t = j.trilha
        self.assertEqual("Comece por aqui", t.base_titulo.text())
        self.assertEqual("azul", t.card_base.property("tom"))
        self.assertEqual(t.card_base, t.lateral.itemAt(0).widget())
        self.assertNotEqual("secundario", t.botao_base.property("variante"))
        self.assertIn("base", t.cabecalho.subtitulo.text())
        self.assertTrue(all(c.estado == SEM_EXERCICIOS for c in t.cartoes.values()))

    def test_com_base_o_card_da_base_fica_secundario(self):
        t = janela().trilha
        self.assertEqual("Base importada", t.base_titulo.text())
        self.assertEqual("secundario", t.botao_base.property("variante"))
        self.assertEqual(t.card_revisao, t.lateral.itemAt(0).widget())

    def test_base_incompleta_lista_as_licoes(self):
        banco = Banco(":memory:")
        g = grupos()
        g[LICOES[1].id] = g[LICOES[1].id][:3]
        banco.guardar_grupos(g, "s")
        t = Janela(banco).trilha
        self.assertEqual("Base incompleta", t.base_titulo.text())
        self.assertIn(LICOES[1].nome, t.base_texto.text())

    def test_erro_ao_abrir_arquivo_aparece_no_card_com_acao(self):
        j = janela(com_base=False)
        j.abrir_base("/caminho/que/nao/existe.csv")
        t = j.trilha
        self.assertEqual("Não foi possível abrir a base", t.base_titulo.text())
        self.assertEqual("rosa", t.card_base.property("tom"))
        self.assertIn("Escolher outro", t.botao_base.text())
        self.assertIsNotNone(j.erro_base)

    def test_abrir_base_valida_limpa_o_erro(self):
        j = janela(com_base=False)
        j.abrir_base("/nao/existe.csv")
        exemplo = Path(__file__).resolve().parent.parent / "dados" / "exemplo.csv"
        j.abrir_base(exemplo)
        self.assertIsNone(j.erro_base)
        self.assertNotEqual("Não foi possível abrir a base", j.trilha.base_titulo.text())

    def test_cabecalho_mostra_nivel_xp_e_sequencia(self):
        j = janela()
        j.banco.dar_xp(180, "x", "r")
        j.mostrar_trilha()
        self.assertIn("Nível 2", j.trilha.nivel.text())
        self.assertIn("80 / 200 XP", j.trilha.nivel.text())
        self.assertIn("dia", j.trilha.sequencia.text())

    def test_janela_minima_sem_barra_horizontal(self):
        j = janela(concluidas=2, andamento=1)
        j.resize(900, 640)
        j.show()
        for _ in range(5):
            app.processEvents()
        barra = j.trilha.rolagem.horizontalScrollBar()
        self.assertEqual(0, barra.maximum())


if __name__ == "__main__":
    unittest.main()
