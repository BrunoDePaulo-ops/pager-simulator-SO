# Documento de Decisões de Implementação
## Simulador de Substituição de Páginas

**Disciplina:** Sistemas Operacionais
**Atividade:** Prática — Paginação
**Linguagem:** Python 3.10+
**Integrantes:** Bruno Augusto de Paulo, Marcos Antônio, Kaique Breno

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
| **Desempate universal:** remove a residente há mais tempo (carga mais antiga) | `base.py::_tie_break()` — chamado por cada `select_victim()` com a lista de candidatas empatadas |
| Evicções = faltas − frames (quando faltas > frames) | `Metrics.register_eviction()` conta cada evicção; como só há evicção com memória cheia, o total resulta igual a faltas − frames |
| Escritas em disco só contam evicção de página com M=1 | `Metrics.register_eviction()`: `if victim.M: disk_writes += 1` |
| Páginas modificadas ainda residentes no fim **não** contam | Não há contagem no encerramento |
| Clock: ponteiro inicia no frame 0 e **só se move em evicções** | `ClockAlgorithm.pointer`; avançado só após escolher vítima |
| Clock: bit R = 1 ao carregar e a cada acesso | `Page.reset_for_load()` (carga) e `Page.touch()` (acerto), comuns a todos os algoritmos |
| NRU: R=1 em todo acesso; M=1 em W | `Page.touch()` (acerto) e `Page.reset_for_load()` + `base.on_access()` (carga) |
| NRU: R de todas as páginas zerado após cada 4 referências | `NRUAlgorithm.on_access()` ao final, se `(idx+1) % 4 == 0` |
| NRU: classe = 2·R + M; vítima = menor classe | `NRUAlgorithm.select_victim()` |
| LFU/MFU: contador zera ao remover | `base.on_access()` cria uma `Page` nova a cada carga, então o contador recomeça (em 1, contando a própria carga) |
| FIFO: remove residente há mais tempo | `FIFOAlgorithm.select_victim()` (usa `load_time`) |
| LRU: remove acesso mais antigo | `LRUAlgorithm.select_victim()` (usa `last_access`) |
| Ótimo: remove cujo próximo acesso está mais distante; nunca-mais = prioridade | `OptAlgorithm.select_victim()` (usa `next_use`; `None` = +∞) |

---

## 5. Padrões de Projeto Utilizados

### 5.1 Strategy — algoritmos de substituição

A classe abstrata `PageReplacementAlgorithm` (`algorithms/base.py`)
define a interface:

- `select_victim(frames: list[Frame]) -> Page` — **obrigatório**: a única
  decisão própria de cada algoritmo
- `on_access(page_id, access_type, idx, memory) -> AccessResult` — o fluxo
  comum (Template Method, seção 5.2), chamado pelo `Simulator` a cada
  referência. NRU e Ótimo o estendem com `super().on_access(...)`: o NRU
  para zerar os bits R a cada 4 referências, o Ótimo para atualizar
  `next_use` antes da decisão
- `on_load(page, idx)`, `on_hit(page, idx)`, `on_evict(victim, idx)` —
  hooks opcionais, vazios por padrão

As 7 implementações concretas herdam dela. O `Simulator` recebe a
instância por injeção e nunca referencia classes concretas.

**Motivo:** permite adicionar algoritmos sem tocar no simulador e
permite testar cada algoritmo isoladamente contra o trace do PDF.

### 5.2 Template Method — fluxo comum + desempate

`base.py` implementa o fluxo:

    acesso → hit? → on_hit
                 → miss? → frame livre? carrega
                                    → senão: select_victim → evicta → carrega

E oferece o **desempate por carga mais antiga** num único método,
`_tie_break(candidatas)`: cada `select_victim()` filtra as páginas
empatadas no seu critério principal e chama `_tie_break` com elas.

**Motivo:** o desempate do enunciado vale para *todos* os algoritmos.
Implementá-lo uma vez só evita 7 cópias da mesma regra e garante consistência.

