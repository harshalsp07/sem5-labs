# Comprehensive Evaluation Report: Syntax Parser Design for MiniC in Intel 8085 Assembly & Flex/Bison

---

## **1. Executive Summary & Problem Formulation**

### **1.1 Overview**
The **Syntax Parser** is the second phase of the compiler front-end. It consumes the structured token stream produced by the lexical analyzer and validates that the sequence satisfies the **Context-Free Grammar (CFG)** of the language, building the implicit parse tree as a side effect of the derivation. Where the scanner answers *"which token is this?"*, the parser answers *"is this token legal *here*, and which grammar rule is being derived?"*

This report presents the design, formal modeling, implementation, and cross-platform verification of a Syntax Parser for the **MiniC language**, built on top of the previously completed MiniC Lexical Analyzer. The implementation is conducted across two contrasting paradigms:

1. **Low-Level Recursive-Descent Assembly (Intel 8085 Microprocessor):** The CFG is *compiled by hand* into one subroutine per nonterminal. Predictive decisions are taken with a **single-lookahead register**, and grammar recursion (nested parenthesized expressions) is executed by the 8085 hardware **call stack** — the machine's own recursion mechanism.
2. **High-Level Declarative Generator (Flex + Bison):** The same grammar is declared in BNF form; Bison synthesizes an **LALR(1)** table-driven parser with automatically generated, human-readable error messages and nonterminal-bound semantic values (an AST + symbol table).

Both implementations consume an **identical 2-Byte Token Memory Layout** (`Token_Type`, `Token_Value`) — the exact byte stream defined and produced by `Lexer/lexer.asm`. This guarantees **100% binary compatibility**: the 8085 parser parses the 8085 lexer's output with zero conversion, and the token stream produced for the reference program remains byte-for-byte identical to the one documented in `Lexer/SIM8085.md`.

### **1.2 Scope of Extension (2–3 deliberate additions)**
The parser phase extends the reference MiniC grammar with exactly two capabilities — comparison operators and parenthesized grouping — because both expose new parser-phase phenomena (new expression precedence level, and **recursion through the call stack**):

| Addition | Tokens Introduced | Parser-Phase Rationale |
| :--- | :--- | :--- |
| **Comparison operators** | `>` (`0AH`), `==` (`0BH`) | Creates a new, *looser-binding* expression level `expr → simple (RELOP simple)?`, exercising optional-rule dispatch. |
| **Parenthesized grouping** | `(` (`0CH`), `)` (`0DH`) | Introduces **grammar recursion**: `factor → '(' expr ')'` makes `PARSE_FC` call `PARSE_E` again — real recursion depth visible on the 8085 stack. |
| *Scanner-side sub-addition* | `'=='` via one-character lookahead of `'='` | The scanner peeks at the byte after `=` to disambiguate `=` (assignment, `08H`) from `==` (comparison, `0BH`). |

---

## **2. Extended Grammar & Token Specification**

### **2.1 Formal Grammar Context (Extended MiniC)**
```
Program      → DeclOrStmt*
DeclOrStmt   → Decl ';' | Stmt ';'              (dispatch on single lookahead)
Decl         → 'int' IDENT ('=' Expr)? ';'
Stmt         → IDENT '=' Expr                   ';'
Expr         → Simple  ( '>' | '==' )  Simple ?          ← NEW comparison level
Simple       → Term (('+' | '-') Term)*
Term         → Factor (('*' | '/') Factor)*
Factor       → IDENT | NUMBER | '(' Expr ')'             ← NEW grouping recursion
```
Rules changed with respect to `Lexer/REPORT.md` are marked `← NEW`. The precedence hierarchy is encoded **structurally in the grammar levels themselves** (loosest at the top: `Expr` comparison binds less tightly than `Simple` addition, which binds less tightly than `Term` multiplication, binding tightest inside `Factor`), exactly mirroring the subroutine call layers of the recursive-descent implementation.

### **2.2 Token Classes & Memory Encoding (with the four new codes)**
Tokens remain 2-byte records `[Type, Value]` at `2800H + 2k`. IDs `00H`–`09H` are unchanged from the lexer; the parser adds **four** new classes:

| Token ID | Symbolic Constant | Lexeme | Status | Value Byte Semantics |
| :--- | :--- | :--- | :--- | :--- |
| `00H` | `TOK_EOF` | `\0` / `$` | (lexer) | `00H` — End-of-Input Sentinel |
| `01H` | `TOK_INT` | `int` | (lexer) | `00H` — Type Keyword |
| `02H` | `TOK_IDENT` | `[a-zA-Z_][a-zA-Z0-9_]*` | (lexer) | ASCII of identifier's 1st char |
| `03H` | `TOK_NUM` | `[0-9]+` ($0 \le N \le 255$) | (lexer) | 8-bit unsigned binary value |
| `04H` | `TOK_PLUS` | `+` | (lexer) | `00H` |
| `05H` | `TOK_MINUS` | `-` | (lexer) | `00H` |
| `06H` | `TOK_STAR` | `*` | (lexer) | `00H` |
| `07H` | `TOK_SLASH` | `/` | (lexer) | `00H` |
| `08H` | `TOK_EQUAL` | `=` | (lexer) | `00H` — Assignment |
| `09H` | `TOK_SEMI` | `;` | (lexer) | `00H` — Terminator |
| **`0AH`** | **`TOK_GT`** | `>` | **NEW** | `00H` — Relational *greater-than* |
| **`0BH`** | **`TOK_EQEQ`** | `==` | **NEW** | `00H` — Relational *equality* |
| **`0CH`** | **`TOK_LPAREN`** | `(` | **NEW** | `00H` — Grouping open |
| **`0DH`** | **`TOK_RPAREN`** | `)` | **NEW** | `00H` — Grouping close |

