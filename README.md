# Treino de tática (protótipo, Fases 1 a 3 em andamento)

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
`~/.local/share/TreinoTatica`. Apagar o arquivo zera o progresso.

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
