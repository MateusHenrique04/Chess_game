"""Paletas e folha de estilo. Sem lógica de xadrez e sem banco.

Identidade "jornada diária de treino": cores com função (azul = ação,
verde = acerto, amarelo = XP, rosa = revisão/erro, roxo = unidade atual).
Cada cor funcional tem variações: a cor viva (preenchimentos e ícones), a
versão "_claro" (fundo suave) e a versão "_texto" (texto legível sobre o
fundo suave ou sobre a superfície).
"""
from string import Template

TEMAS = {
    "claro": dict(
        fundo="#F7F8FC", painel="#FFFFFF", borda="#DDE2EF", trilho="#E4E8F2",
        texto="#24324A", apagado="#5E6A82", foco="#24324A",
        azul="#4A6CF7", azul_botao="#3A5AE0", azul_claro="#E8EDFF",
        azul_texto="#3A5AE0", texto_botao="#FFFFFF",
        verde="#35C98A", verde_botao="#1E7F58", verde_claro="#E3F8EE",
        verde_texto="#1B6F4D", texto_verde="#FFFFFF",
        amarelo="#FFC857", amarelo_claro="#FFF3D6", amarelo_texto="#7A5200",
        rosa="#FF6B8A", rosa_botao="#B4264A", rosa_claro="#FFE6EC",
        rosa_texto="#B4264A", texto_rosa="#FFFFFF", fundo_revisao="#FFF0F4",
        roxo="#865DFF", roxo_claro="#EEE8FF", roxo_texto="#5B34D6",
        bloqueado="#D7DCE8", bloqueado_texto="#4F586B",
        destaque="#3A5AE0", erro="#B4264A", certo="#1B6F4D"),
    "escuro": dict(
        fundo="#121829", painel="#1C2438", borda="#2E3956", trilho="#2E3956",
        texto="#EDF0F8", apagado="#A3ADC6", foco="#EDF0F8",
        azul="#6F8BFF", azul_botao="#7C93FF", azul_claro="#232F57",
        azul_texto="#9DB0FF", texto_botao="#0B1230",
        verde="#35C98A", verde_botao="#35C98A", verde_claro="#173A33",
        verde_texto="#5FDDAA", texto_verde="#0B2A20",
        amarelo="#FFC857", amarelo_claro="#3F3418", amarelo_texto="#FFD98A",
        rosa="#FF6B8A", rosa_botao="#FF6B8A", rosa_claro="#3F1E2C",
        rosa_texto="#FF9DB2", texto_rosa="#2A0A14", fundo_revisao="#241A26",
        roxo="#9B7DFF", roxo_claro="#2D2550", roxo_texto="#B9A5FF",
        bloqueado="#2A3350", bloqueado_texto="#9AA4BD",
        destaque="#7C93FF", erro="#FF9DB2", certo="#5FDDAA"),
}
TEMA_PADRAO = "claro"

# Pares (texto, fundo) que precisam de contraste legível (WCAG AA = 4.5).
PARES_LEGIVEIS = (
    ("texto", "fundo"), ("texto", "painel"), ("texto", "fundo_revisao"),
    ("apagado", "fundo"), ("apagado", "painel"),
    ("texto_botao", "destaque"), ("texto_botao", "azul_botao"),
    ("texto_verde", "verde_botao"), ("texto_rosa", "rosa_botao"),
    ("azul_texto", "painel"), ("azul_texto", "azul_claro"),
    ("verde_texto", "painel"), ("verde_texto", "verde_claro"),
    ("amarelo_texto", "amarelo_claro"),
    ("rosa_texto", "painel"), ("rosa_texto", "rosa_claro"),
    ("roxo_texto", "painel"), ("roxo_texto", "roxo_claro"),
    ("bloqueado_texto", "bloqueado"), ("bloqueado_texto", "painel"),
    ("erro", "painel"), ("certo", "painel"),
)

