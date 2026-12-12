import dataclasses
import os
import sqlite3
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
from PySide6.QtWidgets import QApplication

from tatica.banco import Banco
from tatica.curriculo import LICOES, MINIMO
from tatica.importador import carregar
from tatica.janela import Janela

app = QApplication.instance() or QApplication([])
BASE = carregar(Path(__file__).parent.parent / "dados" / "exemplo.csv")


class Base(unittest.TestCase):
    def setUp(self):
        self.j = Janela(Banco(":memory:"))
        self.j.grupos = {l.id: [dataclasses.replace(BASE[i % len(BASE)], id=f"{l.id}-{i}")
                                for i in range(12)] for l in LICOES}
        self.j.mostrar_trilha()

    def resolver(self, perfeito=True):
        j = self.j
        j.timer.stop()
        j._adversario()
        if not perfeito:
            certo = j.sessao.puzzle.moves[j.sessao.indice]
            j._tentar(next(m for m in j.sessao.board.legal_moves if m.uci() != certo))
        while not j.sessao.resolvido:
            if j.sessao.vez_do_jogador:
                j._tentar(chess.Move.from_uci(j.sessao.puzzle.moves[j.sessao.indice]))
            else:
                j._adversario()
        j.avancar.click()

    def pular(self):
        self.j.timer.stop()
        self.j.avancar.click()

    def fazer_licao(self, licao, acertos):
        self.j.iniciar(licao)
        for i in range(len(self.j.puzzles)):
            if i < acertos:
                self.resolver()
            else:
                self.pular()
        self.j.timer.stop()


class TestResultado(Base):
    def test_aprovado(self):
        self.fazer_licao(LICOES[0], 10)
        j, r = self.j, self.j.pagina_resultado
        self.assertEqual(j.TELA_RESULTADO, j.telas.currentIndex())
        self.assertEqual("Lição concluída!", r.titulo.text())
        self.assertIn(LICOES[0].id, j.banco.licoes_concluidas())
        self.assertIn(LICOES[1].nome, r.proxima.text())
        self.assertFalse(r.proxima.isHidden())
        self.assertEqual("Continuar jornada", r.primario.text())
        self.assertFalse(j.navegacao.isVisible())
        textos = [r.selos.itemAt(i).widget().text() for i in range(r.selos.count())]
        self.assertIn(f"10 de 10 acertos", textos)
        self.assertTrue(any("+50 XP" in t for t in textos))

    def test_aprovado_sem_pendencias_esconde_revisar(self):
        self.fazer_licao(LICOES[0], 10)
        self.assertTrue(self.j.pagina_resultado.secundario.isHidden())

    def test_continuar_jornada_volta_para_a_trilha(self):
        self.fazer_licao(LICOES[0], 10)
        self.j.pagina_resultado.primario.click()
        self.assertEqual(self.j.TELA_TRILHA, self.j.telas.currentIndex())
        self.assertEqual("atual", self.j.trilha.cartoes[LICOES[1].id].estado)

    def test_nao_aprovado_e_encorajador(self):
        self.fazer_licao(LICOES[0], MINIMO - 1)
        j, r = self.j, self.j.pagina_resultado
        self.assertEqual("Quase lá!", r.titulo.text())
        self.assertEqual(f"Você precisa de {MINIMO} acertos. Tente novamente.", r.mensagem.text())
        self.assertEqual("Tentar novamente", r.primario.text())
        self.assertEqual("Voltar à trilha", r.secundario.text())
        self.assertNotIn(LICOES[0].id, j.banco.licoes_concluidas())
        self.assertTrue(r.proxima.isHidden())

    def test_tentar_novamente_reinicia_a_licao(self):
        self.fazer_licao(LICOES[0], 0)
        self.j.pagina_resultado.primario.click()
        self.j.timer.stop()
        self.assertEqual(self.j.TELA_EXERCICIO, self.j.telas.currentIndex())
        self.assertEqual("Exercício 1 de 10", self.j.contador.text())

    def test_aprovado_com_erros_oferece_revisar(self):
        self.j.iniciar(LICOES[0])
        self.resolver(perfeito=False)
        for _ in range(9):
            self.resolver()
        self.j.timer.stop()
        r = self.j.pagina_resultado
        self.assertEqual("Lição concluída!", r.titulo.text())
        self.assertFalse(r.secundario.isHidden())
        self.assertEqual("Revisar resultado", r.secundario.text())
        r.secundario.click()
        self.j.timer.stop()
        self.assertTrue(self.j.revisao)
        self.assertEqual("revisao", self.j.exercicio.property("modo"))

    def test_revisao_concluida(self):
        self.fazer_licao(LICOES[0], MINIMO - 1)  # 2 pulados entram na revisão
        self.j.mostrar_trilha()
        self.j.iniciar_revisao()
        total = len(self.j.puzzles)
        for _ in range(total):
            self.resolver()
        self.j.timer.stop()
        r = self.j.pagina_resultado
        self.assertEqual("Revisão concluída", r.titulo.text())
        self.assertIn(f"{total} de {total}", r.mensagem.text())
        self.assertEqual("revisao", r.property("modo"))

    def test_erro_ao_salvar_mostra_texto_e_acao(self):
        self.j.iniciar(LICOES[0])
        with mock.patch.object(self.j.banco, "concluir_licao",
                               side_effect=sqlite3.OperationalError("disco cheio")):
            for _ in range(10):
                self.resolver()
        r = self.j.pagina_resultado
        self.assertFalse(r.aviso.isHidden())
        self.assertIn("disco cheio", r.aviso.text())
        self.assertIn("refaça", r.aviso.text())


