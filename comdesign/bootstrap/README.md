# MiniC+ Bootstrap Compiler

Builds on the baseline MiniC scanner (`../Lexer/lexer.l`, token codes `00H`–`09H`) and parser (`../parser/parser.l`, `../parser/parser.y`, token codes `0AH`–`0DH`) to provide a full multi-stage compiler and runtime that **type-checks, optimizes, executes, and emits native C99 / 8085 machine code**.

## Bootstrapping Architecture (T-Diagram)

```text
  Stage 0 (Host)                 Stage 1 (MiniC+ Compiler)            Stage 2 (Compiled Output)
┌──────────────────┐           ┌──────────────────────────────┐     ┌──────────────────────────┐
│ Flex + Bison     │           │ bootstrap.l + bootstrap.y    │     │ Standalone C99 (.c)      │
│ + GCC (C99)      │ ─builds─▶ │ + sema.c (types + folding)   │ ──▶ │ compiled by GCC → binary │
│                  │           │ + ir_vm.c (TAC IR + VM)      │     │                          │
└──────────────────┘           │ + codegen.c (C99 & 8085)     │     │ (Differential check:     │
                               └──────────────────────────────┘     │  TAC VM == GCC stdout)   │
                                                                    └──────────────────────────┘
```

## Language Extensions Over `parser/`

1. **New Types & Literals (`double`, `bool`)**:
   - `double` (`0EH`): IEEE-754 64-bit floating-point variables and literals (`3.14`, `.5`, `1e-9`).
   - `bool` (`14H`): `true` (`15H`) and `false` (`16H`) literals.
   - Automatic numeric widening (`int` $\to$ `double`) with explicit `N_CAST` AST nodes, plus narrowing diagnostics (`double` $\to$ `int`).
2. **Output Statement (`print`)**:
   - `print(arg1, arg2, ...);` accepts string labels (`"area ="`) and typed expressions (`int`, `double`, `bool`).
3. **Control Flow & Scoping (`if`, `else`, `while`, `{ ... }`)**:
   - Nested lexical block scopes with unique symbol IDs.
   - Full relational (`<`, `<=`, `>`, `>=`, `==`, `!=`), logical (`&&`, `||`, `!` with short-circuit TAC lowering), modulo (`%`), and unary (`+`, `-`, `!`) operators.
4. **Optimization & Verification**:
   - Compile-time **constant folding** (toggleable via `--no-opt`).
   - **Three-Address Code (TAC)** IR executed directly by an integrated stack/temp VM (`ir_vm.c`).
   - **C99 emitter** (`--emit-c`) and **8085 compatibility emitter** (`--dump-8085`).

## Build & Verify

```bash
make
make run         # Runs built-in MiniC+ demo with tokens, AST, TAC IR, symbol table, output
make test        # Runs C99 differential tests AND Intel 8085 assembly simulator verification
```

## Intel 8085 Self-Hosted Assembly (`bootstrap.asm`)

Alongside the Flex/Bison/C99 compiler, `bootstrap.asm` implements the MiniC+ bootstrap compiler and a **16-bit Q8.8 fixed-point runtime** directly in Intel 8085 assembly (verified via `verify_8085.py` and ready for [Sim8085](SIM8085.md)):
- **New keywords in 8085**: `double` (`0EH`), floating-point literals (`0FH`), `print(...)` (`10H` -> ASCII output at `3A00H`), `if`/`else` (`11H`/`12H`), `while` (`13H`), `<` (`17H`), `{`/`}` (`1FH`/`20H`), unary `-`.
- **Single-pass backpatching** for `if`/`else` and `while` jumps directly in generated 8085 machine code (`2800H+`).
- **Typed Symbol Table** at `3000H` and live Q8.8 variable storage at `3800H`.
