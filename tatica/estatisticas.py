"""Texto das estatísticas. Sem Qt e sem SQL."""


def percentual(parte: int, total: int) -> str:
    return f"{round(100 * parte / total)}%" if total else "—"


def linhas_estatisticas(resumo, desempenho, licoes, a_revisar) -> list[str]:
    """resumo = (tentativas, resolvidas, sem erro); desempenho = {licao_id: (n, sem erro)}."""
    tentativas, resolvidas, sem_erro = resumo
    linhas = [
        f"Exercícios tentados: {tentativas}",
        f"Resolvidos: {resolvidas}",
        f"Resolvidos de primeira: {sem_erro} ({percentual(sem_erro, tentativas)})",
        f"Para revisar: {a_revisar}",
        "",
        "Precisão por tema (de primeira)",
    ]
    for licao in licoes:
        n, certos = desempenho.get(licao.id, (0, 0))
        if n:
            linhas.append(f"{licao.nome}: {percentual(certos, n)}  ({certos}/{n})")
    if len(linhas) == 6:
        linhas.append("Resolva exercícios para ver o desempenho por tema.")
    return linhas