class TestEstatisticas(Base):
    def test_cards_com_os_numeros_existentes(self):
        self.fazer_licao(LICOES[0], 10)
        self.j.mostrar_estatisticas()
        c = self.j.pagina_estatisticas.cards
        self.assertEqual("10", c["resolvidos"].valor.text())
        self.assertEqual("100%", c["precisao"].valor.text())
        self.assertEqual("1", c["licoes"].valor.text())
        self.assertEqual("0", c["unidades"].valor.text())
        self.assertEqual("1", c["sequencia"].valor.text())
        self.assertEqual(str(self.j.banco.xp_total()), c["xp"].valor.text())
        self.assertEqual(1, self.j.pagina_estatisticas.temas.count())

    def test_sem_dados(self):
        self.j.mostrar_estatisticas()
        c = self.j.pagina_estatisticas.cards
        self.assertEqual("—", c["precisao"].valor.text())
        self.assertEqual("0", c["resolvidos"].valor.text())


class TestConfiguracoes(Base):
    def test_escolher_tema_persiste_e_marca_botao(self):
        j = self.j
        j.mostrar_configuracoes()
        j.pagina_config.botoes_tema["escuro"].click()
        self.assertEqual("escuro", j.tema)
        self.assertEqual("escuro", j.banco.valor("tema", "claro"))
        self.assertTrue(j.pagina_config.botoes_tema["escuro"].isChecked())
        self.assertFalse(j.pagina_config.botoes_tema["claro"].isChecked())

    def test_erro_ao_salvar_tema_fica_visivel(self):
        j = self.j
        with mock.patch.object(j.banco, "definir", side_effect=sqlite3.OperationalError("bloqueado")):
            j.definir_tema("escuro")
        self.assertFalse(j.pagina_config.erro_tema.isHidden())
        self.assertIn("bloqueado", j.pagina_config.erro_tema.text())

    def test_zerar_exige_confirmacao(self):
        j = self.j
        j.banco.concluir_licao(LICOES[0].id)
        j.mostrar_configuracoes()
        cfg = j.pagina_config
        self.assertFalse(cfg.botao_zerar.isHidden())
        self.assertTrue(cfg._confirmacao.isHidden())
        cfg.botao_zerar.click()
        self.assertFalse(cfg._confirmacao.isHidden())
        self.assertIn(LICOES[0].id, j.banco.licoes_concluidas())  # ainda não apagou
        self.assertEqual("perigo", cfg.confirmar.property("variante"))
        self.assertNotEqual("perigo", cfg.botao_zerar.property("variante"))
        cfg.cancelar.click()
        self.assertTrue(cfg._confirmacao.isHidden())
        self.assertIn(LICOES[0].id, j.banco.licoes_concluidas())
        cfg.botao_zerar.click()
        cfg.confirmar.click()
        self.assertEqual(set(), j.banco.licoes_concluidas())
        self.assertEqual(j.TELA_TRILHA, j.telas.currentIndex())

    def test_erro_ao_zerar_mostra_texto_e_acao(self):
        j = self.j
        j.mostrar_configuracoes()
        with mock.patch.object(j.banco, "zerar_progresso", side_effect=sqlite3.OperationalError("travado")):
            j.pagina_config.botao_zerar.click()
            j.pagina_config.confirmar.click()
        self.assertFalse(j.pagina_config.erro_zerar.isHidden())
        self.assertIn("tente de novo", j.pagina_config.erro_zerar.text())

    def test_mostra_versao(self):
        from tatica import __version__
        textos = [l.text() for l in self.j.pagina_config.findChildren(
            type(self.j.trilha.cabecalho.titulo))]
        self.assertTrue(any(__version__ in t for t in textos))


class TestErroAoAbrirBase(Base):
    def test_arquivo_invalido_mostra_erro_no_card_da_base(self):
        j = self.j
        j.abrir_base("/caminho/que/nao/existe.csv")
        self.assertIn("Não foi possível abrir a base", j.trilha.base_titulo.text())
        self.assertIn("Escolha outro arquivo", j.trilha.base_texto.text())
        self.assertEqual("rosa", j.trilha.card_base.property("tom"))
        j.abrir_base(Path(__file__).parent.parent / "dados" / "exemplo.csv")
        self.assertNotIn("Não foi possível", j.trilha.base_titulo.text())


