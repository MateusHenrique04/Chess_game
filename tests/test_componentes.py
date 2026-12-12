import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from tatica.banco import Banco
from tatica.componentes import (BadgeEstado, BarraProgresso, Card,
                                NavegacaoLateral)
from tatica.janela import Janela
from tatica.temas import estilo

app = QApplication.instance() or QApplication([])


class TestComponentes(unittest.TestCase):
    def test_card_e_badge_usam_propriedades_de_estilo(self):
        self.assertEqual("verde", Card("verde").property("tom"))
        badge = BadgeEstado("Concluída", "verde")
        self.assertEqual("verde", badge.property("tom"))
        badge.definir("", "verde")
        self.assertTrue(badge.isHidden())

    def test_barra_limita_valores(self):
        barra = BarraProgresso()
        barra.definir(15, 10)
        self.assertEqual(10, barra.value())
        barra.definir(3, 0)
        self.assertEqual(1, barra.maximum())

    def test_navegacao_marca_item_ativo_e_emite_sinal(self):
        nav = NavegacaoLateral()
        self.assertEqual(220, nav.width() or nav.maximumWidth())
        recebidos = []
        nav.navegar.connect(recebidos.append)
        nav.itens["estatisticas"].click()
        self.assertEqual(["estatisticas"], recebidos)
        nav.marcar("estatisticas")
        self.assertTrue(nav.itens["estatisticas"].property("ativo"))
        self.assertFalse(nav.itens["trilha"].property("ativo"))

    def test_revisao_so_habilita_com_pendencias(self):
        nav = NavegacaoLateral()
        nav.definir_revisao(0)
        self.assertFalse(nav.itens["revisao"].isEnabled())
        nav.definir_revisao(3)
        self.assertTrue(nav.itens["revisao"].isEnabled())
        self.assertIn("3", nav.itens["revisao"].text())


class TestJanelaEstrutura(unittest.TestCase):
    def setUp(self):
        app.setStyleSheet("")
        self.janela = Janela(Banco(":memory:"))
        self.janela.setStyleSheet(estilo("claro"))

    def test_navegacao_troca_de_tela_e_destaca_item(self):
        j = self.janela
        j.navegacao.itens["estatisticas"].click()
        self.assertEqual(j.TELA_ESTATISTICAS, j.telas.currentIndex())
        self.assertTrue(j.navegacao.itens["estatisticas"].property("ativo"))
        j.navegacao.itens["config"].click()
        self.assertEqual(j.TELA_CONFIG, j.telas.currentIndex())
        j.navegacao.itens["trilha"].click()
        self.assertEqual(j.TELA_TRILHA, j.telas.currentIndex())

    def test_navegacao_some_no_exercicio(self):
        j = self.janela
        j.show()
        self.assertTrue(j.navegacao.isVisible())
        j.telas.setCurrentIndex(j.TELA_EXERCICIO)
        self.assertFalse(j.navegacao.isVisible())
        j.mostrar_trilha()
        self.assertTrue(j.navegacao.isVisible())

    def test_janela_minima(self):
        self.assertEqual((900, 640), (self.janela.minimumWidth(), self.janela.minimumHeight()))


class TestTrilhaVisual(unittest.TestCase):
    def setUp(self):
        from tatica.curriculo import LICOES
        self.licoes = LICOES
        self.janela = Janela(Banco(":memory:"))

    def test_sem_base_nenhuma_licao_clicavel_e_card_da_base_em_destaque(self):
        j = self.janela
        self.assertTrue(all(not c.botao.isEnabled() for c in j.trilha.cartoes.values()))
        self.assertEqual("azul", j.trilha.card_base.property("tom"))
        self.assertIs(j.trilha.card_base, j.trilha.lateral.itemAt(0).widget())

    def test_licao_atual_tem_selo_continuar_e_inicia_exercicio(self):
        j = self.janela
        j.grupos = {l.id: [object()] * 12 for l in self.licoes}
        j.mostrar_trilha()
        primeira = j.trilha.cartoes[self.licoes[0].id]
        self.assertEqual("atual", primeira.estado)
        self.assertEqual("CONTINUAR", primeira.etiqueta.text())
        self.assertEqual("bloqueada", j.trilha.cartoes[self.licoes[1].id].estado)
        self.assertFalse(j.trilha.cartoes[self.licoes[1].id].botao.isEnabled())

    def test_clicar_na_licao_chama_iniciar_com_ela(self):
        from unittest import mock
        with mock.patch.object(Janela, "iniciar") as iniciar:
            j = Janela(Banco(":memory:"))
            j.grupos = {l.id: [object()] * 12 for l in self.licoes}
            j.mostrar_trilha()
            j.trilha.cartoes[self.licoes[0].id].botao.click()
        iniciar.assert_called_once_with(self.licoes[0])

    def test_progresso_da_unidade(self):
        j = self.janela
        j.grupos = {l.id: [object()] * 12 for l in self.licoes}
        j.banco.concluir_licao(self.licoes[0].id)
        j.mostrar_trilha()
        unidade = next(iter(j.trilha.unidades.values()))
        self.assertTrue(unidade["contagem"].text().startswith("1/"))


