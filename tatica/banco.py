"""Persistência em SQLite. Não conhece a interface."""
import sqlite3
from datetime import date
from pathlib import Path

from .puzzle import Puzzle

ESQUEMA = """
CREATE TABLE IF NOT EXISTS puzzles (
    id TEXT PRIMARY KEY,
    fen TEXT NOT NULL,
    lances TEXT NOT NULL,
    rating INTEGER NOT NULL,
    temas TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tentativas (
    id INTEGER PRIMARY KEY,
    puzzle_id TEXT NOT NULL REFERENCES puzzles(id),
    iniciada_em TEXT NOT NULL DEFAULT (datetime('now')),
    resolvido INTEGER NOT NULL DEFAULT 0,
    erros INTEGER NOT NULL DEFAULT 0,
    segundos REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS licoes_concluidas (
    licao_id TEXT PRIMARY KEY,
    concluida_em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS licao_puzzles (
    licao_id TEXT NOT NULL,
    puzzle_id TEXT NOT NULL REFERENCES puzzles(id),
    PRIMARY KEY (licao_id, puzzle_id)
);
CREATE TABLE IF NOT EXISTS licao_andamento (
    licao_id TEXT PRIMARY KEY,
    puzzle_ids TEXT NOT NULL,
    posicao INTEGER NOT NULL,
    acertos INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS xp_eventos (
    id INTEGER PRIMARY KEY,
    valor INTEGER NOT NULL,
    motivo TEXT NOT NULL,
    ref TEXT NOT NULL,
    em TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (motivo, ref)
);
CREATE TABLE IF NOT EXISTS conquistas (
    id TEXT PRIMARY KEY,
    em TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS dias_estudados (
    dia TEXT PRIMARY KEY
);
"""


