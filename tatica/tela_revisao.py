"""Tela "Revisão". Só apresentação: os dados chegam prontos e a tela emite sinais.

Nada aqui lê o banco; quem decide o que existe para revisar é a `Janela`.
"""
from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLabel, QScrollArea,
                               QSpinBox, QVBoxLayout, QWidget)

from .componentes import (BadgeEstado, BarraProgresso, BotaoPrimario, BotaoSecundario,
                          CabecalhoTela, Card, CardEstatistica)
from .revisao import FiltroRevisao, minutos_estimados, nome_tema

NENHUMA, NOVA, ATRASADA, CONCLUIDA = (
    "nenhuma_revisao", "nova_revisao", "atrasada", "sessao_concluida")


@dataclass(frozen=True)
class DadosRevisao:
    atrasados: int
    para_hoje: int
    novos: int
    dominados: int
    temas: tuple[str, ...]          # temas táticos presentes na fila (nomes do Lichess)
    sequencia_dias: int
    futuros: int = 0
    em_revisao: int = 0             # puzzles que já entraram na revisão alguma vez
    proxima: str = ""               # "Hoje", "Amanhã", "Em 3 dias (15/12)"
    foco: str = ""                  # tema que mais aparece na fila
    motivo: str = ""                # por que o primeiro da fila é o primeiro
    revisados_hoje: int = 0
    sessao_salva: str = ""          # ex.: "3 de 10"; vazio se não há sessão pausada

    @property
    def pendentes(self) -> int:
        return self.atrasados + self.para_hoje + self.novos

    @property
    def estado(self) -> str:
        if self.pendentes == 0:
            return CONCLUIDA if self.revisados_hoje else NENHUMA
        return ATRASADA if self.atrasados else NOVA

    def titulo(self) -> str:
        return {
            NENHUMA: "Nenhum puzzle para revisar agora",
            CONCLUIDA: "Você resolveu todas as revisões de hoje",
            ATRASADA: f"{self.atrasados} revisões atrasadas"
                      if self.atrasados != 1 else "1 revisão atrasada",
            NOVA: f"{self.pendentes} puzzles para revisar hoje"
                  if self.pendentes != 1 else "1 puzzle para revisar hoje",
        }[self.estado]

    def subtitulo(self) -> str:
        if self.pendentes:
            return self.motivo
        if self.futuros and self.proxima:
            quando = self.proxima.lower() if self.proxima in ("Hoje", "Amanhã") else self.proxima
            return f"Sua próxima revisão é {quando}."
        return "Erre, pule ou espie um exercício e ele volta aqui no momento certo."