### 5.3 Factory — criação do algoritmo

`src/cli.py` expõe:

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

O `OptAlgorithm` precisa saber o próximo uso de cada página residente.
O `Simulator` entrega o trace completo a ele (`set_trace()`) antes de
começar. Havia duas opções: pré-calcular uma tabela `next_use[i]` para
todo o trace, ou procurar no trace a partir de `idx+1` quando preciso.

**Decisão:** pré-cálculo. `set_trace()` percorre o trace de trás para
frente e guarda, para cada posição `i`, a próxima posição em que a mesma
página aparece (ou `None`). O `next_use` de uma página só muda quando ela
é acessada, então `OptAlgorithm.on_access()` delega ao fluxo comum e só
atualiza a página acessada (acerto ou recém-carregada). Custo total:
O(referências × frames).

A primeira versão procurava o próximo uso de todas as residentes a cada
referência, varrendo o resto do trace: O(referências² × frames). Com a
visualização (seção 10), que simula a cada edição, um traço grande de
páginas que não se repetem travava a página por minutos; com o
pré-cálculo, 200 000 páginas distintas levam cerca de 1,5 s. As duas
versões dão resultados idênticos (conferido em 400 traços aleatórios e
nos gabaritos).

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
= None`), o desempate por `load_time` decide, via `_tie_break` do `base.py`.

### 6.5 Página recarregada volta limpa (M = 0)

Quando uma página suja (M=1) é evictada, ela é gravada em disco (conta
uma escrita). Se depois for recarregada, a cópia em memória é idêntica à
do disco, então ela volta **limpa** (M=0) e só fica suja de novo se
receber um acesso `W`. No código, isso acontece porque `base.on_access()`
cria um objeto `Page` novo a cada carga. Pelo mesmo motivo, o contador
de LFU/MFU recomeça a cada carga, como pede o enunciado.

Exemplo (FIFO, 3 frames, traço `1 W, 2, 3, 4, 1, 2, 3, 4`): a página 1 é
removida suja no passo 4 (1 escrita), volta limpa no passo 5 e sai de
novo no passo 8 sem gerar escrita. Total: 1 escrita em disco.

---

## 7. Validação contra as Tabelas do Enunciado

### 7.1 `silberschatz2001.trace` (faltas de página)

| Frames | FIFO | LRU | Ótimo | Clock | NRU | LFU | MFU |
|---|---|---|---|---|---|---|---|
| 3 (esperado) | 15 | 12 | 9 | 14 | 10 | 13 | 15 |
| 3 (obtido)   | 15 | 12 | 9 | 14 | 10 | 13 | 15 |
| 4 (esperado) | 10 | 8 | 8 | 9 | 9 | 9 | 12 |
| 4 (obtido)   | 10 | 8 | 8 | 9 | 9 | 9 | 12 |

### 7.2 `belady.trace` (faltas de página)

| Frames | FIFO | LRU | Ótimo | Clock | NRU | LFU | MFU |
|---|---|---|---|---|---|---|---|
| 3 (esperado) | 9 | 10 | 7 | — | — | — | — |
| 3 (obtido)   | 9 | 10 | 7 | 9 | 10 | 10 | 9 |
| 4 (esperado) | 10 | 8 | 6 | — | — | — | — |
| 4 (obtido)   | 10 | 8 | 6 | 10 | 6 | 8 | 10 |

*(Nota: o PDF só fornece gabarito para FIFO, LRU e Ótimo. Os demais algoritmos foram executados para análise da anomalia na Seção 8.)*

### 7.3 `escritas.trace` (3 frames)

| Algoritmo | Faltas (esperado) | Faltas (obtido) | Evicções (esperado) | Evicções (obtido) | Escritas (esperado) | Escritas (obtido) |
|---|---|---|---|---|---|---|
| FIFO  | 6 | 6 | 3 | 3 | 3 | 3 |
| LRU   | 9 | 9 | 6 | 6 | 3 | 3 |
| Clock | 8 | 8 | 5 | 5 | 3 | 3 |
| NRU   | 9 | 9 | 6 | 6 | 2 | 2 |

**Todos os valores obtidos coincidem com os esperados.** O teste
de integração `tests/test_integration.py` automatiza essa comparação.

---

## 8. Análise da Anomalia de Belady

A **anomalia de Belady** ocorre quando o aumento do número de frames (memória física) resulta em um **aumento** no número de faltas de página — um resultado contraintuitivo.

### 8.1 Resultados no `belady.trace`

| Algoritmo | 3 frames | 4 frames | Apresenta anomalia? |
|---|---|---|---|
| **FIFO**  | 9  | 10 | ✅ **SIM** (aumentou 1) |
| **LRU**   | 10 | 8  | ❌ NÃO (diminuiu 2) |
| **Ótimo** | 7  | 6  | ❌ NÃO (diminuiu 1) |
| **Clock** | 9  | 10 | ✅ **SIM** (aumentou 1) |
| **NRU**   | 10 | 6  | ❌ NÃO (diminuiu 4) |
| **LFU**   | 10 | 8  | ❌ NÃO (diminuiu 2) |
| **MFU**   | 9  | 10 | ✅ **SIM** (aumentou 1) |

### 8.2 Explicação

A anomalia de Belady é uma característica de algoritmos que **não são de pilha** (non-stack algorithms). Um algoritmo é dito "de pilha" se o conjunto de páginas residentes com \(N\) frames for **sempre um subconjunto** do conjunto com \(N+1\) frames.

- **FIFO não é um algoritmo de pilha.** A ordem de evicção depende apenas do tempo de carga. Com 4 frames, o FIFO pode manter uma página "ruim" (que não será mais usada) por mais tempo, enquanto expulsa uma página "boa" (que seria usada em breve). Isso piora o desempenho com mais memória.
- **Clock também não é de pilha.** Como o ponteiro avança independentemente da localidade de referência, a adição de um frame pode alterar a sincronização do ponteiro de forma a reter páginas inúteis.
- **MFU (Most Frequently Used)** também apresentou a anomalia no trace. Como ele remove a página mais acessada, a dinâmica com 4 frames pode fazer com que uma página com contador alto "proteja" páginas inúteis, piorando o resultado.
- **LRU e Ótimo são algoritmos de pilha** e, portanto, **imunes** à anomalia em qualquer traço: a prioridade de cada página (último acesso, no LRU; próximo acesso, no Ótimo) não depende do número de frames, então o conjunto residente com N frames está sempre contido no conjunto com N+1.
- **NRU e LFU não apresentaram a anomalia neste traço, mas não são algoritmos de pilha.** No NRU, a classe depende dos bits R, que só valem 1 para páginas residentes; no LFU, o contador zera quando a página sai. Nos dois casos a prioridade de uma página depende de quantos frames existem, então a propriedade de inclusão não é garantida, e outro traço pode exibir a anomalia.

### 8.3 Conclusão

O experimento confirma a teoria: FIFO, Clock e MFU apresentaram a anomalia de Belady neste traço. LRU e Ótimo são imunes por construção. NRU e LFU não a apresentaram aqui, mas, por não serem algoritmos de pilha, não têm essa garantia. Isso mostra a importância de escolher algoritmos cientes da localidade de referência em sistemas reais.

## 9. Métricas Calculadas

- **Faltas de página:** toda referência a página não residente.
- **Taxa de faltas (%):** `faltas / total_refs * 100`, formatada com 2
  casas decimais.
- **Evicções:** remoções de páginas residentes; por consequência,
  `faltas − frames` quando há mais faltas que frames.
- **Escritas em disco:** evicções de páginas com `M = 1`. Páginas
  modificadas ainda residentes no encerramento **não** contam.

---

## 10. Visualização Passo a Passo (Bônus)

`python3 visual.py` sobe um servidor local e abre uma página no navegador.

**Arquitetura.** A página não reimplementa nenhum algoritmo. Ela envia
algoritmo, frames e traço para o servidor, que roda o mesmo
`run_simulation()` da CLI e devolve o estado dos frames depois de cada
referência. Para isso, `run_simulation()` ganhou um parâmetro opcional
`on_step(passo, referência, resultado, memória)`, chamado após cada
referência; a CLI não o usa e continua idêntica. Com uma só
implementação, a visualização nunca diverge do gabarito (o teste
`tests/test_visual.py` compara as duas para os 7 algoritmos, os 3 traços
e 1, 3, 4 e 7 frames).

| Arquivo | Responsabilidade |
|---|---|
| `visual.py` | Entry point: argumentos, sobe o servidor, abre o navegador |
| `src/visual/api.py` | Valida a entrada, roda a simulação, monta a resposta (sem HTTP; testável) |
| `src/visual/server.py` | `http.server` da biblioteca padrão: `GET /`, `GET /api/opcoes`, `GET /api/traco`, `POST /api/simular` |
| `src/visual/static/index.html` | A página (HTML, CSS e JavaScript puros) |

**Traço enviado pelo usuário.** O arquivo escolhido no navegador vai como
texto; `src/trace_parser.py` ganhou `parse_trace_text()`, que aplica as
mesmas regras de `parse_trace()` (que agora só lê o arquivo e delega).
Erros de formato voltam com o número da linha e aparecem na página.

**Editor de traço.** O traço escolhido (da pasta ou aberto do computador)
aparece num editor de texto; a página sempre simula o conteúdo do
editor, então qualquer edição é refeita no servidor enquanto o usuário
digita (com um pequeno atraso, para não simular a cada tecla). O texto
original fica guardado para o botão "Restaurar original".

O editor fica numa coluna à direita (fixa na tela ao rolar), para a
tabela e o texto ficarem visíveis juntos, e pode ser minimizado para
uma faixa estreita; a escolha fica salva no navegador (`localStorage`).
Cada referência devolvida pela API traz também o número da linha do
arquivo (`Reference.line_number`, que o parser já guardava), e a página
usa isso para marcar no editor a linha da referência atual.

**Frames além das páginas distintas.** Com frames ≥ páginas distintas,
todas as páginas cabem na memória: só ocorrem as faltas obrigatórias e
os frames extras ficam vazios, para qualquer algoritmo. A página avisa
isso, para o resultado constante não parecer erro.

**Segurança.** O servidor escuta só em `127.0.0.1`. Traços da pasta
`traces/` são escolhidos por nome, conferido contra a lista da pasta; um
caminho vindo do navegador nunca é aberto. Corpo, tamanho do traço,
frames e tamanho da resposta têm limite.

**Requisitos do enunciado atendidos.** Estado de todos os frames a cada
referência; acerto ou falta destacados, com a página que entrou e a que
saiu (e escrita em disco); avançar, voltar, ir a qualquer passo e
executar tudo; qualquer algoritmo, número de frames e arquivo `.trace`.

---

## 11. Limitações e Trabalhos Futuros

- O simulador é single-thread e single-run; não há paralelismo entre
  algoritmos (o `scripts/run_all.sh` serializa).
- O Ótimo consulta o futuro on-the-fly; para traços muito grandes,
  pré-calcular `next_use` seria mais eficiente (não necessário para os
  traços do enunciado).
- A visualização (bônus) limita o número de frames a 1024 e o tamanho da resposta a 2 milhões de células (referências × frames), para a página continuar utilizável; a CLI não tem esses limites.

---

## 12. Referências

- SILBERSCHATZ, A.; GALVIN, P. B.; GAGNE, G. *Fundamentos de Sistemas
  Operacionais*. 5. ed. 2001. (cadeia de referências oficial)
- Enunciado da atividade prática (PDF fornecido pelo professor).