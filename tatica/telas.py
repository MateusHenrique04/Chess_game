"""Telas secundárias: resultado da lição, estatísticas e configurações.

Só apresentação. Os dados chegam prontos da `Janela`; nada aqui lê o banco.
"""
from dataclasses import dataclass, field

from PySide6.QtCore import QEasingCurve, QVariantAnimation, Qt, Signal
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QLayout, QScrollArea,
                               QVBoxLayout, QWidget)

from . import __version__
from .componentes import (BadgeEstado, BarraProgresso, BotaoPrimario,
                          BotaoSecundario, CabecalhoTela, Card, CardEstatistica,
                          definir_propriedade)
from .estatisticas import percentual


@dataclass
class Resultado:
    tipo: str                 # "aprovado", "reprovado" ou "revisao"
    acertos: int
    total: int
    minimo: int = 0
    xp_linhas: list = field(default_factory=list)  # ex.: ["+50 XP", "Nível 3!"]
    proxima: str | None = None      # lição recém-desbloqueada
    tem_pendentes: bool = False     # há exercícios para revisar
    aviso: str = ""                 # erro explícito, com ação de recuperação
    detalhes: list = field(default_factory=list)  # linhas extras (ex.: quando voltam)


class TelaResultado(QWidget):
    """Tela dedicada ao fim da lição ou da revisão."""

    acao = Signal(str)  # continuar | revisar | voltar_revisao | tentar | trilha

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tela")
        raiz = QVBoxLayout(self)
        raiz.addStretch()
        self.cartao = Card()
        self.cartao.setMaximumWidth(520)
        coluna = QVBoxLayout(self.cartao)
        coluna.setContentsMargins(32, 28, 32, 28)
        coluna.setSpacing(10)
        self.icone = QLabel(alignment=Qt.AlignCenter)
        self.icone.setFixedHeight(84)  # espaço para o ícone crescer na animação
        self.titulo = QLabel(objectName="titulo", alignment=Qt.AlignCenter, wordWrap=True)
        self.mensagem = QLabel(alignment=Qt.AlignCenter, wordWrap=True)
        self.selos = QHBoxLayout()
        self.selos.setAlignment(Qt.AlignCenter)
        self.extras = QVBoxLayout()
        self.extras.setAlignment(Qt.AlignCenter)
        self.detalhes = QVBoxLayout()
        self.proxima = QLabel(alignment=Qt.AlignCenter, wordWrap=True)
        self.aviso = QLabel(alignment=Qt.AlignCenter, wordWrap=True)
        self.aviso.setProperty("estado", "erro")
        self.primario = BotaoPrimario()
        self.secundario = BotaoSecundario()
        self.primario.clicked.connect(lambda: self.acao.emit(self._acoes[0]))
        self.secundario.clicked.connect(lambda: self.acao.emit(self._acoes[1]))
        self._acoes = ("trilha", "trilha")
        for w in (self.icone, self.titulo, self.mensagem):
            coluna.addWidget(w)
        coluna.addLayout(self.selos)
        coluna.addLayout(self.extras)
        coluna.addLayout(self.detalhes)
        for w in (self.proxima, self.aviso):
            coluna.addWidget(w)
        coluna.addSpacing(8)
        coluna.addWidget(self.primario)
        coluna.addWidget(self.secundario)
        linha = QHBoxLayout()
        linha.addStretch()
        linha.addWidget(self.cartao, 1)
        linha.addStretch()
        raiz.addLayout(linha)
        raiz.addStretch()
        self._pulo = QVariantAnimation(self, startValue=26, endValue=60, duration=520)
        self._pulo.setEasingCurve(QEasingCurve.OutBack)
        self._pulo.valueChanged.connect(
            lambda v: self.icone.setStyleSheet(f"font-size: {int(v)}px;"))

    def _limpar(self, layout):
        while layout.count():
            widget = layout.takeAt(0).widget()
            if widget:
                widget.setParent(None)  # some já; deleteLater só destrói depois
                widget.deleteLater()

    def definir(self, r: Resultado):
        self._limpar(self.selos)
        self._limpar(self.extras)
        self._limpar(self.detalhes)
        if r.tipo == "aprovado":
            icone, titulo, tom = "🎉", "Lição concluída!", "verde"
            mensagem = "Você passou desta lição. Continue assim!"
            self._acoes = ("continuar", "revisar")
            textos = ("Continuar jornada", "Revisar resultado")
        elif r.tipo == "revisao":
            icone, titulo, tom = "✅", "Revisão concluída", "rosa"
            mensagem = f"{r.acertos} de {r.total} resolvidos sem erro"
            if r.tem_pendentes:
                self._acoes = ("revisar", "voltar_revisao")
                textos = ("Continuar revisando", "Voltar à revisão")
            else:
                self._acoes = ("voltar_revisao", "voltar_revisao")
                textos = ("Voltar à revisão", "")
        else:
            icone, titulo, tom = "💪", "Quase lá!", "azul"
            mensagem = f"Você precisa de {r.minimo} acertos. Tente novamente."
            self._acoes = ("tentar", "trilha")
            textos = ("Tentar novamente", "Voltar à trilha")
        self.icone.setText(icone)
        self.titulo.setText(titulo)
        self.mensagem.setText(mensagem)
        self.cartao.definir_tom(tom)
        if r.tipo != "revisao":
            self.selos.addWidget(BadgeEstado(
                f"{r.acertos} de {r.total} acertos", "verde" if r.tipo == "aprovado" else "azul"))
        for i, linha in enumerate(r.xp_linhas):
            selo = BadgeEstado(f"⭐ {linha}" if i == 0 else linha,
                               "amarelo" if i == 0 else "roxo")
            (self.selos if i == 0 else self.extras).addWidget(selo, 0, Qt.AlignCenter)
        for linha in r.detalhes:
            self.detalhes.addWidget(QLabel(linha, objectName="subtitulo",
                                           alignment=Qt.AlignCenter))
        self.proxima.setText(f"🔓 Próxima lição desbloqueada: {r.proxima}" if r.proxima else "")
        self.proxima.setVisible(bool(r.proxima))
        self.aviso.setText(r.aviso)
        self.aviso.setVisible(bool(r.aviso))
        self.primario.setText(textos[0])
        self.secundario.setText(textos[1])
        definir_propriedade(self.primario, "variante", "sucesso" if r.tipo == "aprovado" else "")
        # "Revisar" só faz sentido se houver o que revisar.
        self.secundario.setVisible(
            not (self._acoes[1] == "revisar" and not r.tem_pendentes)
            and not (r.tipo == "revisao" and not r.tem_pendentes))
        self._pulo.stop()
        self._pulo.start()