class Banco:
    def __init__(self, caminho):
        if str(caminho) != ":memory:":
            Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        self.caminho = caminho
        self.conexao = sqlite3.connect(caminho)
        self.conexao.execute("PRAGMA foreign_keys = ON")
        self.conexao.executescript(ESQUEMA)
        self.conexao.execute("PRAGMA user_version = 7")

    def registrar(self, puzzle: Puzzle, resolvido: bool, erros: int,
                  segundos: float, tentativa: int | None = None) -> int:
        """Cria a tentativa (ou atualiza a informada) e devolve o id dela."""
        with self.conexao:  # transação: grava tudo ou nada
            if tentativa is None:
                self.conexao.execute(
                    "INSERT OR IGNORE INTO puzzles VALUES (?, ?, ?, ?, ?)",
                    (puzzle.id, puzzle.fen, " ".join(puzzle.moves),
                     puzzle.rating, " ".join(puzzle.themes)))
                return self.conexao.execute(
                    "INSERT INTO tentativas (puzzle_id, resolvido, erros, segundos)"
                    " VALUES (?, ?, ?, ?)",
                    (puzzle.id, resolvido, erros, segundos)).lastrowid
            self.conexao.execute(
                "UPDATE tentativas SET resolvido = ?, erros = ?, segundos = ? WHERE id = ?",
                (resolvido, erros, segundos, tentativa))
            return tentativa

    def resolvidos(self) -> set[str]:
        sql = "SELECT DISTINCT puzzle_id FROM tentativas WHERE resolvido = 1"
        return {linha[0] for linha in self.conexao.execute(sql)}

    def resumo(self) -> tuple[int, int, int]:
        """(tentativas, resolvidas, resolvidas sem erro)."""
        return self.conexao.execute(
            "SELECT COUNT(*), COALESCE(SUM(resolvido), 0),"
            " COALESCE(SUM(resolvido = 1 AND erros = 0), 0) FROM tentativas").fetchone()

    def para_revisar(self, limite: int = 10) -> list[Puzzle]:
        """Puzzles cuja tentativa mais recente teve erro (ou foi pulada)."""
        sql = ("SELECT p.id, p.fen, p.lances, p.rating, p.temas FROM puzzles p"
               " JOIN tentativas t ON t.id = (SELECT MAX(id) FROM tentativas"
               "                              WHERE puzzle_id = p.id)"
               " WHERE t.erros > 0 ORDER BY t.id DESC LIMIT ?")
        return [Puzzle(i, fen, tuple(l.split()), r, tuple(t.split()))
                for i, fen, l, r, t in self.conexao.execute(sql, (limite,))]

    def total_para_revisar(self) -> int:
        return self.conexao.execute(
            "SELECT COUNT(*) FROM puzzles p JOIN tentativas t ON t.id ="
            " (SELECT MAX(id) FROM tentativas WHERE puzzle_id = p.id)"
            " WHERE t.erros > 0").fetchone()[0]

    def desempenho_por_licao(self) -> dict[str, tuple[int, int]]:
        """{licao_id: (tentativas concluídas, resolvidas sem erro)}."""
        sql = ("SELECT lp.licao_id, COUNT(*), SUM(t.resolvido = 1 AND t.erros = 0)"
               " FROM tentativas t JOIN licao_puzzles lp ON lp.puzzle_id = t.puzzle_id"
               " WHERE t.resolvido = 1 OR t.erros > 0 GROUP BY lp.licao_id")
        return {l: (n, c or 0) for l, n, c in self.conexao.execute(sql)}

    def zerar_progresso(self):
        """Apaga o progresso do usuário; mantém os puzzles importados (cache)."""
        with self.conexao:
            for tabela in ("tentativas", "licoes_concluidas", "licao_andamento",
                           "xp_eventos", "conquistas", "dias_estudados"):
                self.conexao.execute(f"DELETE FROM {tabela}")

    def valor(self, chave: str, padrao: str) -> str:
        """Preferência do usuário (ex.: tema). Sobrevive a "zerar progresso"."""
        linha = self.conexao.execute(
            "SELECT valor FROM meta WHERE chave = ?", ("pref:" + chave,)).fetchone()
        return linha[0] if linha else padrao

    def definir(self, chave: str, valor: str):
        with self.conexao:
            self.conexao.execute(
                "INSERT OR REPLACE INTO meta VALUES (?, ?)", ("pref:" + chave, valor))

    def concluir_licao(self, licao_id: str):
        with self.conexao:
            self.conexao.execute(
                "INSERT OR IGNORE INTO licoes_concluidas (licao_id) VALUES (?)", (licao_id,))

    def licoes_concluidas(self) -> set[str]:
        sql = "SELECT licao_id FROM licoes_concluidas"
        return {linha[0] for linha in self.conexao.execute(sql)}

    def guardar_grupos(self, grupos: dict[str, list[Puzzle]], assinatura: str):
        """Substitui o cache de puzzles por lição (tentativas antigas ficam intactas)."""
        with self.conexao:
            self.conexao.execute("DELETE FROM licao_puzzles")
            self.conexao.execute("DELETE FROM licao_andamento")  # puzzles mudaram
            for licao_id, puzzles in grupos.items():
                self.conexao.executemany(
                    "INSERT OR IGNORE INTO puzzles VALUES (?, ?, ?, ?, ?)",
                    [(p.id, p.fen, " ".join(p.moves), p.rating, " ".join(p.themes))
                     for p in puzzles])
                self.conexao.executemany(
                    "INSERT OR IGNORE INTO licao_puzzles VALUES (?, ?)",
                    [(licao_id, p.id) for p in puzzles])
            self.conexao.execute(
                "INSERT OR REPLACE INTO meta VALUES ('assinatura', ?)", (assinatura,))

    def carregar_grupos(self) -> dict[str, list[Puzzle]]:
        grupos: dict[str, list[Puzzle]] = {}
        sql = ("SELECT lp.licao_id, p.id, p.fen, p.lances, p.rating, p.temas"
               " FROM licao_puzzles lp JOIN puzzles p ON p.id = lp.puzzle_id")
        for licao_id, pid, fen, lances, rating, temas in self.conexao.execute(sql):
            grupos.setdefault(licao_id, []).append(
                Puzzle(pid, fen, tuple(lances.split()), rating, tuple(temas.split())))
        return grupos

    def assinatura(self) -> str | None:
        linha = self.conexao.execute(
            "SELECT valor FROM meta WHERE chave = 'assinatura'").fetchone()
        return linha[0] if linha else None

    def salvar_andamento(self, licao_id: str, puzzle_ids: list[str],
                         posicao: int, acertos: int):
        """Guarda onde o usuário parou numa lição ainda não finalizada."""
        with self.conexao:
            self.conexao.execute(
                "INSERT OR REPLACE INTO licao_andamento VALUES (?, ?, ?, ?)",
                (licao_id, " ".join(puzzle_ids), posicao, acertos))

    def andamento(self, licao_id: str) -> tuple[list[str], int, int] | None:
        """(ids dos puzzles, posição, acertos) ou None."""
        linha = self.conexao.execute(
            "SELECT puzzle_ids, posicao, acertos FROM licao_andamento WHERE licao_id = ?",
            (licao_id,)).fetchone()
        return (linha[0].split(), linha[1], linha[2]) if linha else None

    def andamentos(self) -> dict[str, tuple[int, int]]:
        """{licao_id: (feitos, total)} das lições em andamento."""
        return {l: (pos, len(ids.split())) for l, ids, pos in self.conexao.execute(
            "SELECT licao_id, puzzle_ids, posicao FROM licao_andamento")}

    def limpar_andamento(self, licao_id: str):
        with self.conexao:
            self.conexao.execute(
                "DELETE FROM licao_andamento WHERE licao_id = ?", (licao_id,))

    def dar_xp(self, valor: int, motivo: str, ref: str) -> bool:
        """Registra XP uma única vez por (motivo, ref); False se já existia."""
        with self.conexao:
            return self.conexao.execute(
                "INSERT OR IGNORE INTO xp_eventos (valor, motivo, ref) VALUES (?, ?, ?)",
                (valor, motivo, ref)).rowcount == 1

    def xp_total(self) -> int:
        return self.conexao.execute(
            "SELECT COALESCE(SUM(valor), 0) FROM xp_eventos").fetchone()[0]

    def marcar_dia(self, dia: date):
        with self.conexao:
            self.conexao.execute(
                "INSERT OR IGNORE INTO dias_estudados VALUES (?)", (dia.isoformat(),))

    def dias_estudados(self) -> set[date]:
        return {date.fromisoformat(l[0])
                for l in self.conexao.execute("SELECT dia FROM dias_estudados")}

    def conquistas(self) -> set[str]:
        return {l[0] for l in self.conexao.execute("SELECT id FROM conquistas")}

    def registrar_conquista(self, conquista_id: str):
        with self.conexao:
            self.conexao.execute(
                "INSERT OR IGNORE INTO conquistas (id) VALUES (?)", (conquista_id,))

    def fechar(self):
        self.conexao.close()