_QSS = Template("""
* { font-family: "Nunito", "Segoe UI", "SF Pro Rounded", "Helvetica Neue", Arial, sans-serif; }
QMainWindow, QDialog { background: $fundo; }
QWidget#tela { background: $fundo; }
QWidget#tela[modo="revisao"] { background: $fundo_revisao; }
QLabel { color: $texto; font-size: 14px; font-weight: 500; background: transparent; }
QLabel#titulo { font-size: 26px; font-weight: 800; }
QLabel#subtitulo { color: $apagado; font-size: 14px; }
QLabel#unidade { font-size: 18px; font-weight: 800; margin-top: 10px; }
QLabel#numero { font-size: 28px; font-weight: 800; }
QLabel#secao { color: $apagado; font-size: 12px; font-weight: 800; letter-spacing: 1px; }
QLabel#logo { font-size: 17px; font-weight: 800; }
QLabel#situacao { font-size: 16px; font-weight: 800; color: $azul_texto; }
QLabel#xp { color: $amarelo_texto; font-weight: 800; }
QLabel[estado="erro"] { color: $erro; font-weight: 700; }
QLabel[estado="certo"] { color: $certo; font-weight: 700; }

/* Cards */
QFrame#card, QWidget#painel { background: $painel; border: 2px solid $borda; border-radius: 20px; }
QFrame#card[tom="azul"]   { background: $azul_claro; border-color: $azul; }
QFrame#card[tom="verde"]  { background: $verde_claro; border-color: $verde; }
QFrame#card[tom="amarelo"]{ background: $amarelo_claro; border-color: $amarelo; }
QFrame#card[tom="rosa"]   { background: $rosa_claro; border-color: $rosa; }
QFrame#card[tom="roxo"]   { background: $roxo_claro; border-color: $roxo; }
QFrame#card QLabel, QWidget#painel QLabel { background: transparent; }

/* Botões: o padrão é o primário (azul). Variantes por propriedade. */
QPushButton { background: $azul_botao; color: $texto_botao; border: 2px solid $azul_botao;
              border-radius: 16px; padding: 10px 18px; min-height: 24px; font-weight: 800; }
QPushButton:hover { border-color: $foco; }
QPushButton:pressed { padding-top: 12px; padding-bottom: 8px; }
QPushButton:focus { border-color: $foco; }
QPushButton:disabled { background: $bloqueado; color: $bloqueado_texto; border-color: $bloqueado; }
QPushButton[variante="secundario"] { background: $painel; color: $azul_texto; border-color: $borda; }
QPushButton[variante="secundario"]:hover { border-color: $azul; background: $azul_claro; }
QPushButton[variante="secundario"]:focus { border-color: $azul_texto; }
QPushButton[variante="secundario"]:disabled { background: $painel; color: $bloqueado_texto; border-color: $borda; }
QPushButton[variante="secundario"][ativo="true"] { background: $azul_claro; border-color: $azul_texto; }
QPushButton[variante="sucesso"] { background: $verde_botao; color: $texto_verde; border-color: $verde_botao; }
QPushButton[variante="perigo"]  { background: $rosa_botao; color: $texto_rosa; border-color: $rosa_botao; }

/* Navegação lateral */
QFrame#navegacao { background: $painel; border-right: 2px solid $borda; }
QPushButton#nav { background: transparent; color: $apagado; border: 2px solid transparent;
                  border-left: 5px solid transparent; border-radius: 14px;
                  text-align: left; padding: 10px 14px; font-size: 15px; }
QPushButton#nav:hover { background: $azul_claro; color: $azul_texto; }
QPushButton#nav[ativo="true"] { background: $azul_claro; color: $azul_texto;
                                border-left: 5px solid $azul_botao; }
QPushButton#nav:focus { border-color: $azul_texto; }

/* Selos de estado (texto + cor, nunca só cor) */
QLabel#badge { border-radius: 10px; padding: 3px 10px; font-size: 12px; font-weight: 800; }
QLabel#badge[tom="azul"]    { background: $azul_claro;    color: $azul_texto; }
QLabel#badge[tom="verde"]   { background: $verde_claro;   color: $verde_texto; }
QLabel#badge[tom="amarelo"] { background: $amarelo_claro; color: $amarelo_texto; }
QLabel#badge[tom="rosa"]    { background: $rosa_claro;    color: $rosa_texto; }
QLabel#badge[tom="roxo"]    { background: $roxo_claro;    color: $roxo_texto; }
QLabel#badge[tom="cinza"]   { background: $bloqueado;     color: $bloqueado_texto; }

/* Lições da trilha: círculos de 72 px (ver CartaoLicao) */
QPushButton#licao { border-radius: 36px; min-width: 68px; max-width: 68px;
                    min-height: 68px; max-height: 68px; padding: 0; font-size: 24px; }
QPushButton#licao[estado="concluida"]  { background: $verde_botao; color: $texto_verde; border-color: $verde_botao; }
QPushButton#licao[estado="atual"]      { background: $azul_botao; color: $texto_botao; border-color: $azul_texto; }
QPushButton#licao[estado="disponivel"] { background: $painel; color: $azul_texto; border-color: $azul; }
QPushButton#licao[estado="andamento"]  { background: $azul_claro; color: $azul_texto; border-color: $azul; }
QPushButton#licao[estado="bloqueada"]  { background: $bloqueado; color: $bloqueado_texto; border-color: $bloqueado; }
QPushButton#licao[estado="andamento"], QPushButton#licao[estado="atual"][pct="1"] { font-size: 18px; }
QLabel#nomelicao { font-size: 14px; font-weight: 800; }
QFrame#conector { background: $trilho; min-width: 6px; max-width: 6px; border-radius: 3px; }
QFrame#conector[feito="true"] { background: $verde; }

/* Painel de feedback do exercício (faixa colorida no rodapé do painel) */
QFrame#feedback { border-radius: 16px; border: 2px solid $azul; background: $azul_claro; }
QFrame#feedback QLabel { font-size: 15px; font-weight: 700; color: $azul_texto; }
QFrame#feedback[estado="espera"]   { background: $azul_claro;    border-color: $azul; }
QFrame#feedback[estado="parcial"]  { background: $verde_claro;   border-color: $verde; }
QFrame#feedback[estado="certo"]    { background: $verde_claro;   border-color: $verde; }
QFrame#feedback[estado="erro_res"] { background: $amarelo_claro; border-color: $amarelo; }
QFrame#feedback[estado="errado"]   { background: $rosa_claro;    border-color: $rosa; }
QFrame#feedback[estado="adversario"] { background: $roxo_claro;  border-color: $roxo; }
QFrame#feedback[estado="parcial"] QLabel, QFrame#feedback[estado="certo"] QLabel { color: $verde_texto; }
QFrame#feedback[estado="erro_res"] QLabel { color: $amarelo_texto; }
QFrame#feedback[estado="errado"] QLabel { color: $rosa_texto; }
QFrame#feedback[estado="adversario"] QLabel { color: $roxo_texto; }

/* Barras de progresso */
QProgressBar { background: $trilho; border: none; border-radius: 6px; }
QProgressBar::chunk { background: $azul; border-radius: 6px; }
QProgressBar[tom="verde"]::chunk { background: $verde; }
QProgressBar[tom="amarelo"]::chunk { background: $amarelo; }
QProgressBar[tom="rosa"]::chunk { background: $rosa; }

/* Rolagem */
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: $borda; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: $azul; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

/* Campos de escolha (filtros da revisão) */
QComboBox, QSpinBox { background: $painel; color: $texto; border: 2px solid $borda;
                      border-radius: 12px; padding: 6px 10px; min-height: 24px; font-weight: 700; }
QComboBox:hover, QSpinBox:hover { border-color: $azul; }
QComboBox:focus, QSpinBox:focus { border-color: $azul_texto; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: $painel; color: $texto; border: 2px solid $borda;
                              selection-background-color: $azul_claro; selection-color: $azul_texto; }
QCheckBox { color: $texto; font-size: 14px; font-weight: 600; spacing: 8px; background: transparent; }
QCheckBox::indicator { width: 18px; height: 18px; border: 2px solid $borda; border-radius: 6px;
                       background: $painel; }
QCheckBox::indicator:checked { background: $azul_botao; border-color: $azul_botao; }
QCheckBox:focus { color: $azul_texto; }

QMessageBox, QInputDialog { background: $fundo; }
""")


def estilo(tema: str) -> str:
    return _QSS.substitute(TEMAS.get(tema, TEMAS[TEMA_PADRAO]))


def _luminancia(cor: str) -> float:
    canais = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(cor_a: str, cor_b: str) -> float:
    claro, escuro = sorted((_luminancia(cor_a), _luminancia(cor_b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)