class TelaRevisao(QWidget):
    iniciar = Signal(object)            # FiltroRevisao
    continuar = Signal()                # retomar a sessão pausada
    filtros_alterados = Signal(object)  # a Janela responde com definir_disponiveis()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("tela")
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(32, 24, 32, 24)
        raiz.setSpacing(16)
        raiz.addWidget(CabecalhoTela("Revisão", "Refaça o que errou, na hora certa."))

        # --- coluna principal ---
        self.card = Card("rosa")
        c = QVBoxLayout(self.card)
        c.setContentsMargins(24, 20, 24, 20)
        c.setSpacing(8)
        c.addWidget(QLabel("REVISÃO INTELIGENTE", objectName="secao"))
        self.titulo = QLabel(objectName="titulo", wordWrap=True)
        self.subtitulo = QLabel(objectName="subtitulo", wordWrap=True)
        self.botao = BotaoPrimario("Iniciar revisão")
        self.botao.clicked.connect(lambda: self.iniciar.emit(self.filtro()))
        self.detalhe = QLabel(objectName="subtitulo")
        self.botao_continuar = BotaoSecundario("Continuar sessão anterior")
        self.botao_continuar.clicked.connect(self.continuar)
        self.botao_antecipar = BotaoSecundario("Antecipar revisões futuras")
        self.botao_antecipar.clicked.connect(self._antecipar)
        for w in (self.titulo, self.subtitulo, self.botao, self.detalhe,
                  self.botao_continuar, self.botao_antecipar):
            c.addWidget(w)

        self.metricas = {}
        linha = QHBoxLayout()
        linha.setSpacing(14)
        for chave, icone, titulo, desc, tom in (
                ("atrasados", "⚠", "Atrasados", "Fora do prazo", "rosa"),
                ("hoje", "📅", "Hoje", "Disponíveis agora", "azul"),
                ("novos", "✨", "Novos", "Erros recentes", "roxo")):
            card = CardEstatistica(icone, titulo, desc, tom)
            self.metricas[chave] = card
            linha.addWidget(card)

        self.selos = QHBoxLayout()
        self.selos.setSpacing(8)
        self.selo_atrasados = BadgeEstado("", "rosa")
        self.selo_hoje = BadgeEstado("", "azul")
        self.selo_futuros = BadgeEstado("", "cinza")
        self.selo_dominados = BadgeEstado("", "verde")
        self.selo_dias = BadgeEstado("", "amarelo")
        for w in (self.selo_atrasados, self.selo_hoje, self.selo_futuros,
                  self.selo_dominados, self.selo_dias):
            self.selos.addWidget(w)
        self.selos.addStretch()
        self.rotulo_barra = QLabel(objectName="subtitulo")
        self.barra = BarraProgresso(altura=14, tom="verde")

        # --- coluna lateral ---
        self.lateral = Card()
        self.lateral.setFixedWidth(290)
        s = QVBoxLayout(self.lateral)
        s.setContentsMargins(18, 16, 18, 16)
        s.setSpacing(6)
        s.addWidget(QLabel("PRÓXIMA REVISÃO", objectName="secao"))
        self.proxima = QLabel(objectName="numero", wordWrap=True)
        self.proxima.setStyleSheet("font-size: 20px;")
        s.addWidget(self.proxima)
        s.addSpacing(6)
        s.addWidget(QLabel("FOCO", objectName="secao"))
        self.foco = QLabel(wordWrap=True)
        self.foco.setStyleSheet("font-weight: 800; font-size: 16px;")
        s.addWidget(self.foco)
        s.addSpacing(6)
        self.disponiveis = QLabel()
        self.botao_filtros = BotaoSecundario("Ajustar filtros")
        self.botao_filtros.setCheckable(True)
        self.botao_filtros.toggled.connect(self._alternar_filtros)
        s.addWidget(self.disponiveis)
        s.addWidget(self.botao_filtros)

        # Filtros recolhíveis
        self.filtros = Card()
        f = QVBoxLayout(self.filtros)
        f.setContentsMargins(18, 14, 18, 14)
        f.setSpacing(6)
        self.combo_tema = QComboBox()
        self.combo_faixa = QComboBox()
        self.combo_faixa.addItem("Qualquer rating", "qualquer")
        self.combo_faixa.addItem("Faixa atual (±200)", "atual")
        self.combo_ordem = QComboBox()
        self.combo_ordem.addItem("Mais fracos primeiro", "fracos")
        self.combo_ordem.addItem("Mais atrasados primeiro", "atrasados")
        self.combo_qtd = QComboBox()
        for n in (5, 10, 20):
            self.combo_qtd.addItem(f"{n} puzzles", n)
        self.combo_qtd.addItem("Personalizado…", 0)
        self.combo_qtd.setCurrentIndex(1)
        self.spin = QSpinBox(minimum=1, maximum=100, value=15)
        self.spin.setVisible(False)
        self.check_futuras = QCheckBox("Incluir revisões futuras")
        self.vazio = QLabel(wordWrap=True)
        self.vazio.setProperty("estado", "erro")
        self.vazio.setVisible(False)
        for rotulo, w in (("TEMA", self.combo_tema), ("RATING", self.combo_faixa),
                          ("ORDEM", self.combo_ordem), ("QUANTIDADE", self.combo_qtd)):
            f.addWidget(QLabel(rotulo, objectName="secao"))
            f.addWidget(w)
        f.addWidget(self.spin)
        f.addWidget(self.check_futuras)
        f.addWidget(self.vazio)
        self.filtros.setVisible(False)
        for w in (self.combo_tema, self.combo_faixa, self.combo_ordem, self.combo_qtd):
            w.currentIndexChanged.connect(self._mudou)
        self.spin.valueChanged.connect(self._mudou)
        self.check_futuras.toggled.connect(self._mudou)

        esquerda = QVBoxLayout()
        esquerda.setSpacing(14)
        esquerda.addWidget(self.card)
        esquerda.addLayout(linha)
        esquerda.addLayout(self.selos)
        esquerda.addWidget(self.rotulo_barra)
        esquerda.addWidget(self.barra)
        esquerda.addStretch()
        direita = QVBoxLayout()
        direita.setSpacing(14)
        direita.addWidget(self.lateral)
        direita.addWidget(self.filtros)
        direita.addStretch()

        conteudo = QWidget()
        corpo = QHBoxLayout(conteudo)
        corpo.setContentsMargins(0, 0, 12, 0)
        corpo.setSpacing(20)
        corpo.addLayout(esquerda, 1)
        corpo.addLayout(direita)
        rolagem = QScrollArea(widgetResizable=True)
        rolagem.setWidget(conteudo)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        raiz.addWidget(rolagem, 1)
        self._disponiveis = 0

    # --- leitura do que o usuário escolheu ---
    def filtro(self) -> FiltroRevisao:
        qtd = self.combo_qtd.currentData()
        return FiltroRevisao(
            tema=self.combo_tema.currentData(), faixa=self.combo_faixa.currentData(),
            ordem=self.combo_ordem.currentData(),
            limite=qtd or self.spin.value(), antecipar=self.check_futuras.isChecked())

    def _mudou(self, *_):
        self.spin.setVisible(self.combo_qtd.currentData() == 0)
        self.filtros_alterados.emit(self.filtro())

    def _alternar_filtros(self, ligado):
        self.filtros.setVisible(ligado)

    def _antecipar(self):
        self.check_futuras.setChecked(True)
        self.iniciar.emit(self.filtro())

    # --- dados vindos da Janela ---
    def definir(self, d: DadosRevisao):
        atual = self.combo_tema.currentData()
        self.combo_tema.blockSignals(True)
        self.combo_tema.clear()
        self.combo_tema.addItem("Todos os temas", None)
        for tema in d.temas:
            self.combo_tema.addItem(nome_tema(tema), tema)
        i = self.combo_tema.findData(atual)
        self.combo_tema.setCurrentIndex(max(i, 0))
        self.combo_tema.blockSignals(False)

        self.titulo.setText(d.titulo())
        self.subtitulo.setText(d.subtitulo())
        self.subtitulo.setVisible(bool(d.subtitulo()))
        self.metricas["atrasados"].definir(d.atrasados)
        self.metricas["hoje"].definir(d.para_hoje)
        self.metricas["novos"].definir(d.novos)
        self.selo_atrasados.definir(f"⚠ {d.atrasados} atrasada(s)" if d.atrasados else "", "rosa")
        self.selo_hoje.definir(f"Hoje: {d.para_hoje}", "azul")
        self.selo_futuros.definir(f"Futuras: {d.futuros}", "cinza")
        self.selo_dominados.definir(f"✔ Dominadas: {d.dominados}", "verde")
        self.selo_dias.definir(f"🔥 {d.sequencia_dias} dia(s) seguidos" if d.sequencia_dias else "", "amarelo")
        self.rotulo_barra.setText(
            f"Dominados: {d.dominados} de {d.em_revisao} puzzles já enviados para revisão")
        self.barra.definir(d.dominados, d.em_revisao)
        self.proxima.setText(d.proxima or "—")
        self.foco.setText(nome_tema(d.foco) if d.foco else "Sem foco definido")
        self.botao_continuar.setVisible(bool(d.sessao_salva))
        self.botao_continuar.setText(f"Continuar sessão anterior ({d.sessao_salva})")
        self.botao_antecipar.setVisible(d.pendentes == 0 and d.futuros > 0)
        self.definir_disponiveis(self._disponiveis)

    def definir_disponiveis(self, n: int):
        """Quantos puzzles o filtro atual alcança; sem nenhum, não há o que iniciar."""
        self._disponiveis = n
        filtro = self.filtro()
        self.disponiveis.setText(f"Puzzles disponíveis: {n}")
        self.botao.setEnabled(n > 0)
        self.botao_antecipar.setEnabled(True)
        self.vazio.setVisible(n == 0)
        if n == 0:
            self.vazio.setText("Nenhum puzzle com esses filtros. Troque o tema ou o rating, "
                               "ou inclua as revisões futuras.")
        quantidade = min(filtro.limite, n) if n else filtro.limite
        self.detalhe.setText(
            f"{quantidade} puzzles  |  Cerca de {minutos_estimados(quantidade)} minutos")
