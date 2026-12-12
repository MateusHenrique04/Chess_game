# Treino de tática (protótipo, Fases 1 a 6)

## Rodar (Windows, na pasta do projeto)
    py -3.11 -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python main.py
No Linux: `python3 -m venv venv && source venv/bin/activate`.

Para usar a base completa: `python main.py C:\caminho\lichess_db_puzzle.csv`
(ou o botão "Abrir base do Lichess").

## Testes
    python -m unittest discover -s tests -t .

## Progresso
Fica em `progresso.db`: no Windows, `%APPDATA%\TreinoTatica`; no Linux,
`~/.local/share/TreinoTatica`. Apagar o arquivo zera o progresso, ou use "Configurações > Zerar progresso" no app
(a tela mostra o caminho exato do arquivo; a pasta `AppData` fica oculta no Windows).

## Lições
Escolha a base completa na primeira vez: os puzzles de cada lição são
importados uma só vez e guardados em `progresso.db`; nas próximas aberturas
o app não relê a base. Se a base, o currículo ou as faixas de rating mudarem,
a importação é refeita automaticamente (basta apontar a base de novo).
A trilha tem 4 unidades; lições sem 10 puzzles na faixa ficam desativadas.
Lição em andamento guarda onde você parou (volta no mesmo exercício, com os acertos já feitos); ao terminar a lição, ela recomeça do zero na próxima vez.
10 exercícios por lição; 8 sem erro para concluir e liberar a próxima.

## Módulos
- `tatica/curriculo.py`: trilha e regras
- `tatica/banco.py`: SQLite
- `tatica/puzzle.py`: regras do exercício (sem Qt)
- `tatica/importador.py`: leitura do CSV
- `tatica/tabuleiro.py`: desenho e cliques
- `tatica/janela.py`: tela e fluxo

## Gamificação
XP: 10 por exercício sem erro, 4 com erro, 50 por lição concluída (uma vez por exercício/lição).
Níveis, sequência de dias e conquistas em `tatica/gamificacao.py`.

## Revisão e estatísticas
Exercícios errados ou pulados (a tentativa mais recente teve erro) entram em
"Revisar erros". Resolver sem erro tira o exercício da lista. A revisão não
altera o desbloqueio das lições. "Estatísticas" mostra totais e a precisão de
primeira por tema. Lógica em `tatica/estatisticas.py` (sem Qt).

## Tema
"Configurações > Tema" alterna entre escuro e claro; a escolha fica salva e não é
apagada por "Zerar progresso". As paletas estão em `tatica/temas.py` e os testes
exigem contraste mínimo de 4,5:1 (WCAG AA) nos pares de cor de texto.

## Gerar o executável
    pip install -r requirements.txt -r requirements-dev.txt
    python build.py
Saída em `dist/TreinoTatica/` (execute `TreinoTatica.exe` no Windows, `TreinoTatica`
no Linux). **Cada sistema gera o seu**: um executável não roda no outro.
- Linux: gere numa distribuição antiga (ex.: Ubuntu 22.04) para rodar nas mais novas.
  O Qt 6 exige a biblioteca `libxcb-cursor0` (Debian/Ubuntu) instalada na máquina.
- Windows: ainda não foi testado; faça um teste em máquina limpa antes de distribuir.
- A base do Lichess não vai junto: o usuário escolhe o arquivo na primeira vez.

## Erro e melhor lance
Lance errado: as casas ficam vermelhas por instantes e a mensagem diz qual lance foi
errado. Depois do primeiro erro no exercício aparece "Ver melhor lance" (seta no
tabuleiro). Usá-lo conta como erro: o exercício entra na revisão e não conta como
acerto limpo.

## Animação e rever lances
A peça desliza até a casa clicada (roque move a torre junto, a peça capturada some só
quando a outra chega). Lance errado: a peça vai até a casa clicada e volta.
Setas na tela de exercício: ← volta um lance, → avança, ↑/Home vão ao início,
↓/End ao lance atual. Ao rever lances antigos o tabuleiro fica bloqueado até voltar
ao presente; nada disso altera acertos, erros ou XP. Lógica em `tatica/historico.py`
e `tatica/movimento.py` (sem Qt).

## Trilha por rating
A trilha não é mais dividida por tema: são 9 unidades de 200 pontos de rating (600 a 2400),
cada uma com 5 lições de 40 pontos. Os temas vêm misturados e o rating sobe de lição em
lição; dentro da lição os 10 exercícios vão do mais fácil ao mais difícil. A importação
guarda até 1000 puzzles por lição (populares, `LIMITE_POR_LICAO` em `importador.py`) e cada
tentativa sorteia 10 deles, dando preferência aos ainda não resolvidos. Faixa e tamanho
das lições: constantes no topo de `curriculo.py`. Ao abrir o app com a base antiga, ele
reimporta sozinho (a assinatura mudou); as lições concluídas da trilha antiga não contam mais.

## Revisão inteligente
Tela "Revisão" (barra lateral) com repetição espaçada. Regras puras em `tatica/revisao.py`,
gravação em `revisao_puzzles` (`banco.py`), tela em `tatica/tela_revisao.py`.
- Erro, pulo ou "Ver melhor lance" põem o puzzle no nível 1, para hoje. Cada resolução limpa
  sobe um nível e agenda: 1, 3, 7, 14, 30 dias. Nível 6 + 3 limpos seguidos = dominado (sai da fila).
- Fila ordenada por pontuação fixa (atraso, erros, erros seguidos, novo, pulo, rating perto do
  foco); sem sorteio. Empate: tentativa mais antiga, depois o id.
- Filtros: tema, faixa de rating (±200 da lição atual), ordem, quantidade (5/10/20/outra) e
  "incluir futuras". A sessão pausada é retomada na próxima abertura.
- O tema do puzzle só aparece depois de resolvido. A revisão não conclui lições nem dá XP de
  lição; o XP por exercício continua sendo dado uma única vez por puzzle.
- Tentativas antigas continuam como histórico; na primeira abertura, quem tinha erro como
  última tentativa entra na revisão nova.
