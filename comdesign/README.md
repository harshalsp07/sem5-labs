# Compiler Design

Compiler Design lab work and projects: a MiniC front end implemented twice (Flex/Bison and
Intel 8085 assembly), a MiniC bootstrap compiler, and a SQL query compiler/optimizer.

## Components

| Folder | What it contains |
| :--- | :--- |
| [`Lexer/`](./Lexer) | MiniC lexical analyser in Flex (`lexer.l`) and 8085 assembly (`lexer.asm`), plus the evaluation report |
| [`parser/`](./parser) | MiniC parser in Flex/Bison (`parser.l`, `parser.y`) and 8085 assembly, plus the report and table-parser guide |
| [`bootstrap/`](./bootstrap) | MiniC+ bootstrap compiler: Flex/Bison front end, semantic analysis, constant folding, TAC IR/VM, C99 and 8085 code generation, tests, and report |
| [`Bootstrapping/`](./Bootstrapping) | Earlier bootstrapping report, 8085 compiler assembly, telemetry, and verification script |
| [`project/`](./project) | **SQL Query Compiler and Optimizer** — four frontends, one optimizer, three storage backends, React console |
| [`lecture/`](./lecture) | Parsing lecture notes (LL(1), LR(0), SLR, LALR, conflicts) |
| [`REPORT.md`](./REPORT.md) | Lexical-analysis evaluation report |

## Build the compiler labs

The Flex/Bison labs use `make`:

```bash
cd Lexer
make
./lex sample1.mc

cd ../parser
make
./parser sample1.mc
```

The bootstrap compiler has its own demo and verification targets:

```bash
cd bootstrap
make          # build
make run      # tokens, AST, TAC IR, symbol table, output
make test     # C99 differential tests + 8085 simulator checks
```

## SQL compiler project

See [`project/README.md`](./project/README.md) for the full architecture, CLI examples, web
console, and test matrix. Quick start:

```bash
cd project
uv venv
uv pip install -r requirements.txt
uv run pytest
uv run python cli.py "SELECT name FROM student WHERE marks > 80;"
```

The project uses the Rust storage engine in [`project/key-vault/`](./project/key-vault) for
the `kb_db` backend. Its upstream is
[`Kanadb30/key-vault`](https://github.com/Kanadb30/key-vault); the source is vendored here so
the project remains buildable from a single clone.

## Notes

- Generated lexer/parser sources, object files, and compiled binaries are ignored.
- Reports are checked in as PDFs; LaTeX sources are included where available.
