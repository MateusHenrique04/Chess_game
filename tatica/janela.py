"""Telas de trilha e de exercício."""
import random
import sqlite3
import time
from datetime import date

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel,
                               QGridLayout, QMainWindow, QMessageBox,
                               QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout,
                               QWidget)

from .banco import REVISAO_ANDAMENTO
from .componentes import (BadgeEstado, BarraProgresso, BlocoUnidade, BotaoPrimario,
                          BotaoSecundario, CabecalhoTela, Card, CartaoLicao,
                          NavegacaoLateral, PainelFeedback, definir_propriedade)
from .curriculo import (DESCRICOES, EXERCICIOS, LICOES, MINIMO, UNIDADES,
                        aprovado, liberada)
from .estatisticas import linhas_estatisticas
from .gamificacao import (CONQUISTAS, XP_COM_ERRO, XP_LICAO, XP_PERFEITO,
                           coletar, novas, progresso_nivel)
from .historico import Navegador, posicoes
from .importador import assinatura, carregar_por_licao
from .puzzle import Sessao
from .revisao import (NIVEL_MAXIMO, FiltroRevisao, descrever_data, faixa_de_rating, motivo,
                      nome_tema, resumo_da_sessao, temas_taticos)
from .tela_revisao import DadosRevisao, TelaRevisao
from .trilha_estado import (ATUAL, estados_das_licoes,
                            mensagem_inicial, texto_base)
from .temas import TEMA_PADRAO, TEMAS, estilo
from .tabuleiro import Tabuleiro
from .telas import (Resultado, TelaConfiguracoes, TelaEstatisticas,
                    TelaResultado)

