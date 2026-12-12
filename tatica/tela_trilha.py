"""Tela da trilha: cabeçalho, percurso de lições e cards laterais.

Só desenha e emite sinais; quem decide o estado é `trilha.py` e quem guarda o
progresso é a Janela.
"""
from dataclasses import dataclass

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

from .componentes import (BadgeEstado, BarraProgresso, BotaoPrimario,
                          BotaoSecundario, CabecalhoTela, CartaoLicao, Card,
                          ConectorTrilha, definir_propriedade)
from .curriculo import UNIDADES
from .trilha import CONCLUIDA, EstadoBase, EstadoLicao, plural_dias

DESCRICOES = {
    "Unidade 1: Fundamentos táticos": "Os padrões básicos que aparecem em quase toda partida.",
    "Unidade 2: Combinações": "Lances que se somam para criar ameaças difíceis de parar.",
    "Unidade 3: Sacrifícios": "Entregar material para ganhar mais depois.",
    "Unidade 4: Xeque-mate": "Calcule até o mate, de um a três lances.",
}


@dataclass(frozen=True)
class DadosTrilha:
    estados: dict[str, EstadoLicao]
    nivel: int
    xp: int
    no_nivel: int
    exigido: int
    dias: int
    mensagem: str
    pendentes: int
    base: EstadoBase
    conquistas: str


