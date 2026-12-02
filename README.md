# Semester 5 Labs & Coursework — IIT Bhilai

Coursework for Semester 5 of the B.Tech Computer Science and Engineering programme at
IIT Bhilai. This repository collects lab assignments, projects, notes, and exam-preparation
material for five courses.

## Courses

| Course | Directory | What is inside |
| :--- | :--- | :--- |
| **Artificial Intelligence** | [`ai/`](./ai) | BFS/DFS, A*, minimax/alpha-beta, CSP, genetic algorithms, Prolog, PDDL, and a Monopoly AI project |
| **Compiler Design** | [`comdesign/`](./comdesign) | MiniC lexer and parser (Flex/Bison + Intel 8085 assembly), a MiniC bootstrap compiler, and a SQL query compiler/optimizer |
| **Database Management Systems** | [`dbms/`](./dbms) | SQL labs, transactions, ER design, heap files, B+ trees, a buffer pool, and a DB-backed CLI application |
| **Natural Language Processing** | [`nlp/`](./nlp) | 13 labs plus instruction tuning/LoRA, two group assignments, and the RouterGuard MoE-compression project |
| **Operating Systems** | [`os/`](./os) | IPC, scheduling, synchronization, file systems, xv6 modifications, and a full lab-exam preparation kit |

## Repository layout

```text
.
├── ai/                  # Artificial Intelligence
│   ├── lab1/ … lab-9/   # Lab assignments (notebooks, Python, Prolog, PDDL)
│   ├── Group_assignement/
│   ├── Group_assignment_2/
│   ├── Project/         # Monopoly AI (Three.js + expectiminimax)
│   ├── lecture/
│   └── AI_LAB_EXAM_MASTER_PREPARATION_GUIDE.md
├── comdesign/           # Compiler Design
│   ├── Lexer/           # MiniC lexer: Flex and 8085 assembly
│   ├── parser/          # MiniC parser: Flex/Bison and 8085 assembly
│   ├── bootstrap/       # MiniC+ bootstrap compiler and reports
│   ├── Bootstrapping/   # Earlier bootstrapping report and telemetry
│   ├── project/         # SQL Query Compiler and Optimizer
│   └── lecture/
├── dbms/                # Database Management Systems
│   ├── lab1/ … lab9/    # SQL, storage, B+ tree, buffer-pool labs
│   ├── lecture/
│   ├── exam-kit/
│   ├── exam-revision/
│   └── app.py
├── nlp/                 # Natural Language Processing
│   ├── lab-1/ … lab13/  # Lab assignments
│   ├── Group Assignment 1/
│   ├── Group_assignment_2/
│   ├── NLP_SUBMISSION/  # Earlier GA-1 submission snapshot
│   ├── project/         # RouterGuard: post-training MoE compression
│   ├── lectures/
│   └── lab-exam-prep/
└── os/                  # Operating Systems
    ├── lab-3/ … lab12/  # Current lab assignments
    ├── labs-not-in-exam/ # Older labs kept for reference
    ├── simplified_labs/ # Standalone rewrites of Labs 1–6
    ├── xv6/             # xv6-riscv changes
    ├── notes/
    └── exam-kit/
```

## Highlights

### Monopoly AI — [`ai/Project/`](./ai/Project)

A Monopoly-style game with a Three.js board, a 2D mode, an interactive decision tree,
Human-vs-AI and AI-vs-AI play, and an expectiminimax-style search engine.

```bash
cd ai/Project
npm install
npm run dev
```

### SQL Query Compiler and Optimizer — [`comdesign/project/`](./comdesign/project)

Four frontends (SQL, visual builder, controlled natural language, and an Elastic-style DSL)
compile into one relational-algebra plan, which is optimized and executed against fixtures,
SQLite, or a Rust storage engine. A React console exposes every pipeline stage.

```bash
cd comdesign/project
uv venv && uv pip install -r requirements.txt
uv run pytest
uv run python cli.py "SELECT name FROM student WHERE marks > 80;"
```

### RouterGuard — [`nlp/project/routerguard/`](./nlp/project/routerguard)

Post-training compression for sparse Mixture-of-Experts language models: post-hoc router
load balancing plus redundancy-aware expert pruning, evaluated on OLMoE.

### MiniC bootstrap compiler — [`comdesign/bootstrap/`](./comdesign/bootstrap)

A MiniC+ compiler with semantic analysis, constant folding, a TAC interpreter, and C99/8085
code generation, plus an Intel 8085 assembly implementation verified with Sim8085.

## Working with this repository

The repository intentionally tracks source, notebooks, reports, and notes. Generated files
and large binaries are ignored — virtual environments, `node_modules`, build output, trained
weights, datasets, archives, databases, and core dumps. See [`.gitignore`](./.gitignore).

After cloning, install dependencies per project:

- **Python projects:** use a local virtual environment (`uv venv` or `python -m venv .venv`).
- **Frontend projects:** run `npm install` inside the relevant project directory.
- **C labs:** compile with `gcc -std=gnu11 -Wall -Wextra` and `-pthread` where needed.

Some notebooks reference datasets or model checkpoints that are not committed because of
their size. The corresponding lab README or notebook states where to download them.

## Course-specific documentation

- [Artificial Intelligence](./ai/README.md)
- [Compiler Design](./comdesign/README.md)
- [Database Management Systems](./dbms/README.md)
- [Natural Language Processing](./nlp/README.md)
- [Operating Systems](./os/README.md)

## Academic note

This repository is a personal record of coursework completed at IIT Bhilai. Lab solutions
are shared for reference and revision. If you are taking one of these courses, follow your
instructor's collaboration and academic-integrity policy.
