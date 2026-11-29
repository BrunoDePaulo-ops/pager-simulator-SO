# Pager Simulator — Simulador de Substituição de Páginas

## O que é este projeto?

Este é um **simulador de substituição de páginas** da memória virtual de um sistema operacional. Ele lê uma **cadeia de referências** (um arquivo `.trace`) e simula o comportamento de **7 algoritmos clássicos** de substituição, reportando métricas como faltas de página, taxa de faltas, evicções e escritas em disco.

O projeto foi desenvolvido como atividade prática da disciplina de **Sistemas Operacionais** e tem como objetivo **demonstrar experimentalmente**:

- Como cada algoritmo se comporta sob a mesma carga de trabalho;
- O impacto do **número de frames** no desempenho da memória virtual;
- A **anomalia de Belady** (aumentar a memória pode aumentar as faltas);
- O efeito da **localidade de referência**;
- A diferença entre **páginas limpas e sujas** (bit `M`).

## Algoritmos implementados

| Algoritmo | Estratégia | Vantagem | Desvantagem |
|---|---|---|---|
| **FIFO** | Remove a página residente há mais tempo (`load_time`) | Simples de implementar | Sofre a anomalia de Belady; ignora localidade |
| **LRU** | Remove a página com o acesso mais antigo (`last_access`) | Boa localidade; sem anomalia de Belady | Difícil de implementar em hardware real (precisa de timestamp por acesso) |
| **Ótimo (OPT)** | Remove a página cujo próximo acesso está mais distante no futuro | Melhor taxa de faltas possível (teórico) | Impossível em tempo real (precisa do futuro); serve como **limite inferior** |
| **Clock** | Fila circular com bit `R`; zera `R=1` e avança até achar `R=0` | Aproximação eficiente do LRU; barato em hardware | Pode ser menos preciso que LRU |
| **NRU** | Classes `2·R + M`; reset de `R` a cada 4 referências | Simples; distingue leitura/escrita | Grosseiro (só 4 classes) |
| **LFU** | Remove a página com **menor** contador de acessos | Favorece páginas muito usadas | Páginas novas (contador baixo) são evictadas cedo; contador não decai |
| **MFU** | Remove a página com **maior** contador de acessos | Favorece páginas novas | Contraintuitivo; raramente usado na prática |

## Como funciona (arquitetura)

O simulador é dividido em **camadas**, cada uma com uma responsabilidade clara:

```
┌─────────────────────────────────────────────────────────────┐
│  pager.py                                                   │
│  Entry point. Só delega para src.cli.main().                │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  src/cli.py                                                 │
│  Lê argumentos, valida, cria o algoritmo (Factory),         │
│  chama o simulador, imprime o resultado formatado.          │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  src/core/simulator.py                                      │
│  Orquestrador. Percorre o trace, chama algo.on_access()     │
│  em cada referência, atualiza Metrics.                      │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  src/algorithms/base.py                                     │
│  Classe abstrata. Define o FLUXO comum:                     │
│  hit? → frame livre? → evicção → contagem de escrita.       │
│  Aplica o DESEMPATE universal (carga mais antiga).          │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  src/algorithms/fifo.py, lru.py, opt.py, clock.py, ...      │
│  Cada algoritmo implementa APENAS select_victim().          │
│  O resto (hit, miss, evicção) vem do base.py.               │
└─────────────────────────────────────────────────────────────┘
```

**A grande sacada:** o `base.py` contém o **fluxo comum** (checar hit, achar frame livre, evictar, contar escrita). Cada algoritmo só responde: *"quem sai?"*. Isso evita **7 cópias** do mesmo código e garante que hit/miss/evicção sejam tratados **identicamente** em todos os algoritmos.

## Estrutura do projeto

