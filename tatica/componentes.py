"""Componentes visuais reutilizáveis. Sem regra de negócio e sem banco.

Todo estilo vem do QSS de temas.py, escolhido por objectName e propriedades
dinâmicas (tom, variante, estado, ativo).
"""
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect,
                               QGraphicsOpacityEffect, QHBoxLayout,
                               QLabel, QProgressBar, QPushButton, QVBoxLayout,
                               QWidget)


def definir_propriedade(widget, nome, valor):
    """Muda uma propriedade usada pelo QSS e reaplica o estilo."""
    widget.setProperty(nome, valor)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


class Card(QFrame):
    """Superfície arredondada. `tom`: azul, verde, amarelo, rosa ou roxo."""

    def __init__(self, tom="", parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.definir_tom(tom)

    def definir_tom(self, tom):
        definir_propriedade(self, "tom", tom)


class BotaoPrimario(QPushButton):
    def __init__(self, texto="", parent=None):
        super().__init__(texto, parent)
        self.setMinimumHeight(44)


class BotaoSecundario(BotaoPrimario):
    def __init__(self, texto="", parent=None):
        super().__init__(texto, parent)
        self.setProperty("variante", "secundario")


class BarraProgresso(QProgressBar):
    """Barra grossa e arredondada. `tom`: "", verde, amarelo ou rosa."""

    def __init__(self, altura=12, tom="", parent=None):
        super().__init__(parent)
        self.setTextVisible(False)
        self.setFixedHeight(altura)
        if tom:
            self.setProperty("tom", tom)

    def definir(self, valor, maximo):
        self.setMaximum(max(maximo, 1))
        self.setValue(min(max(valor, 0), self.maximum()))


class BadgeEstado(QLabel):
    """Selo pequeno com texto. `tom`: azul, verde, amarelo, rosa, roxo, cinza."""

    def __init__(self, texto="", tom="cinza", parent=None):
        super().__init__(texto, parent)
        self.setObjectName("badge")
        self.definir(texto, tom)

    def definir(self, texto, tom):
        self.setText(texto)
        definir_propriedade(self, "tom", tom)
        self.setVisible(bool(texto))


class CabecalhoTela(QWidget):
    """Título grande com subtítulo opcional, no topo de cada tela."""

    def __init__(self, titulo="", subtitulo="", parent=None):
        super().__init__(parent)
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 0, 0, 0)
        coluna.setSpacing(2)
        self.titulo = QLabel(titulo, objectName="titulo")
        self.subtitulo = QLabel(subtitulo, objectName="subtitulo", wordWrap=True)
        coluna.addWidget(self.titulo)
        coluna.addWidget(self.subtitulo)
        self.subtitulo.setVisible(bool(subtitulo))

    def definir(self, titulo, subtitulo=""):
        self.titulo.setText(titulo)
        self.subtitulo.setText(subtitulo)
        self.subtitulo.setVisible(bool(subtitulo))


class NavegacaoLateral(QFrame):
    """Barra de 220 px: logo, itens, card de XP/sequência/nível e configurações."""

    LARGURA = 220
    # chave, ícone, texto
    ITENS = (("trilha", "🗺", "Trilha"),
             ("revisao", "🔁", "Revisão"),
             ("estatisticas", "📊", "Estatísticas"))
    CONFIG = ("config", "⚙", "Configurações")

    navegar = Signal(str)  # chave do item clicado

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("navegacao")
        self.setFixedWidth(self.LARGURA)
        self.itens = {}
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(14, 18, 14, 14)
        coluna.setSpacing(6)

        logo = QLabel("♞  Treino de Tática", objectName="logo", wordWrap=True)
        coluna.addWidget(logo)
        coluna.addSpacing(14)
        for chave, icone, texto in self.ITENS:
            coluna.addWidget(self._item(chave, icone, texto))
        coluna.addStretch()

        self.cartao = Card()
        interno = QVBoxLayout(self.cartao)
        interno.setContentsMargins(14, 12, 14, 12)
        interno.setSpacing(4)
        self.nivel = QLabel(objectName="secao")
        self.xp = QLabel(objectName="xp")
        self.barra = BarraProgresso(altura=10, tom="amarelo")
        self.sequencia = QLabel()
        for w in (self.nivel, self.xp, self.barra, self.sequencia):
            interno.addWidget(w)
        coluna.addWidget(self.cartao)
        coluna.addSpacing(6)
        coluna.addWidget(self._item(*self.CONFIG))

    def _item(self, chave, icone, texto):
        botao = QPushButton(f"{icone}  {texto}", objectName="nav")
        botao.setMinimumHeight(44)
        botao.setProperty("ativo", False)
        botao.clicked.connect(lambda _=False, c=chave: self.navegar.emit(c))
        self.itens[chave] = botao
        return botao

    def marcar(self, chave):
        """Destaca o item ativo (use None quando nenhum se aplica)."""
        for k, botao in self.itens.items():
            definir_propriedade(botao, "ativo", k == chave)

    def definir_status(self, nivel, xp, no_nivel, exigido, dias):
        self.nivel.setText(f"NÍVEL {nivel}")
        self.xp.setText(f"⭐ {xp} XP  ({no_nivel}/{exigido})")
        self.barra.definir(no_nivel, exigido)
        self.sequencia.setText(f"🔥 Sequência: {dias} dia(s)")

    def definir_revisao(self, pendentes):
        botao = self.itens["revisao"]
        botao.setText(f"🔁  Revisão ({pendentes})" if pendentes else "🔁  Revisão")
        botao.setEnabled(pendentes > 0)


