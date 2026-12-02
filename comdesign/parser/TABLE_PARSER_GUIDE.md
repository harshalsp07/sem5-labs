# Table-Driven LL(1) Parser (`table_parser.asm`) Guide for Sim8085

This guide explains how to run, inspect, and understand the **Table-Driven (Non-Recursive) LL(1) Parser** on the **Sim8085 Online Simulator** ([https://sim8085.com](https://sim8085.com)).

---

## 1. Architectural Comparison

| Dimension | Recursive-Descent Parser (`parser.asm`) | Table-Driven LL(1) Parser (`table_parser.asm`) |
| :--- | :--- | :--- |
| **Parsing Strategy** | Top-down predictive via mutually recursive subroutines | Top-down predictive via an explicit pushdown stack & parse table |
| **Where the Grammar Lives** | Hardcoded in `CALL`, `CPI`, and `JZ` branching logic | Stored as a **2D Matrix at `3800H`** and **Rule Table at `4300H+`** |
| **Stack Mechanism** | Uses 8085 **Hardware Call Stack** (`SP` at `0FFFFH`) | Uses an **Explicit Software Grammar Stack** at **`3900H`** |
| **Recursion Handling** | Hardware pushes return addresses on `(` | Software pushes RHS symbols `) expr (` in reverse order |
| **Inspectability** | Call stack frames visible in hardware SP | Entire pushdown stack contents visible directly at `3900H` |

---

## 2. Complete Memory Address Map

| Address Range | Size | Component / Purpose | Description |
| :--- | :--- | :--- | :--- |
| **`2000H – 27FFH`** | 2 KB | **Source Buffer** | MiniC ASCII source code, null-terminated (`00H`). Sample 1 is pre-embedded. |
| **`2800H – 2FFFH`** | 2 KB | **Token Stream (Phase A)** | Scanned 2-byte token records `(Type, Value)`. Identical to `parser.asm`. |
| **`3000H – 37FFH`** | 2 KB | **Parallel Line Table** | 1 byte per token: records the source line number. |
| **`3800H – 38CFH`** | 208 B | **2D LL(1) Parse Table** | 13 Nonterminals $\times$ 16 Terminal Columns ($M[X, a]$ matrix). |
| **`3900H – 39FFH`** | 256 B | **Grammar Pushdown Stack** | Explicit pushdown stack buffer storing symbols during parsing. |
| **`4000H – 4C00H`** | ~2 KB | **Parser Executable Code** | Integrated Scanner + Table-Driven Parsing Engine (Entry: `4000H`). |
| **`7F00H – 7F13H`** | 20 B | **Scanner State** | `SRC_PTR`, `TOK_PTR`, `TOK_CNT`, `LINE_NUM`, `CUR_TYPE`, `CUR_VAL`. |
| **`7F20H – 7F2FH`** | 16 B | **Parser State & Results** | `PARSE_OK`, `STMT_CNT`, `NODE_CNT`, `DEPTH`, `MAX_DEPTH`, `ERR_*`. |
| **`7F30H – 7F31H`** | 2 B | **`STK_PTR`** | Memory address of the top of the grammar stack (in `3900H` buffer). |
| **`0FFFFH`** | — | **8085 Hardware SP** | Only used for normal `CALL`/`RET` subroutine linkage. |

---

## 3. How to Simulate on Sim8085

1. Open **[https://sim8085.com](https://sim8085.com)** in your browser.
2. Select and delete any default code in the editor panel.
3. Open [`table_parser.asm`](table_parser.asm), copy all lines, and paste into the editor.
4. Click **Assemble**. The status will show success.
   * `PC` is initialized to **`4000H`**.
   * Sample 1 is automatically preloaded at `2000H`.
   * The 2D Parse Table matrix is preloaded at `3800H`.
5. Click **Run** (or use **Step** to watch the pushdown stack evolve at `3900H`).
6. The program executes Phase A (lexing) and Phase B (table-driven parsing), halting at `HLT`.

---

## 4. Where to Look in the Simulator Memory View

### A. Results & Status Scoreboard (`7F20H`)
Type `7F20` in the "Jump To Address 0x" box:

| Address | Grid Position | Expected Value (Sample 1) | Meaning |
| :--- | :--- | :---: | :--- |
| **`7F20H`** | Row `7F20`, Col `+0` | **`01`** | **`PARSE_OK = 01H` (SYNTAX ACCEPTED! 🎉)** |
| **`7F21H`** | Row `7F20`, Col `+1` | **`05`** | **`STMT_CNT = 05H`** (5 statements completed) |
| **`7F22H`** | Row `7F20`, Col `+2` | **`52H`** (82 dec) | **`NODE_CNT`** (total derivation steps) |
| **`7F23H`** | Row `7F20`, Col `+3` | **`00`** | **`DEPTH = 00H`** (stack unwound completely) |
| **`7F24H`** | Row `7F20`, Col `+4` | **`08H`** (8 dec) | **`MAX_DEPTH`** (peak stack depth) |
| **`7F30H`** | Row `7F30`, Col `+0` | **`00 39`** | **`STK_PTR = 3900H`** (stack pointer returned to base) |

---

### B. The 2D Parse Table Matrix (`3800H`)
Type `3800` in the Memory View. You will see the entire $13 \times 16$ parse table matrix:
- Each row represents a **Nonterminal**:
  - `3800H`: Row 0 = `NT_PROGRAM` (`10H`)
  - `3810H`: Row 1 = `NT_DS_LIST` (`11H`)
  - `3820H`: Row 2 = `NT_DS` (`12H`)
  - `3830H`: Row 3 = `NT_DECL` (`13H`)
  - `3840H`: Row 4 = `NT_OPT_INIT` (`14H`)
  - `3850H`: Row 5 = `NT_STMT` (`15H`)
  - `3860H`: Row 6 = `NT_EXPR` (`16H`)
  - `3870H`: Row 7 = `NT_OPT_REL` (`17H`)
  - `3880H`: Row 8 = `NT_SIMPLE` (`18H`)
  - `3890H`: Row 9 = `NT_SIM_TAIL` (`19H`)
  - `38A0H`: Row 10 = `NT_TERM` (`1AH`)
  - `38B0H`: Row 11 = `NT_TRM_TAIL` (`1BH`)
  - `38C0H`: Row 12 = `NT_FACTOR` (`1CH`)
- Each cell contains the **Rule Number** (e.g., `01H` to `18H` = Rules 1 to 24), or `00H` if syntax error.

---

### C. The Pushdown Grammar Stack (`3900H`)
Type `3900` in the Memory View.
- During execution, grammar symbols (Nonterminals `10H`–`1CH` and Terminals `00H`–`0DH`) are pushed and popped here.
- At the end of execution, `3900H` contains `00H` (`TOK_EOF` sentinel), and the stack pointer `STK_PTR` (`7F30H`) points back to `3900H`.
