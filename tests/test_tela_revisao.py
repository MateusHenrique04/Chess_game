"""Tela de revisão e fluxos da sessão (offscreen)."""
import dataclasses
import os
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import chess
from PySide6.QtWidgets import QApplication

from tatica.banco import REVISAO_ANDAMENTO, Banco
from tatica.importador import carregar
from tatica.janela import Janela
from tatica.temas import TEMAS

app = QApplication.instance() or QApplication([])
BASE = carregar(Path(__file__).parent.parent / "dados" / "exemplo.csv")
HOJE = date.today()


def puzzle(i, rating=700, temas=("fork", "short")):
    return dataclasses.replace(BASE[i % len(BASE)], id=f"r{i}", rating=rating, themes=temas)


class Base(unittest.TestCase):
    def setUp(self):
        self.j = Janela(Banco(":memory:"))

    def errar(self, puzzles, dia=HOJE):
        for x in puzzles:
            self.j.banco.registrar(x, True, 1, 1.0)
            self.j.banco.registrar_revisao(x.id, True, 1, hoje=dia)

    def limpar(self, x, dia):
        self.j.banco.registrar(x, True, 0, 1.0)
        self.j.banco.registrar_revisao(x.id, True, 0, hoje=dia)

    def abrir(self):
        self.j.mostrar_revisao()
        return self.j.pagina_revisao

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


class TestTela(Base):
    def test_sem_revisao_desativa_o_botao(self):
        t = self.abrir()
        self.assertFalse(t.botao.isEnabled())
        self.assertEqual("Nenhum puzzle para revisar agora", t.titulo.text())
        self.assertEqual(self.j.TELA_REVISAO, self.j.telas.currentIndex())
        self.assertFalse(self.j.navegacao.itens["revisao"].isEnabled())

    def test_revisao_futura_mostra_proxima_data_e_mantem_o_menu_ativo(self):
        x = puzzle(0)
        self.errar([x])
        self.limpar(x, HOJE)
        t = self.abrir()
        self.assertEqual("Amanhã", t.proxima.text())
        self.assertIn("amanhã", t.subtitulo.text())
        self.assertFalse(t.botao_antecipar.isHidden())
        self.assertTrue(self.j.navegacao.itens["revisao"].isEnabled())

    def test_revisao_atrasada_mostra_contagem(self):
        x = puzzle(0)
        self.errar([x], HOJE - timedelta(days=10))
        self.limpar(x, HOJE - timedelta(days=10))
        t = self.abrir()
        self.assertEqual("1 revisão atrasada", t.titulo.text())
        self.assertEqual("1", t.metricas["atrasados"].valor.text())
        self.assertIn("Revisão (1)", self.j.navegacao.itens["revisao"].text())

    def test_iniciar_abre_a_tela_de_exercicio(self):
        self.errar([puzzle(i) for i in range(3)])
        t = self.abrir()
        self.assertEqual("3 puzzles para revisar hoje", t.titulo.text())
        t.botao.click()
        self.j.timer.stop()
        self.assertEqual(self.j.TELA_EXERCICIO, self.j.telas.currentIndex())
        self.assertEqual("Revisão inteligente", self.j.nome_licao.text())
        self.assertFalse(self.j.selo_revisao.isHidden())
        self.assertEqual("Exercício 1 de 3", self.j.contador.text())
        self.assertEqual("Pular", self.j.avancar.text())

    def test_concluir_abre_o_resultado_sem_xp_de_licao_nem_desbloqueio(self):
        self.errar([puzzle(i) for i in range(3)])
        self.abrir().botao.click()
        for _ in range(3):
            self.resolver()
        self.j.timer.stop()
        r = self.j.pagina_resultado
        self.assertEqual(self.j.TELA_RESULTADO, self.j.telas.currentIndex())
        self.assertEqual("Revisão concluída", r.titulo.text())
        self.assertEqual("3 de 3 resolvidos sem erro", r.mensagem.text())
        self.assertTrue(r.proxima.isHidden())
        self.assertEqual(set(), self.j.banco.licoes_concluidas())
        textos = " ".join(r.detalhes.itemAt(i).widget().text() for i in range(r.detalhes.count()))
        self.assertIn("Amanhã: 3 puzzle(s)", textos)

    def test_resultado_oferece_continuar_ou_voltar(self):
        self.errar([puzzle(i) for i in range(2)])
        self.abrir().botao.click()
        self.resolver(perfeito=False)
        self.resolver(perfeito=False)  # erram: continuam elegíveis
        self.j.timer.stop()
        r = self.j.pagina_resultado
        self.assertEqual(("Continuar revisando", "Voltar à revisão"),
                         (r.primario.text(), r.secundario.text()))
        r.primario.click()
        self.j.timer.stop()
        self.assertEqual(self.j.TELA_EXERCICIO, self.j.telas.currentIndex())  # continuar atualiza a fila

    def test_sem_pendencias_so_oferece_voltar(self):
        self.errar([puzzle(0)])
        self.abrir().botao.click()
        self.resolver()
        self.j.timer.stop()
        r = self.j.pagina_resultado
        self.assertEqual("Voltar à revisão", r.primario.text())
        self.assertTrue(r.secundario.isHidden())
        r.primario.click()
        self.assertEqual(self.j.TELA_REVISAO, self.j.telas.currentIndex())
        self.assertEqual("Você resolveu todas as revisões de hoje", self.j.pagina_revisao.titulo.text())

    def test_filtro_vazio_explica_e_nao_inicia(self):
        self.errar([puzzle(0, 700, ("fork",))])
        t = self.abrir()
        t.combo_faixa.setCurrentIndex(1)           # faixa atual: 620 ± 200 inclui 700
        self.assertTrue(t.botao.isEnabled())
        self.j.banco.zerar_progresso()
        self.errar([puzzle(2, 2300, ("pin",))])    # fora da faixa
        t = self.abrir()
        t.combo_faixa.setCurrentIndex(1)
        self.assertFalse(t.botao.isEnabled())
        self.assertFalse(t.vazio.isHidden())
        self.assertIn("Nenhum puzzle", t.vazio.text())
        t.botao.click()
        self.assertEqual(self.j.TELA_REVISAO, self.j.telas.currentIndex())

    def test_filtro_por_tema_na_tela(self):
        self.errar([puzzle(0, 700, ("fork",)), puzzle(1, 700, ("pin",))])
        t = self.abrir()
        i = t.combo_tema.findData("pin")
        t.combo_tema.setCurrentIndex(i)
        self.assertEqual("Puzzles disponíveis: 1", t.disponiveis.text())
        t.botao.click()
        self.j.timer.stop()
        self.assertEqual(["r1"], [x.id for x in self.j.puzzles])

    def test_voltar_a_trilha(self):
        self.abrir()
        self.j.navegacao.itens["trilha"].click()
        self.assertEqual(self.j.TELA_TRILHA, self.j.telas.currentIndex())

    def test_barra_lateral_abre_a_tela_de_revisao(self):
        self.errar([puzzle(0)])
        self.j.mostrar_trilha()
        self.j.navegacao.itens["revisao"].click()
        self.assertEqual(self.j.TELA_REVISAO, self.j.telas.currentIndex())