class TestAtualizacaoRepetida(Base):
    def test_estatisticas_pode_ser_aberta_varias_vezes_e_atualiza_lateral(self):
        self.j.mostrar_estatisticas()
        self.fazer_licao(LICOES[0], 10)
        self.j.mostrar_estatisticas()
        self.j.mostrar_estatisticas()
        self.assertEqual(1, self.j.pagina_estatisticas.temas.count())
        self.assertIn(str(self.j.banco.xp_total()), self.j.navegacao.xp.text())

    def test_resultado_repetido_nao_acumula_selos(self):
        self.fazer_licao(LICOES[0], 10)
        self.fazer_licao(LICOES[1], 10)
        r = self.j.pagina_resultado
        self.assertLessEqual(r.selos.count(), 2)


class TestRever(Base):
    """Setas do teclado: rever lances sem alterar o exercício."""

    def abrir(self):
        j = self.j
        j.iniciar(LICOES[0])
        j.timer.stop()
        j._adversario()
        return j

    def test_voltar_mostra_posicao_anterior_e_bloqueia_jogo(self):
        j = self.abrir()
        self.assertTrue(j.tabuleiro.ativo)
        j._rever_lances("voltar")
        self.assertFalse(j.nav.ao_vivo)
        self.assertFalse(j.tabuleiro.ativo)
        self.assertEqual(j.tabuleiro.board.fen(), chess.Board(j.sessao.puzzle.fen).fen())
        self.assertFalse(j.aviso_vista.isHidden())

    def test_avancar_volta_ao_presente_e_libera_jogo(self):
        j = self.abrir()
        j._rever_lances("voltar")
        j._rever_lances("avancar")
        self.assertTrue(j.nav.ao_vivo)
        self.assertTrue(j.tabuleiro.ativo)
        self.assertTrue(j.aviso_vista.isHidden())
        self.assertEqual(j.tabuleiro.board.fen(), j.sessao.board.fen())

    def test_inicio_e_fim(self):
        j = self.abrir()
        j._rever_lances("inicio")
        self.assertEqual(j.nav.indice, 0)
        j._rever_lances("fim")
        self.assertTrue(j.nav.ao_vivo)

    def test_nao_altera_o_exercicio(self):
        j = self.abrir()
        indice, erros = j.sessao.indice, j.sessao.erros
        j._rever_lances("voltar")
        self.assertEqual((j.sessao.indice, j.sessao.erros), (indice, erros))

    def test_lance_do_adversario_nao_arrasta_quem_revisa(self):
        longos = [p for p in BASE if len(p.moves) >= 4]  # precisa de réplica do adversário
        self.j.grupos[LICOES[0].id] = [dataclasses.replace(longos[i % len(longos)], id=f"l{i}")
                                       for i in range(12)]
        j = self.abrir()
        j._tentar(chess.Move.from_uci(j.sessao.puzzle.moves[j.sessao.indice]))
        self.assertFalse(j.sessao.resolvido)
        j._rever_lances("inicio")
        j._adversario()
        self.assertEqual(j.nav.indice, 0)
        self.assertFalse(j.tabuleiro.ativo)
        j._rever_lances("fim")
        self.assertTrue(j.tabuleiro.ativo)

    def test_novo_exercicio_comeca_ao_vivo(self):
        j = self.abrir()
        j._rever_lances("voltar")
        j.timer.stop()
        j._carregar_exercicio()
        self.assertTrue(j.nav.ao_vivo)
        self.assertTrue(j.aviso_vista.isHidden())

    def test_atalhos_so_valem_na_tela_de_exercicio(self):
        j = self.abrir()
        self.assertTrue(all(a.isEnabled() for a in j.atalhos))
        j.mostrar_trilha()
        self.assertFalse(any(a.isEnabled() for a in j.atalhos))

    def test_animacao_do_lance_errado_vai_e_volta(self):
        j = self.abrir()
        certo = j.sessao.puzzle.moves[j.sessao.indice]
        errado = next(m for m in j.sessao.board.legal_moves if m.uci() != certo)
        j._tentar(errado)
        t = j.tabuleiro
        self.assertTrue(t._ida_volta)
        self.assertEqual(t._ocultas, {errado.from_square})
        self.assertEqual(t.board.fen(), j.sessao.board.fen())  # posição não mudou


class TestOrdemPorRating(Base):
    def test_exercicios_da_licao_vem_do_mais_facil_ao_mais_dificil(self):
        j = self.j
        grupo = [dataclasses.replace(BASE[i % len(BASE)], id=f"x{i}", rating=2000 - i * 37)
                 for i in range(40)]
        j.grupos[LICOES[0].id] = grupo
        j.iniciar(LICOES[0])
        j.timer.stop()
        ratings = [p.rating for p in j.puzzles]
        self.assertEqual(ratings, sorted(ratings))
