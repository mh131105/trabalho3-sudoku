# Análise Crítica — Trabalho 3

**Equipe** · Matheus Henrique de Oliveira Garcia, Gabriel Gregório dos Santos Vitor, Lucas Melo dos Santos, Murillo Rafael de Alcântara Mota, Samuel de Sousa Castro e Samuel Mendes Izumisawa

**Repositório** · [mh131105/trabalho3-sudoku](https://github.com/mh131105/trabalho3-sudoku)

## 1. Contexto e abordagens — por Samuel de Sousa Castro

No Sudoku, preencher uma casa restringe as escolhas na mesma linha, na mesma coluna e no mesmo bloco. Se já existe um 2 na primeira linha, por exemplo, três possibilidades deixam de existir de uma vez. A representação proposicional torna essa dependência explícita. Para cada grupo de quatro alternativas, uma cláusula exige que alguma seja verdadeira e seis excluem os pares incompatíveis. Repetir essa construção para células, linhas, colunas e blocos produz as 448 cláusulas de R1 a R4. As pistas entram em R5.

A LTN atribui um grau de verdade a cada uma das 64 proposições. O gradiente indica como ajustar esses graus para aumentar a satisfação conjunta. A LBM atribui energia a uma configuração inteira e amostra mudanças com preferência por estados de menor energia. Seu caráter generativo vem da possibilidade de produzir grades a partir da distribuição definida pelas regras, inclusive sem pistas. O reparo inspirado em MaxSAT intervém quando uma proposta falha. Ele localiza as cláusulas violadas, libera uma pista envolvida e chama o mesmo solucionador novamente.

## 2. Resultados — por Matheus Henrique de Oliveira Garcia

O [arquivo experimental](../data/benchmark.csv) contém 30 tabuleiros distintos. Para construí-lo, enumeramos em ordem lexicográfica as permutações de 1 a 4 que podem formar quatro linhas distintas e filtramos as combinações que satisfazem colunas e blocos. Restaram 288 grades completas. Com `random.Random(2026)`, sorteamos uma grade por vez com `choice` e escolhemos com `sample(range(16), p)` as posições preservadas. Usamos dez sorteios por nível, na ordem fácil, médio e difícil, com 9, 6 e 4 pistas. Essa classificação mede a quantidade de informação disponível. Ela não estima quantas deduções uma pessoa faria.

O Minisat22 enumerou os modelos das fórmulas DIMACS. Uma segunda verificação filtrou diretamente as 288 grades pelas pistas de cada entrada. Os conjuntos coincidiram. Todas as entradas do benchmark admitem solução. Preservamos separadamente os [seis exemplos originais](../data/sample_boards.csv), pois dois deles não admitem solução com todas as pistas.

Cada linha das próximas tabelas agrega dez tabuleiros com as sementes 0, 1 e 2. **Resolvidos** conta sucessos nas 30 execuções e **3/3** conta os tabuleiros resolvidos com todas as sementes. As médias de tempo, violações e reparos incluem as falhas. A coluna **Passos até resolver** considera apenas os sucessos e soma todas as chamadas do método, inclusive os reinícios. Um passo é uma atualização de Adam na LTN ou uma proposta de Metropolis na LBM. O tempo foi medido em CPU após aquecimento. Nenhuma execução atingiu o limite de 120 segundos.

### 2.1 Tabuleiros fáceis (10)

| Método | Resolvidos | 3/3 | Tempo (s) | Passos até resolver | Violações residuais | Reparos |
|---|---:|---:|---:|---:|---:|---:|
| LTN | 30/30 | 10/10 | 0,00837 | 6,77 | 0 | 0 |
| LBM | 30/30 | 10/10 | 0,00207 | 28,33 | 0 | 0 |
| LTN + MaxSAT (degree) | 30/30 | 10/10 | 0,00917 | 6,77 | 0 | 0 |
| LBM + MaxSAT (degree) | 30/30 | 10/10 | 0,00295 | 28,33 | 0 | 0 |

Oito tabuleiros tinham solução única. Nos outros dois, o solucionador podia escolher entre duas grades válidas. Nenhuma proposta final exigiu reparo. A diferença de tempo entre as versões diretas e as versões com MaxSAT inclui o custo de verificar a proposta e registrar o histórico, mesmo quando o laço termina na primeira chamada.

### 2.2 Tabuleiros médios (10)

| Método | Resolvidos | 3/3 | Tempo (s) | Passos até resolver | Violações residuais | Reparos |
|---|---:|---:|---:|---:|---:|---:|
| LTN | 26/30 | 7/10 | 0,03901 | 14,08 | 1,067 | 0 |
| LBM | 30/30 | 10/10 | 0,00829 | 2089,97 | 0 | 0 |
| LTN + MaxSAT (degree) | 29/30 | 9/10 | 0,06074 | 36,03 | 0,133 | 0,200 |
| LBM + MaxSAT (degree) | 30/30 | 10/10 | 0,00913 | 2089,97 | 0 | 0 |

As quatro falhas da LTN concentraram-se nos índices 10, 11 e 12. O índice 11 ilustra a sensibilidade à inicialização. Com a semente 0, a LTN resolveu a grade em 18 passos. Com as sementes 1 e 2, chegou ao limite de 200 passos com quatro e doze violações. A heurística `degree` recuperou o segundo desses dois casos. Na LBM, três execuções precisaram de uma segunda cadeia, o que elevou a média de passos apesar do sucesso nas 30 tentativas.

### 2.3 Tabuleiros difíceis (10)

| Método | Resolvidos | 3/3 | Tempo (s) | Passos até resolver | Violações residuais | Reparos |
|---|---:|---:|---:|---:|---:|---:|
| LTN | 18/30 | 3/10 | 0,10364 | 45,67 | 3,333 | 0 |
| LBM | 28/30 | 8/10 | 0,03175 | 5825,50 | 0,267 | 0 |
| LTN + MaxSAT (degree) | 24/30 | 5/10 | 0,15507 | 106,46 | 0,400 | 0,533 |
| LBM + MaxSAT (degree) | 29/30 | 9/10 | 0,03331 | 7696,31 | 0,033 | 0,067 |

Cada entrada difícil admitia entre duas e dez soluções. Essa liberdade aumentou a variedade de respostas, mas também deixou mais decisões para os métodos. No índice 20, com a semente 2, o reparo da LBM produziu uma grade válida para as regras estruturais, trocando a pista da última casa de 3 para 1. Contá-la como acerto elevaria indevidamente a taxa de 29/30 para 30/30. Por isso, todas as tabelas exigem satisfação da base original.

### 2.4 Heurísticas do MaxSAT

| Heurística | Nº médio de reparos | Tempo médio (s) | Resolvidos na KB original | Resolvidos na KB ativa | Recuperados após reparo |
|---|---:|---:|---:|---:|---:|
| degree | 0,133 | 0,04506 | 172/180 | 178/180 | 10/17 |
| random | 0,133 | 0,04582 | 168/180 | 177/180 | 6/17 |
| greedy | 0,133 | 0,04558 | 171/180 | 177/180 | 9/17 |

Cada heurística recebeu as mesmas 90 entradas da LTN e 90 da LBM. Em 162, a proposta inicial já satisfazia a base. Das 18 falhas restantes, uma não envolvia pista ativa em nenhuma cláusula violada, no índice 22 com a semente 2 da LTN. Restaram 17 oportunidades efetivas de intervenção por heurística. Cada estratégia fez 24 reparos, ou 1,41 por execução em que houve intervenção. A diferença veio das pistas escolhidas.

## 3. Discussão — por Lucas Melo dos Santos e Gabriel Gregório dos Santos Vitor

### 3.1 Comparação direta LTN × LBM

Os pares desta seção usam os métodos sem reparo. Cada par tem o mesmo `board_idx` e a mesma `seed` no [CSV de resultados](../results.csv). A semente controla a inicialização em cada biblioteca. PyTorch e NumPy mantêm geradores distintos.

#### 1. As soluções foram idênticas?

Em **46 dos 90 pares** as 16 células coincidiram. Em outros 26, as grades eram diferentes e ambas válidas. Nos 18 pares restantes, uma das propostas falhou. No índice 3, por exemplo, com a semente 0, a LTN retornou `2413/3142/1234/4321` e a LBM retornou `3412/2143/1234/4321`. As quatro diferenças trocam os valores 2 e 3 nos extremos das duas primeiras linhas. As pistas continuam intactas.

A tabela conta as células diferentes entre as grades finais. **†** indica que um dos métodos falhou. Os índices 0 a 9 são fáceis, 10 a 19 são médios e 20 a 29 são difíceis.

| Tabuleiro | Semente 0 | Semente 1 | Semente 2 |
|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 |
| 2 | 0 | 0 | 0 |
| 3 | 4 | 4 | 4 |
| 4 | 0 | 0 | 0 |
| 5 | 0 | 0 | 0 |
| 6 | 0 | 4 | 4 |
| 7 | 0 | 0 | 0 |
| 8 | 0 | 0 | 0 |
| 9 | 0 | 0 | 0 |
| 10 | 0 | 0 | 4† |
| 11 | 0 | 8† | 6† |
| 12 | 4 | 2† | 4 |
| 13 | 4 | 4 | 0 |
| 14 | 8 | 8 | 8 |
| 15 | 0 | 0 | 0 |
| 16 | 0 | 0 | 0 |
| 17 | 4 | 4 | 0 |
| 18 | 0 | 0 | 0 |
| 19 | 0 | 0 | 0 |
| 20 | 0 | 0 | 7† |
| 21 | 11† | 8† | 9† |
| 22 | 0 | 10 | 5† |
| 23 | 7 | 0 | 7 |
| 24 | 5† | 7 | 3† |
| 25 | 6† | 7† | 4 |
| 26 | 8 | 8 | 10 |
| 27 | 7† | 8 | 10 |
| 28 | 8† | 7† | 7 |
| 29 | 7 | 8† | 4† |

#### 2. Qual convergiu primeiro?

Nos 72 pares em que os dois resolveram a entrada, a LBM terminou primeiro em 66. O tempo médio foi de **7,96 ms para a LBM e 18,92 ms para a LTN**. A vantagem média da LBM persistiu nos três níveis. Ao incluir as falhas, o tempo médio subiu para 14,03 ms e 50,34 ms, respectivamente. A separação é importante porque uma tentativa encerrada pelo limite de passos consumiu tempo sem convergir.

| Dificuldade | Pares com dois acertos | Tempo LTN (ms) | Tempo LBM (ms) | LTN primeiro | LBM primeiro |
|---|---:|---:|---:|---:|---:|
| Fácil | 30 | 8,37 | 2,07 | 0 | 30 |
| Média | 26 | 15,53 | 9,10 | 3 | 23 |
| Difícil | 16 | 44,23 | 17,16 | 3 | 13 |

#### 3. As soluções variaram com a semente?

Sim. Considerando todas as grades retornadas, cada método mudou de resposta em 16 dos 30 tabuleiros. Se contarmos só as grades válidas distintas por entrada, a LTN produziu mais de uma solução em nove tabuleiros e a LBM em quinze. Essa medida depende das oportunidades de observar uma segunda solução. A LTN, por exemplo, só acertou uma das três sementes em seis tabuleiros.

Para medir estabilidade, calculamos por tabuleiro a variância amostral das três observações, usando divisor 2. Depois tiramos a média dessas variâncias dentro de cada nível e no conjunto inteiro. Isso evita confundir diferenças de dificuldade entre grades com o efeito de mudar a semente na mesma grade. As unidades são segundos ao quadrado e cláusulas ao quadrado.

| Nível | Var. tempo LTN (s²) | Var. tempo LBM (s²) | Var. violações LTN | Var. violações LBM |
|---|---:|---:|---:|---:|
| Fácil | 0,0000142894 | 0,0000000135 | 0 | 0 |
| Médio | 0,0027742678 | 0,0003530706 | 9,0667 | 0 |
| Difícil | 0,0046539427 | 0,0025803067 | 24,4000 | 1,0667 |
| Geral | 0,0024808333 | 0,0009777969 | 11,1556 | 0,3556 |

#### 4. Os métodos acertaram e falharam nos mesmos casos?

Nos 72 acertos conjuntos, as duas propostas cumpriram R1 a R5. A matriz de concordância mostra que **nenhum par teve duas falhas**. Há uma diferença entre parear por semente e comparar apenas o tabuleiro. O índice 21, por exemplo, provocou falhas em ambos os métodos, mas a LTN falhou nas sementes 0 e 1 e a LBM falhou na semente 2.

| Resultado LTN × LBM | LBM resolveu | LBM falhou | Total |
|---|---:|---:|---:|
| LTN resolveu | 72 | 2 | 74 |
| LTN falhou | 16 | 0 | 16 |
| Total | 88 | 2 | 90 |

#### 5. Quais regras foram violadas?

| Método | Execuções com falha | R1 | R2 | R3 | R4 | R5 |
|---|---:|---:|---:|---:|---:|---:|
| LTN | 16 | 0 | 48 | 48 | 36 | 0 |
| LBM | 2 | 0 | 0 | 8 | 0 | 0 |

As colunas R1 a R5 contam cláusulas. Uma repetição pode violar a exclusão de um par e deixar ausente outro valor. Na LTN, 13 falhas atingiram linhas, 13 atingiram colunas e 10 atingiram blocos, com sobreposição. O `argmax` por célula garante R1, mas a decisão local pode projetar dois graus de verdade próximos no mesmo dígito em casas vizinhas. A LBM representa cada casa com um único bit ativo, inicializa as linhas com permutações e inclui trocas dentro da linha. Isso ajuda a explicar por que as duas falhas observadas se limitaram a colunas. Como a amostra tem só duas falhas da LBM e a substituição individual também é permitida, o resultado não garante que R2 e R4 sempre serão preservadas.

### 3.2 Discussão geral

#### 6. Quando a LTN foi melhor?

Nos seis pares em que a LTN foi mais rápida, a LBM esgotou a primeira cadeia e precisou iniciar outra. No índice 16 com semente 0, bastaram sete atualizações de Adam, cerca de 8,81 ms. A LBM precisou de 20.028 propostas, cerca de 62,09 ms. Com a semente 2, só a LTN resolveu os tabuleiros 20 e 21. A LBM preservou todas as pistas, mas violou quatro cláusulas de coluna (R3) em cada caso.

A perda combina `1 − SatAgg(R1, R2, R3, R4)` com dez vezes a soma dos erros quadráticos nas proposições fixadas. A conjunção usa produto. A existência usa a disjunção probabilística `1 − ∏(1 − x)` e a quantificação universal usa a média de potência dos erros com expoente 2. Isso permite que várias alternativas contribuam para o gradiente. Todos os graus são atualizados juntos, o que ajuda quando poucas decisões estão em aberto. A verificação discreta determina a parada.

#### 7. Quando a LBM foi melhor?

A LBM acertou os 16 pares em que a LTN falhou. A diferença foi maior nos difíceis, com dez acertos a mais. Para um estado binário, cada cláusula violada acrescenta dez unidades à energia. Uma proposta que melhora ou mantém a energia é aceita. Se a energia aumenta em ΔE, a probabilidade de aceitação é `exp(−ΔE/τ)`. A temperatura cai de 5 para 0,05 ao longo de cada cadeia. No início ainda é possível sair de uma configuração localmente favorável. Perto do fim, um aumento de dez unidades é muito improvável. Uma nova cadeia pode então explorar outra região.

O método também se beneficiou do custo por passo. A implementação combina máscaras de bits que indicam as cláusulas satisfeitas, enquanto a LTN calcula derivadas. Uma comparação baseada apenas na contagem de passos ignoraria essa diferença.

#### 8. Qual heurística teve melhor desempenho?

`degree` recuperou dez das 17 tentativas com pistas elegíveis. A contagem de ocorrências em cláusulas violadas favorece pistas ligadas a vários conflitos. `greedy` recuperou nove. Para estimar o efeito de liberar uma pista, ela retira a unitária correspondente e testa os quatro valores possíveis nessa casa, mantendo as demais escolhas da proposta. O teste local não prevê todas as mudanças da próxima chamada. No índice 11 com semente 2, `degree` escolheu (4,4) e resolveu em uma intervenção. `greedy` escolheu (2,1) e depois (3,4). `random` sorteia entre as candidatas e recuperou seis tentativas. A vantagem de um único acerto sobre `greedy` é pequena para sustentar uma preferência geral.

#### 9. Qual método mais se beneficiou do reparo?

Com `degree`, a LTN passou de 74 para 83 acertos, ganho de dez pontos percentuais. A LBM passou de 88 para 89, ganho de 1,11 ponto percentual. A LTN tinha mais falhas a recuperar. A melhora teve custo, pois o tempo médio da LTN subiu de 50,34 para 74,99 ms e o da LBM de 14,03 para 15,13 ms. Uma nova chamada pode reencontrar o valor da pista retirada, mesmo sem receber essa restrição. É o que ocorre nos três primeiros casos da seção 4.

#### 10. A LBM gerou soluções a partir do vazio?

Sim. No teste adicional sem R5, cada uma das três sementes levou a uma grade diferente com energia zero. A ausência de pistas deixa 288 soluções possíveis. A energia favorece grades que obedecem às regras e a inicialização aleatória permite percorrer caminhos diferentes.

| Semente | Grade final | Passos | Energia |
|---:|---|---:|---:|
| 0 | `3124/4231/2413/1342` | 16 | 0 |
| 1 | `3214/1432/4123/2341` | 264 | 0 |
| 2 | `1432/3241/4123/2314` | 20060 | 0 |

Esses três exemplos demonstram geração sob restrições. Eles não permitem concluir que todas as soluções sejam amostradas com a mesma frequência.

#### 11. Quais são as limitações?

A satisfação contínua pode subir enquanto a grade projetada ainda contém repetições. A amostragem pode se estabilizar acima de energia zero e consumir todas as tentativas. O laço de reparo, por sua vez, escolhe pistas com base na proposta atual. Uma falha do solucionador pode levá-lo a retirar uma pista correta de um problema perfeitamente consistente. O laço para quando satisfaz a base ativa, esgota as candidatas ou alcança um limite. Ele preserva a melhor proposta, priorizando R1 a R4 e depois o menor número total de violações originais. A estratégia não certifica que retirou o número mínimo de pistas.

Por fim, três sementes e dez entradas por nível permitem examinar casos concretos, mas dão pouca informação sobre eventos raros. Os resultados dependem da inicialização, do orçamento de cada método, da implementação e da máquina usada para os testes.

## 4. Trace de resolução — por Samuel Mendes Izumisawa e Murillo Rafael de Alcântara Mota

Cada barra separa duas linhas da grade. O zero indica uma casa livre, e as coordenadas das pistas começam em 1. A rodada 0 é a primeira chamada do solucionador. A coluna **Liberada** indica a pista retirada antes da próxima chamada. As violações **originais** incluem todas as pistas e as **ativas** só incluem as que continuam obrigatórias, sempre com R1 a R4.

Os rastros da LTN mostram a satisfação em cada passo, arredondada a seis casas. Cada linha começa com o intervalo de passos e os valores seguintes estão em ordem crescente de passo. Os da LBM mostram a melhor energia acumulada em cada intervalo inclusivo de passos, incluindo os reinícios. Em ambos, o passo 0 é a inicialização. Para reproduzir os registros, acrescente `--trace` ao comando do [README](../README.md) correspondente ao arquivo de entrada.

### 4.1 Uma pista liberada recupera seu valor

**LTN + MaxSAT (degree)** · `benchmark.csv` · índice 12 · semente 1

**Tabuleiro inicial** `4000/0040/2010/1003`

| Rodada | Grade proposta | Passos | Originais | Ativas | Liberada |
|---:|---|---:|---:|---:|---|
| 0 | `4131/3242/2314/1423` | 200 | 4 | 4 | (1,1) |
| 1 | `4132/3241/2314/1423` | 7 | 0 | 0 | — |

<details>
<summary>Satisfação da LTN por passo em cada rodada</summary>

**Rodada 0**

```text
  0–  7   0.707394 0.715826 0.723299 0.730131 0.736713 0.743251 0.749805 0.756377
  8– 15   0.762957 0.769520 0.776027 0.782429 0.788677 0.794723 0.800532 0.806087
 16– 23   0.811392 0.816472 0.821357 0.826075 0.830639 0.835047 0.839284 0.843330
 24– 31   0.847166 0.850777 0.854150 0.857275 0.860137 0.862718 0.865007 0.867004
 32– 39   0.868729 0.870221 0.871520 0.872665 0.873695 0.874637 0.875509 0.876310
 40– 47   0.877027 0.877646 0.878163 0.878590 0.878957 0.879304 0.879655 0.880016
 48– 55   0.880374 0.880708 0.881002 0.881249 0.881453 0.881627 0.881780 0.881920
 56– 63   0.882051 0.882174 0.882287 0.882387 0.882476 0.882557 0.882635 0.882714
 64– 71   0.882792 0.882870 0.882942 0.883007 0.883063 0.883111 0.883154 0.883195
 72– 79   0.883235 0.883274 0.883313 0.883350 0.883384 0.883415 0.883445 0.883473
 80– 87   0.883501 0.883529 0.883557 0.883583 0.883608 0.883632 0.883654 0.883676
 88– 95   0.883698 0.883719 0.883741 0.883761 0.883781 0.883799 0.883816 0.883833
 96–103   0.883849 0.883864 0.883879 0.883894 0.883909 0.883923 0.883937 0.883951
104–111   0.883965 0.883978 0.883992 0.884005 0.884017 0.884030 0.884042 0.884053
112–119   0.884064 0.884076 0.884087 0.884098 0.884108 0.884118 0.884129 0.884139
120–127   0.884148 0.884158 0.884167 0.884177 0.884186 0.884195 0.884204 0.884212
128–135   0.884221 0.884229 0.884238 0.884246 0.884254 0.884262 0.884269 0.884277
136–143   0.884285 0.884292 0.884299 0.884306 0.884313 0.884320 0.884327 0.884334
144–151   0.884341 0.884347 0.884354 0.884360 0.884366 0.884372 0.884379 0.884385
152–159   0.884391 0.884396 0.884402 0.884408 0.884414 0.884419 0.884425 0.884430
160–167   0.884435 0.884441 0.884446 0.884451 0.884456 0.884461 0.884466 0.884471
168–175   0.884475 0.884480 0.884485 0.884490 0.884494 0.884499 0.884503 0.884507
176–183   0.884512 0.884516 0.884520 0.884525 0.884529 0.884533 0.884537 0.884541
184–191   0.884545 0.884549 0.884553 0.884556 0.884560 0.884564 0.884568 0.884571
192–199   0.884575 0.884578 0.884582 0.884585 0.884589 0.884592 0.884596 0.884599
200–200   0.884602
```

**Rodada 1**

```text
  0–  7   0.706381 0.714494 0.721559 0.727884 0.733721 0.739270 0.744723 0.750243
```

</details>

**Solução final** `4132/3241/2314/1423` · **1 reparo** · 207 passos no total.

A primeira grade repetia 1 na primeira linha e 2 na segunda. Ao liberar (1,1), a LTN voltou a escolher 4 para essa casa e corrigiu a última posição das duas linhas. A segunda proposta satisfez a KB com um grau de satisfação contínua menor que o da primeira.

### 4.2 Duas rodadas de reparo

**LTN + MaxSAT (greedy)** · `benchmark.csv` · índice 11 · semente 2

**Tabuleiro inicial** `0002/3204/0003/0001`

| Rodada | Grade proposta | Passos | Originais | Ativas | Liberada |
|---:|---|---:|---:|---:|---|
| 0 | `1432/3214/3123/4311` | 200 | 12 | 12 | (2,1) |
| 1 | `4132/3214/2443/4321` | 200 | 6 | 6 | (3,4) |
| 2 | `4132/3214/1423/2341` | 42 | 0 | 0 | — |

<details>
<summary>Satisfação da LTN por passo em cada rodada</summary>

**Rodada 0**

```text
  0–  7   0.717909 0.726089 0.733269 0.739522 0.745084 0.750172 0.754948 0.759522
  8– 15   0.763973 0.768342 0.772636 0.776837 0.780922 0.784867 0.788665 0.792327
 16– 23   0.795889 0.799404 0.802938 0.806555 0.810316 0.814256 0.818384 0.822678
 24– 31   0.827099 0.831597 0.836115 0.840585 0.844930 0.849065 0.852912 0.856416
 32– 39   0.859553 0.862324 0.864755 0.866889 0.868774 0.870459 0.871973 0.873332
 40– 47   0.874537 0.875586 0.876481 0.877232 0.877855 0.878377 0.878832 0.879249
 48– 55   0.879648 0.880031 0.880391 0.880718 0.881006 0.881255 0.881469 0.881659
 56– 63   0.881832 0.881997 0.882156 0.882309 0.882451 0.882578 0.882688 0.882780
 64– 71   0.882858 0.882925 0.882985 0.883043 0.883098 0.883151 0.883202 0.883248
 72– 79   0.883290 0.883327 0.883361 0.883393 0.883426 0.883459 0.883492 0.883527
 80– 87   0.883560 0.883592 0.883623 0.883651 0.883678 0.883703 0.883728 0.883753
 88– 95   0.883776 0.883799 0.883822 0.883842 0.883862 0.883880 0.883898 0.883915
 96–103   0.883932 0.883948 0.883964 0.883980 0.883995 0.884010 0.884024 0.884038
104–111   0.884052 0.884065 0.884079 0.884092 0.884105 0.884118 0.884130 0.884142
112–119   0.884154 0.884165 0.884177 0.884188 0.884199 0.884209 0.884220 0.884230
120–127   0.884240 0.884250 0.884260 0.884269 0.884279 0.884288 0.884297 0.884306
128–135   0.884315 0.884323 0.884332 0.884340 0.884349 0.884357 0.884365 0.884373
136–143   0.884380 0.884388 0.884395 0.884403 0.884410 0.884417 0.884425 0.884431
144–151   0.884438 0.884445 0.884452 0.884458 0.884465 0.884471 0.884478 0.884484
152–159   0.884490 0.884496 0.884502 0.884508 0.884514 0.884520 0.884525 0.884531
160–167   0.884537 0.884542 0.884547 0.884553 0.884558 0.884563 0.884568 0.884573
168–175   0.884578 0.884583 0.884588 0.884593 0.884598 0.884602 0.884607 0.884612
176–183   0.884616 0.884621 0.884625 0.884630 0.884634 0.884638 0.884642 0.884647
184–191   0.884651 0.884655 0.884659 0.884663 0.884667 0.884671 0.884675 0.884678
192–199   0.884682 0.884686 0.884690 0.884693 0.884697 0.884700 0.884704 0.884708
200–200   0.884711
```

**Rodada 1**

```text
  0–  7   0.715017 0.722928 0.729545 0.735101 0.739890 0.744134 0.747982 0.751540
  8– 15   0.754890 0.758095 0.761200 0.764229 0.767202 0.770135 0.773048 0.775965
 16– 23   0.778917 0.781931 0.785029 0.788228 0.791532 0.794937 0.798425 0.801971
 24– 31   0.805542 0.809103 0.812621 0.816064 0.819409 0.822635 0.825725 0.828664
 32– 39   0.831439 0.834035 0.836439 0.838641 0.840638 0.842432 0.844037 0.845477
 40– 47   0.846784 0.847997 0.849155 0.850289 0.851417 0.852553 0.853707 0.854889
 48– 55   0.856096 0.857309 0.858504 0.859674 0.860849 0.862083 0.863425 0.864893
 56– 63   0.866478 0.868153 0.869882 0.871625 0.873347 0.875020 0.876627 0.878169
 64– 71   0.879663 0.881140 0.882634 0.884173 0.885766 0.887404 0.889063 0.890707
 72– 79   0.892295 0.893787 0.895152 0.896369 0.897429 0.898334 0.899094 0.899725
 80– 87   0.900247 0.900676 0.901030 0.901322 0.901565 0.901767 0.901937 0.902081
 88– 95   0.902204 0.902311 0.902405 0.902491 0.902570 0.902643 0.902711 0.902774
 96–103   0.902834 0.902889 0.902940 0.902988 0.903033 0.903076 0.903117 0.903157
104–111   0.903195 0.903233 0.903270 0.903305 0.903340 0.903374 0.903407 0.903439
112–119   0.903470 0.903500 0.903530 0.903560 0.903589 0.903618 0.903646 0.903674
120–127   0.903702 0.903729 0.903756 0.903782 0.903809 0.903835 0.903861 0.903887
128–135   0.903912 0.903938 0.903963 0.903988 0.904013 0.904037 0.904062 0.904086
136–143   0.904110 0.904134 0.904157 0.904180 0.904203 0.904226 0.904248 0.904270
144–151   0.904292 0.904313 0.904333 0.904353 0.904373 0.904392 0.904410 0.904428
152–159   0.904445 0.904461 0.904477 0.904491 0.904506 0.904519 0.904532 0.904544
160–167   0.904556 0.904567 0.904578 0.904588 0.904599 0.904609 0.904620 0.904630
168–175   0.904640 0.904651 0.904661 0.904672 0.904683 0.904694 0.904705 0.904716
176–183   0.904726 0.904737 0.904748 0.904759 0.904769 0.904780 0.904790 0.904800
184–191   0.904810 0.904821 0.904831 0.904840 0.904850 0.904860 0.904869 0.904879
192–199   0.904888 0.904897 0.904906 0.904914 0.904923 0.904931 0.904939 0.904946
200–200   0.904953
```

**Rodada 2**

```text
  0–  7   0.703957 0.713004 0.720294 0.726067 0.730703 0.734646 0.738235 0.741670
  8– 15   0.745042 0.748381 0.751690 0.754972 0.758223 0.761449 0.764665 0.767894
 16– 23   0.771157 0.774474 0.777856 0.781312 0.784842 0.788433 0.792066 0.795706
 24– 31   0.799315 0.802853 0.806284 0.809583 0.812739 0.815753 0.818639 0.821416
 32– 39   0.824108 0.826744 0.829355 0.831979 0.834659 0.837445 0.840394 0.843572
 40– 42   0.847051 0.850905 0.855199
```

</details>

**Solução final** `4132/3214/1423/2341` · **2 reparos** · 442 passos no total.

A primeira intervenção reduziu as violações de doze para seis. A segunda mudou a configuração das duas últimas linhas. As duas casas liberadas, (2,1) e (3,4), voltaram a receber o dígito 3 na solução final.

### 4.3 Outra cadeia após uma falha de coluna

**LBM + MaxSAT (random)** · `benchmark.csv` · índice 21 · semente 2

**Tabuleiro inicial** `0200/0020/0340/0000`

| Rodada | Grade proposta | Passos | Originais | Ativas | Liberada |
|---:|---|---:|---:|---:|---|
| 0 | `1234/3421/2341/4123` | 60000 | 4 | 4 | (2,3) |
| 1 | `3214/4123/1342/2431` | 79 | 0 | 0 | — |

| Rodada | Passos | Melhor energia | Violações nesse estado |
|---:|---:|---:|---:|
| 0 | 0–1 | 190 | 19 |
| 0 | 2 | 140 | 14 |
| 0 | 3–6 | 120 | 12 |
| 0 | 7–40 | 80 | 8 |
| 0 | 41–60000 | 40 | 4 |
| 1 | 0–5 | 280 | 28 |
| 1 | 6–7 | 240 | 24 |
| 1 | 8 | 220 | 22 |
| 1 | 9–11 | 200 | 20 |
| 1 | 12–15 | 180 | 18 |
| 1 | 16–20 | 160 | 16 |
| 1 | 21–47 | 120 | 12 |
| 1 | 48–51 | 100 | 10 |
| 1 | 52–58 | 80 | 8 |
| 1 | 59–78 | 40 | 4 |
| 1 | 79 | 0 | 0 |

**Solução final** `3214/4123/1342/2431` · **1 reparo** · 60079 passos no total.

A energia chegou a 40 no passo 41 da primeira chamada e nenhuma das três cadeias a reduziu mais. Depois de liberar (2,3), a nova chamada encontrou energia zero no passo 79. A casa liberada recebeu novamente o valor 2.

### 4.4 Uma pista inconsistente da amostra

**LBM + MaxSAT (degree)** · `sample_boards.csv` · índice 4 · semente 0

**Tabuleiro inicial** `0002/1000/0030/0040`

| Rodada | Grade proposta | Passos | Originais | Ativas | Liberada |
|---:|---|---:|---:|---:|---|
| 0 | `3412/1243/4132/2341` | 60000 | 4 | 4 | (1,4) |
| 1 | `3214/1423/4132/2341` | 97 | 1 | 0 | — |

| Rodada | Passos | Melhor energia | Violações nesse estado |
|---:|---:|---:|---:|
| 0 | 0–4 | 220 | 22 |
| 0 | 5–8 | 170 | 17 |
| 0 | 9–19 | 120 | 12 |
| 0 | 20–23 | 100 | 10 |
| 0 | 24–100 | 80 | 8 |
| 0 | 101–60000 | 40 | 4 |
| 1 | 0–5 | 100 | 10 |
| 1 | 6–7 | 80 | 8 |
| 1 | 8–96 | 60 | 6 |
| 1 | 97 | 0 | 0 |

**Solução final da KB relaxada** `3214/1423/4132/2341` · **1 reparo** · 60097 passos no total.

A amostra de índice 4 não tem modelo com todas as pistas. Ao liberar (1,4), a LBM substituiu 2 por 4. O resultado resolve a base relaxada e conserva uma violação de R5 na original. Como a base original é insatisfatível e bastou retirar uma pista, neste caso o reparo foi mínimo.

## 5. Referências consultadas

- Edjard Mota. [Trabalho 3 — Raciocínio em NeSy AI, Sudoku 4×4 com LTN, LBM e MaxSAT](../ENUNCIADO.pdf). ICOMP/UFAM, 2026. Especificação das regras e do protocolo experimental.
- Material da disciplina. [Teoria de LTN, LBM e MaxSAT](teoria.md) e [resumo de raciocínio em inteligência artificial neuro-simbólica](neurosymbolic_resumo.md).
- LTNtorch 1.0.2. Implementação e documentação dos operadores `AndProd`, `NotStandard`, `AggregPMeanError` e `SatAgg` no módulo `ltn.fuzzy_ops` instalado.
- OpenAI Codex. Assistência na implementação, execução dos experimentos, verificação dos resultados e redação desta análise.