```
pager-simulator-so/
├── pager.py                    # Entry point (delega para src.cli.main)
├── visual.py                   # Visualização passo a passo (bônus)
├── requirements.txt            # Dependências (pytest)
├── README.md                   # Este arquivo
├── DOCUMENTO_DECISOES.md       # Decisões de implementação
│
├── src/
│   ├── __init__.py
│   ├── cli.py                  # Parsing de args + Factory de algoritmos
│   ├── trace_parser.py         # Leitura do .trace
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── page.py             # Estrutura Page (R, M, load_time, etc.)
│   │   ├── frame.py            # Estrutura Frame
│   │   ├── memory.py           # Memória física (lista de frames)
│   │   ├── metrics.py          # Contadores (faltas, evicções, escritas)
│   │   └── simulator.py        # Orquestrador da simulação
│   │
│   ├── algorithms/
│   │   ├── __init__.py
│   │   ├── base.py             # Classe abstrata + fluxo comum + desempate
│   │   ├── fifo.py
│   │   ├── lru.py
│   │   ├── opt.py
│   │   ├── clock.py
│   │   ├── nru.py
│   │   ├── lfu.py
│   │   └── mfu.py
│   │
│   ├── visual/                 # Bônus: servidor local + página
│   │   ├── api.py              # Simulação para a página (usa src/core)
│   │   ├── server.py           # HTTP local (127.0.0.1)
│   │   └── static/index.html   # A página
│   │
│   └── output/
│       ├── __init__.py
│       ├── formatter.py        # Resumo final
│       └── verbose.py          # Impressão passo a passo
│
├── traces/                     # Arquivos .trace do enunciado
│   ├── silberschatz2001.trace
│   ├── belady.trace
│   └── escritas.trace
│
├── tests/                      # Testes (pytest)
│   └── ...
│
└── scripts/                    # Automação
    ├── run_all.sh
    └── validate.py
```
## Formato do arquivo `.trace`

Uma referência por linha. Cada linha traz o número da página e, opcionalmente, o tipo de acesso (`R` leitura ou `W` escrita). Sem letra, o acesso é leitura. Linhas em branco e iniciadas por `#` são ignoradas.

```
# Exemplo
7          # leitura da página 7
0 R        # leitura da página 0
1 W        # escrita na página 1 (página passa a modificada)
```

### Regras

- **Número da página:** inteiro ≥ 0
- **Tipo de acesso:** `R` (leitura) ou `W` (escrita). Opcional; sem letra = `R`
- **Comentários:** linhas iniciadas por `#` são ignoradas
- **Linhas em branco:** ignoradas
- **Erros:** linhas malformadas geram `TraceParseError` com o número da linha

## Traces inclusos

| Arquivo | Descrição | Uso no enunciado |
|---|---|---|
| `traces/silberschatz2001.trace` | Cadeia oficial — 20 acessos, 6 páginas (Silberschatz et al., 2001) | Validação principal |
| `traces/belady.trace` | Anomalia de Belady — 12 acessos, 5 páginas | Demonstrar anomalia |
| `traces/escritas.trace` | Acessos com R/W — 10 acessos, 5 páginas | Testar bit `M` e escritas |

Para testar com outro traço, basta criar um arquivo no mesmo formato e passá-lo em `--trace`.

## Resultados obtidos

### `silberschatz2001.trace` — faltas de página

| Frames | FIFO | LRU | Ótimo | Clock | NRU | LFU | MFU |
|---|---|---|---|---|---|---|---|
| **3** | 15 | 12 | 9 | 14 | 10 | 13 | 15 |
| **4** | 10 | 8 | 8 | 9 | 9 | 9 | 12 |

### `belady.trace` — faltas de página

| Frames | FIFO | LRU | Ótimo |
|---|---|---|---|
| **3** | 9 | 10 | 7 |
| **4** | 10 | 8 | 6 |

> **Anomalia de Belady:** no FIFO, aumentar de 3 para 4 frames **aumenta** as faltas (9 → 10). LRU e Ótimo **não** apresentam a anomalia.
>
> **Por quê?** FIFO **não é** um algoritmo de pilha (stack algorithm). Aumentar a memória pode reter uma página "ruim" por mais tempo, piorando o desempenho. LRU e Ótimo são algoritmos de pilha: o conjunto residente com N frames é sempre subconjunto do conjunto com N+1 frames, então são imunes à anomalia.

### `escritas.trace` — 3 frames

