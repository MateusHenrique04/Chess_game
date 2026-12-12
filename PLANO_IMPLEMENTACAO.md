# Plano de implementação do redesign

Cada passo termina com todos os testes passando e o app abrindo.

- [x] **Passo 1 — Fundação visual:** nova paleta (claro padrão + escuro), QSS de cards, botões (variantes), navegação, badges, círculos de lição, painel de feedback e barras; testes de contraste AA.
- [x] **Passo 2 — Estrutura:** `componentes.py` (Card, BotaoPrimario/Secundario, BarraProgresso, BadgeEstado, CabecalhoTela, NavegacaoLateral); janela com barra lateral de 220 px + `QStackedWidget`.
- [x] **Passo 3 — Trilha:** `CartaoLicao` (5 estados), conectores, cabeçalho "Vamos treinar?", cards Revisar erros e Base Lichess.
- [x] **Passo 4 — Exercício:** cabeçalho com progresso grosso, tabuleiro maior/arredondado, `PainelFeedback`, botão Continuar verde, animações discretas.
- [x] **Passo 5 — Resultado e telas secundárias:** tela de resultado (aprovado / quase lá), revisão em rosa, estatísticas em cards, configurações em seções.
- [ ] **Passo 6 — Validação:** fluxos, temas, contraste, 900×640, estados vazios/erro.
