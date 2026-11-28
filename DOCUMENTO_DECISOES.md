# Documento de Decisões de Implementação
## Simulador de Substituição de Páginas

**Disciplina:** Sistemas Operacionais
**Atividade:** Prática — Paginação
**Linguagem:** Python 3.10+
**Integrantes:** [preencher]

---

## 1. Visão Geral

O simulador lê uma cadeia de referências de um arquivo `.trace`, executa
um dos sete algoritmos clássicos de substituição de páginas sobre um número
fixo de frames e reporta métricas (faltas, taxa, evicções, escritas em
disco) e o conjunto residente final.

A interface de linha de comando é:

    python3 pager.py --algo <ALGO> --frames <N> --trace <arquivo> [--verbose]

com `ALGO ∈ {fifo, lru, opt, clock, nru, lfu, mfu}`.

---

## 2. Estrutura de Arquivos e Responsabilidades

Optamos por **separar o modelo de domínio da política de substituição**.
O simulador não conhece algoritmos concretos: ele conversa apenas com a
interface `PageReplacementAlgorithm`. Isso permite adicionar novos
algoritmos sem tocar no orquestrador e permite testar cada algoritmo
isoladamente.

| Arquivo / pasta | Responsabilidade |
|---|---|
| `pager.py` | Entry point mínimo; delega para `src.cli.main()` |
| `src/cli.py` | Parsing de argumentos, validação, criação do algoritmo (factory) |
| `src/trace_parser.py` | Leitura do `.trace`, tratamento de comentários e R/W |
| `src/core/page.py` | Estrutura `Page` (id, R, M, carga, último acesso, contador, próximo uso) |
| `src/core/frame.py` | Estrutura `Frame` (id, página residente ou `None`) |
| `src/core/memory.py` | Memória física: lista de frames, menor frame livre, ocupação |
| `src/core/metrics.py` | Contadores: faltas, evicções, escritas em disco |
| `src/core/simulator.py` | Orquestrador: percorre o trace, chama o algoritmo, atualiza estado |
| `src/algorithms/base.py` | Classe abstrata + fluxo comum + desempate universal |
| `src/algorithms/*.py` | As 7 implementações concretas |
| `src/output/formatter.py` | Formatação do resumo final |
| `src/output/verbose.py` | Impressão passo a passo (`--verbose`) |
| `traces/` | Os três traços do enunciado |
| `tests/` | Testes unitários + teste de integração contra as tabelas do PDF |

**Por que essa separação:** o estado (frames, bits, contadores) vive em
`core/`; a *política* de escolha da vítima vive em `algorithms/`. Isso
evita que cada algoritmo reimplemente a lógica de "menor frame livre" ou
"desempate por carga mais antiga" — regras que o enunciado exige para
*todos*.

---

## 3. Estruturas de Dados de Controle

### 3.1 `Page` (`src/core/page.py`)

| Campo | Tipo | Significado |
|---|---|---|
| `id` | `int` | Número da página (vem do `.trace`) |
| `R` | `bool` | Bit de referência (usado por Clock e NRU) |
| `M` | `bool` | Bit de modificação (setado em acessos `W`; usado por NRU e escritas) |
| `load_time` | `int` | Instante (índice da referência) em que foi carregada — **desempate universal** |
| `last_access` | `int` | Instante do último acesso — usado por LRU |
| `counter` | `int` | Contador de acessos desde a carga — usado por LFU/MFU |
| `next_use` | `int \| None` | Próximo índice futuro de acesso — usado por Ótimo |

### 3.2 `Frame` (`src/core/frame.py`)

| Campo | Tipo | Significado |
|---|---|---|
| `id` | `int` | Índice do frame (0..N-1) |
| `page` | `Page \| None` | Página residente, ou `None` se livre |

### 3.3 `Memory` (`src/core/memory.py`)

Encapsula a lista de `Frame`. Métodos principais:
- `find_free_frame() -> Frame | None` — retorna o **menor** frame livre.
- `is_full() -> bool`
- `occupants() -> list[Page]`

### 3.4 `Metrics` (`src/core/metrics.py`)

Contadores: `page_faults`, `evictions`, `disk_writes`, `total_refs`.
`fault_rate = page_faults / total_refs * 100`.

---

## 4. Regras de Simulação (implementação)

Esta seção mapeia cada regra do enunciado para o ponto do código onde
ela é garantida.