class TestTelaExercicio(unittest.TestCase):
    def setUp(self):
        import dataclasses

        import chess
        from tatica.curriculo import LICOES
        from tatica.importador import carregar
        from pathlib import Path
        self.chess = chess
        base = carregar(Path(__file__).parent.parent / "dados" / "exemplo.csv")
        self.licao = LICOES[0]
        self.janela = Janela(Banco(":memory:"))
        self.janela.grupos = {l.id: [dataclasses.replace(base[i % len(base)], id=f"{l.id}-{i}")
                                     for i in range(12)] for l in LICOES}
        self.janela.mostrar_trilha()
        self.janela.iniciar(self.licao)
        self.janela.timer.stop()

    def jogar(self, uci):
        self.janela._tentar(self.chess.Move.from_uci(uci))

    def test_estado_inicial(self):
        j = self.janela
        self.assertEqual(j.TELA_EXERCICIO, j.telas.currentIndex())
        self.assertEqual("adversario", j.feedback.estado)
        self.assertIn("adversário", j.feedback.texto.text())
        self.assertEqual("Pular", j.avancar.text())
        self.assertEqual("Exercício 1 de 10", j.contador.text())
        self.assertEqual(self.licao.nome, j.nome_licao.text())

    def test_vez_do_jogador_e_lance_errado_e_certo(self):
        j = self.janela
        j._adversario()
        self.assertEqual("espera", j.feedback.estado)
        self.assertEqual("Encontre o melhor lance.", j.feedback.texto.text())
        correto = j.sessao.puzzle.moves[j.sessao.indice]
        errado = next(m for m in j.sessao.board.legal_moves if m.uci() != correto)
        j._tentar(errado)
        self.assertEqual("errado", j.feedback.estado)
        self.assertTrue(j.dica.isVisibleTo(j.exercicio))
        while not j.sessao.resolvido:
            if j.sessao.vez_do_jogador:
                self.jogar(j.sessao.puzzle.moves[j.sessao.indice])
            else:
                j._adversario()
        self.assertEqual("erro_res", j.feedback.estado)  # resolvido com erro
        self.assertIn("+4 XP", j.feedback.texto.text())
        self.assertEqual("Continuar", j.avancar.text())
        self.assertEqual("sucesso", j.avancar.property("variante"))

    def test_acerto_perfeito(self):
        j = self.janela
        j._adversario()
        while not j.sessao.resolvido:
            if j.sessao.vez_do_jogador:
                self.jogar(j.sessao.puzzle.moves[j.sessao.indice])
                if not j.sessao.resolvido:
                    self.assertEqual("parcial", j.feedback.estado)
            else:
                j._adversario()
        self.assertEqual("certo", j.feedback.estado)
        self.assertIn("Perfeito!", j.feedback.texto.text())
        self.assertIn("+10 XP", j.feedback.texto.text())

    def test_continuar_vai_para_o_proximo_e_volta_ao_pular(self):
        j = self.janela
        j._adversario()
        while not j.sessao.resolvido:
            if j.sessao.vez_do_jogador:
                self.jogar(j.sessao.puzzle.moves[j.sessao.indice])
            else:
                j._adversario()
        j.avancar.click()
        j.timer.stop()
        self.assertEqual("Exercício 2 de 10", j.contador.text())
        self.assertEqual("Pular", j.avancar.text())
        self.assertEqual("secundario", j.avancar.property("variante"))

    def test_sair_pede_confirmacao_quando_ha_progresso(self):
        from unittest import mock
        j = self.janela
        j._adversario()
        with mock.patch.object(Janela, "_confirmar_saida", return_value=False) as c:
            j.sair.click()  # sem progresso ainda: sai direto
            self.assertEqual(0, c.call_count)
        j.iniciar(self.licao)
        j.timer.stop()
        j._adversario()
        errado = next(m for m in j.sessao.board.legal_moves
                      if m.uci() != j.sessao.puzzle.moves[j.sessao.indice])
        j._tentar(errado)
        with mock.patch.object(Janela, "_confirmar_saida", return_value=False) as c:
            j.sair.click()
            self.assertEqual(1, c.call_count)
            self.assertEqual(j.TELA_EXERCICIO, j.telas.currentIndex())
        with mock.patch.object(Janela, "_confirmar_saida", return_value=True):
            j.sair.click()
        self.assertEqual(j.TELA_TRILHA, j.telas.currentIndex())

    def test_revisao_marca_o_modo(self):
        j = self.janela
        j._adversario()
        errado = next(m for m in j.sessao.board.legal_moves
                      if m.uci() != j.sessao.puzzle.moves[j.sessao.indice])
        j._tentar(errado)
        j._avancar()  # pula: entra na revisão
        j.mostrar_trilha()
        j.iniciar_revisao()
        j.timer.stop()
        self.assertEqual("revisao", j.exercicio.property("modo"))
        self.assertEqual("Revisão inteligente", j.nome_licao.text())
