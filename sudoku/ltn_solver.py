"""Solucionador LTN para Sudoku 4x4 (raciocínio por diferenciação)."""
from __future__ import annotations

from time import perf_counter

import torch
from ltn import fuzzy_ops

from .kb import BLOCK, N, build_kb
from .maxsat_repair import count_violations


class LTNSudoku(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.x_tensor = torch.nn.Parameter(torch.zeros(N, N, N))

    def x(self, r, c, k):
        return torch.sigmoid(self.x_tensor[r.long(), c.long(), k.long()])

    def x_block(self, b, dr, dc, k):
        xb = (self.x_tensor
              .reshape(2, 2, 2, 2, N)
              .permute(0, 2, 1, 3, 4)
              .reshape(4, 2, 2, N))
        return torch.sigmoid(xb[b.long(), dr.long(), dc.long(), k.long()])


# O pacote LTNtorch expõe os operadores em fuzzy_ops. Avaliamos em paralelo
# os 16 grupos de cada regra, quantificando no último eixo (4 alternativas).
And = fuzzy_ops.AndProd(stable=False)
Not = fuzzy_ops.NotStandard()
Forall = fuzzy_ops.AggregPMeanError(p=2)
SatAgg = fuzzy_ops.SatAgg()
DOMAIN = torch.arange(N)
OFFSET = torch.arange(BLOCK)


def _exactly_one(values, first, second):
    # Existe = disjunção probabilística. Para "no máximo um", basta i < j.
    at_least = Not(torch.prod(Not(values), dim=-1))
    i, j = torch.where(first[:, None] < second[None, :])
    both = And(values[..., i], values[..., j])
    at_most = Forall(Not(both), dim=-1)
    return Forall(And(at_least, at_most))


def compute_R1(x_fn, r, c, k, k1, k2) -> torch.Tensor:
    """R1: exatamente um valor por célula."""
    values = x_fn(r[:, None, None], c[None, :, None], k)
    return _exactly_one(values, k1, k2)


def compute_R2(x_fn, r, c, k, c1, c2) -> torch.Tensor:
    """R2: para cada (linha, valor), exatamente uma coluna."""
    values = x_fn(r[:, None, None], c, k[None, :, None])
    return _exactly_one(values, c1, c2)


def compute_R3(x_fn, r, c, k, r1, r2) -> torch.Tensor:
    """R3: para cada (coluna, valor), exatamente uma linha."""
    values = x_fn(r, c[:, None, None], k[None, :, None])
    return _exactly_one(values, r1, r2)


def compute_R4(x_fn_block, b, k, dr, dc, dr1, dc1, dr2, dc2) -> torch.Tensor:
    """R4: para cada (bloco, valor), exatamente um par de deslocamentos."""
    values = x_fn_block(b[:, None, None, None], dr[:, None], dc, k[None, :, None, None])
    pos1 = (BLOCK * dr1[:, None] + dc1).flatten()
    pos2 = (BLOCK * dr2[:, None] + dc2).flatten()
    return _exactly_one(values.flatten(-2), pos1, pos2)


def _satisfaction(model):
    d, o = DOMAIN, OFFSET
    return SatAgg(
        compute_R1(model.x, d, d, d, d, d),
        compute_R2(model.x, d, d, d, d, d),
        compute_R3(model.x, d, d, d, d, d),
        compute_R4(model.x_block, d, d, o, o, o, o, o, o),
    )


def prefilled_loss(x_tensor, board):
    mask = torch.zeros_like(x_tensor)
    for r in range(N):
        for c in range(N):
            k = board[r][c]
            if k > 0:
                mask[r, c, k - 1] = 1.0
    probs = torch.sigmoid(x_tensor)
    return ((1.0 - probs) * mask).pow(2).sum()


def ltn_loss(model, board, lambda_prefilled=10.0, *, sat=None):
    """L = (1 - SatAgg(R1,R2,R3,R4)) + lambda * prefilled_loss."""
    if sat is None:
        sat = _satisfaction(model)
    return 1 - sat + lambda_prefilled * prefilled_loss(model.x_tensor, board)


def solve(board, max_iter=2000, lr=1e-2, lambda_prefilled=10.0, seed=0, *,
          deadline=None) -> dict:
    """Otimiza com Adam. Só converge se a projeção discreta satisfizer a KB."""
    if max_iter < 0:
        raise ValueError("max_iter deve ser não negativo.")
    clauses = build_kb(board)
    model = LTNSudoku()
    rng = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        # Quebra a simetria entre dígitos e inicializa as pistas com alta confiança.
        model.x_tensor.normal_(std=0.1, generator=rng)
        for r, row in enumerate(board):
            for c, value in enumerate(row):
                if value:
                    model.x_tensor[r, c] = -4
                    model.x_tensor[r, c, value - 1] = 4

    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    trace = []
    last = None
    for step in range(max_iter + 1):
        sat = _satisfaction(model)
        trace.append((step, sat.item()))
        proposal = extract_solution(model, board)
        if proposal != last:
            violations = count_violations(proposal, clauses)
            last = proposal
        if not violations or step == max_iter or (deadline is not None and perf_counter() >= deadline):
            break
        loss = ltn_loss(model, board, lambda_prefilled, sat=sat)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    return dict(board=proposal, sat=sat.item(), iters=step, converged=not violations,
                trace=trace, n_viol=violations)


@torch.no_grad()
def extract_solution(model, board):
    """Projeta pelo argmax de sigmoid e preserva as pistas."""
    digits = model.x_tensor.sigmoid().argmax(dim=-1).add(1).tolist()
    return [[int(k) if k else digits[r][c] for c, k in enumerate(row)]
            for r, row in enumerate(board)]
