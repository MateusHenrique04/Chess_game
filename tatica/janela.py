"""Telas de trilha e de exercício."""
import random
import sqlite3
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel,
                               QMainWindow, QMessageBox, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout,
                               QWidget)

from .curriculo import (EXERCICIOS, LICOES, MINIMO, UNIDADES, aprovado,
                        liberada)
from .importador import assinatura, carregar_por_licao
from .puzzle import Sessao
from .tabuleiro import Tabuleiro

ESTILO = """
QMainWindow, QDialog { background: #202322; }
QLabel { color: #E6E9E5; font-size: 14px; }
QLabel#titulo { font-size: 22px; font-weight: 600; }
QWidget#painel { background: #303735; border-radius: 8px; }
QPushButton { background: #78A88A; color: #202322; border: 2px solid #78A88A;
              border-radius: 6px; padding: 9px; font-weight: 600; }
QPushButton:disabled { background: #303735; color: #8E9692; border-color: #303735; }
QPushButton:focus { border-color: #E6E9E5; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #303735; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #78A88A; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QLabel#unidade { font-size: 16px; font-weight: 600; margin-top: 10px; }
"""


class Janela(QMainWindow):
    def __init__(self, banco, caminho=None):
        super().__init__()
        self.banco = banco
        self.tentativa, self.inicio = None, 0.0
        self.setWindowTitle("Treino de tática")
        self.setStyleSheet(ESTILO)
        self.resize(900, 640)
        self.grupos, self.licao, self.sessao = {}, None, None
        self.puzzles, self.posicao, self.acertos = [], 0, 0
        self.caminho = None
        # Um único timer: trocar de exercício cancela o lance pendente.
        self.timer = QTimer(self, singleShot=True, interval=600)
        self.timer.timeout.connect(self._adversario)

        self.tabuleiro = Tabuleiro()
        self.tabuleiro.lance.connect(self._tentar)
        self.titulo = QLabel(objectName="titulo")
        self.info = QLabel(wordWrap=True)
        self.feedback = QLabel(wordWrap=True)
        self.progresso = QLabel(wordWrap=True)
        self.avancar = QPushButton()
        self.avancar.clicked.connect(self._avancar)
        self.explicacao = QLabel(wordWrap=True)
        voltar = QPushButton("Voltar à trilha")
        voltar.clicked.connect(self.mostrar_trilha)

        painel = QWidget(objectName="painel")
        painel.setFixedWidth(260)
        coluna = QVBoxLayout(painel)
        for w in (self.titulo, self.info, self.explicacao, self.feedback):
            coluna.addWidget(w)
        coluna.addStretch()
        coluna.addWidget(self.progresso)
        coluna.addWidget(self.avancar)
        coluna.addWidget(voltar)

        centro = QWidget()
        linha = QHBoxLayout(centro)
        linha.addWidget(self.tabuleiro, 1)
        linha.addWidget(painel)
        self.exercicio = centro
        self.trilha = QWidget()
        pagina = QVBoxLayout(self.trilha)
        pagina.setContentsMargins(40, 30, 40, 30)
        conteudo = QWidget()
        lista = QVBoxLayout(conteudo)
        lista.setContentsMargins(0, 0, 12, 0)
        self.botoes, self.rotulos = {}, {}
        for nome, licoes in UNIDADES.items():
            rotulo = QLabel(objectName="unidade")
            lista.addWidget(rotulo)
            self.rotulos[nome] = rotulo
            for licao in licoes:
                botao = QPushButton()
                botao.clicked.connect(lambda _, l=licao: self.iniciar(l))
                lista.addWidget(botao)
                self.botoes[licao.id] = botao
        lista.addStretch()
        rolagem = QScrollArea(widgetResizable=True)
        rolagem.setWidget(conteudo)
        rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.aviso = QLabel(wordWrap=True)
        abrir = QPushButton("Escolher base do Lichess")
        abrir.clicked.connect(self._escolher)
        pagina.addWidget(QLabel("Trilha de tática", objectName="titulo"))
        pagina.addWidget(rolagem, 1)
        pagina.addWidget(self.aviso)
        pagina.addWidget(abrir)

        self.telas = QStackedWidget()
        self.telas.addWidget(self.trilha)
        self.telas.addWidget(self.exercicio)
        self.setCentralWidget(self.telas)
        # Puzzles já importados ficam no banco: abrir o app não relê a base.
        self.grupos = self.banco.carregar_grupos()
        if caminho:
            self.abrir_base(caminho)
        self.mostrar_trilha()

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
        except Exception as erro:  # fronteira da interface: mostrar ao usuário
            QMessageBox.warning(self, "Não foi possível abrir a base", str(erro))
        self.mostrar_trilha()

    def mostrar_trilha(self):
        self.timer.stop()
        concluidas = self.banco.licoes_concluidas()
        andamentos = self.banco.andamentos()
        for licao in LICOES:
            botao = self.botoes[licao.id]
            livre = liberada(licao, concluidas)
            suficientes = len(self.grupos.get(licao.id, ())) >= EXERCICIOS
            estado = ("concluída" if licao.id in concluidas
                      else "sem exercícios suficientes" if not suficientes
                      else "bloqueada" if not livre
                      else "em andamento: {}/{}".format(*andamentos[licao.id])
                      if licao.id in andamentos else "disponível")
            botao.setText(f"{licao.nome} ({estado})")
            botao.setEnabled(livre and suficientes)
        for nome, licoes in UNIDADES.items():
            feitas = sum(l.id in concluidas for l in licoes)
            self.rotulos[nome].setText(f"{nome}  ·  {feitas}/{len(licoes)}")
        faltam = [l.nome for l in LICOES if len(self.grupos.get(l.id, ())) < EXERCICIOS]
        if not any(self.grupos.values()):
            self.aviso.setText("Escolha o arquivo lichess_db_puzzle para começar.")
        elif faltam:
            self.aviso.setText("Sem exercícios suficientes: " + ", ".join(faltam)
                               + ". Escolha a base completa para importar de novo.")
        else:
            self.aviso.setText("")
        self.telas.setCurrentIndex(0)

    def iniciar(self, licao):
        retomado = self._retomar(licao)
        if not retomado:
            feitos = self.banco.resolvidos()
            grupo = self.grupos[licao.id]
            # Sorteia dando preferência aos ainda não resolvidos.
            self.puzzles = sorted(random.sample(grupo, len(grupo)),
                                  key=lambda p: p.id in feitos)[:EXERCICIOS]
            self.posicao, self.acertos = 0, 0
        self.licao = licao
        self.explicacao.setText(licao.explicacao)
        if self.posicao >= len(self.puzzles):  # parou depois do último exercício
            self._finalizar()
            return
        self._guardar_andamento()
        self.telas.setCurrentIndex(1)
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
                self.licao.id, [p.id for p in self.puzzles], posicao, self.acertos)
        except sqlite3.Error as erro:
            self.progresso.setText(f"Progresso não salvo: {erro}")

    def _carregar_exercicio(self):
        self.timer.stop()
        puzzle = self.puzzles[self.posicao]
        self.sessao = Sessao(puzzle)
        self.tentativa, self.inicio = None, time.monotonic()
        self.contado = False
        self._mostrar_progresso()
        cor = self.sessao.cor_do_jogador
        self.titulo.setText("Brancas jogam" if cor else "Pretas jogam")
        self.info.setText(f"{self.licao.nome}: {self.posicao + 1} de {len(self.puzzles)}\n"
                          f"Rating {puzzle.rating}")
        self.avancar.setText("Pular (conta como erro)")
        self.feedback.setText("Observe o lance do adversário.")
        self.tabuleiro.orientacao = cor
        self.tabuleiro.mostrar(self.sessao.board)
        self.timer.start()

    def _avancar(self):
        # Se resolveu, o exercício já foi contado e salvo em _tentar; pular não conta.
        self.posicao += 1
        if self.posicao < len(self.puzzles):
            self._guardar_andamento()
            self._carregar_exercicio()
            return
        self._finalizar()

    def _finalizar(self):
        self.timer.stop()
        self.banco.limpar_andamento(self.licao.id)  # próxima vez recomeça do zero
        if aprovado(self.acertos):
            self.banco.concluir_licao(self.licao.id)
            texto = "Lição concluída!"
        else:
            texto = f"São necessários {MINIMO} acertos. Tente a lição de novo."
        QMessageBox.information(
            self, "Resultado", f"{self.acertos} de {len(self.puzzles)} sem erro.\n{texto}")
        self.mostrar_trilha()

    def _adversario(self):
        move = self.sessao.jogar_adversario()
        self.tabuleiro.mostrar(self.sessao.board, move, ativo=True)
        if self.sessao.indice == 1:
            self.inicio = time.monotonic()
            self.feedback.setText("Sua vez. Encontre o melhor lance.")

    def _mostrar_progresso(self):
        self.progresso.setText(
            f"Acertos nesta lição: {self.acertos}")

    def _salvar(self):
        try:
            self.tentativa = self.banco.registrar(
                self.sessao.puzzle, self.sessao.resolvido, self.sessao.erros,
                time.monotonic() - self.inicio, self.tentativa)
            self._mostrar_progresso()
        except sqlite3.Error as erro:
            self.progresso.setText(f"Progresso não salvo: {erro}")

    def _tentar(self, move):
        correto = self.sessao.tentar(move)
        self._salvar()
        if not correto:
            self.feedback.setText("✗ Não é esse lance. Tente de novo.")
            return
        self.tabuleiro.mostrar(self.sessao.board, move)
        if self.sessao.resolvido:
            erros = self.sessao.erros
            if not self.contado:  # conta e salva já, para não perder se fechar agora
                self.contado = True
                self.acertos += not erros
                self._guardar_andamento(self.posicao + 1)
            self.avancar.setText("Continuar")
            self.feedback.setText(
                "✓ Resolvido de primeira!" if not erros
                else f"✓ Resolvido, com {erros} tentativa(s) errada(s).")
        else:
            self.feedback.setText("✓ Correto. Continue.")
            self.timer.start()