| Regra do enunciado | Onde é garantida |
|---|---|
| Página nova ocupa o **menor frame livre** | `Memory.find_free_frame()` |
| Com memória cheia, ocupa o frame da vítima | `Simulator` chama `select_victim()` |
| **Desempate universal:** remove a residente há mais tempo (carga mais antiga) | `base.py::tie_break()` — aplicado como fallback em `select_victim()` |
| Evicções = faltas − frames (quando faltas > frames) | `Metrics` calcula por consequência |
| Escritas em disco só contam evicção de página com M=1 | `Simulator` ao remover: `if victim.M: metrics.disk_writes += 1` |
| Páginas modificadas ainda residentes no fim **não** contam | Não há contagem no encerramento |
| Clock: ponteiro inicia no frame 0 e **só se move em evicções** | `ClockAlgorithm.pointer`; avançado só após escolher vítima |
| Clock: bit R = 1 ao carregar e a cada acesso | `on_load()` e `on_hit()` do Clock |
| NRU: R=1 em todo acesso; M=1 em W | `Simulator` antes de chamar o algoritmo |
| NRU: R de todas as páginas zerado após cada 4 referências | `NRUAlgorithm.on_access()` ao final, se `(idx+1) % 4 == 0` |
| NRU: classe = 2·R + M; vítima = menor classe | `NRUAlgorithm.select_victim()` |
| LFU/MFU: contador zera ao remover | `Simulator` ao evictar: `victim.counter = 0` |
| FIFO: remove residente há mais tempo | `FIFOAlgorithm.select_victim()` (usa `load_time`) |
| LRU: remove acesso mais antigo | `LRUAlgorithm.select_victim()` (usa `last_access`) |
| Ótimo: remove cujo próximo acesso está mais distante; nunca-mais = prioridade | `OptAlgorithm.select_victim()` (usa `next_use`; `None` = +∞) |

---

## 5. Padrões de Projeto Utilizados

### 5.1 Strategy — algoritmos de substituição

A classe abstrata `PageReplacementAlgorithm` (`algorithms/base.py`)
define a interface:

- `select_victim(frames: list[Frame]) -> Page`
- `on_load(page, idx)` — hook chamado ao carregar
- `on_hit(page, idx)` — hook chamado em acerto
- `on_access(page, access_type, idx)` — hook genérico (usado pelo NRU)

As 7 implementações concretas herdam dela. O `Simulator` recebe a
instância por injeção e nunca referencia classes concretas.

**Motivo:** permite adicionar algoritmos sem tocar no simulador e
permite testar cada algoritmo isoladamente contra o trace do PDF.

### 5.2 Template Method — fluxo comum + desempate

`base.py` implementa o fluxo:

    acesso → hit? → on_hit
                 → miss? → frame livre? carrega
                                    → senão: select_victim → evicta → carrega

E aplica o **desempate por carga mais antiga** como fallback comum
quando `select_victim()` retorna mais de uma candidata empatada.

**Motivo:** o desempate do enunciado vale para *todos* os algoritmos.
Centralizá-lo evita 7 cópias do mesmo `if` e garante consistência.

### 5.3 Factory — criação do algoritmo

`src/cli.py` (ou `algorithms/__init__.py`) expõe:

    ALGORITHMS = {
        "fifo": FIFOAlgorithm,
        "lru": LRUAlgorithm,
        "opt": OptAlgorithm,
        "clock": ClockAlgorithm,
        "nru": NRUAlgorithm,
        "lfu": LFUAlgorithm,
        "mfu": MFUAlgorithm,
    }

**Motivo:** o nome do algoritmo vem da CLI; o mapeamento nome→classe
fica num único ponto.

### 5.4 Dataclass — `Page` e `Frame`

`@dataclass` puro, sem herança. **Motivo:** são registros de estado, não
têm comportamento próprio; o comportamento fica no algoritmo.

---

## 6. Decisões Não Óbvias

### 6.1 Ótimo precisa do futuro

O `OptAlgorithm` recebe, além dos frames, o trace completo e o índice
atual, para calcular `next_use` de cada página residente. O `Simulator`
pré-calcula, antes de iniciar, uma lista `next_use[i]` para cada
referência — ou o algoritmo consulta o trace a partir de `idx+1` a cada
evicção (mais simples, custo desprezível para os traços do enunciado).

**Decisão:** cálculo *on-the-fly* a partir de `idx+1`. Justificativa:
traços pequenos; simplicidade > micro-otimização.

### 6.2 Reset do bit R no NRU

O reset ocorre **após processar** a 4ª, 8ª, 12ª... referência. Ou seja:
a referência atual conta para a classe *antes* do reset, e o reset
prepara o próximo intervalo. Documentado aqui porque é o ponto de erro
mais comum na implementação do NRU.

### 6.3 Clock: ponteiro só avança em evicção

O ponteiro **não** avança em hits nem em cargas em frame livre. Ele
avança **uma posição após** inserir a nova página no frame escolhido.
Isso segue literalmente o enunciado: *"o ponteiro zera os bits R que
encontra com valor 1 e avança, até achar R = 0; a página nova ocupa esse
frame e o ponteiro avança uma posição"*.

