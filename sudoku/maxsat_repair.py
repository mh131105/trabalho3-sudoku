"""Laço de reparo inspirado em MaxSAT (raciocínio simbólico sobre a KB).

Uso:
    from sudoku.ltn_solver import solve as ltn_solve
    from sudoku.maxsat_repair import repair
    result = repair(
        board     = [[1,0,0,0],[0,0,4,0],[0,3,0,0],[0,0,0,2]],
        solver_fn = lambda b: ltn_solve(b, max_iter=500),
        heuristic = 'degree',    # 'degree' | 'random' | 'greedy'
        max_iter  = 10,
    )
"""
from __future__ import annotations
import random
from collections import Counter
from time import perf_counter
from typing import Dict, List
from .kb import build_kb, N


def _eval_literal(board, lit):
    r, c, k, sign = lit
    cell = board[r - 1][c - 1]
    if cell == 0:
        return 0
    is_true = (cell == k)
    return int(is_true) if sign == +1 else int(not is_true)


def clause_satisfied(board, clause) -> bool:
    return any(_eval_literal(board, lit) for lit in clause)


def count_violations(board, clauses) -> int:
    return sum(1 for cl in clauses if not clause_satisfied(board, cl))


def violated_clauses(board, clauses) -> List[int]:
    return [i for i, cl in enumerate(clauses)
            if not clause_satisfied(board, cl)]


def _cells_of_clause(clause):
    seen = set()
    cells = []
    for (r, c, _, _) in clause:
        if (r, c) not in seen:
            seen.add((r, c))
            cells.append((r, c))
    return cells


# Heurísticas
def _degrees(clues, clauses, violadas):
    """Conta uma ocorrência por cláusula, apenas para pistas ainda ativas."""
    return Counter((r, c) for i in violadas
                   for r, c in _cells_of_clause(clauses[i])
                   if clues[r - 1][c - 1] != 0)


def _without_clues(clauses, cells):
    """Só R5 tem cláusulas unitárias na KB do Sudoku."""
    return [cl for cl in clauses if len(cl) != 1 or cl[0][:2] not in cells]


def heuristic_degree(board, clauses, violadas, k=1, *, clues=None):
    """Seleciona até k pistas por grau decrescente, com desempate por posição."""
    degrees = _degrees(board if clues is None else clues, clauses, violadas)
    return sorted(degrees, key=lambda cell: (-degrees[cell], cell))[:k]


def heuristic_random(board, clauses, violadas, k=1, rng=None, *, clues=None):
    """Amostra até k pistas distintas entre as envolvidas nas violações."""
    candidates = sorted(_degrees(board if clues is None else clues, clauses, violadas))
    rng = rng if rng is not None else random
    return rng.sample(candidates, min(k, len(candidates)))


def heuristic_greedy(board, clauses, violadas, k=1, *, clues=None):
    """Libera cada candidata e mede o melhor preenchimento local possível.

    Um zero faz até os literais negativos falharem em _eval_literal. Em vez
    de pontuar essa ausência como erro, testamos os quatro valores permitidos
    sem a unitária R5 da pista. Só o solver decide a atribuição definitiva.
    """
    candidates = set(_degrees(board if clues is None else clues, clauses, violadas))
    trial = [list(row) for row in board]
    chosen = []
    for _ in range(min(k, len(candidates))):
        scores = []
        for r, c in candidates:
            remaining = _without_clues(clauses, {(r, c)})
            old = trial[r - 1][c - 1]
            for value in range(1, N + 1):
                trial[r - 1][c - 1] = value
                scores.append((count_violations(trial, remaining), r, c, value))
            trial[r - 1][c - 1] = old
        _, r, c, value = min(scores)
        trial[r - 1][c - 1] = value
        chosen.append((r, c))
        candidates.remove((r, c))
        clauses = _without_clues(clauses, {(r, c)})
    return chosen


HEURISTICS = {
    'degree': heuristic_degree,
    'random': heuristic_random,
    'greedy': heuristic_greedy,
}


def repair(board, solver_fn, clauses=None, heuristic="degree",
           max_iter=10, k_reset=1, seed=0, verbose=True, *, deadline=None) -> Dict:
    """Executa uma tentativa inicial e até max_iter rodadas de reparo.

    solved e n_viol sempre usam a KB original. A variante relaxed exclui
    somente as pistas retiradas, sem alterar R1–R4. O prazo é absoluto
    (perf_counter) e deve ser compartilhado com o solver.
    """
    if heuristic not in HEURISTICS:
        raise ValueError(f"Heurística desconhecida: {heuristic}")
    if max_iter < 0 or k_reset < 1:
        raise ValueError("max_iter deve ser não negativo e k_reset positivo")

    clues = [list(row) for row in board]
    original = build_kb(clues) if clauses is None else clauses
    active = original
    options = {"rng": random.Random(seed)} if heuristic == "random" else {}
    history = []
    best = clues
    best_score = None
    for step in range(max_iter + 1):
        if deadline is not None and perf_counter() >= deadline:
            break
        result = solver_fn([row[:] for row in clues])
        if not isinstance(result, dict):
            result = {"board": result}
        proposal = [list(row) for row in result["board"]]
        violations = violated_clauses(proposal, active)
        n_viol = count_violations(proposal, original)
        # Uma grade que respeita R1–R4 precede qualquer grade inválida.
        hard_error = any(len(active[i]) != 1 for i in violations)
        score = (hard_error, n_viol)
        if best_score is None or score < best_score:
            best, best_score = proposal, score

        reset = []
        if violations and step < max_iter and (deadline is None or perf_counter() < deadline):
            reset = HEURISTICS[heuristic](proposal, active, violations, k_reset,
                                          clues=clues, **options)
        history.append({
            "iter": step, "board": proposal, "reset_cells": reset,
            "n_viol": n_viol, "n_viol_relaxed": len(violations),
            "iters": result.get("iters", 0), "trace": result.get("trace", []),
        })
        if verbose:
            print(f"iter={step} violações={n_viol} ativas={len(violations)} reset={reset}")
        if not reset:
            break
        for r, c in reset:
            clues[r - 1][c - 1] = 0
        active = _without_clues(active, reset)

    n_viol = count_violations(best, original)
    return {
        "solved": n_viol == 0, "board": best, "n_viol": n_viol,
        "solved_relaxed": count_violations(best, active) == 0,
        "n_repairs": sum(bool(h["reset_cells"]) for h in history),
        "iters": sum(h["iters"] for h in history), "history": history,
    }
