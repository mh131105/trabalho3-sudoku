# Trabalho 3 — Raciocínio em NeSy AI com Sudoku 4×4

Fundamentos de IA · ICOMP/UFAM · Prof. Edjard Mota · 2026

Uma mesma base de conhecimento orienta a otimização por gradiente da LTN,
a amostragem da LBM e o reparo de pistas por MaxSAT. A base tem 64 variáveis
e 448 cláusulas para as regras de célula, linha, coluna e bloco. Cada pista
acrescenta uma cláusula unitária.

[Enunciado](ENUNCIADO.pdf) · [Teoria](docs/teoria.md) · [Resumo de NeSy AI](docs/neurosymbolic_resumo.md) · [Análise e rastros](docs/ANALISE.md) · [Resultados individuais](results.csv)

## Instalação e verificação

Use Python 3.10 ou superior. Os testes foram executados com Python 3.12.12
em CPU Apple M4 Pro, macOS 15.7.7. Na raiz do projeto, execute os comandos
abaixo. No Windows, ative o ambiente com `.venv\Scripts\activate`.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m sudoku.kb
```

A última linha verifica a contagem e imprime `64 variáveis e 448 cláusulas sem pistas.`
O pacote `ltntorch` fornece o módulo `ltn` usado com PyTorch. O pacote de
distribuição chamado `ltn` usa TensorFlow. O ambiente de medição usou
LTNtorch 1.0.2, PyTorch 2.15.0, NumPy 2.5.5 e pandas 3.1.2.

## Reprodução

### Verificação rápida com a amostra original

```bash
python -m sudoku.experiments --benchmark data/sample_boards.csv --out out.csv --methods ltn lbm ltn+maxsat lbm+maxsat --timeout 120
```

Sem outras opções, o programa usa a semente 0 e a heurística `degree`.
O arquivo tem seis tabuleiros e o comando produz 24 linhas de dados.
Os índices 2 e 4 da amostra são inconsistentes. Uma grade que só resolve
o problema depois da remoção de uma pista pode ter `solved_relaxed=True`
e `solved=False`.

### Protocolo completo

```bash
python -m sudoku.experiments --benchmark data/benchmark.csv --out out.csv --methods ltn lbm ltn+maxsat lbm+maxsat --timeout 120 --seed 0 1 2 --heuristics degree random greedy
```

Compare `out.csv` com o [CSV da medição](results.csv). O programa imprime
um resumo por dificuldade, método e heurística. Acrescente `--trace` para
imprimir também os rastros em JSON, um por execução, antes do resumo.
Os tempos variam com a máquina e a carga do sistema.

O [benchmark](data/benchmark.csv) contém dez grades fáceis, dez médias e dez
difíceis com 9, 6 e 4 pistas, respectivamente. Cada linha traz 16 inteiros em
ordem de leitura e o rótulo de dificuldade, sem cabeçalho. Zero indica
célula livre. A [análise](docs/ANALISE.md) explica a geração e a validação.
Para cada combinação de grade e semente, o programa executa dois métodos
diretos e seis combinações com reparo. São 720 medições após o aquecimento.

| Componente | Configuração experimental |
|---|---|
| [KB](sudoku/kb.py) | R1–R4 em grupos de 112 cláusulas, seguidas por R5. Índices lógicos de 1 a 4. |
| [LTN](sudoku/ltn_solver.py) | Adam, taxa de aprendizado 0,1, até 200 atualizações por chamada e peso 10 para as pistas. |
| [LBM](sudoku/lbm_solver.py) | Peso 10, até 3 cadeias de 20.000 passos, temperatura geométrica de 5 a 0,05. |
| [MaxSAT](sudoku/maxsat_repair.py) | Até 10 reparos, uma pista por vez. A mesma semente é reutilizada em cada chamada ao solucionador. |
| [Experimentos](sudoku/experiments.py) | Limite de 120 s por execução, compartilhado entre as tentativas de reparo. |

## Resultados

Cada linha considera 30 tabuleiros e três sementes. A taxa de solução exige
todas as pistas originais. As médias incluem as tentativas sem sucesso.
Os passos contam atualizações de Adam ou propostas de Metropolis, incluindo
reinícios e novas chamadas durante o reparo.

| Método | Heurística | Resolvidos | Taxa | Tempo médio (s) | Passos médios | Violações médias | Reparos médios |
|---|---|---:|---:|---:|---:|---:|---:|
| LTN | — | 74/90 | 82,22% | 0,05034 | 51,01 | 1,467 | 0 |
| LBM | — | 88/90 | 97,78% | 0,01403 | 3851,81 | 0,089 | 0 |
| LTN + MaxSAT | degree | 83/90 | 92,22% | 0,07499 | 75,86 | 0,178 | 0,244 |
| LTN + MaxSAT | random | 79/90 | 87,78% | 0,07730 | 78,04 | 0,300 | 0,244 |
| LTN + MaxSAT | greedy | 82/90 | 91,11% | 0,07680 | 77,57 | 0,256 | 0,244 |
| LBM + MaxSAT | degree | 89/90 | 98,89% | 0,01513 | 4075,12 | 0,011 | 0,022 |
| LBM + MaxSAT | random | 89/90 | 98,89% | 0,01435 | 3853,42 | 0,011 | 0,022 |
| LBM + MaxSAT | greedy | 89/90 | 98,89% | 0,01436 | 3853,42 | 0,011 | 0,022 |

Use `board_idx` (a partir de zero) e `seed` para parear os métodos.
`board` separa as linhas da grade por barras. `R1` a `R5` discriminam
as cláusulas violadas e somam `n_viol`. `iters` conta os passos,
`n_repairs` conta as rodadas de reparo e `timed_out` sinaliza o limite de tempo.
Para obter a média de passos **até convergir**, filtre `solved=True` antes
de calcular a média de `iters`.

## Verificações adicionais

Para reproduzir a geração sem pistas, execute na raiz do projeto.

```bash
python -c "from sudoku.experiments import run_one
for seed in range(3):
    result = run_one([[0]*4 for _ in range(4)], 'lbm', seed=seed)
    print(seed, result['board'], result['n_viol'], result['iters'])"
```

Para validar a codificação DIMACS de forma independente, instale
opcionalmente `python-sat`. O teste enumera os modelos da amostra original.

```bash
python -m pip install python-sat
python -c "from pysat.formula import CNF
from pysat.solvers import Minisat22
from sudoku.experiments import load_benchmark
from sudoku.kb import build_kb, write_cnf
for i, board in enumerate(load_benchmark('data/sample_boards.csv').board):
    write_cnf(build_kb(board), 'sudoku.cnf')
    with Minisat22(bootstrap_with=CNF(from_file='sudoku.cnf').clauses) as solver:
        print(i, sum(1 for _ in solver.enum_models()))"
```

As contagens esperadas, na ordem do arquivo, são **1, 1, 0, 1, 0 e 2**.