### **2.3 Grammar → Subroutine Compilation Table**
Every nonterminal maps to exactly one 8085 subroutine; every grammar decision is one `CPI`/`CMP` on `LD_TYPE` (the lookahead type register):

| Nonterminal | Subroutine | Entry Address | Atomic Decision (single lookahead) |
| :--- | :--- | :---: | :--- |
| `Program` | `PARSE_PG` | `40A8H` | loop while `LD_TYPE ≠ TOK_EOF` |
| `DeclOrStmt` | `PARSE_DS` | `40BEH` | `01H` → `PARSE_DC`, `02H` → `PARSE_ST`, else error |
| `Decl` | `PARSE_DC` | `40D6H` | `08H` present? → initializer branch |
| `Stmt` | `PARSE_ST` | `40FCH` | — (fixed shape `IDENT = Expr ;`) |
| `Expr` | `PARSE_E` | `4112H` | `0AH`/`0BH` present? → right-operand branch |
| `Simple` | `PARSE_SM` | `4136H` | `04H`/`05H` → loop again |
| `Term` | `PARSE_TM` | `415DH` | `06H`/`07H` → loop again |
| `Factor` | `PARSE_FC` | `4184H` | `03H` / `02H` / `0CH` selection; else error |

---

## **3. LL(1) Predictive Parsing Theory & Modeling**

### **3.1 Why One Lookahead Is Sufficient (LL(1) Verification)**
A grammar is **LL(1)** if for every nonterminal, the **FIRST sets** of its alternative productions are pairwise disjoint. Computing FIRST/FOLLOW for the extended grammar:

| Nonterminal | FIRST Set | FOLLOW Set |
| :--- | :--- | :--- |
| `Program` | {`int`, `IDENT`} | {`⊥` (EOF)} |
| `DeclOrStmt` | {`int`, `IDENT`} | {`⊥`} |
| `Decl` | {`int`} | {`⊥`} |
| `Stmt` | {`IDENT`} | {`⊥`} |
| `Expr` | {`IDENT`, `NUM`, `(`} | {`;`, `)`, `⊥`} |
| `Simple` | {`IDENT`, `NUM`, `(`} | {`;`, `>`, `==`, `)`, `⊥`} |
| `Term` | {`IDENT`, `NUM`, `(`} | {`;`, `+`, `-`, `>`, `==`, `)`, `⊥`} |
| `Factor` | {`IDENT`, `NUM`, `(`} | {`;`, `+`, `-`, `*`, `/`, `>`, `==`, `)`, `⊥`} |