class CartaoLicao(QWidget):
    """Círculo da lição + nome + selo. Estado nunca depende só da cor:
    cada um tem ícone/texto próprio (✓, ▶, ♞, %, 🔒) e um selo."""

    clicada = Signal(object)  # a lição clicada
    LARGURA = 170
    LADO = 68
    LADO_DESTAQUE = 82
    ICONES = {"concluida": "✓", "atual": "▶", "disponivel": "♞",
              "andamento": "♞", "bloqueada": "🔒", "sem_exercicios": "🔒"}
    SITUACOES = {
        "concluida": ("Concluída", "verde"),
        "atual": ("Continuar", "azul"),
        "disponivel": ("Disponível", ""),
        "andamento": ("Em andamento", "azul"),
        "bloqueada": ("Bloqueada", "cinza"),
        "sem_exercicios": ("Sem exercícios", "amarelo"),
    }

    def __init__(self, licao, parent=None):
        super().__init__(parent)
        self.licao, self.estado = licao, ""
        self.setFixedWidth(self.LARGURA)
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 4, 0, 4)
        coluna.setSpacing(6)
        self.botao = QPushButton(objectName="licao")
        self.botao.clicked.connect(lambda: self.clicada.emit(self.licao))
        self.botao.setFixedSize(self.LADO, self.LADO)
        self.nome = QLabel(licao.nome, objectName="nomelicao", wordWrap=True)
        self.nome.setAlignment(Qt.AlignCenter)
        self.situacao = QLabel(objectName="subtitulo", wordWrap=True)
        self.situacao.setAlignment(Qt.AlignCenter)
        self.etiqueta = BadgeEstado()
        coluna.addWidget(self.botao, 0, Qt.AlignHCenter)
        coluna.addWidget(self.nome)
        coluna.addWidget(self.situacao)
        coluna.addWidget(self.etiqueta, 0, Qt.AlignHCenter)
        self._animacao = None

    def definir(self, estado, destaque=False, andamento=None):
        self.estado = estado
        icone = self.ICONES[estado]
        percentual = self._percentual(andamento)
        com_pct = percentual is not None and estado == "andamento"
        self.botao.setText(f"{percentual}%" if com_pct else icone)
        self.botao.setProperty("pct", "1" if com_pct else "0")
        definir_propriedade(self.botao, "estado", estado)
        self.botao.setEnabled(estado not in ("bloqueada", "sem_exercicios"))
        texto, tom = self.SITUACOES[estado]
        if com_pct and estado == "andamento":
            texto = f"Em andamento {andamento[0]}/{andamento[1]} ({percentual}%)"
        self.situacao.setText(texto)
        self.etiqueta.definir("CONTINUAR" if destaque else "", "azul")
        self.etiqueta.setVisible(destaque)
        descricao = f"{self.licao.nome}: {texto}"
        self.botao.setAccessibleName(descricao)
        self.botao.setToolTip(descricao)
        self.botao.setFixedSize(
            self.LADO_DESTAQUE if destaque else self.LADO,
            self.LADO_DESTAQUE if destaque else self.LADO,
        )
        self._pulsar(destaque)

    @staticmethod
    def _percentual(andamento):
        if not andamento or andamento[1] <= 0:
            return None
        feitos, total = andamento
        return round(100 * min(feitos, total) / total)

    def _pulsar(self, ligar):
        """Sombra azul que respira: só na lição atual."""
        if self._animacao:
            self._animacao.stop()
            self._animacao = None
        if not ligar:
            self.botao.setGraphicsEffect(None)
            return
        efeito = QGraphicsDropShadowEffect(self.botao)
        efeito.setColor(QColor(74, 108, 247, 200))
        efeito.setOffset(0, 6)
        efeito.setBlurRadius(18)
        self.botao.setGraphicsEffect(efeito)
        self._animacao = QPropertyAnimation(efeito, b"blurRadius", self)
        self._animacao.setStartValue(14)
        self._animacao.setKeyValueAt(0.5, 38)
        self._animacao.setEndValue(14)
        self._animacao.setDuration(1600)
        self._animacao.setLoopCount(-1)
        self._animacao.start()