### 6.4 Desempate por carga mais antiga — inclusive no Ótimo

Mesmo no Ótimo, se duas páginas nunca mais forem acessadas (`next_use
= None`), o desempate por `load_time` decide. O `base.py` garante isso
sem que cada algoritmo precise repetir a lógica.

### 6.5 Persistência do bit M ao recarregar

Quando uma página suja (M=1) é evictada e depois recarregada, M permanece 1. O enunciado diz "cada evicção de página com M=1 conta uma escrita" — a página continua suja até ser evictada de novo.

---

## 7. Validação contra as Tabelas do Enunciado

### 7.1 `silberschatz2001.trace`

| Frames | FIFO | LRU | Ótimo | Clock | NRU | LFU | MFU |
|---|---|---|---|---|---|---|---|
| 3 (esperado) | 15 | 12 | 9 | 14 | 10 | 13 | 15 |
| 3 (obtido)   | _ | _ | _ | _ | _ | _ | _ |
| 4 (esperado) | 10 | 8 | 8 | 9 | 9 | 9 | 12 |
| 4 (obtido)   | _ | _ | _ | _ | _ | _ | _ |

### 7.2 `belady.trace`

| Frames | FIFO | LRU | Ótimo |
|---|---|---|---|
| 3 (esperado) | 9 | 10 | 7 |
| 3 (obtido)   | _ | _ | _ |
| 4 (esperado) | 10 | 8 | 6 |
| 4 (obtido)   | _ | _ | _ |

### 7.3 `escritas.trace` (3 frames)

| Algoritmo | Faltas | Evicções | Escritas |
|---|---|---|---|
| FIFO (esperado)  | 6 | 3 | 3 |
| FIFO (obtido)    | _ | _ | _ |
| LRU (esperado)   | 9 | 6 | 3 |
| LRU (obtido)     | _ | _ | _ |
| Clock (esperado) | 8 | 5 | 3 |
| Clock (obtido)   | _ | _ | _ |
| NRU (esperado)   | 9 | 6 | 2 |
| NRU (obtido)     | _ | _ | _ |

**Todos os valores obtidos devem coincidir com os esperados.** O teste
de integração `tests/test_integration.py` automatiza essa comparação.

---

## 8. Análise da Anomalia de Belady

> **[Preencher após execução — obrigatório pelo enunciado]**

O enunciado pede explicitamente: *"execute todos os algoritmos nos dois
traços, indique quais apresentam a anomalia e explique por quê"*.

Rascunho de estrutura para a resposta:

- **Definição:** anomalia de Belady = aumento de faltas ao aumentar o
  número de frames.
- **Observação no `belady.trace`:** FIFO passa de ___ faltas (3 frames)
  para ___ faltas (4 frames) → **apresenta** a anomalia.
- **LRU:** ___ → ___ → **não apresenta**.
- **Ótimo:** ___ → ___ → **não apresenta**.
- **Demais algoritmos (no `belady.trace`):** [preencher com os 7].
- **Explicação:** FIFO não é uma pilha (stack algorithm); a ordem de
  evicção não é monotônica em relação ao tamanho da memória, então um
  frame a mais pode reter uma página "ruim" por mais tempo. LRU e Ótimo
  são algoritmos de pilha — o conjunto residente com N frames é sempre
  subconjunto do conjunto com N+1 frames — logo são imunes à anomalia.

---

## 9. Métricas Calculadas

- **Faltas de página:** toda referência a página não residente.
- **Taxa de faltas (%):** `faltas / total_refs * 100`, formatada com 2
  casas decimais.
- **Evicções:** remoções de páginas residentes; por consequência,
  `faltas − frames` quando há mais faltas que frames.
- **Escritas em disco:** evicções de páginas com `M = 1`. Páginas
  modificadas ainda residentes no encerramento **não** contam.

---

## 10. Limitações e Trabalhos Futuros

- O simulador é single-thread e single-run; não há paralelismo entre
  algoritmos (o `scripts/run_all.sh` serializa).
- O Ótimo consulta o futuro on-the-fly; para traços muito grandes,
  pré-calcular `next_use` seria mais eficiente (não necessário para os
  traços do enunciado).
- A visualização (bônus) não foi implementada / foi implementada como
  [descrever] — **[ajustar conforme decisão final]**.

---

## 11. Referências

- SILBERSCHATZ, A.; GALVIN, P. B.; GAGNE, G. *Fundamentos de Sistemas
  Operacionais*. 5. ed. 2001. (cadeia de referências oficial)
- Enunciado da atividade prática (PDF fornecido pelo professor).