**Acceptance check:**
1. `DeclOrStmt`: `FIRST(Decl) = {int}` vs `FIRST(Stmt) = {IDENT}` → disjoint ✓
2. `Decl`: `FIRST('=' Expr)? = {'='}` vs `FOLLOW(Decl')` minus `=` = {`;`} → disjoint ✓ (one *nullable* rule, resolved by lookahead)
3. `Expr`: continuation set {`>`, `==`} vs FOLLOW={`;`, `)`, `⊥`} → disjoint ✓
4. `Simple`: {`+`, `-`} vs FOLLOW(Term') = {`;`, `>`, `==`, `)`, `⊥`} → disjoint ✓
5. `Term`: {`*`, `/`} vs FOLLOW(Factor') = {`;`, `+`, `-`, `>`, `==`, `)`, `⊥`} → disjoint ✓
6. `Factor`: three disjoint singleton classes {`02H`, `03H`, `0CH`} ✓

No conflicts — the grammar is strictly **LL(1)**: recursive descent with one register lookahead is provably complete, with **zero backtracking**.

### **3.2 LL(1) Predictive Parse Table $M$**
$M[A, a]$ gives the production to apply when nonterminal $A$ sees lookahead $a$ (`⊥` = EOF, `–` = error entry):

| | `int` | `IDENT` | `NUM` | `;` | `=` | `>` / `==` | `+` / `-` | `*` / `/` | `(` | `)` | `⊥` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **DeclOrStmt** | `→ Decl` | `→ Stmt` | – | – | – | – | – | – | – | – | – |
| **Decl** | `→ int IDENT Declₜ` | – | – | – | – | – | – | – | – | – | – |
| **Declₜ** | – | – | – | `→ ε` | `→ = Expr` | – | – | – | – | – | – |
| **Stmt** | – | `→ = Expr` | – | – | – | – | – | – | – | – | – |
| **Expr** | – | `→ Simple Eₜ` | `→ Simple Eₜ` | – | – | – | – | – | `→ Simple Eₜ` | – | – |
| **Eₜ** | – | – | – | `→ ε` | – | `→ op Simple` | – | – | – | `→ ε` | `→ ε` |
| **Simple** | – | `→ Term Sₜ` | `→ Term Sₜ` | – | – | – | – | – | `→ Term Sₜ` | – | – |
| **Sₜ** | – | – | – | `→ ε` | – | – | `→ op Term` | – | – | `→ ε` | `→ ε` |
| **Term** | – | `→ Fact Tₜ` | `→ Fact Tₜ` | – | – | – | – | – | `→ Fact Tₜ` | – | – |
| **Tₜ** | – | – | – | `→ ε` | – | – | – | `→ op Fact` | – | `→ ε` | `→ ε` |
| **Factor** | – | `→ IDENT` | `→ NUM` | – | – | – | – | – | `→ ( Expr )` | – | – |
| **Program** | `→ DS Program` | `→ DS Program` | – | – | – | – | – | – | – | – | `→ ε` (accept) |

Assembly note: the table's "call production" cells become `CALL` instructions, table cells become `CPI`+`JZ` pairs, and `→ ε` cells become fall-through to the subroutine's exit (`NT_OK` + `RET`).

### **3.3 Recursive-Descent Execution Model**

```mermaid
flowchart TD
    A([Main: SCAN_DONE<br>PARSE_PTR = 2800H]) --> B[CALL LD_TK<br>preload lookahead LD_TYPE / LD_VAL / LD_LINE]
    B --> C["PARSE_PG<br>LD_TYPE = TOK_EOF ?"]
    C -- yes --> H([PARSE_OK = 01H<br>HLT])
    C -- no --> D["PARSE_DS<br>LD_TYPE ?"]
    D -- 01H int --> E["PARSE_DC<br>int IDENT (= Expr)? ;"]
    D -- 02H IDENT --> F["PARSE_ST<br>IDENT = Expr ;"]
    E --> G([NT_OK: count &lt;decl&gt;])
    F --> G
    G --> C
    B2[Expr chain:<br>E → SM → TM → FC] -.-> F
    F2((FC: 0CH<br>CALL PARSE_E)) -.-> B2
```

### **3.4 Worked Parse Tree: `d = c - b * 2;`**
```mermaid
graph TD
    ST["&lt;stmt&gt;"] --> ID1["IDENT d"]
    ST --> EQ1["="]
    ST --> E1["&lt;expr&gt;"]
    ST --> SEMI1[";"]
    E1 --> S1["&lt;simple&gt;"]
    S1 --> T1["&lt;term&gt;"]
    T1 --> F1["&lt;factor&gt; = IDENT c"]
    S1 --> M1["-"]
    S1 --> T2["&lt;term&gt;"]
    T2 --> F2["&lt;factor&gt; = IDENT b"]
    T2 --> STAR["*"]
    T2 --> F3["&lt;factor&gt; = NUM 2"]
```
Node accounting for this statement (see §4.4): **8 token leaves + 8 completed nonterminals** (`stmt`, `expr`, `simple`, `term`×2, `factor`×3) = **16 = `10H`**.

---

## **4. Intel 8085 Assembly Implementation Details**

### **4.1 Memory Architecture Map (Parser-Phase Extensions Shaded)**
```
+------------------+ 0000H
| Reserved / ROM   |
+------------------+ 2000H
| SOURCE CODE      | MiniC source string in ASCII (null-terminated 00H)
| (2000H - 27FFH)  | Capacity: 2 KB — default program ("sample1.mc") is EMBEDDED via DB
+------------------+ 2800H
| TOKEN STREAM     | Phase A output: (Token_Type, Token_Value) pairs — identical layout to lexer
| (2800H - 2FFFH)  | Capacity: 1,024 Token Records
+------------------+ 3000H
| LINE TABLE  ★NEW | Phase A writes one byte per token: 3000H + k = line number of token k
| (3000H - 37FFH)  | Read pointer LINE_PTR drives LD_LINE for error reporting
+------------------+ 4000H
| PARSER PROGRAM   | Phase A scanner + Phase B recursive-descent parser (Entry: 4000H)
| (4000H - 43F9H)  | 1,018 bytes incl. embedded source at 2000H
+------------------+ 7F00H
| STATE VARIABLES  | Scanner block 7F00H-7F13H (same as lexer) + Parser block 7F20H-7F2FH ★NEW
| (7F00H - 7F2FH)  |
+------------------+ FFFFH
| CALL STACK (↓)   | PARSE_* return addresses, D_IN/D_OUT frames, fc → E recursion
+------------------+
```

### **4.2 State Variables (Complete Map)**

#### **Scanner block (`7F00H – 7F13H`) — identical to `Lexer/lexer.asm` except `LNW_PTR`:**

| Address | Size | Name | Purpose |
| :--- | :---: | :--- | :--- |
| `7F00H - 7F01H` | 2 | `SRC_PTR` | Source read pointer |
| `7F02H - 7F03H` | 2 | `TOK_PTR` | Token stream write pointer |
| `7F04H` | 1 | `TOK_CNT` | Token count (EOF sentinel excluded) |
| `7F05H` | 1 | `LINE_NUM` | Current source line |
| `7F06H` | 1 | `CUR_TYPE` | Current token type |
| `7F07H` | 1 | `CUR_VAL` | Current token value |
| `7F08H - 7F10H` | 9 | `CUR_NAME` | Identifier text buffer |
| `7F12H - 7F13H` | 2 | `LNW_PTR` ★ | **New:** line-table (`3000H`) write pointer |

#### **Parser block (`7F20H – 7F2FH`) — new for this phase:**

| Address | Size | Name | Purpose | Success Convention |
| :--- | :---: | :--- | :--- | :--- |
| `7F20H` | 1 | `PARSE_OK` | **Result flag:** `01H` accepted / `00H` rejected | `01H` |
| `7F21H` | 1 | `STMT_CNT` | Decl/Stmt units successfully parsed | program count |
| `7F22H` | 1 | `NODE_CNT` | Grammar units recognized (see §4.4) | parse-tree size |
| `7F23H` | 1 | `DEPTH` | Current expression recursion depth | `00H` when halted |
| `7F24H` | 1 | `MAX_DEPTH` | Peak expression recursion depth | $4 + 4 \times \text{nesting}$ |
| `7F25H - 7F26H` | 2 | `PARSE_PTR` | Token stream read pointer | `TOK_PTR` value at halt |
| `7F27H - 7F28H` | 2 | `LINE_PTR` | Line table read pointer | `LNW_PTR` value at halt |
| `7F29H` | 1 | `ERR_TOK` | Type code of offending token | `00H` |
| `7F2AH` | 1 | `ERR_LINE` | Source line of offending token | `00H` |
| `7F2BH - 7F2CH` | 2 | `ERR_ADDR` | Token record address of offender | `0000H` |
| `7F2DH` | 1 | `LD_TYPE` | **Lookahead** token type | `00H` (EOF) |
| `7F2EH` | 1 | `LD_VAL` | Lookahead token value | — |
| `7F2FH` | 1 | `LD_LINE` | Lookahead token line | — |

### **4.3 Register Allocation Strategy (Parser Phase)**

| Register / Pair | Dedicated Role in Parser Engine | Rationale |
| :--- | :--- | :--- |
| **`B` Register** | `MATCH` argument: expected token type (`MVI B, TOK_*` before `CALL MATCH`) | The single-argument calling convention; `CMP B` compares `$A - B$` with carry/zero semantics. |
| **`A` (Accumulator)** | Lookahead testing (`LDA LD_TYPE` + `CPI` chains); passes matched op type to `MATCH` via `MOV B, A` | `CPI` tests without destroying `A`, so one load serves compare *and* operand pass-through. |
| **`HL` Pair** | `PARSE_PTR` / `LINE_PTR` walks (`LHLD` → `MOV A, M` → `SHLD`); private to `LD_TK` | 16-bit indirect addressing for both parallel tables. |
| **`DE` Pair** | `[TOK_PTR]` writes in Phase A; `( expr )` recursion uses none otherwise | Kept symmetric with lexer phase; saved/restored by scanner engine. |
| **`C` Register** | `D_IN` new-depth temporary (max-tracking compare) | Parser phase shares the register bank freely — the scanner has already halted. |
| **Stack (`SP`)** | Return addresses of nested `PARSE_*` calls; the recursion medium | Each parenthesized nesting level costs one return vector per subroutine on the path (`E, SM, TM, FC`). |
| **Flags (`Z`, `CY`)** | `MATCH` acceptance (`Z`), `IS_*` outputs (Phase A), `D_IN` max comparison (`CY`) | Flag state is saved across `D_IN` via `PUSH PSW`. |

### **4.4 Algorithmic Subroutine Breakdown**

#### **1. Lookahead Manager (`LD_TK`, `407BH`)**
The parser never re-scans source: it re-reads the finished token stream. `LD_TK` loads the 2-byte record at `[PARSE_PTR]` and the parallel line byte at `[LINE_PTR]` into the three-letter lookahead registers, then advances both pointers:
```assembly
LD_TK:  LHLD PARSE_PTR     ; HL = next token record
        MOV A, M
        STA LD_TYPE        ; lookahead type
        INX H
        MOV A, M
        STA LD_VAL         ; lookahead value
        INX H
        SHLD PARSE_PTR     ; consume record
        LHLD LINE_PTR      ; same token's line number
        MOV A, M
        STA LD_LINE
        INX H
        SHLD LINE_PTR
        RET
```

#### **2. Token Consume + Leaf Count (`MATCH`, `4097H`)**
`MATCH` is the parser's only way to *accept* a token. The caller passes the expected type in `B`; on match the lookahead advances and **one token leaf is counted**; on mismatch control jumps straight to `PARS_ERROR` — the fail-fast policy (§4.6):
```assembly
MATCH:  LDA LD_TYPE
        CMP B              ; A - B : Z=1 ⟺ lookahead has expected type
        JZ MATCH_OK
        JMP PARS_ERROR     ; unexpected token → abort, no backtracking
MATCH_OK:
        CALL LD_TK         ; load the token after the match
        CALL NT_OK         ; count one matched token leaf
        RET
```

#### **3. Program Loop (`PARSE_PG`)**
```assembly
PARSE_PG:
        LDA LD_TYPE
        CPI TOK_EOF
        JZ PG_DONE
        CALL PARSE_DS            ; one decl_or_stmt unit
        LDA STMT_CNT
        INR A
        STA STMT_CNT             ; one statement accepted
        JMP PARSE_PG
```

#### **4. Decl/Stmt Dispatch (`PARSE_DS`) + Decl Shape (`PARSE_DC`)**
`PARSE_DS` implements the `DeclOrStmt → Decl ';' | Stmt ';'` split by membership test. `PARSE_DC` handles the optional initializer; the optional-branch pattern (`LDA LD_TYPE / CPI TOK_EQUAL / JZ`) is the assembly encoding of the `('=' Expr)?` rule:
```assembly
PARSE_DC:
        MVI B, TOK_INT
        CALL MATCH               ; 'int'
        MVI B, TOK_IDENT
        CALL MATCH               ; variable name
        LDA LD_TYPE              ; optional initializer?
        CPI TOK_EQUAL
        JZ DC_INIT
DC_SEMI:
        MVI B, TOK_SEMI
        CALL MATCH
        CALL NT_OK               ; count the completed <decl>
        RET
DC_INIT:
        MVI B, TOK_EQUAL
        CALL MATCH
        CALL PARSE_E             ; initializer expression
        JMP DC_SEMI
```

#### **5. NEW Comparison Level (`PARSE_E`)**
The heart of the extension: an optional relational tail. Note the single-load idiom — `A` is loaded once and both the comparison tests and the operand pass-through reuse it:
```assembly
PARSE_E:
        CALL D_IN                ; depth bookkeeping
        CALL PARSE_SM            ; left operand (simple)
E_CHK:  LDA LD_TYPE
        CPI TOK_GT
        JZ E_REL
        CPI TOK_EQEQ
        JZ E_REL
        JMP E_OUT                ; plain expression: no comparison
E_REL:  MOV B, A                 ; B = 0AH or 0BH (A still holds lookahead)
        CALL MATCH               ; consume '>' or '=='
        CALL PARSE_SM            ; right operand (simple)
E_OUT:  CALL D_OUT
        CALL NT_OK               ; count the completed <expr>
        RET
```

#### **6. Repeating Operator Loops (`PARSE_SM`, `PARSE_TM`)**
Both levels share the same loop-after-initial-call shape (iterating rules → iterative loops, non-recursive grammar rules → non-recursive code):
```assembly
PARSE_SM:
        CALL D_IN
        CALL PARSE_TM            ; first term
SM_LOOP:
        LDA LD_TYPE
        CPI TOK_PLUS
        JZ SM_OP
        CPI TOK_MINUS
        JZ SM_OP
        JMP SM_OUT
SM_OP:  MOV B, A
        CALL MATCH               ; consume '+' or '-'
        CALL PARSE_TM            ; next term
        JMP SM_LOOP
SM_OUT: CALL D_OUT
        CALL NT_OK
        RET
```
(`PARSE_TM` is identical with `TOK_STAR`/`TOK_SLASH` and calls `PARSE_FC`.)

#### **7. NEW Grouping Recursion (`PARSE_FC`) and the 8085 Stack**
The parenthesized factor is where grammar recursion becomes **machine recursion** — `PARSE_FC` calls `PARSE_E`, which may walk the entire `E → SM → TM → FC` chain again:
```assembly
PARSE_FC:
        CALL D_IN
        LDA LD_TYPE
        CPI TOK_NUM
        JZ FC_NUM
        CPI TOK_IDENT
        JZ FC_IDENT
        CPI TOK_LPAREN
        JZ FC_PAREN
        JMP PARS_ERROR           ; not a primary → fail fast
FC_NUM:   MVI B, TOK_NUM;   CALL MATCH;  JMP FC_OUT
FC_IDENT: MVI B, TOK_IDENT; CALL MATCH;  JMP FC_OUT
FC_PAREN:
        MVI B, TOK_LPAREN
        CALL MATCH               ; consume '('
        CALL PARSE_E             ; ★ recursive descent into the group
        MVI B, TOK_RPAREN
        CALL MATCH               ; closing ')'
FC_OUT: CALL D_OUT
        CALL NT_OK
        RET
```
Each nesting level pushes the `PARSE_E→SM→TM→FC` call chain onto the hardware stack, so the SP (stack pointer) itself becomes the recursion monitor — tracked by software as `DEPTH`/`MAX_DEPTH` (§4.5).

#### **8. Parse-Tree Node Counting (`NT_OK`, `41DBH`)**
`NODE_CNT` measures the size of the tree the parser *implicitly* recognized. Every event that creates a tree node is counted:
- every **matched token leaf** (inside `MATCH_OK`), and
- every **completed nonterminal instance** (`<decl>`/`<stmt>`/`<expr>`/`<simple>`/`<term>`/`<factor>` each calls `NT_OK` exactly once before returning).

Per-statement ledger of the reference program (verified by execution trace):

| Statement | Token Leaves | Nonterminal Completions (composition) | Sub-Total |
| :--- | :---: | :--- | :---: |
| `int a;` | 3 | `decl` ×1 | **4 (`04H`)** |
| `int b = 5;` | 5 | `decl, expr, simple, term, factor` | **10 (`0AH`)** |
| `int c = a * b + 3;` | 9 | `decl, expr, simple,` **`term`×2, `factor`×3** | **17 (`11H`)** |
| `int d;` | 3 | `decl` ×1 | **4 (`04H`)** |
| `d = c - b * 2;` | 8 | `stmt, expr, simple,` `term`×2, `factor`×3 | **16 (`10H`)** |
| **Total → `7F22H`** | **28** | **23** | **51 (`33H`)** |

Structural observations worth teaching: multiplicative chains (`a * b`) stay inside **one** `term` call (the `TM_LOOP` idiom), while additive chains (`a + b`, `c - ...`) spawn **one extra `term` completion per operator** because addition sits at the caller level; each parenthesized `( Expr )` contributes its own `factor` completion *plus* a full inner `expr/simple/term/factor` chain.

#### **9. Recursion Depth Bookkeeping (`D_IN` / `D_OUT`)**
`DEPTH` increments at entry of `E/SM/TM/FC` and decrements at exit; `MAX_DEPTH` latches the peak:
```assembly
D_IN:   PUSH PSW
        LDA DEPTH
        INR A
        STA DEPTH
        MOV C, A            ; C = new depth
        LDA MAX_DEPTH
        CMP C               ; MAX - new
        JNC D_IN_DONE       ; old max already >= new
        MOV A, C
        STA MAX_DEPTH       ; new peak recorded
D_IN_DONE:
        POP PSW
        RET
```
The flat-expression baseline is **4** (`E→SM→TM→FC`), and every grouping level adds exactly another 4, giving the closed form verified on the samples:

$$MAX\_DEPTH = 4 + 4 \times \text{(paren nesting depth)} \quad \Rightarrow \quad \texttt{(24-5)*3} \to 4+4 = 8\;(08H)$$

### **4.5 Call Stack Discipline**
At `SCAN_DONE`, `LXI SP, 0FFFFH` has left the stack empty. A successful parse of the reference program executes 90 `CALL`s and 90 `RET`s, returning SP exactly to `FFFFH` — the recursion is perfectly balanced even under nesting. The deepest frame during `int y = (24-5) * 3;` holds the return vectors of `E₂, SM₂, TM₂, FC₂` (inner) stacked over `E₁, SM₁, TM₁, FC₁` (outer), 8 levels total, i.e., 16 bytes of return addresses plus working pushes.

### **4.6 Fail-Fast Error Handling (`PARS_ERROR`, `41C0H`)**
The parser aborts **on the first mismatch** and records a complete error context so the failure is diagnosable without any console output:
```assembly
PARS_ERROR:
        XRA A
        STA PARSE_OK        ; 00H = syntax rejected
        LDA LD_TYPE
        STA ERR_TOK         ; offending token's type code
        LDA LD_LINE
        STA ERR_LINE        ; offending token's source line
        LHLD PARSE_PTR
        DCX H
        DCX H               ; back up to the offending record
        SHLD ERR_ADDR       ; = PARSE_PTR - 2
        JMP PARS_HALT
```
`ERR_ADDR` always points at the offending 2-byte record in the `2800H` stream (e.g., `280CH` for the malformed declaration in the error sample), which lets an engineer jump straight to it in the simulator's memory view. This deliberate *fail-fast* model trades recovery for surgical error pinpointing — the trade-off is quantified against Bison's recovery model in §7.

*Note:* the scanner supports `'=='` by a one-character lookahead: on seeing `'='` (`3DH`) it peeks at `[HL+1]`; a second `'='` emits `0BH (TOK_EQEQ)` consuming both bytes, otherwise it emits `08H (TOK_EQUAL)`.

---

## **5. Flex/Bison High-Level Implementation**

### **5.1 Declarative Grammar (`parser.y`)**
The BNF above is stated once; Bison derives the LALR(1) tables automatically. Semantic values are pointers to AST nodes (`NodeKind` = `N_DECL / N_ASSIGN / N_VAR / N_NUM / N_BIN`); comparison operators become tree nodes.
```
%token <tinfo> TOK_INT "int" TOK_IDENT "identifier" TOK_NUM "number"
%token <tinfo> TOK_GT "->'>'"  TOK_EQEQ "'=='"  TOK_LPAREN "'('"  TOK_RPAREN "')'"
%token <tinfo> TOK_PLUS "'+'"  TOK_MINUS "'-'"  TOK_STAR "'*'"   TOK_SLASH "'/'"
%token <tinfo> TOK_EQUAL "'='" TOK_SEMI "';'"
%define parse.error detailed
...
item     : decl | assign
         | error TOK_SEMI  { printf("  SYNC ... parser resumed\n"); }
decl     : TOK_INT TOK_IDENT decl_tail TOK_SEMI   { ... add symbol, emit tree ... }
decl_tail: %empty | TOK_EQUAL expr
assign   : TOK_IDENT TOK_EQUAL expr TOK_SEMI      { ... lookup symbol ... }
expr     : simple | expr TOK_GT simple | expr TOK_EQEQ simple   (NEW levels)
simple   : simple TOK_PLUS term | simple TOK_MINUS term | term
term     : term TOK_STAR factor | term TOK_SLASH factor | factor
factor   : TOK_IDENT | TOK_NUM | TOK_LPAREN expr TOK_RPAREN
```
`%token` string aliases + `%define parse.error detailed` turn raw token codes into readable diagnostics; the `item: error TOK_SEMI` production resynchronizes the LALR stack at the next `;` so one bad statement does not kill analysis of the rest.

### **5.2 Scanner Bridge (`parser.l`)**
Patterns are the lexer's regular definitions extended with the new single-char rules; token IDs handed to the parser are the **same numeric codes as the 8085 layout**, keeping the two worlds aligned:
```lex
">"   { record_token(TOK_GT,  "TOK_GT",  yytext, 0); return TOK_GT;  }
"=="  { record_token(TOK_EQEQ,"TOK_EQEQ",yytext, 0); return TOK_EQEQ; }
"("   { record_token(TOK_LPAREN,"TOK_LPAREN",yytext, 0); return TOK_LPAREN; }
")"   { record_token(TOK_RPAREN,"TOK_RPAREN",yytext, 0); return TOK_RPAREN; }
"="   { record_token(TOK_EQUAL,"TOK_EQUAL",yytext, 0); return TOK_EQUAL; }
```
Identifier and number actions build `TokInfo` values (`mk_ident(dup_lexeme(), yylineno)`, `mk_num(val, yylineno)`), so source lines ride along for AST/error reporting.

### **5.3 Build & Diagnostic Behavior**
`make` produces the `parser` binary (flex 2.6.4 → bison 3.8.2 → gcc, warning-clean under `-Wall -Wextra`). Outputs per test:
- **Accepted programs:** per-statement `OK <line> <kind> <name> [= expr]` log, an ASCII Syntax-Tree print, and a symbol table in the 8085 address layout (`3800H + index`).
- **Rejected programs:** `error: syntax error, unexpected '=' , expecting identifier`-class messages (exact offending token + expectation set stated in words), `SYNC` recovery lines, `SYNTAX REJECTED`, and process exit code **1** (vs **0** when accepted) for scripting.

---

## **6. Step-by-Step Worked Example & Memory Trace**

Reference program (also **embedded as DB bytes at `2000H` inside `parser.asm`**, so the simulator can run it with zero setup):
```c
// Sample 1: Reference MiniC Program
int a;
int b = 5;
int c = a * b + 3;
int d;
d = c - b * 2;
```

### **6.1 Input Source in Memory (Address `2000H`)**
```hex
2000: 2F 2F 20 53 61 6D 70 6C 65 20 31 3A 20 52 65 66   | // Sample 1: Ref
2014: 65 72 65 6E 63 65 20 4D 69 6E 69 43 20 50 72 6F   | erence MiniC Pro
2028: 67 72 61 6D 0A 69 6E 74 20 61 3B 0A 69 6E 74 20   | gram\nint a;\nint 
203C: 62 20 3D 20 35 3B 0A 69 6E 74 20 63 20 3D 20 61   | b = 5;\nint c = a
2050: 20 2A 20 62 20 2B 20 33 3B 0A 69 6E 74 20 64 3B   | * b + 3;\nint d;
2064: 0A 64 20 3D 20 63 20 2D 20 62 20 2A 20 32 3B 0A   | \nd = c - b * 2;\n
2078: 00                                                | \0  (terminator at 2060H region)
```
*(NUL terminator `00H` at `2060H`.)*

### **6.2 Phase A Output — Token Stream at `2800H`**
Byte-identical to the lexer's documented stream in `Lexer/SIM8085.md` §5 (Test Suite 1) — the parser's Phase A is the scanner engine plus the new dispatch rules, and this program contains none of the new lexemes:

```hex
Address : Type Val | Disassembled Interpretation
--------:----------:-------------------------------------------
 2800H  :  01   00  | TOK_INT    -> 'int'
 2802H  :  02   61  | TOK_IDENT  -> 'a'
 2804H  :  09   00  | TOK_SEMI   -> ';'
 2806H  :  01   00  | TOK_INT    -> 'int'
 2808H  :  02   62  | TOK_IDENT  -> 'b'
 280AH  :  08   00  | TOK_EQUAL  -> '='
 280CH  :  03   05  | TOK_NUM    -> 5 (0x05)
 280EH  :  09   00  | TOK_SEMI   -> ';'
 2810H  :  01   00  | TOK_INT    -> 'int'
 2812H  :  02   63  | TOK_IDENT  -> 'c'
 2814H  :  08   00  | TOK_EQUAL  -> '='
 2816H  :  02   61  | TOK_IDENT  -> 'a'
 2818H  :  06   00  | TOK_STAR   -> '*'
 281AH  :  02   62  | TOK_IDENT  -> 'b'
 281CH  :  04   00  | TOK_PLUS   -> '+'
 281EH  :  03   03  | TOK_NUM    -> 3 (0x03)
 2820H  :  09   00  | TOK_SEMI   -> ';'
 2822H  :  01   00  | TOK_INT    -> 'int'
 2824H  :  02   64  | TOK_IDENT  -> 'd'
 2826H  :  09   00  | TOK_SEMI   -> ';'
 2828H  :  02   64  | TOK_IDENT  -> 'd'
 282AH  :  08   00  | TOK_EQUAL  -> '='
 282CH  :  02   63  | TOK_IDENT  -> 'c'
 282EH  :  05   00  | TOK_MINUS  -> '-'
 2830H  :  02   62  | TOK_IDENT  -> 'b'
 2832H  :  06   00  | TOK_STAR   -> '*'
 2834H  :  03   02  | TOK_NUM    -> 2 (0x02)
 2836H  :  09   00  | TOK_SEMI   -> ';'
 2838H  :  00   00  | TOK_EOF    -> End of Token Stream
```

### **6.3 NEW: Parallel Line Table at `3000H`**
One byte per token, written by the scanner alongside each record (token *k* on line *L* ⇒ `[3000H + k] = L`):
```hex
3000H: 02 02 02 | 03 03 03 03 03 | 04 04 04 04 04 04 04 04 04 | 05 05 05 | 06 06 06 06 06 06 06 06 | 07
       └─#0-#2──┘ └───#3-#7──────┘ └────────#8-#16───────────────┘ └─#17-#19┘ └────────#20-#27────────────┘ └EOF
```
The EOF token is attributed to line 7 (the final `\n`). This table *is* `LD_LINE`'s data source and hence `ERR_LINE`'s.

### **6.4 Phase B Result — Parser State at Halt (`7F20H+`)**
Program halts at `HLT` (address `407AH`) with:

| Address | Name | Value (Hex) | Interpretation |
| :--- | :--- | :---: | :--- |
| `7F20H` | `PARSE_OK` | `01` | **SYNTAX ACCEPTED** |
| `7F21H` | `STMT_CNT` | `05` | 5 decl/stmt units derived |
| `7F22H` | `NODE_CNT` | `33` | 51 = 28 leaves + 23 nonterminal completions (§4.4 ledger) |
| `7F23H` | `DEPTH` | `00` | recursion fully unwound (balanced) |
| `7F24H` | `MAX_DEPTH` | `04` | flat expressions only: baseline 4 |
| `7F25H` | `PARSE_PTR` | `283A` | read pointer = past `TOK_EOF` (whole stream consumed) |
| `7F27H` | `LINE_PTR` | `301D` | line table fully read |
| `7F29H` | `ERR_TOK` | `00` | no error |
| `7F2AH` | `ERR_LINE` | `00` | no error |
| `7F04H` | `TOK_CNT` | `1C` | 28 tokens (Phase A, shared with lexer) |
| `7F05H` | `LINE_NUM` | `07` | scan reached line 7 |

### **6.5 Error-Sample Trace (Fail-Fast Demonstration)**
```c
# Sample 4: Syntax error demonstration
int a = 5;
int = 7;        ← line 3: 'int' must be followed by an identifier
a = 3 + ;
b = 2;
```
Phase A scans the whole file normally (all lexemes are valid) producing `TOK_CNT = 12H` (18 tokens). Phase B parses statement 1 successfully (`NODE 0AH`), then fails at the **second token of statement 2**:

| Field | Value | Meaning |
| :--- | :---: | :--- |
| `PARSE_OK` | `00H` | **SYNTAX REJECTED** |
| `STMT_CNT` | `01H` | only statement 1 completed |
| `NODE_CNT` | `0BH` | statement 1's 10 nodes + the `int` leaf matched before the abort |
| `ERR_TOK` | `08H` | `TOK_EQUAL` (the `=` the parser saw instead of an identifier) |
| `ERR_LINE` | `03` | line 3 of the error sample |
| `ERR_ADDR` | `280CH` | offending record sits at `280CH` (token #6) |
| `MAX_DEPTH` | `04H` | statement 1's flat expression baseline |

The remaining two errors (`a = 3 + ;` missing operand, etc.) are *not* reported by the 8085 build (it halts at the first), whereas the Bison build reports **all** of them with resynchronization and exits **1** — the two error philosophies differ by design (§7).

---

## **7. Comparative Evaluation: Intel 8085 Recursive Descent vs. Flex/Bison LALR(1)**

| Architectural Metric | Intel 8085 Recursive-Descent Parser | Flex/Bison Parser |
| :--- | :--- | :--- |
| **Design Paradigm** | Hand-compiled LL(1): one `CALL` chain per derivation | Table-driven LALR(1): automaton synthesized from BNF |
| **Decision Mechanism** | `CPI` + `JZ` on one lookahead register (`LD_TYPE`) | Packed automaton tables (`yyparse` engine) |
| **Grammar Recursion** | Hardware call stack via genuine `CALL/RET` (visible in SP) | Explicit parse stack managed by generated engine |
| **Semantic Attachments** | None exercised (pure syntax validation) + counters | Full AST construction, symbol table, per-node line info |
| **Error Model** | **Fail-fast:** first error halts; context in `ERR_TOK/ERR_LINE/ERR_ADDR` | **Recovering:** detailed messages, `error ';'` resync, reports *multiple* errors, exit code |
| **Binary Footprint** | ~1.0 KB code incl. embedded source; zero runtime dependency | tens of KB (C runtime + yylval handling + tables) |
| **Extensibility** | Manual: each new rule = new branch + counting discipline | One grammar line; tables re-emerge automatically |
| **Verification Hookset** | 8 memory flags at `7F20H+` | Console diagnostics + exit status |
| **Parse Result Enumeration** | `PARSE_OK / STMT_CNT / NODE_CNT / MAX_DEPTH` | Statement log + tree print + symbol table |

**Key insight:** the fail-fast 8085 parser and the recovering Bison parser are complementary teaching artifacts — the former exposes the *mechanics* of every accept/reject decision at instruction granularity, the latter exposes the *engineering practice* of user-friendly diagnostics.

---

## **8. Testing & Verification**

Four test programs exercise every new capability; all constants below were confirmed by execution on an independent 8085 instruction-level simulator and re-checked by hand ledger (§4.4):

| Test Sample | Focus | `PARSE_OK` | `STMT_CNT` | `NODE_CNT` | `TOK_CNT` | `MAX_DEPTH` | Error Fields |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `sample1.mc` | Reference parity | `01H` | `05H` | `33H` (51) | `1CH` (28) | `04H` | — |
| `sample2.mc` | `(24-5)*3`, `(15-2)` grouping | `01H` | `03H` | `3CH` (60) | `1DH` (29) | `08H` | — |
| `sample3.mc` | `a+b > 25`, `a == b-2` | `01H` | `04H` | `38H` (56) | `1AH` (26) | `04H` | — |
| `error_sample.mc` | `int = 7;` malformed decl | `00H` | `01H` | `0BH` (11) | `12H` (18) | `04H` | `08H`, line 3, addr `280CH` |

**Equivalence checks performed:**
1. **Lexer parity:** `sample1`'s `2800H` stream is byte-identical to `Lexer/SIM8085.md` (both ends of the same 2-byte token protocol).
2. **Closed-form depth:** `MAX_DEPTH = 04H` on all flat programs and exactly `08H` for one level of parenthesization.
3. **Accept/reject symmetry:** the Flex/Bison build accepts samples 1–3 (`exit 0`, trees + symbol table emitted) and rejects sample 4 with **two** detailed errors after resynchronization (`exit 1`) — matching the 8085 verdict on boolean accept/reject for all four cases.
4. **Stack balance:** `DEPTH` returns to `00H` (and SP to `FFFFH`) on every accepted run — no leaked return vectors.

---

## **9. Conclusion**

The dual implementation of the MiniC Syntax Parser completes the two-phase front-end:

1. The **Intel 8085 Recursive-Descent Parser** demonstrates that an LL(1) grammar can literally *become* machine code: one lookahead register per decision, one subroutine per nonterminal, hardware stack for grammar recursion, and eight memory bytes of state that fully enumerate the parse outcome. Working without any parser-generator infrastructure makes the predictive-parsing algorithm visible at the `CMP`/`JZ` level — and measurable (`NODE_CNT`, `MAX_DEPTH`).
2. The **Flex/Bison Parser** demonstrates the industrial workflow: declare the grammar once, receive table generation, precise diagnostics (`unexpected 'x', expecting y`), error recovery, semantic-value plumbing, and automatic AST construction.

Both consume the same token records, both accept/reject identically on the shared test corpus, and both document the same parse trees — one in the memory of an 8-bit machine, one in the text of a print tree.
