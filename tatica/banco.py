"""Persistência em SQLite. Não conhece a interface."""
import sqlite3
from collections import Counter
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path

from . import revisao as rev
from .puzzle import Puzzle

REVISAO_ANDAMENTO = "__revisao__"  # id reservado em licao_andamento: sessão de revisão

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
CREATE TABLE IF NOT EXISTS revisao_puzzles (
    puzzle_id TEXT PRIMARY KEY REFERENCES puzzles(id),
    nivel INTEGER NOT NULL DEFAULT 0,
    intervalo_dias INTEGER NOT NULL DEFAULT 0,
    proxima_em TEXT,
    ultima_revisao TEXT,
    acertos INTEGER NOT NULL DEFAULT 0,
    erros INTEGER NOT NULL DEFAULT 0,
    pulos INTEGER NOT NULL DEFAULT 0,
    suspenso INTEGER NOT NULL DEFAULT 0,
    atualizada_em TEXT NOT NULL,
    acertos_seguidos INTEGER NOT NULL DEFAULT 0,
    erros_seguidos INTEGER NOT NULL DEFAULT 0,
    ultimo_resultado TEXT NOT NULL DEFAULT ''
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
        self.conexao.execute("PRAGMA user_version = 8")
        self._migrar_revisao()

    def _migrar_revisao(self):
        """Uma vez: quem já tinha erro como última tentativa entra na revisão nova."""
        if self.conexao.execute(
                "SELECT 1 FROM meta WHERE chave = 'revisao_migrada'").fetchone():
            return
        sql = ("SELECT t.puzzle_id, MAX(t.id), date(MAX(t.iniciada_em)) FROM tentativas t"
               " WHERE t.erros > 0 AND t.id = (SELECT MAX(id) FROM tentativas"
               "                               WHERE puzzle_id = t.puzzle_id)"
               " GROUP BY t.puzzle_id")
        agora = datetime.now().isoformat(timespec="microseconds")
        with self.conexao:
            for pid, _, dia in self.conexao.execute(sql).fetchall():
                self.conexao.execute(
                    "INSERT OR IGNORE INTO revisao_puzzles (puzzle_id, nivel, proxima_em,"
                    " erros, atualizada_em, erros_seguidos, ultimo_resultado)"
                    " VALUES (?, 1, ?, 1, ?, 1, 'erro')", (pid, dia, agora))
            self.conexao.execute("INSERT INTO meta VALUES ('revisao_migrada', '1')")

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

    # --- Revisão espaçada: as regras ficam em revisao.py; aqui só leitura e gravação ---

    def _estados(self) -> list[rev.EstadoRevisao]:
        sql = ("SELECT r.puzzle_id, p.rating, p.temas, r.nivel, r.intervalo_dias,"
               " r.proxima_em, r.ultima_revisao, r.acertos, r.erros, r.pulos, r.suspenso,"
               " r.acertos_seguidos, r.erros_seguidos, r.ultimo_resultado, r.atualizada_em"
               " FROM revisao_puzzles r JOIN puzzles p ON p.id = r.puzzle_id")
        dia = lambda v: date.fromisoformat(v) if v else None
        return [rev.EstadoRevisao(pid, rating, tuple(temas.split()), nivel, intervalo,
                                  dia(prox), dia(ultima), acertos, erros, pulos,
                                  bool(susp), a_seg, e_seg, resultado, atualizada)
                for (pid, rating, temas, nivel, intervalo, prox, ultima, acertos, erros,
                     pulos, susp, a_seg, e_seg, resultado, atualizada)
                in self.conexao.execute(sql)]

    def puzzles_por_id(self, ids) -> list[Puzzle]:
        """Os puzzles pedidos, na ordem pedida (ids desconhecidos são ignorados)."""
        ids = list(ids)
        if not ids:
            return []
        marcas = ",".join("?" * len(ids))
        achados = {i: Puzzle(i, fen, tuple(l.split()), r, tuple(t.split()))
                   for i, fen, l, r, t in self.conexao.execute(
                       "SELECT id, fen, lances, rating, temas FROM puzzles"
                       f" WHERE id IN ({marcas})", ids)}
        return [achados[i] for i in ids if i in achados]

    def listar_revisoes(self, limite: int = 10, tema: str | None = None,
                        rating_min: int | None = None, rating_max: int | None = None,
                        hoje: date | None = None, rating_foco: int | None = None,
                        ordem: str = "fracos", antecipar: bool = False) -> list[Puzzle]:
        """Puzzles para revisar, do mais urgente ao menos. Sem sorteio.

        Entram os que estão na fila de hoje (novos, atrasados, de hoje); com
        `antecipar`, os futuros vêm depois, sem desordenar os da fila.
        """
        hoje = hoje or date.today()
        estados = rev.filtrar(self._estados(), tema, rating_min, rating_max)
        fila = rev.ordenar([e for e in estados if rev.vence(e, hoje)],
                           hoje, rating_foco, ordem)
        if antecipar:
            fila += rev.ordenar([e for e in estados
                                 if rev.classificar(e, hoje) == rev.FUTURO],
                                hoje, rating_foco, ordem)
        return self.puzzles_por_id(e.puzzle_id for e in fila[:limite])

    def estado_revisao(self, puzzle_id: str, hoje: date | None = None) -> dict | None:
        """Estado de repetição do puzzle (com a chave "situacao") ou None."""
        hoje = hoje or date.today()
        for e in self._estados():
            if e.puzzle_id == puzzle_id:
                return {**asdict(e), "situacao": rev.classificar(e, hoje)}
        return None

    def estados_revisao(self, ids) -> list[rev.EstadoRevisao]:
        pedidos = set(ids)
        return [e for e in self._estados() if e.puzzle_id in pedidos]

    def atualizar_agendamento(self, puzzle_id: str, resultado: str, hoje: date | None = None):
        """Aplica UM resultado de tentativa ao agendamento do puzzle (numa transação)."""
        hoje = hoje or date.today()
        atual = next((e for e in self._estados() if e.puzzle_id == puzzle_id), None)
        novo = rev.proximo_estado(atual, resultado, hoje, puzzle_id)
        if novo is None:
            return
        dia = lambda d: d.isoformat() if d else None
        with self.conexao:
            self.conexao.execute(
                "INSERT OR REPLACE INTO revisao_puzzles (puzzle_id, nivel, intervalo_dias,"
                " proxima_em, ultima_revisao, acertos, erros, pulos, suspenso, atualizada_em,"
                " acertos_seguidos, erros_seguidos, ultimo_resultado)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (puzzle_id, novo.nivel, novo.intervalo_dias, dia(novo.proxima_em),
                 dia(novo.ultima_revisao), novo.acertos, novo.erros, novo.pulos,
                 novo.suspenso, datetime.now().isoformat(timespec="microseconds"),
                 novo.acertos_seguidos, novo.erros_seguidos, novo.ultimo_resultado))

    def registrar_revisao(self, puzzle_id: str, resolvido: bool, erros: int,
                          pulou: bool = False, revelou_lance: bool = False,
                          hoje: date | None = None) -> None:
        """Fim de uma tentativa: erro, pulo ou lance revelado entram na revisão;
        uma resolução limpa avança o puzzle que já estava nela."""
        resultado = rev.resultado_da_tentativa(resolvido, erros, pulou, revelou_lance)
        if resultado:
            self.atualizar_agendamento(puzzle_id, resultado, hoje)

    def total_para_revisar(self, hoje: date | None = None) -> int:
        hoje = hoje or date.today()
        return sum(rev.vence(e, hoje) for e in self._estados())

    def para_revisar(self, limite: int = 10) -> list[Puzzle]:
        """Compatibilidade: a fila padrão de revisão."""
        return self.listar_revisoes(limite)

    def obter_resumo_revisao(self, hoje: date | None = None) -> dict:
        """Contagens e estatísticas da revisão, prontas para a interface."""
        hoje = hoje or date.today()
        estados = self._estados()
        c = rev.contar(estados, hoje)
        fila = [e for e in estados if rev.vence(e, hoje)]
        temas = Counter(t for e in fila for t in rev.temas_taticos(e.temas))
        entraram = len(estados)
        limpas = sum(e.acertos for e in estados)
        falhas_depois = sum(max(e.erros - 1, 0) for e in estados)  # 1º erro = entrada
        realizadas = limpas + falhas_depois
        tempo = self.conexao.execute(
            "SELECT AVG(t.segundos) FROM tentativas t WHERE t.resolvido = 1 AND t.erros = 0"
            " AND EXISTS (SELECT 1 FROM tentativas e WHERE e.puzzle_id = t.puzzle_id"
            "             AND e.id < t.id AND e.erros > 0)"
            " AND t.puzzle_id IN (SELECT puzzle_id FROM revisao_puzzles)").fetchone()[0]
        return {
            "atrasados": c[rev.ATRASADO], "para_hoje": c[rev.HOJE], "novos": c[rev.NOVO],
            "futuros": c[rev.FUTURO], "dominados": c[rev.DOMINADO],
            "suspensos": c[rev.SUSPENSO], "total": entraram,
            "revisados_hoje": sum(e.ultima_revisao == hoje for e in estados), "pendentes": len(fila),
            "proxima": rev.proxima_data(estados, hoje),
            "temas": tuple(t for t, _ in temas.most_common()),
            "foco": temas.most_common(1)[0][0] if temas else None,
            "realizadas": realizadas,
            "taxa_limpa": (limpas / realizadas) if realizadas else None,
            "retomada": (sum(e.acertos > 0 for e in estados) / entraram) if entraram else None,
            "tempo_medio": tempo,
            "mais_urgente": (rev.ordenar(fila, hoje)[0] if fila else None),
        }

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
                           "xp_eventos", "conquistas", "dias_estudados", "revisao_puzzles"):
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