class TelaEstatisticas(QWidget):
    """Cards de números e precisão por tema. Recebe os valores já calculados."""

    CARDS = (("resolvidos", "✅", "Exercícios resolvidos", "Total concluídos", "verde"),
             ("precisao", "🎯", "Precisão de primeira", "Resolvidos sem errar", "azul"),
             ("licoes", "📘", "Lições concluídas", "Aprovadas com 8 acertos ou mais", ""),
             ("unidades", "🏆", "Unidades completas", "Todas as lições feitas", "roxo"),
             ("sequencia", "🔥", "Sequência atual", "Dias seguidos estudando", "amarelo"),
             ("xp", "⭐", "XP total", "Pontos de experiência", "amarelo"))

    CARDS_REVISAO = (
        ("rev_realizadas", "🔁", "Revisões realizadas", "Tentativas depois do erro", "rosa"),
        ("rev_dominadas", "✔", "Puzzles dominados", "Saíram da fila", "verde"),
        ("rev_taxa", "🎯", "Acerto sem erro", "Das revisões feitas", "azul"),
        ("rev_retomada", "↩", "Taxa de retomada", "Puzzles já refeitos com acerto", ""),
        ("rev_tempo", "⏱", "Tempo médio", "Em revisões sem erro", ""),
        ("rev_programadas", "📅", "Programadas", "Em datas futuras", "roxo"),
        ("rev_atrasadas", "⚠", "Atrasadas", "Fora do prazo", "amarelo"))

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tela")
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(32, 24, 32, 24)
        raiz.setSpacing(16)
        raiz.addWidget(CabecalhoTela("Estatísticas", "Seu desempenho até agora."))
        conteudo = QWidget()
        coluna = QVBoxLayout(conteudo)
        coluna.setContentsMargins(0, 0, 12, 0)
        coluna.setSpacing(16)
        grade = QGridLayout()
        grade.setSpacing(14)
        self.cards = {}
        for i, (chave, icone, titulo, desc, tom) in enumerate(self.CARDS):
            card = CardEstatistica(icone, titulo, desc, tom)
            self.cards[chave] = card
            grade.addWidget(card, i // 3, i % 3)
        coluna.addLayout(grade)
        coluna.addWidget(QLabel("REVISÃO", objectName="secao"))
        grade_rev = QGridLayout()
        grade_rev.setSpacing(14)
        for i, (chave, icone, titulo, desc, tom) in enumerate(self.CARDS_REVISAO):
            card = CardEstatistica(icone, titulo, desc, tom)
            self.cards[chave] = card
            grade_rev.addWidget(card, i // 3, i % 3)
        coluna.addLayout(grade_rev)
        coluna.addWidget(QLabel("PRECISÃO POR FAIXA DE RATING", objectName="secao"))
        self.temas = QVBoxLayout()
        self.temas.setSpacing(10)
        coluna.addLayout(self.temas)
        coluna.addStretch()
        rolagem = QScrollArea(widgetResizable=True)
        rolagem.setWidget(conteudo)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        raiz.addWidget(rolagem, 1)

    def definir(self, resumo, desempenho, licoes, estat, xp, revisao=None):
        """resumo=(tentativas, resolvidas, sem erro); desempenho={id: (n, certos)};
        estat = gamificacao.Estatisticas."""
        tentativas, resolvidas, sem_erro = resumo
        valores = {"resolvidos": resolvidas, "precisao": percentual(sem_erro, tentativas),
                   "licoes": estat.licoes, "unidades": estat.unidades,
                   "sequencia": estat.sequencia, "xp": xp}
        for chave, valor in valores.items():
            self.cards[chave].definir(valor)
        r = revisao or {}
        pct = lambda v: "—" if v is None else f"{round(v * 100)}%"
        tempo = r.get("tempo_medio")
        for chave, valor in {
                "rev_realizadas": r.get("realizadas", 0), "rev_dominadas": r.get("dominados", 0),
                "rev_taxa": pct(r.get("taxa_limpa")), "rev_retomada": pct(r.get("retomada")),
                "rev_tempo": "—" if tempo is None else f"{tempo:.0f} s",
                "rev_programadas": r.get("futuros", 0),
                "rev_atrasadas": r.get("atrasados", 0)}.items():
            self.cards[chave].definir(valor)
        while self.temas.count():
            widget = self.temas.takeAt(0).widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
        com_dados = 0
        for licao in licoes:
            n, certos = desempenho.get(licao.id, (0, 0))
            if not n:
                continue
            com_dados += 1
            card = Card()
            linha = QVBoxLayout(card)
            linha.setContentsMargins(16, 10, 16, 12)
            linha.setSpacing(6)
            topo = QHBoxLayout()
            nome = QLabel(licao.nome)
            nome.setStyleSheet("font-weight: 800;")
            detalhe = QLabel(f"{percentual(certos, n)}  ·  {certos}/{n} de primeira",
                             objectName="subtitulo")
            topo.addWidget(nome)
            topo.addStretch()
            topo.addWidget(detalhe)
            barra = BarraProgresso(altura=10, tom="verde")
            barra.definir(certos, n)
            linha.addLayout(topo)
            linha.addWidget(barra)
            self.temas.addWidget(card)
        if not com_dados:
            self.temas.addWidget(QLabel("Resolva exercícios para ver o desempenho por tema.",
                                        objectName="subtitulo"))


class TelaConfiguracoes(QWidget):
    """Aparência, dados, progresso e sobre, cada um em seu card."""

    tema_escolhido = Signal(str)
    escolher_base = Signal()
    zerar = Signal()  # já confirmado

    def __init__(self, temas, parent=None):
        super().__init__(parent)
        self.setObjectName("tela")
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(32, 24, 32, 24)
        raiz.setSpacing(16)
        raiz.addWidget(CabecalhoTela("Configurações"))
        conteudo = QWidget()
        coluna = QVBoxLayout(conteudo)
        coluna.setContentsMargins(0, 0, 12, 0)
        coluna.setSpacing(14)

        # Aparência
        self.botoes_tema = {}
        linha = QHBoxLayout()
        nomes = {"claro": "☀  Tema claro", "escuro": "🌙  Tema escuro"}
        for nome in temas:
            b = BotaoSecundario(nomes.get(nome, nome))
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, n=nome: self.tema_escolhido.emit(n))
            self.botoes_tema[nome] = b
            linha.addWidget(b)
        self.erro_tema = QLabel(wordWrap=True)
        self.erro_tema.setProperty("estado", "erro")
        self.erro_tema.setVisible(False)
        coluna.addWidget(self._secao("Aparência", linha, self.erro_tema))

        # Dados
        self.arquivo = QLabel(wordWrap=True)
        self.base = QLabel(wordWrap=True)
        for w in (self.arquivo, self.base):
            w.setTextInteractionFlags(Qt.TextSelectableByMouse)
        botao_base = BotaoSecundario("Escolher outra base")
        botao_base.clicked.connect(self.escolher_base)
        coluna.addWidget(self._secao("Dados", self.arquivo, self.base, botao_base))

        # Progresso: o vermelho só aparece na confirmação.
        self.aviso_zerar = QLabel("Apagar lições concluídas, XP, conquistas, sequência e "
                                  "histórico de exercícios? Os puzzles importados são mantidos. "
                                  "Isso não pode ser desfeito.", wordWrap=True)
        self.erro_zerar = QLabel(wordWrap=True)
        self.erro_zerar.setProperty("estado", "erro")
        self.erro_zerar.setVisible(False)
        self.botao_zerar = BotaoSecundario("Zerar progresso")
        self.botao_zerar.clicked.connect(lambda: self.confirmando(True))
        self.cancelar = BotaoSecundario("Cancelar")
        self.cancelar.clicked.connect(lambda: self.confirmando(False))
        self.confirmar = BotaoPrimario("Sim, zerar progresso")
        self.confirmar.setProperty("variante", "perigo")
        self.confirmar.clicked.connect(self._confirmado)
        confirmacao = QHBoxLayout()
        confirmacao.addWidget(self.cancelar)
        confirmacao.addWidget(self.confirmar)
        self._confirmacao = QWidget()
        self._confirmacao.setLayout(confirmacao)
        confirmacao.setContentsMargins(0, 0, 0, 0)
        coluna.addWidget(self._secao("Progresso", self.aviso_zerar, self.erro_zerar,
                                     self.botao_zerar, self._confirmacao))
        self.confirmando(False)

        coluna.addWidget(self._secao(
            "Sobre", QLabel(f"Treino de Tática · versão {__version__}\nUm lance por vez.")))
        coluna.addStretch()
        rolagem = QScrollArea(widgetResizable=True)
        rolagem.setWidget(conteudo)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        raiz.addWidget(rolagem, 1)

    @staticmethod
    def _secao(titulo, *itens):
        card = Card()
        coluna = QVBoxLayout(card)
        coluna.setContentsMargins(20, 16, 20, 16)
        coluna.setSpacing(10)
        coluna.addWidget(QLabel(titulo, objectName="unidade"))
        for item in itens:
            if isinstance(item, QLayout):
                coluna.addLayout(item)
            else:
                coluna.addWidget(item)
        return card

    def confirmando(self, ligado):
        self.aviso_zerar.setVisible(ligado)
        self._confirmacao.setVisible(ligado)
        self.botao_zerar.setVisible(not ligado)
        if ligado:
            self.erro_zerar.setVisible(False)

    def _confirmado(self):
        self.confirmando(False)
        self.zerar.emit()

    def mostrar_erro_zerar(self, texto):
        self.erro_zerar.setText(texto)
        self.erro_zerar.setVisible(bool(texto))

    def mostrar_erro_tema(self, texto):
        self.erro_tema.setText(texto)
        self.erro_tema.setVisible(bool(texto))

    def definir(self, tema, caminho_banco, caminho_base):
        for nome, b in self.botoes_tema.items():
            b.setChecked(nome == tema)
            definir_propriedade(b, "ativo", nome == tema)
        self.arquivo.setText(f"Arquivo do progresso: {caminho_banco}")
        self.base.setText(f"Base importada: {caminho_base or 'nenhuma escolhida'}")
        self.confirmando(False)