class TelaTrilha(QWidget):
    iniciar = Signal(object)  # Licao escolhida
    revisar = Signal()
    escolher_base = Signal()
    LARGURA_LATERAL = 260

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tela")
        self.cartoes, self.unidades, self.conectores = {}, {}, []

        pagina = QVBoxLayout(self)
        pagina.setContentsMargins(28, 22, 28, 22)
        pagina.setSpacing(14)

        topo = QHBoxLayout()
        topo.setSpacing(16)
        self.cabecalho = CabecalhoTela("Vamos treinar?")
        topo.addWidget(self.cabecalho, 1)
        topo.addWidget(self._card_nivel())
        pagina.addLayout(topo)

        corpo = QHBoxLayout()
        corpo.setSpacing(18)
        self.rolagem = QScrollArea(widgetResizable=True)
        self.rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.rolagem.setWidget(self._percurso())
        corpo.addWidget(self.rolagem, 1)
        # Coluna lateral rolável: o card da base pode crescer (mensagem de erro longa)
        # e a janela mínima de 900 x 640 não comporta tudo de uma vez.
        coluna_lateral = QWidget()
        self.lateral = QVBoxLayout(coluna_lateral)
        self.lateral.setContentsMargins(0, 0, 8, 0)
        self.lateral.setSpacing(12)
        self.card_revisao = self._card_revisao()
        self.card_base = self._card_base()
        self.card_conquistas = self._card_conquistas()
        self.rolagem_lateral = QScrollArea(widgetResizable=True)
        self.rolagem_lateral.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.rolagem_lateral.setWidget(coluna_lateral)
        self.rolagem_lateral.setFixedWidth(self.LARGURA_LATERAL + 22)
        corpo.addWidget(self.rolagem_lateral)
        pagina.addLayout(corpo, 1)

        # Rolar depois do layout, para a lição em destaque ficar à vista.
        self._rolar = QTimer(self, singleShot=True, interval=0)
        self._rolar.timeout.connect(self._rolar_para_destaque)
        self._destaque = None

    # ---- construção ---------------------------------------------------
    def _card_nivel(self):
        card = Card("azul")
        card.setFixedWidth(270)
        coluna = QVBoxLayout(card)
        coluna.setContentsMargins(16, 12, 16, 12)
        coluna.setSpacing(6)
        self.nivel = QLabel(objectName="xp")
        self.barra_nivel = BarraProgresso(altura=12, tom="amarelo")
        self.sequencia = QLabel()
        for w in (self.nivel, self.barra_nivel, self.sequencia):
            coluna.addWidget(w)
        return card

    def _percurso(self):
        conteudo = QWidget()
        conteudo.setMinimumWidth(0)
        lista = QVBoxLayout(conteudo)
        lista.setContentsMargins(0, 0, 10, 0)
        lista.setSpacing(16)
        for nome, licoes in UNIDADES.items():
            lista.addWidget(self._unidade(nome, licoes), 0, Qt.AlignHCenter)
        lista.addStretch()
        return conteudo

    def _unidade(self, nome, licoes):
        numero, separador, titulo = nome.partition(": ")
        if not separador:
            numero, titulo = "", nome
        card = Card()
        card.setMinimumWidth(0)
        card.setMaximumWidth(520)
        card.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        coluna = QVBoxLayout(card)
        coluna.setContentsMargins(18, 14, 18, 16)
        coluna.setSpacing(4)

        # Linha de cima: "UNIDADE 2", selo de estado e contagem; o título vem abaixo,
        # para o cabeçalho não exigir largura mínima grande.
        linha = QHBoxLayout()
        linha.setSpacing(8)
        linha.addWidget(QLabel(numero.upper(), objectName="secao"))
        selo = BadgeEstado("", "roxo")
        linha.addWidget(selo)
        linha.addStretch()
        contagem = QLabel(objectName="numero")
        contagem.setStyleSheet("font-size: 20px;")
        linha.addWidget(contagem)
        coluna.addLayout(linha)
        coluna.addWidget(QLabel(titulo, objectName="unidade", wordWrap=True))
        barra = BarraProgresso(altura=10, tom="verde")
        coluna.addWidget(barra)
        descricao = QLabel(DESCRICOES.get(nome, ""), objectName="subtitulo", wordWrap=True)
        coluna.addWidget(descricao)
        coluna.addSpacing(8)

        anterior = None
        for licao in licoes:
            if anterior is not None:
                conector = ConectorTrilha()
                coluna.addWidget(conector, 0, Qt.AlignHCenter)
                self.conectores.append((conector, anterior.id))
            cartao = CartaoLicao(licao)
            cartao.clicada.connect(self.iniciar)
            coluna.addWidget(cartao, 0, Qt.AlignHCenter)
            self.cartoes[licao.id] = cartao
            anterior = licao
        self.unidades[nome] = dict(card=card, selo=selo, contagem=contagem, barra=barra)
        return card

    def _card_revisao(self):
        card = Card("rosa")
        coluna = QVBoxLayout(card)
        coluna.setContentsMargins(16, 14, 16, 14)
        coluna.setSpacing(6)
        coluna.addWidget(QLabel("🔁  Revisar erros", objectName="unidade"))
        self.revisao_numero = QLabel(objectName="numero")
        self.revisao_texto = QLabel(wordWrap=True)
        self.botao_revisao = BotaoPrimario("Iniciar revisão")
        self.botao_revisao.setProperty("variante", "revisao")
        self.botao_revisao.clicked.connect(self.revisar)
        for w in (self.revisao_numero, self.revisao_texto, self.botao_revisao):
            coluna.addWidget(w)
        return card

    def _card_base(self):
        card = Card()
        coluna = QVBoxLayout(card)
        coluna.setContentsMargins(16, 14, 16, 14)
        coluna.setSpacing(6)
        self.base_titulo = QLabel(objectName="unidade", wordWrap=True)
        self.base_texto = QLabel(wordWrap=True)
        self.botao_base = BotaoSecundario("Escolher arquivo")
        self.botao_base.clicked.connect(self.escolher_base)
        coluna.addWidget(QLabel("BASE LICHESS", objectName="secao"))
        for w in (self.base_titulo, self.base_texto, self.botao_base):
            coluna.addWidget(w)
        return card

    def _card_conquistas(self):
        card = Card()
        coluna = QVBoxLayout(card)
        coluna.setContentsMargins(16, 12, 16, 12)
        coluna.setSpacing(4)
        coluna.addWidget(QLabel("CONQUISTAS", objectName="secao"))
        self.conquistas = QLabel(wordWrap=True)
        coluna.addWidget(self.conquistas)
        return card

    # ---- atualização --------------------------------------------------
    def atualizar(self, d: DadosTrilha):
        self.cabecalho.definir("Vamos treinar?", d.mensagem)
        self.nivel.setText(f"⭐ Nível {d.nivel} — {d.no_nivel} / {d.exigido} XP")
        self.barra_nivel.definir(d.no_nivel, d.exigido)
        self.sequencia.setText(f"🔥 Sequência: {plural_dias(d.dias)}")

        self._destaque = None
        for id_, cartao in self.cartoes.items():
            e = d.estados[id_]
            cartao.definir(e.estado, e.destaque, e.andamento)
            if e.destaque:
                self._destaque = cartao
        for conector, anterior in self.conectores:
            conector.definir(d.estados[anterior].estado == CONCLUIDA)
        for nome, licoes in UNIDADES.items():
            feitas = sum(d.estados[l.id].estado == CONCLUIDA for l in licoes)
            u = self.unidades[nome]
            u["contagem"].setText(f"{feitas}/{len(licoes)}")
            u["barra"].definir(feitas, len(licoes))
            atual = any(d.estados[l.id].destaque for l in licoes)
            completa = feitas == len(licoes)
            u["selo"].definir("UNIDADE ATUAL" if atual else "COMPLETA" if completa else "",
                              "roxo" if atual else "verde")
            u["card"].definir_tom("roxo" if atual else "verde" if completa else "")

        self._atualizar_revisao(d.pendentes)
        self._atualizar_base(d.base)
        self.conquistas.setText(d.conquistas)
        # Sem base, o card da base é o principal destaque e vem primeiro.
        ordem = ([self.card_base, self.card_revisao] if d.base.primario
                 else [self.card_revisao, self.card_base]) + [self.card_conquistas]
        while self.lateral.count():
            self.lateral.takeAt(0)
        for card in ordem:
            self.lateral.addWidget(card)
            card.setFixedWidth(self.LARGURA_LATERAL)
            # Texto com quebra de linha: reserva a altura certa para a largura fixa
            # (+16 px de folga: a estimativa de quebra de linha costuma ficar curta).
            card.setMinimumHeight(0)
            card.setMinimumHeight(card.layout().heightForWidth(self.LARGURA_LATERAL) + 16)
        self.lateral.addStretch()
        self.lateral.invalidate()
        if self._destaque is not None:
            self._rolar.start()

    def _atualizar_revisao(self, pendentes):
        if pendentes:
            self.revisao_numero.setText(f"{pendentes} pendente(s)")
            self.revisao_texto.setText("Exercícios que você errou ou pulou. "
                                       "A revisão não altera o desbloqueio.")
        else:
            self.revisao_numero.setText("Tudo em dia")
            self.revisao_texto.setText("Nenhum erro pendente. Bom trabalho!")
        self.botao_revisao.setEnabled(pendentes > 0)

    def _atualizar_base(self, base: EstadoBase):
        self.card_base.definir_tom(base.tom if base.chave != "ok" else "")
        self.base_titulo.setText(base.titulo)
        self.base_texto.setText(base.texto)
        self.botao_base.setText(base.botao)
        # primário (azul) quando é a ação principal; secundário nos demais casos
        definir_propriedade(self.botao_base, "variante", "" if base.primario else "secundario")

    def _rolar_para_destaque(self):
        if self._destaque is not None:
            self.rolagem.ensureWidgetVisible(self._destaque, 0, 140)
