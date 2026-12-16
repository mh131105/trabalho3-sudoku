"""Experimentos do Trabalho 3.

Uso:
    python -m sudoku.experiments --benchmark data/sample_boards.csv --out out.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import pandas as pd

from .kb import N, build_kb, clause_prefilled
from .lbm_solver import LogicalBoltzmannMachine
from .ltn_solver import solve as solve_ltn
from .maxsat_repair import HEURISTICS, repair, violated_clauses

METHODS = ("ltn", "lbm", "ltn+maxsat", "lbm+maxsat")
# ponytail: no 4×4 cada regra ocupa 16 grupos de 7 cláusulas consecutivas.
CLAUSES_PER_RULE = 16 * 7


def load_benchmark(path: Path) -> pd.DataFrame:
    """Lê o CSV sem cabeçalho, com 16 inteiros e um rótulo de dificuldade."""
    rows = []
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        for line, fields in enumerate(csv.reader(stream), 1):
            if not fields:
                continue
            if len(fields) != N * N + 1 or not fields[-1].strip():
                raise ValueError(f"Linha {line}: esperados 16 valores e a dificuldade.")
            try:
                cells = list(map(int, fields[:-1]))
                board = [cells[i:i + N] for i in range(0, N * N, N)]
                clause_prefilled(board)  # Valida os valores antes de iniciar as medições.
            except ValueError as exc:
                raise ValueError(f"Linha {line}: {exc}") from exc
            rows.append({"board": board, "difficulty": fields[-1].strip()})
    if not rows:
        raise ValueError("Benchmark vazio.")
    return pd.DataFrame(rows)


def run_one(board, method, timeout=120.0, seed=0, *, heuristic="degree") -> dict:
    """Mede uma execução. A correção final sempre inclui as pistas originais."""
    if method not in METHODS:
        raise ValueError(f"Método desconhecido: {method}")
    if timeout <= 0:
        raise ValueError("timeout deve ser positivo.")
    board = [list(row) for row in board]
    start = time.perf_counter()
    deadline = start + timeout
    clauses = build_kb(board)
    base, _, variant = method.partition("+")

    def solver(puzzle):
        if base == "ltn":
            return solve_ltn(puzzle, max_iter=200, lr=0.1, seed=seed, deadline=deadline)
        kb = clauses if puzzle == board else build_kb(puzzle)
        return LogicalBoltzmannMachine(kb).solve(puzzle, seed=seed, deadline=deadline)

    if variant:
        result = repair(board, solver, clauses, heuristic, seed=seed, verbose=False,
                        deadline=deadline)
    else:
        result = solver(board)

    solution = result["board"]
    violations = violated_clauses(solution, clauses)
    elapsed = time.perf_counter() - start
    counts = {f"R{i}": 0 for i in range(1, 6)}
    for index in violations:
        counts[f"R{1 + index // CLAUSES_PER_RULE}"] += 1
    return {
        "method": method, "heuristic": heuristic if variant else "-", "seed": seed,
        "solved": not violations, "time": elapsed, "n_viol": len(violations),
        "iters": result["iters"], "n_repairs": result.get("n_repairs", 0),
        "solved_relaxed": result.get("solved_relaxed", not violations),
        "timed_out": elapsed >= timeout, **counts, "board": solution,
        "trace": result["history"] if variant else result["trace"],
    }


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Taxa de solução e médias por método, dificuldade e heurística."""
    groups = ["method", "difficulty"]
    if "heuristic" in df:
        groups.append("heuristic")
    metrics = ["solved", "time", "n_viol", "iters", "n_repairs"]
    return df.groupby(groups, sort=False)[[c for c in metrics if c in df]].mean()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--benchmark", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--methods", nargs="+", choices=METHODS, default=METHODS)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--seed", nargs="+", type=int, default=[0])
    ap.add_argument("--heuristics", nargs="+", choices=HEURISTICS, default=["degree"])
    ap.add_argument("--trace", action="store_true", help="Mostra o rastro de cada execução.")
    args = ap.parse_args()

    bench = load_benchmark(args.benchmark)
    # A primeira construção de Adam carrega módulos do PyTorch sob demanda.
    # Aquecer os dois métodos fora da medição evita penalizar a primeira linha.
    for base in sorted({m.split("+")[0] for m in args.methods}):
        run_one(bench.iloc[0]["board"], base, args.timeout, args.seed[0])

    rows = []
    for i, row in bench.iterrows():
        for seed in args.seed:
            for method in args.methods:
                for heuristic in (args.heuristics if "+" in method else ["-"]):
                    result = run_one(row["board"], method, args.timeout, seed,
                                     heuristic=heuristic)
                    result.update(difficulty=row["difficulty"], board_idx=i)
                    if args.trace:
                        print(json.dumps(result, ensure_ascii=False))
                    del result["trace"]
                    result["board"] = "/".join("".join(map(str, r)) for r in result["board"])
                    rows.append(result)

    df = pd.DataFrame(rows)
    df.to_csv(args.out, index=False)
    print("\n=== Resumo ===")
    print(summarize(df).to_string())


if __name__ == "__main__":
    main()