class ConectorTrilha(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("conector")
        self.setFixedHeight(22)
        self.definir(False)

    def definir(self, feito):
        definir_propriedade(self, "feito", bool(feito))


class BlocoUnidade(Card):
    """Card de uma unidade: título, progresso n/m, descrição e lições ligadas."""

    def __init__(self, titulo, descricao="", parent=None):
        super().__init__(parent=parent)
        self._cartoes = []
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(20, 16, 20, 16)
        coluna.setSpacing(4)
        topo = QHBoxLayout()
        self.titulo = QLabel(titulo, objectName="unidade", wordWrap=True)
        self.titulo.setStyleSheet("margin-top: 0;")
        self.progresso = BadgeEstado()
        topo.addWidget(self.titulo, 1)
        topo.addWidget(self.progresso)
        coluna.addLayout(topo)
        self.descricao = QLabel(descricao, objectName="subtitulo", wordWrap=True)
        self.descricao.setVisible(bool(descricao))
        coluna.addWidget(self.descricao)
        self.barra = BarraProgresso(altura=10, tom="verde")
        coluna.addWidget(self.barra)
        coluna.addSpacing(8)
        self.caminho = QVBoxLayout()
        self.caminho.setSpacing(0)
        coluna.addLayout(self.caminho)

    def adicionar(self, cartao):
        if self._cartoes:  # linha entre a lição anterior e esta
            ligacao = QFrame(objectName="conector")
            ligacao.setFixedHeight(22)
            self.caminho.addWidget(ligacao, 0, Qt.AlignHCenter)
            self._cartoes[-1][1] = ligacao
        self.caminho.addWidget(cartao, 0, Qt.AlignHCenter)
        self._cartoes.append([cartao, None])

    def definir_progresso(self, feitas, total, atual):
        self.progresso.definir(f"{feitas}/{total}", "verde" if feitas == total else "azul")
        self.barra.definir(feitas, total)
        self.definir_tom("roxo" if atual else "")
        for cartao, ligacao in self._cartoes:
            if ligacao is not None:
                definir_propriedade(ligacao, "feito", cartao.estado == "concluida")


class PainelFeedback(QFrame):
    """Faixa colorida com ícone e mensagem, no rodapé do painel do exercício.

    Estados: espera, parcial, certo, erro_res (resolvido com erro), errado,
    adversario. Cada um tem ícone próprio: a cor nunca é o único sinal.
    """

    ICONES = {"espera": "🎯", "parcial": "✓", "certo": "🎉",
              "erro_res": "👍", "errado": "✗", "adversario": "⏳"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("feedback")
        linha = QHBoxLayout(self)
        linha.setContentsMargins(14, 12, 14, 12)
        linha.setSpacing(10)
        self.icone = QLabel()
        self.icone.setStyleSheet("font-size: 22px;")
        self.texto = QLabel(wordWrap=True)
        linha.addWidget(self.icone, 0, Qt.AlignTop)
        linha.addWidget(self.texto, 1)
        self.estado = ""
        self._efeito = QGraphicsOpacityEffect(self)
        self._efeito.setOpacity(1.0)
        self.setGraphicsEffect(self._efeito)
        self._anim = QPropertyAnimation(self._efeito, b"opacity", self)
        self._anim.setDuration(220)
        self._anim.setStartValue(0.35)
        self._anim.setEndValue(1.0)

    def definir(self, texto, estado="espera"):
        mudou = estado != self.estado
        self.estado = estado
        self.texto.setText(texto)
        self.icone.setText(self.ICONES.get(estado, ""))
        definir_propriedade(self, "estado", estado)
        for filho in (self.icone, self.texto):  # seletores "pai filho" não reavaliam sozinhos
            filho.style().unpolish(filho)
            filho.style().polish(filho)
        if mudou:  # animação curta só quando o tipo de feedback muda
            self._anim.stop()
            self._anim.start()


class CardEstatistica(Card):
    """Ícone, número grande, título e descrição curta."""

    def __init__(self, icone, titulo, descricao, tom="", parent=None):
        super().__init__(tom, parent)
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(16, 14, 16, 14)
        coluna.setSpacing(2)
        topo = QHBoxLayout()
        self.icone = QLabel(icone)
        self.icone.setStyleSheet("font-size: 24px;")
        self.valor = QLabel("—", objectName="numero")
        topo.addWidget(self.icone)
        topo.addStretch()
        topo.addWidget(self.valor)
        coluna.addLayout(topo)
        self.titulo = QLabel(titulo)
        self.titulo.setStyleSheet("font-weight: 800; font-size: 15px;")
        self.descricao = QLabel(descricao, objectName="subtitulo", wordWrap=True)
        coluna.addWidget(self.titulo)
        coluna.addWidget(self.descricao)

    def definir(self, valor):
        self.valor.setText(str(valor))