| Algoritmo | Faltas | Evicções | Escritas em disco |
|---|---|---|---|
| FIFO | 6 | 3 | 3 |
| LRU | 9 | 6 | 3 |
| Clock | 8 | 5 | 3 |
| NRU | 9 | 6 | 2 |

> **Por que o NRU tem menos escritas?** O NRU distingue páginas limpas (`M=0`) de sujas (`M=1`) através da classe `2·R + M`. Ele prefere evictar páginas limpas, evitando escritas em disco. Os outros algoritmos não olham para `M`, então evictam páginas sujas com mais frequência.

## Decisões de implementação

As decisões arquiteturais estão documentadas em [`DOCUMENTO_DECISOES.md`](DOCUMENTO_DECISOES.md). Resumo:

| Decisão | Onde está | Por quê |
|---|---|---|
| Fluxo comum (hit/miss/evicção) na classe base | `src/algorithms/base.py` | Evita 7 cópias do mesmo código |
| Desempate universal (carga mais antiga) | `base.py::_tie_break` | Regra do enunciado, implementada num único método |
| Página recarregada volta limpa (`M=0`) e com contador zerado | `base.py::on_access` (cria `Page` nova a cada carga) | Na evicção a página suja foi gravada em disco; ao voltar, a cópia em memória é igual à do disco |
| Menor frame livre | `memory.py::find_free_frame` | Regra do enunciado |
| Parser retorna `list[Reference]` | `trace_parser.py` | Carrega `access_type` (essencial para NRU) |

## Limitações

- **Single-thread:** o simulador roda um algoritmo por vez. Não há paralelismo.
- **Visualização com teto de frames:** a página aceita até 1024 frames (a CLI não tem limite). Mais que isso não cabe numa tabela legível, e frames além do número de páginas distintas nunca são usados.

## Instalação

### Requisitos

- Python 3.10 ou superior
- `pip` para instalar o pytest (opcional, só para testes)



### Passo a passo

```bash
# 1. Clonar o repositório
git clone https://github.com/BrunoDePaulo-ops/pager-simulator-SO.git
cd pager-simulator-SO

# 2. Criar e ativar o venv (recomendado)
python3 -m venv .venv
source .venv/bin/activate          # Linux/macOS
# .venv\Scripts\activate           # Windows

# 3. Instalar dependências (só o pytest, para os testes)
pip install -r requirements.txt
```

O simulador em si não tem dependências externas: só a biblioteca padrão do Python.

## Execução

```bash
python3 pager.py --algo <ALGO> --frames <N> --trace <arquivo> [--verbose]
```

- `--algo`: `fifo`, `lru`, `opt`, `clock`, `nru`, `lfu` ou `mfu`
- `--frames`: inteiro ≥ 1
- `--trace`: caminho de qualquer arquivo `.trace` (nenhum traço está fixo no código)
- `--verbose`: imprime o estado dos frames a cada referência

No Windows, use `python` (ou `py`) no lugar de `python3`.

Exemplos:

```bash
python3 pager.py --algo lru --frames 3 --trace traces/silberschatz2001.trace
python3 pager.py --algo fifo --frames 4 --trace traces/belady.trace --verbose
python3 pager.py --algo nru --frames 3 --trace traces/escritas.trace
```

Saída esperada do primeiro exemplo:

```text
Algoritmo: LRU
Frames: 3
Referências: 20
Faltas de página: 12
Taxa de faltas: 60.00%
Evicções: 9
Escritas em disco: 0
Conjunto residente final:
frame_ids:   0   1   2
page_ids:    1   0   7
```

## Visualização passo a passo (bônus)

```bash
python3 visual.py
```

Abre no navegador uma página que mostra, a cada referência, o estado de todos os frames, destacando acerto ou falta, a página que entrou e a que saiu (com escrita em disco, se houver). Dá para:

- avançar e voltar um passo por vez, ir a qualquer passo pelo controle deslizante ou executar tudo de uma vez (atalhos: ← → Home End);
- escolher qualquer algoritmo, qualquer número de frames (≥ 1) e um traço da pasta `traces/` ou **qualquer arquivo `.trace`** do computador ("Abrir arquivo .trace…");
- **editar o traço na própria página**: o editor fica numa coluna à direita da tabela (dá para ver os dois ao mesmo tempo), com números de linha e a linha da referência atual marcada; a simulação é refeita enquanto você digita (erros de formato mostram a linha; "Restaurar original" desfaz as edições);
- **minimizar o editor** ("Minimizar ▸") para a tabela ocupar a largura toda; a página lembra a escolha. Em telas estreitas o editor fica abaixo da tabela.

Quando o número de frames chega ao número de páginas distintas do traço, a página avisa que a partir dali o resultado não muda mais (só ocorrem as faltas obrigatórias e os frames extras ficam vazios).

A página não tem simulação própria: o servidor (`src/visual/`) roda o mesmo `run_simulation()` da linha de comando, então os números são sempre iguais aos do `pager.py`. O resumo no fim da página repete a saída da CLI para conferência. Tudo usa só a biblioteca padrão do Python; o servidor escuta apenas em `127.0.0.1` (opções: `--port 8000`, `--no-browser`; Ctrl+C encerra).

### Rodar todos os algoritmos de uma vez

```bash
bash scripts/run_all.sh          # 7 algoritmos × traços do enunciado
python3 scripts/validate.py      # compara com o gabarito do PDF
```

## Testes

O projeto tem **182 testes** cobrindo parser, algoritmos, integração, formato da saída e visualização. Eles podem ser rodados de qualquer pasta (`tests/conftest.py` ajusta o diretório).

### Rodar todos os testes

```bash
pytest tests/ -v
```

**Saída esperada:**

```text
tests/test_clock.py::test_silberschatz_3_frames PASSED
tests/test_clock.py::test_silberschatz_4_frames PASSED
tests/test_fifo.py::test_silberschatz_3_frames PASSED
...
tests/test_trace_parser.py::test_escritas_real PASSED

============================== 182 passed in 4.61s ==============================
```

### Rodar testes específicos

```bash
# Só do parser
pytest tests/test_trace_parser.py -v

# Só de integração (compara com as tabelas do PDF)
pytest tests/test_integration.py -v

# Só de um algoritmo
pytest tests/test_nru.py -v

# Só testes com "fifo" no nome
pytest tests/ -k "fifo"
```

### Cobertura por arquivo

| Arquivo | Testes | O que cobre |
|---|---|---|
| `test_trace_parser.py` | 20 | Parser: comentários, R/W, erros (inclusive "+2" e "1_0"), BOM, quebras de linha, traces reais |
| `test_fifo.py` | 6 | FIFO: gabarito + controle de estado |
| `test_lru.py` | 6 | LRU: gabarito + controle de estado |
| `test_opt.py` | 4 | Ótimo: gabarito |
| `test_clock.py` | 2 | Clock: gabarito |
| `test_nru.py` | 3 | NRU: gabarito + escritas.trace |
| `test_lfu.py` | 2 | LFU: gabarito |
| `test_mfu.py` | 2 | MFU: gabarito |
| `test_integration.py` | 11 | Integração contra as tabelas do PDF + bit M ao recarregar |
| `test_belady_todos.py` | 14 | Os 7 algoritmos no belady.trace e quais apresentam a anomalia (regressão da tabela 8.1 do documento) |
| `test_output.py` | 4 | Resumo final e `--verbose` idênticos aos exemplos do PDF |
| `test_visual.py` | 108 | Visualização: mesmos números da CLI (7 algoritmos × 3 traços × 1/3/4/7 frames), traço enviado, entradas inválidas e rotas do servidor |
| **Total** | **182** | — |

## Referências

- SILBERSCHATZ, A.; GALVIN, P. B.; GAGNE, G. *Fundamentos de Sistemas Operacionais*. 5. ed. 2001. (cadeia de referências oficial)
- Enunciado da atividade prática (PDF fornecido pelo professor).
- BELADY, L. A. *A Study of Replacement Algorithms for a Virtual-Storage Computer*. IBM Systems Journal, 1966.

## Licença

Trabalho acadêmico — uso livre para fins educacionais.