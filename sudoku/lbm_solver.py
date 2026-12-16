"""Solucionador LBM para Sudoku 4x4 (raciocínio por amostragem)."""
from __future__ import annotations

import math
import time
from functools import reduce
from itertools import combinations
from operator import or_
from typing import List

import numpy as np

from .kb import Clause, N, var_index


class LogicalBoltzmannMachine:
    def __init__(self, clauses: List[Clause], lam: float = 10.0):
        if lam <= 0:
            raise ValueError("lambda deve ser positivo.")
        self.clauses = clauses
        self.lam = lam
        self._clause_idx = self._precompute()
        self._masks = self._cell_masks()

    def _precompute(self):
        """Para cada cláusula, lista de (índice a partir de zero, sinal)."""
        return [[(var_index(r, c, k) - 1, sign) for r, c, k, sign in clause]
                for clause in self.clauses]

    def clause_violation(self, x: np.ndarray, i: int) -> float:
        """Produto de (1 - valor do literal), inclusive para x fracionário."""
        return math.prod(1.0 - float(x[j]) if sign == 1 else float(x[j])
                         for j, sign in self._clause_idx[i])

    def energy(self, x: np.ndarray) -> float:
        """E(x) = lambda * SUM_i phi_i(x)."""
        return self.lam * sum(self.clause_violation(x, i)
                              for i in range(len(self.clauses)))

    def n_violations(self, x: np.ndarray) -> int:
        """Conta cláusulas com penalidade positiva."""
        return sum(self.clause_violation(x, i) > 0 for i in range(len(self.clauses)))

    def _cell_masks(self):
        """O bit i indica que a célula, sozinha, satisfaz a cláusula i.

        Cada célula admite 16 configurações dos seus quatro bits. A união das
        máscaras permite avaliar toda a KB binária em cada passo do SA.
        """
        masks = [[0] * (1 << N) for _ in range(N * N)]
        for i, clause in enumerate(self._clause_idx):
            for j, sign in clause:
                cell, digit = divmod(j, N)
                for bits in range(1 << N):
                    if bool(bits & (1 << digit)) == (sign == 1):
                        masks[cell][bits] |= 1 << i
        return masks

    def sample(self, x_init, n_steps=20_000, tau_init=5.0, tau_final=0.05,
               rng=None, *, deadline=None, board=None):
        """SA com Metropolis-Hastings. Retorna (best_x, best_energy, trace).

        Sem tabuleiro, inverte um bit aleatório. Com tabuleiro, condiciona
        as pistas e preserva R1 por trocas simétricas. O trace registra
        (passo, energia, violações) do melhor estado no início, nas melhorias
        e no fim. O prazo absoluto usa time.perf_counter().
        """
        if n_steps < 0 or not 0 < tau_final <= tau_init:
            raise ValueError("Passos ou temperaturas inválidos.")
        if rng is None:
            rng = np.random.default_rng()
        weights = 1 << np.arange(N)
        bits = np.asarray(x_init).reshape(N * N, N)
        if not np.all((bits == 0) | (bits == 1)):
            raise ValueError("A amostragem requer um estado binário.")
        state = (bits.astype(int) @ weights).tolist()
        if board is not None:
            if not np.all(bits.sum(axis=1) == 1):
                raise ValueError("A amostragem com pistas requer uma grade one-hot.")
            for i, k in enumerate(np.ravel(board)):
                if k:
                    state[i] = 1 << (int(k) - 1)
            free = [i for i, k in enumerate(np.ravel(board)) if k == 0]
            pairs = [(i, j) for i, j in combinations(free, 2) if i // N == j // N]
            if not free:
                n_steps = 0

        def violations(cells):
            satisfied = reduce(or_, (mask[v] for mask, v in zip(self._masks, cells)))
            return len(self.clauses) - satisfied.bit_count()

        best = state.copy()
        best_v = current_v = violations(state)
        trace = [(0, self.lam * best_v, best_v)]
        tau = tau_init
        rho = (tau_final / tau_init) ** (1 / max(n_steps - 1, 1))
        step = 0
        while best_v and step < n_steps:
            if deadline is not None and time.perf_counter() >= deadline:
                break
            step += 1
            candidate = state.copy()
            if board is None:
                i, bit = divmod(int(rng.integers(N ** 3)), N)
                candidate[i] ^= 1 << bit
            elif pairs and rng.random() < 0.5:
                i, j = pairs[rng.integers(len(pairs))]
                candidate[i], candidate[j] = state[j], state[i]
            else:
                i = free[rng.integers(len(free))]
                candidate[i] = 1 << int(rng.integers(N))

            v = violations(candidate)
            delta = self.lam * (v - current_v)
            if delta <= 0 or rng.random() < math.exp(-delta / tau):
                state, current_v = candidate, v
                if v < best_v:
                    best, best_v = state.copy(), v
                    trace.append((step, self.lam * v, v))
            tau = max(tau_final, tau * rho)

        if trace[-1][0] != step:
            trace.append((step, self.lam * best_v, best_v))
        x = ((np.array(best)[:, None] & weights) != 0).astype(int).ravel()
        return x, self.lam * best_v, trace

    def solve(self, board, n_restarts=3, n_steps=20_000, seed=0, *, deadline=None) -> dict:
        """Inicia cada cadeia com uma permutação dos dígitos livres por linha."""
        if n_restarts < 1:
            raise ValueError("É necessária pelo menos uma tentativa.")
        rng = np.random.default_rng(seed)
        trace = []
        steps = 0
        best_energy = math.inf
        for _ in range(n_restarts):
            initial = np.array(board, dtype=int)
            for row in initial:
                missing = [k for k in range(1, N + 1) if k not in row]
                row[row == 0] = rng.permutation(missing)[:np.count_nonzero(row == 0)]
            x, energy, chain = self.sample(
                board_to_state(initial, noise=0, rng=rng), n_steps=n_steps,
                rng=rng, board=board, deadline=deadline,
            )
            for step, e, v in chain:
                if not trace or e < trace[-1][1]:
                    trace.append((steps + step, e, v))
            steps += chain[-1][0]
            if energy < best_energy:
                best, best_energy = x, energy
            if best_energy == 0 or (deadline is not None and time.perf_counter() >= deadline):
                break

        n_viol = self.n_violations(best)
        if trace[-1][0] != steps:
            trace.append((steps, best_energy, n_viol))
        return {"x": best, "board": state_to_board(best, board),
                "energy": best_energy, "n_viol": n_viol, "trace": trace, "iters": steps}


def board_to_state(board, noise=0.1, rng=None):
    """Codifica as pistas em one-hot e sorteia bits Bernoulli nas casas vazias."""
    if not 0 <= noise <= 1:
        raise ValueError("O ruído deve estar entre 0 e 1.")
    if rng is None:
        rng = np.random.default_rng()
    cells = np.asarray(board).reshape(N * N, 1)
    state = cells == np.arange(1, N + 1)
    empty = cells[:, 0] == 0
    state[empty] = rng.random((int(empty.sum()), N)) < noise
    return state.astype(int).ravel()


def state_to_board(x, original):
    """Decodifica pelo maior bit de cada célula, preservando as pistas."""
    values = np.asarray(x).reshape(N, N, N).argmax(axis=2) + 1
    return np.where(np.asarray(original) != 0, original, values).tolist()