class Janela(QMainWindow):
    (TELA_TRILHA, TELA_EXERCICIO, TELA_ESTATISTICAS, TELA_CONFIG,
     TELA_RESULTADO, TELA_REVISAO) = range(6)

    def __init__(self, banco, caminho=None):
        super().__init__()
        self.banco = banco
        self.tentativa, self.inicio = None, 0.0
        self.setWindowTitle("Treino de tática")
        self.tema = banco.valor("tema", TEMA_PADRAO)
        self.setStyleSheet(estilo(self.tema))
        self.setMinimumSize(900, 640)
        self.resize(1100, 720)
        self.grupos, self.licao, self.sessao = {}, None, None
        self.puzzles, self.posicao, self.acertos = [], 0, 0
        self.caminho = None
        self.erro_base = None
        self.revisao = False
        self.filtro_revisao = FiltroRevisao()  # último filtro usado na revisão
        self.revelou = False       # espiou o melhor lance neste exercício
        self._fechada = False      # a tentativa atual já foi para o agendamento
        self.xp_sessao, self.tempos = 0, []
        self.nav = Navegador()   # qual lance do exercício está na tela
        self.dica_move = None    # seta de "melhor lance" a restaurar ao voltar ao presente
        # Um único timer: trocar de exercício cancela o lance pendente.
        self.timer = QTimer(self, singleShot=True, interval=600)
        self.timer.timeout.connect(self._adversario)

        self.tabuleiro = Tabuleiro()
        self.tabuleiro.lance.connect(self._tentar)
        self.nome_licao = QLabel(objectName="titulo", wordWrap=True)
        self.nome_licao.setStyleSheet("font-size: 22px;")
        self.situacao = QLabel(objectName="situacao")
        self.info = QLabel(objectName="subtitulo", wordWrap=True)
        self.explicacao = QLabel(wordWrap=True)
        self.feedback = PainelFeedback()
        self.progresso = QLabel(objectName="subtitulo", wordWrap=True)
        self.aviso_vista = QLabel(objectName="subtitulo", wordWrap=True)
        self.aviso_vista.setVisible(False)
        self.avancar = BotaoPrimario()
        self.avancar.clicked.connect(self._avancar)
        self.aviso_pular = QLabel("Pular conta como erro e envia o exercício para a revisão.",
                                  objectName="subtitulo", wordWrap=True)
        self.dica = BotaoSecundario("Ver melhor lance")
        self.dica.clicked.connect(self._ver_melhor_lance)
        self.dica.setVisible(False)
        self.barra_licao = BarraProgresso(altura=16, tom="verde")
        self.conquistas = QLabel(wordWrap=True)

        # Cabeçalho do exercício: sair, progresso grosso, contador, XP e sequência.
        self.sair = BotaoSecundario("← Sair")
        self.sair.setFixedWidth(104)
        self.sair.clicked.connect(self._sair)
        self.contador = QLabel(objectName="numero")
        self.contador.setStyleSheet("font-size: 16px;")
        self.xp_exercicio = BadgeEstado("", "amarelo")
        self.chama_exercicio = BadgeEstado("", "cinza")
        self.selo_revisao = BadgeEstado("REVISÃO", "rosa")
        self.selo_revisao.setVisible(False)
        topo = QHBoxLayout()
        topo.setSpacing(14)
        topo.addWidget(self.sair)
        topo.addWidget(self.barra_licao, 1)
        topo.addWidget(self.selo_revisao)
        topo.addWidget(self.contador)
        topo.addWidget(self.xp_exercicio)
        topo.addWidget(self.chama_exercicio)

        painel = Card()
        painel.setFixedWidth(300)
        coluna = QVBoxLayout(painel)
        coluna.setContentsMargins(18, 18, 18, 18)
        coluna.setSpacing(8)
        for w in (self.nome_licao, self.situacao, self.info, self.explicacao):
            coluna.addWidget(w)
        coluna.addStretch()
        coluna.addWidget(self.aviso_vista)
        coluna.addWidget(self.progresso)
        coluna.addWidget(self.dica)
        coluna.addWidget(self.feedback)
        coluna.addWidget(self.avancar)
        coluna.addWidget(self.aviso_pular)

        corpo_ex = QHBoxLayout()
        corpo_ex.setSpacing(20)
        corpo_ex.addWidget(self.tabuleiro, 1)
        corpo_ex.addWidget(painel)
        centro = QWidget(objectName="tela")
        pagina_ex = QVBoxLayout(centro)
        pagina_ex.setContentsMargins(28, 20, 28, 24)
        pagina_ex.setSpacing(16)
        pagina_ex.addLayout(topo)
        pagina_ex.addLayout(corpo_ex, 1)
        self.exercicio = centro
        self.trilha = QWidget(objectName="tela")
        pagina = QVBoxLayout(self.trilha)
        pagina.setContentsMargins(32, 24, 32, 24)
        pagina.setSpacing(16)
        # Cabeçalho: saudação, nível e sequência.
        self.saudacao = CabecalhoTela("Vamos treinar?")
        self.texto_nivel = QLabel(objectName="numero")
        self.texto_nivel.setStyleSheet("font-size: 16px;")
        self.barra_nivel = BarraProgresso(altura=14, tom="amarelo")
        self.chama = BadgeEstado()
        cab = Card()
        cab_l = QGridLayout(cab)
        cab_l.setContentsMargins(20, 16, 20, 16)
        cab_l.addWidget(self.saudacao, 0, 0)
        cab_l.addWidget(self.chama, 0, 1, Qt.AlignRight | Qt.AlignTop)
        cab_l.addWidget(self.texto_nivel, 1, 0, 1, 2)
        cab_l.addWidget(self.barra_nivel, 2, 0, 1, 2)

        # Caminho de aprendizagem: um bloco por unidade, lições ligadas por linha.
        conteudo = QWidget()
        lista = QVBoxLayout(conteudo)
        lista.setContentsMargins(0, 0, 12, 0)
        lista.setSpacing(16)
        self.cartoes, self.blocos = {}, {}
        for nome, licoes in UNIDADES.items():
            bloco = BlocoUnidade(nome, DESCRICOES.get(nome, ""))
            lista.addWidget(bloco)
            self.blocos[nome] = bloco
            for licao in licoes:
                cartao = CartaoLicao(licao)
                cartao.aberta.connect(self.iniciar)
                bloco.adicionar(cartao)
                self.cartoes[licao.id] = cartao
        lista.addStretch()
        self.rolagem = QScrollArea(widgetResizable=True)
        self.rolagem.setWidget(conteudo)
        self.rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # Cards de ação rápida ao lado da trilha.
        self.card_revisao = Card("rosa")
        rev = QVBoxLayout(self.card_revisao)
        rev.setContentsMargins(16, 14, 16, 14)
        rev.addWidget(QLabel("Revisar erros", objectName="unidade"))
        self.texto_revisao = QLabel(wordWrap=True)
        self.botao_revisao = BotaoPrimario("Iniciar revisão")
        self.botao_revisao.clicked.connect(lambda: self.iniciar_revisao())
        rev.addWidget(self.texto_revisao)
        rev.addWidget(self.botao_revisao)
        self.card_base = Card()
        base = QVBoxLayout(self.card_base)
        base.setContentsMargins(16, 14, 16, 14)
        base.addWidget(QLabel("Base Lichess", objectName="unidade"))
        self.aviso = QLabel(wordWrap=True)
        self.botao_base = BotaoPrimario("Escolher base do Lichess")
        self.botao_base.clicked.connect(self._escolher)
        base.addWidget(self.aviso)
        base.addWidget(self.botao_base)
        self.card_conquistas = Card()
        conq = QVBoxLayout(self.card_conquistas)
        conq.setContentsMargins(16, 14, 16, 14)
        conq.addWidget(QLabel("Conquistas", objectName="unidade"))
        conq.addWidget(self.conquistas)
        self.lateral = QVBoxLayout()
        self.lateral.setSpacing(14)
        self.lateral.addWidget(self.card_base)
        self.lateral.addWidget(self.card_revisao)
        self.lateral.addWidget(self.card_conquistas)
        self.lateral.addStretch()
        interior = QWidget()
        interior.setLayout(self.lateral)
        self.lateral.setContentsMargins(0, 0, 8, 0)
        coluna_lateral = QScrollArea(widgetResizable=True)
        coluna_lateral.setWidget(interior)
        coluna_lateral.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        coluna_lateral.setFixedWidth(266)

        pagina.addWidget(cab)
        miolo = QHBoxLayout()
        miolo.setSpacing(20)
        miolo.addWidget(self.rolagem, 1)
        miolo.addWidget(coluna_lateral)
        pagina.addLayout(miolo, 1)

        self.pagina_estatisticas = TelaEstatisticas()
        self.pagina_config = TelaConfiguracoes(list(TEMAS))
        self.pagina_config.tema_escolhido.connect(self.definir_tema)
        self.pagina_config.escolher_base.connect(self._escolher)
        self.pagina_config.zerar.connect(self.zerar_progresso)
        self.pagina_resultado = TelaResultado()
        self.pagina_resultado.acao.connect(self._acao_resultado)
        self.pagina_revisao = TelaRevisao()
        self.pagina_revisao.iniciar.connect(lambda f: self.iniciar_revisao(filtro=f))
        self.pagina_revisao.continuar.connect(self.retomar_revisao)
        self.pagina_revisao.filtros_alterados.connect(self._atualizar_disponiveis)

        self.telas = QStackedWidget()
        self.telas.addWidget(self.trilha)
        self.telas.addWidget(self.exercicio)
        self.telas.addWidget(self.pagina_estatisticas)
        self.telas.addWidget(self.pagina_config)
        self.telas.addWidget(self.pagina_resultado)
        self.telas.addWidget(self.pagina_revisao)
        self.navegacao = NavegacaoLateral()
        self.navegacao.navegar.connect(self._navegar)
        # Setas rever lances. QShortcut vence os botões, que usariam as setas
        # para mudar o foco; só ficam ligados na tela de exercício.
        self.atalhos = []
        for tecla, acao in (("Left", "voltar"), ("Right", "avancar"), ("Up", "inicio"),
                            ("Home", "inicio"), ("Down", "fim"), ("End", "fim")):
            atalho = QShortcut(QKeySequence(tecla), self)
            atalho.setEnabled(False)
            atalho.activated.connect(lambda a=acao: self._rever_lances(a))
            self.atalhos.append(atalho)
        self.telas.currentChanged.connect(
            lambda i: [a.setEnabled(i == self.TELA_EXERCICIO) for a in self.atalhos])
        # Na tela de exercício o tabuleiro é o foco: a navegação some.
        self.telas.currentChanged.connect(
            lambda i: self.navegacao.setVisible(
                i not in (self.TELA_EXERCICIO, self.TELA_RESULTADO)))
        raiz = QWidget()
        corpo = QHBoxLayout(raiz)
        corpo.setContentsMargins(0, 0, 0, 0)
        corpo.setSpacing(0)
        corpo.addWidget(self.navegacao)
        corpo.addWidget(self.telas, 1)
        self.setCentralWidget(raiz)
        # Puzzles já importados ficam no banco: abrir o app não relê a base.
        self.grupos = self.banco.carregar_grupos()
        if caminho:
            self.abrir_base(caminho)
        self.mostrar_trilha()

    def _navegar(self, chave):
        {"trilha": self.mostrar_trilha, "revisao": self.mostrar_revisao,
         "estatisticas": self.mostrar_estatisticas,
         "config": self.mostrar_configuracoes}[chave]()

    def _escolher(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Base de puzzles", "", "Puzzles (*.csv *.zst)")
        if caminho:
            self.abrir_base(caminho)

    def abrir_base(self, caminho):
        """Usa o cache do banco se ele corresponde a esta base e a este currículo."""
        try:
            chave = assinatura(caminho, LICOES)
            if chave != self.banco.assinatura():
                QApplication.setOverrideCursor(Qt.WaitCursor)
                try:
                    # Leitura única da base; pode levar alguns segundos.
                    grupos = carregar_por_licao(caminho, LICOES)
                finally:
                    QApplication.restoreOverrideCursor()
                self.banco.guardar_grupos(grupos, chave)
            self.grupos = self.banco.carregar_grupos()
            self.caminho = str(caminho)
            self.erro_base = None
        except Exception as erro:  # fronteira da interface: mostrar ao usuário
            self.erro_base = str(erro) or erro.__class__.__name__
        self.mostrar_trilha()

    def mostrar_trilha(self):
        self.timer.stop()
        self._atualizar_cabecalho()
        concluidas = self.banco.licoes_concluidas()
        andamentos = self.banco.andamentos()
        contagens = {l.id: len(self.grupos.get(l.id, ())) for l in LICOES}
        estados = estados_das_licoes(LICOES, concluidas, andamentos, contagens)
        for licao in LICOES:
            e = estados[licao.id]
            self.cartoes[licao.id].definir(e.estado, e.clicavel, e.percentual)
        for nome, licoes in UNIDADES.items():
            feitas = sum(l.id in concluidas for l in licoes)
            atual = any(estados[l.id].estado == ATUAL for l in licoes)
            self.blocos[nome].definir_progresso(feitas, len(licoes), atual)
        faltam = [l.nome for l in LICOES if contagens[l.id] < EXERCICIOS]
        tem_base = any(self.grupos.values())
        texto, tom = texto_base(tem_base, sum(contagens.values()), faltam, self.erro_base)
        self.aviso.setText(texto)
        self.card_base.definir_tom(tom)
        self.botao_base.setProperty("variante", "" if not tem_base else "secundario")
        self.botao_base.style().unpolish(self.botao_base)
        self.botao_base.style().polish(self.botao_base)
        # Sem base, o card da base é o destaque; com base, ele cede o topo.
        self.lateral.insertWidget(0 if not tem_base else 1, self.card_base)
        QTimer.singleShot(0, self._rolar_ate_atual)
        resumo = self.banco.obter_resumo_revisao()
        pendentes = resumo["pendentes"]
        self.texto_revisao.setText(
            f"{pendentes} exercício(s) para revisar. A revisão não altera o desbloqueio."
            if pendentes else "Nenhum exercício pendente. Bom trabalho!")
        self.botao_revisao.setEnabled(pendentes > 0)
        self.navegacao.definir_revisao(pendentes, resumo["futuros"])
        self.navegacao.marcar("trilha")
        self.telas.setCurrentIndex(self.TELA_TRILHA)

    def _rolar_ate_atual(self):
        for licao in LICOES:
            cartao = self.cartoes[licao.id]
            if cartao.estado == ATUAL and cartao.isVisible():
                self.rolagem.ensureWidgetVisible(cartao, 0, 80)
                return

    def mostrar_estatisticas(self):
        self._atualizar_cabecalho()
        self.pagina_estatisticas.definir(
            self.banco.resumo(), self.banco.desempenho_por_licao(), LICOES,
            coletar(self.banco, date.today()), self.banco.xp_total(),
            self.banco.obter_resumo_revisao())
        self.navegacao.marcar("estatisticas")
        self.telas.setCurrentIndex(self.TELA_ESTATISTICAS)

    def mostrar_configuracoes(self):
        self._atualizar_cabecalho()
        self.pagina_config.definir(self.tema, self.banco.caminho, self.caminho)
        self.navegacao.marcar("config")
        self.telas.setCurrentIndex(self.TELA_CONFIG)

    def alternar_tema(self):
        nomes = list(TEMAS)
        atual = self.tema if self.tema in nomes else TEMA_PADRAO
        self.definir_tema(nomes[(nomes.index(atual) + 1) % len(nomes)])

    def definir_tema(self, nome):
        self.tema = nome if nome in TEMAS else TEMA_PADRAO
        erro = ""
        try:
            self.banco.definir("tema", self.tema)
        except sqlite3.Error as e:
            erro = (f"Preferência de tema não salva: {e}. O tema vale até fechar o "
                    "app; verifique se o arquivo de progresso está liberado.")
        self.setStyleSheet(estilo(self.tema))
        self.mostrar_configuracoes()
        self.pagina_config.mostrar_erro_tema(erro)

    def zerar_progresso(self):
        """Chamado depois da confirmação na própria tela de configurações."""
        try:
            self.banco.zerar_progresso()
        except sqlite3.Error as erro:
            self.pagina_config.mostrar_erro_zerar(
                f"Não foi possível zerar o progresso: {erro}. Feche outros programas "
                "que usam o arquivo e tente de novo.")
            return
        self.mostrar_trilha()

    def _rating_foco(self):
        """Meio da faixa da lição atual da trilha (referência dos filtros de rating)."""
        feitas = self.banco.licoes_concluidas()
        atual = next((l for l in LICOES if l.id not in feitas), LICOES[-1])
        return (atual.rating_min + atual.rating_max) // 2

    def _listar_revisao(self, filtro, limite):
        minimo, maximo = faixa_de_rating(filtro, foco := self._rating_foco())
        return self.banco.listar_revisoes(
            limite, filtro.tema, minimo, maximo, rating_foco=foco,
            ordem=filtro.ordem, antecipar=filtro.antecipar)

    def _atualizar_disponiveis(self, filtro):
        self.pagina_revisao.definir_disponiveis(len(self._listar_revisao(filtro, 10 ** 6)))

    def _sessao_salva(self):
        """(ids, posição, acertos) da sessão pausada, se ainda for válida."""
        salvo = self.banco.andamento(REVISAO_ANDAMENTO)
        if not salvo:
            return None
        ids, posicao, acertos = salvo
        if len(self.banco.puzzles_por_id(ids)) != len(ids) or posicao >= len(ids):
            self.banco.limpar_andamento(REVISAO_ANDAMENTO)
            return None
        return ids, posicao, acertos

    def atualizar_resumo_revisao(self):
        """Lê o resumo no banco e entrega à tela (a tela nunca lê o banco)."""
        hoje = date.today()
        r = self.banco.obter_resumo_revisao(hoje)
        urgente = r["mais_urgente"]
        salva = self._sessao_salva()
        self.pagina_revisao.definir(DadosRevisao(
            atrasados=r["atrasados"], para_hoje=r["para_hoje"], novos=r["novos"],
            dominados=r["dominados"], temas=r["temas"],
            sequencia_dias=coletar(self.banco, hoje).sequencia, futuros=r["futuros"],
            em_revisao=r["total"], proxima=descrever_data(r["proxima"], hoje) if r["proxima"] else "",
            foco=r["foco"] or "", motivo=motivo(urgente, hoje) if urgente else "",
            revisados_hoje=r["revisados_hoje"],
            sessao_salva=f"{salva[1]} de {len(salva[0])}" if salva else ""))
        self._atualizar_disponiveis(self.pagina_revisao.filtro())
        self.navegacao.definir_revisao(r["pendentes"], r["futuros"])

    def mostrar_revisao(self):
        self.timer.stop()
        self._atualizar_cabecalho()
        self.atualizar_resumo_revisao()
        self.navegacao.marcar("revisao")
        self.telas.setCurrentIndex(self.TELA_REVISAO)

    def iniciar_revisao(self, tema=None, limite=10, filtro=None):
        """Sessão de revisão: os mais urgentes primeiro. Não afeta a trilha."""
        filtro = filtro or FiltroRevisao(tema=tema, limite=limite)
        puzzles = self._listar_revisao(filtro, filtro.limite)
        if not puzzles:
            return
        self.filtro_revisao = filtro
        self._abrir_revisao(puzzles, 0, 0)
        self._guardar_andamento()

    def retomar_revisao(self):
        salva = self._sessao_salva()
        if salva:
            ids, posicao, acertos = salva
            self._abrir_revisao(self.banco.puzzles_por_id(ids), posicao, acertos)

    def _abrir_revisao(self, puzzles, posicao, acertos):
        self.revisao, self.licao = True, None
        self.puzzles, self.posicao, self.acertos = puzzles, posicao, acertos
        self.xp_sessao, self.tempos = 0, []
        self.explicacao.setText("Refaça os exercícios que você errou ou pulou. "
                                "A revisão não altera o desbloqueio das lições.")
        self.navegacao.marcar("revisao")
        self.telas.setCurrentIndex(self.TELA_EXERCICIO)
        self._carregar_exercicio()

    def finalizar_revisao(self):
        self.timer.stop()
        try:
            self.banco.limpar_andamento(REVISAO_ANDAMENTO)
            estados = self.banco.estados_revisao(p.id for p in self.puzzles)
        except sqlite3.Error:
            estados = []
        detalhes = resumo_da_sessao(estados, date.today())
        if self.tempos:
            detalhes.append(f"Tempo médio: {sum(self.tempos) / len(self.tempos):.0f} s"
                            f"  ·  melhor: {min(self.tempos):.0f} s")
        self._mostrar_resultado(Resultado(
            "revisao", self.acertos, len(self.puzzles),
            xp_linhas=[f"+{self.xp_sessao} XP"] if self.xp_sessao else [],
            detalhes=detalhes, tem_pendentes=self._ha_pendentes()))

    def iniciar(self, licao):
        self.revisao = False
        retomado = self._retomar(licao)
        if not retomado:
            feitos = self.banco.resolvidos()
            grupo = self.grupos[licao.id]
            # Sorteia dando preferência aos ainda não resolvidos.
            sorteados = sorted(random.sample(grupo, len(grupo)),
                               key=lambda p: p.id in feitos)[:EXERCICIOS]
            self.puzzles = sorted(sorteados, key=lambda p: p.rating)  # do mais fácil ao mais difícil
            self.posicao, self.acertos = 0, 0
        self.licao = licao
        self.explicacao.setText(licao.explicacao)
        if self.posicao >= len(self.puzzles):  # parou depois do último exercício
            self._finalizar()
            return
        self._guardar_andamento()
        self.telas.setCurrentIndex(self.TELA_EXERCICIO)
        self._carregar_exercicio()

    def _retomar(self, licao) -> bool:
        """Restaura uma lição em andamento; False se não houver (ou estiver inválida)."""
        salvo = self.banco.andamento(licao.id)
        if not salvo:
            return False
        ids, posicao, acertos = salvo
        por_id = {p.id: p for p in self.grupos.get(licao.id, ())}
        if not all(i in por_id for i in ids):
            self.banco.limpar_andamento(licao.id)
            return False
        self.puzzles = [por_id[i] for i in ids]
        self.posicao, self.acertos = posicao, acertos
        return True

    def _guardar_andamento(self, posicao=None):
        posicao = self.posicao if posicao is None else posicao
        try:
            self.banco.salvar_andamento(
                REVISAO_ANDAMENTO if self.revisao else self.licao.id,
                [p.id for p in self.puzzles], posicao, self.acertos)
        except sqlite3.Error as erro:
            self._aviso_erro(f"Progresso não salvo: {erro}. Tente de novo ou feche outros programas que usam o arquivo.")

    def _carregar_exercicio(self):
        self.timer.stop()
        puzzle = self.puzzles[self.posicao]
        self.sessao = Sessao(puzzle)
        self.tentativa, self.inicio = None, time.monotonic()
        self.contado, self.revelou, self._fechada = False, False, False
        self._mostrar_progresso()
        cor = self.sessao.cor_do_jogador
        self.situacao.setText("⚪ Brancas jogam" if cor else "⚫ Pretas jogam")
        self.nome_licao.setText("Revisão inteligente" if self.revisao else self.licao.nome)
        self.selo_revisao.setVisible(self.revisao)
        self.contador.setText(f"Exercício {self.posicao + 1} de {len(self.puzzles)}")
        self.info.setText(self._texto_info(puzzle))
        definir_propriedade(self.exercicio, "modo", "revisao" if self.revisao else "")
        self._modo_botao(resolvido=False)
        self._atualizar_status_exercicio()
        self._feedback("O adversário está jogando...", "adversario")
        self._atualizar_dica()
        self.tabuleiro.orientacao = cor
        self.nav, self.dica_move = Navegador(), None
        self._exibir(animar=False)
        self.timer.start()

    def _texto_info(self, puzzle, resolvido=False):
        texto = f"Dificuldade (rating): {puzzle.rating}"
        if not self.revisao:
            return texto
        try:
            estado = self.banco.estado_revisao(puzzle.id)
        except sqlite3.Error:
            estado = None
        if estado:
            texto += (f"\nHistórico: {estado['erros']} erro(s) · nível {estado['nivel']}"
                      f" de {NIVEL_MAXIMO}")
        if resolvido:  # o tema só aparece depois de resolver, para não entregar o padrão
            temas = [nome_tema(t) for t in temas_taticos(puzzle.themes)]
            if temas:
                texto += "\nTemas: " + ", ".join(temas)
        return texto

    def _fechar_tentativa(self, pulou=False):
        """Entrega ao agendamento da revisão o resultado final da tentativa (uma vez)."""
        if self.sessao is None or self._fechada:
            return
        self._fechada = True
        try:
            self.banco.registrar_revisao(
                self.sessao.puzzle.id, self.sessao.resolvido, self.sessao.erros,
                pulou=pulou, revelou_lance=self.revelou)
        except sqlite3.Error as erro:
            self._aviso_erro(f"Progresso não salvo: {erro}. Tente de novo ou feche outros programas que usam o arquivo.")

    def closeEvent(self, evento):
        if self.telas.currentIndex() == self.TELA_EXERCICIO:
            self._fechar_tentativa()  # errou e fechou: o exercício não se perde
        super().closeEvent(evento)

    def _avancar(self):
        # Se resolveu, o exercício já foi contado e salvo em _tentar.
        # Pular não conta como acerto e entra na revisão.
        if not self.sessao.resolvido:
            self._registrar_pulo()
            self._fechar_tentativa(pulou=True)
        self.posicao += 1
        if self.posicao < len(self.puzzles):
            self._guardar_andamento()
            self._carregar_exercicio()
            return
        self._finalizar()

    def _registrar_pulo(self):
        try:
            self.tentativa = self.banco.registrar(
                self.sessao.puzzle, False, max(1, self.sessao.erros),
                time.monotonic() - self.inicio, self.tentativa)
        except sqlite3.Error as erro:
            self._aviso_erro(f"Progresso não salvo: {erro}. Tente de novo ou feche outros programas que usam o arquivo.")

    def _finalizar(self):
        self.timer.stop()
        total = len(self.puzzles)
        if self.revisao:
            self.finalizar_revisao()
            return
        linhas, proxima, aviso = [], None, ""
        passou = aprovado(self.acertos)
        try:
            self.banco.limpar_andamento(self.licao.id)  # próxima vez recomeça do zero
            if passou:
                antes = self.banco.licoes_concluidas()
                self.banco.concluir_licao(self.licao.id)
                ganho = self._conceder(XP_LICAO, "licao", self.licao.id)
                if ganho is None:
                    aviso = self._aviso_salvar()
                else:
                    ganhou, nivel, conquistas = ganho
                    linhas = ([f"+{XP_LICAO} XP"] if ganhou else []) \
                        + ([f"Nível {nivel}!"] if nivel else []) \
                        + [f"Conquista: {c.nome}" for c in conquistas]
                i = LICOES.index(self.licao) + 1
                if i < len(LICOES) and not liberada(LICOES[i], antes):
                    proxima = LICOES[i].nome
        except sqlite3.Error as erro:
            aviso = self._aviso_salvar(erro)
        self._mostrar_resultado(Resultado(
            "aprovado" if passou else "reprovado", self.acertos, total, MINIMO,
            linhas, proxima, self._ha_pendentes(), aviso))

    @staticmethod
    def _aviso_salvar(erro=None):
        return ("Não foi possível salvar o progresso"
                + (f" ({erro})" if erro else "")
                + ". Feche outros programas que usam o arquivo e refaça a lição.")

    def _ha_pendentes(self):
        try:
            return self.banco.total_para_revisar() > 0
        except sqlite3.Error:
            return False

    def _mostrar_resultado(self, resultado):
        self.pagina_resultado.definir(resultado)
        definir_propriedade(self.pagina_resultado, "modo",
                            "revisao" if resultado.tipo == "revisao" else "")
        self.navegacao.marcar(None)
        self.telas.setCurrentIndex(self.TELA_RESULTADO)

    def _acao_resultado(self, chave):
        if chave == "tentar" and self.licao:
            self.iniciar(self.licao)
        elif chave == "revisar":
            self.iniciar_revisao(filtro=self.filtro_revisao if self.revisao else None)
        elif chave == "voltar_revisao":
            self.mostrar_revisao()
        else:
            self.mostrar_trilha()

    def _adversario(self):
        self.sessao.jogar_adversario()
        self._nova_posicao()
        if self.sessao.indice == 1:
            self.inicio = time.monotonic()
            self._feedback("Encontre o melhor lance.", "espera")
        self._atualizar_dica()

    def _aviso_erro(self, texto):
        self.progresso.setText(texto)
        definir_propriedade(self.progresso, "estado", "erro")

    def _mostrar_progresso(self):
        self.progresso.setText(f"Acertos sem erro: {self.acertos}")
        definir_propriedade(self.progresso, "estado", "")
        self.barra_licao.setMaximum(max(len(self.puzzles), 1))
        self.barra_licao.setValue(self.posicao)

    def _atualizar_cabecalho(self):
        xp = self.banco.xp_total()
        nivel, no_nivel, exigido = progresso_nivel(xp)
        dias = coletar(self.banco, date.today()).sequencia
        self.navegacao.definir_status(nivel, xp, no_nivel, exigido, dias)
        self.texto_nivel.setText(f"Nível {nivel} — {no_nivel} / {exigido} XP")
        self.barra_nivel.definir(no_nivel, exigido)
        self.chama.definir(f"🔥 {dias} dia(s)", "amarelo" if dias else "cinza")
        self.saudacao.definir("Vamos treinar?", mensagem_inicial(
            any(self.grupos.values()), dias))
        obtidas = self.banco.conquistas()
        nomes = ", ".join(c.nome for c in CONQUISTAS if c.id in obtidas)
        self.conquistas.setText(
            f"Conquistas {len(obtidas)}/{len(CONQUISTAS)}: {nomes or 'nenhuma ainda'}")

    def _conceder(self, xp, motivo, ref):
        """Dá XP (uma vez por exercício/lição). Devolve (ganhou, nível novo ou None,
        conquistas) ou None se o banco falhar."""
        try:
            nivel = progresso_nivel(self.banco.xp_total())[0]
            ganhou = self.banco.dar_xp(xp, motivo, ref)
            self.banco.marcar_dia(date.today())
            obtidas = novas(coletar(self.banco, date.today()), self.banco.conquistas())
            for conquista in obtidas:
                self.banco.registrar_conquista(conquista.id)
            novo_nivel = progresso_nivel(self.banco.xp_total())[0]
        except sqlite3.Error as erro:
            self._aviso_erro(f"Progresso não salvo: {erro}. Tente de novo ou feche outros programas que usam o arquivo.")
            return None
        return ganhou, (novo_nivel if novo_nivel > nivel else None), obtidas

    def _premiar(self, xp, motivo, ref) -> str:
        """Como _conceder, mas devolve o texto do ganho para o painel de feedback."""
        ganho = self._conceder(xp, motivo, ref)
        if ganho is None:
            return ""
        ganhou, novo_nivel, obtidas = ganho
        if ganhou:
            self.xp_sessao += xp
        texto = f"  +{xp} XP" if ganhou else ""
        if novo_nivel:
            texto += f"\nNível {novo_nivel}!"
        return texto + "".join(f"\nConquista: {c.nome}" for c in obtidas)

    def _salvar(self):
        try:
            self.tentativa = self.banco.registrar(
                self.sessao.puzzle, self.sessao.resolvido, self.sessao.erros,
                time.monotonic() - self.inicio, self.tentativa)
            self._mostrar_progresso()
        except sqlite3.Error as erro:
            self._aviso_erro(f"Progresso não salvo: {erro}. Tente de novo ou feche outros programas que usam o arquivo.")

    def _feedback(self, texto, estado="espera"):
        """Estados: espera, parcial, certo, erro_res, errado, adversario."""
        self.feedback.definir(texto, estado)

    def _modo_botao(self, resolvido):
        """Pular (secundário) até resolver; depois Continuar (verde, largura total)."""
        self.avancar.setText("Continuar" if resolvido else "Pular")
        self.avancar.setProperty("variante", "sucesso" if resolvido else "secundario")
        definir_propriedade(self.avancar, "variante", "sucesso" if resolvido else "secundario")
        self.aviso_pular.setVisible(not resolvido)

    def _atualizar_status_exercicio(self):
        xp = self.banco.xp_total()
        dias = coletar(self.banco, date.today()).sequencia
        self.xp_exercicio.definir(f"⭐ {xp} XP", "amarelo")
        self.chama_exercicio.definir(f"🔥 {dias}", "amarelo" if dias else "cinza")

    def _tem_progresso(self):
        return bool(self.sessao) and (self.posicao > 0 or self.sessao.erros > 0
                                      or self.sessao.resolvido)

    def _confirmar_saida(self):
        return QMessageBox.question(
            self, "Sair do exercício",
            "Sair agora? O que você já resolveu fica salvo e você pode continuar depois."
        ) == QMessageBox.Yes

    def _sair(self):
        if self._tem_progresso() and not self._confirmar_saida():
            return
        self._fechar_tentativa()
        if self.revisao:
            self.mostrar_revisao()
        else:
            self.mostrar_trilha()

    def _exibir(self, animar=True, desfazendo=None):
        """Mostra no tabuleiro a posição escolhida em self.nav (só se joga na atual)."""
        board = posicoes(self.sessao.board)[self.nav.indice]
        ultimo = board.peek() if board.move_stack else None
        ativo = self.nav.ao_vivo and self.sessao.vez_do_jogador
        self.tabuleiro.mostrar(board, ultimo, ativo=ativo, animar=animar,
                               desfazendo=desfazendo)
        if ativo and self.dica_move:
            self.tabuleiro.mostrar_dica(self.dica_move)
        self._atualizar_aviso_vista()

    def _nova_posicao(self):
        """O exercício ganhou um lance. Quem revê lances antigos não é arrastado."""
        acompanhava = self.nav.ao_vivo
        self.nav.atualizar_total(len(self.sessao.board.move_stack) + 1)
        if acompanhava:
            self._exibir(animar=True)
        else:
            self._atualizar_aviso_vista()

    def _rever_lances(self, acao):
        """Setas: ← volta, → avança, ↑/Home início, ↓/End presente. Não altera o exercício."""
        if self.sessao is None or self.telas.currentIndex() != self.TELA_EXERCICIO:
            return
        antes = self.nav.indice
        if not getattr(self.nav, acao)():
            return
        passo = self.nav.indice - antes
        if passo == -1:
            self._exibir(desfazendo=self.sessao.board.move_stack[antes - 1])
        else:
            self._exibir(animar=passo == 1)

    def _atualizar_aviso_vista(self):
        ao_vivo = self.nav.ao_vivo
        self.aviso_vista.setVisible(not ao_vivo)
        if not ao_vivo:
            onde = ("Posição inicial" if self.nav.indice == 0
                    else f"Após o lance {self.nav.indice} de {self.nav.total - 1}")
            self.aviso_vista.setText(
                f"{onde}. Você só joga na posição atual: use → ou End para voltar.")

    def _atualizar_dica(self):
        """O botão de melhor lance só aparece depois de um erro neste exercício."""
        self.dica.setVisible(self.sessao.erros > 0 and not self.sessao.resolvido)
        self.dica.setEnabled(self.sessao.vez_do_jogador)

    def _ver_melhor_lance(self):
        if not self.sessao.vez_do_jogador:
            return
        move = self.sessao.revelar()  # conta como erro: o exercício não fica "limpo"
        self.revelou = True
        self._salvar()
        self.dica_move = move
        self.tabuleiro.mostrar_dica(move)
        self._feedback(f"Melhor lance: {self.sessao.board.san(move)} (seta no tabuleiro)."
                       " Jogue-o para continuar.", "espera")
        self._atualizar_dica()

    def _tentar(self, move):
        legal = move in self.sessao.board.legal_moves
        san = self.sessao.board.san(move) if legal else str(move)
        correto = self.sessao.tentar(move)
        self._salvar()
        if not correto:
            self.tabuleiro.marcar_erro(move)
            self._feedback(f"Não é esse lance ({san}). Observe a posição.", "errado")
            self._atualizar_dica()
            return
        self.dica_move = None
        self._nova_posicao()
        if self.sessao.resolvido:
            erros = self.sessao.erros
            bonus = ""
            self._fechar_tentativa()
            if self.revisao:
                self.info.setText(self._texto_info(self.sessao.puzzle, resolvido=True))
                if not erros:
                    self.tempos.append(time.monotonic() - self.inicio)
            if not self.contado:  # conta e salva já, para não perder se fechar agora
                self.contado = True
                self.acertos += not erros
                self._guardar_andamento(self.posicao + 1)
                self.barra_licao.setValue(self.posicao + 1)
                bonus = self._premiar(XP_COM_ERRO if erros else XP_PERFEITO,
                                      "exercicio", self.sessao.puzzle.id)
            self._modo_botao(resolvido=True)
            texto = "Perfeito!" if not erros else "Resolvido!"
            if bonus:
                texto += bonus if bonus.startswith("\n") else " " + bonus.strip()
            self._feedback(texto, "certo" if not erros else "erro_res")
            self._atualizar_status_exercicio()
            self._atualizar_dica()
        else:
            self._feedback("Correto. Continue.", "parcial")
            self.timer.start()
            self._atualizar_dica()