class TestFluxos(Base):
    def test_fechar_a_janela_depois_de_errar_nao_perde_o_exercicio(self):
        j = self.j
        self.errar([puzzle(0)])
        j.iniciar_revisao()
        j.timer.stop()
        j._adversario()
        certo = j.sessao.puzzle.moves[j.sessao.indice]
        j._tentar(next(m for m in j.sessao.board.legal_moves if m.uci() != certo))
        j.close()
        self.assertEqual(2, j.banco.estado_revisao("r0")["erros"])

    def test_fechar_durante_o_lance_do_adversario(self):
        self.errar([puzzle(0)])
        self.j.iniciar_revisao()
        self.assertTrue(self.j.timer.isActive())
        self.j.close()       # sem erro na tentativa: nada a registrar, nada quebra
        self.assertEqual(1, self.j.banco.estado_revisao("r0")["erros"])

    def test_retomar_sessao_parcial(self):
        self.errar([puzzle(i) for i in range(4)])
        j = self.j
        j.iniciar_revisao()
        ids = [p.id for p in j.puzzles]
        self.resolver()
        j.timer.stop()
        self.assertIsNotNone(j.banco.andamento(REVISAO_ANDAMENTO))
        with mock.patch.object(j, "_confirmar_saida", return_value=True):
            j._sair()
        t = j.pagina_revisao
        self.assertEqual(j.TELA_REVISAO, j.telas.currentIndex())
        self.assertFalse(t.botao_continuar.isHidden())
        self.assertIn("1 de 4", t.botao_continuar.text())
        t.botao_continuar.click()
        j.timer.stop()
        self.assertEqual(ids, [p.id for p in j.puzzles])
        self.assertEqual("Exercício 2 de 4", j.contador.text())
        self.assertEqual(1, j.acertos)

    def test_sessao_concluida_nao_fica_salva(self):
        self.errar([puzzle(0)])
        self.j.iniciar_revisao()
        self.resolver()
        self.j.timer.stop()
        self.assertIsNone(self.j.banco.andamento(REVISAO_ANDAMENTO))

    def test_todos_errados_continuam_na_fila(self):
        self.errar([puzzle(i) for i in range(3)])
        self.j.iniciar_revisao()
        for _ in range(3):
            self.resolver(perfeito=False)
        self.j.timer.stop()
        self.assertEqual("0 de 3 resolvidos sem erro", self.j.pagina_resultado.mensagem.text())
        self.assertEqual(3, self.j.banco.total_para_revisar())

    def test_todos_limpos_saem_da_fila(self):
        self.errar([puzzle(i) for i in range(3)])
        self.j.iniciar_revisao()
        for _ in range(3):
            self.resolver()
        self.j.timer.stop()
        self.assertEqual(0, self.j.banco.total_para_revisar())
        self.assertEqual(3, self.j.acertos)

    def test_pular_agenda_para_hoje_e_conta_o_pulo(self):
        self.errar([puzzle(0)])
        self.j.iniciar_revisao()
        self.j.timer.stop()
        self.j.avancar.click()   # pular
        e = self.j.banco.estado_revisao("r0")
        self.assertEqual(1, e["pulos"])
        self.assertEqual(HOJE, e["proxima_em"])

    def test_ver_melhor_lance_nao_conta_como_limpo(self):
        j = self.j
        self.errar([puzzle(0)])
        j.iniciar_revisao()
        j.timer.stop()
        j._adversario()
        j._tentar(next(m for m in j.sessao.board.legal_moves
                       if m.uci() != j.sessao.puzzle.moves[j.sessao.indice]))
        j._ver_melhor_lance()
        while not j.sessao.resolvido:
            if j.sessao.vez_do_jogador:
                j._tentar(chess.Move.from_uci(j.sessao.puzzle.moves[j.sessao.indice]))
            else:
                j._adversario()
        e = j.banco.estado_revisao("r0")
        self.assertEqual(0, e["acertos"])
        self.assertEqual(HOJE, e["proxima_em"])

    def test_revisao_nao_altera_a_trilha(self):
        self.errar([puzzle(0)])
        antes = (self.j.banco.licoes_concluidas(), dict(self.j.banco.andamentos()))
        self.j.iniciar_revisao()
        self.resolver()
        self.j.timer.stop()
        self.assertEqual(antes[0], self.j.banco.licoes_concluidas())
        self.assertNotIn("__revisao__", [k for k in self.j.banco.andamentos()])

    def test_tema_so_aparece_depois_de_resolver(self):
        j = self.j
        self.errar([puzzle(0, 700, ("fork", "short"))])
        j.iniciar_revisao()
        j.timer.stop()
        self.assertNotIn("Garfo", j.info.text())
        self.assertIn("Histórico", j.info.text())
        j._adversario()
        while not j.sessao.resolvido:
            if j.sessao.vez_do_jogador:
                j._tentar(chess.Move.from_uci(j.sessao.puzzle.moves[j.sessao.indice]))
            else:
                j._adversario()
        self.assertIn("Temas: Garfo", j.info.text())
        self.assertNotIn("short", j.info.text())

    def test_alternar_tema_claro_e_escuro(self):
        self.errar([puzzle(0)])
        for nome in TEMAS:
            self.j.definir_tema(nome)
            self.j.mostrar_revisao()
            self.assertEqual("1 puzzle para revisar hoje", self.j.pagina_revisao.titulo.text())

    def test_sem_base_importada(self):
        self.assertEqual({}, {k: v for k, v in self.j.grupos.items() if v})
        t = self.abrir_sem_nada()
        self.assertFalse(t.botao.isEnabled())

    def abrir_sem_nada(self):
        self.j.mostrar_revisao()
        return self.j.pagina_revisao

    def test_muitos_puzzles_atrasados(self):
        lote = [puzzle(i, 600 + i) for i in range(300)]
        self.errar(lote, HOJE - timedelta(days=30))
        t = self.abrir()
        self.assertEqual("300 puzzles para revisar hoje", t.titulo.text())
        self.assertEqual("Puzzles disponíveis: 300", t.disponiveis.text())
        self.j.iniciar_revisao(limite=20)
        self.j.timer.stop()
        self.assertEqual(20, len(self.j.puzzles))

    def test_estatisticas_mostram_a_revisao(self):
        x = puzzle(0)
        self.errar([x, puzzle(1)], HOJE - timedelta(days=5))
        self.limpar(x, HOJE - timedelta(days=5))   # vence em 4 dias atrás: atrasado
        self.j.mostrar_estatisticas()
        c = self.j.pagina_estatisticas.cards
        self.assertEqual("1", c["rev_realizadas"].valor.text())
        self.assertEqual("100%", c["rev_taxa"].valor.text())
        self.assertEqual("1", c["rev_atrasadas"].valor.text())


if __name__ == "__main__":
    unittest.main()
