# Artificial Intelligence

Lab assignments, group assignments, lecture notes, and a course project for
**Artificial Intelligence** (Semester 5).

## Labs

| Folder | Topic | Main files |
| :--- | :--- | :--- |
| [`lab1/`](./lab1) | Uninformed search — BFS and DFS | `BFS.ipynb`, `DFS.ipynb` |
| [`Lab-2/`](./Lab-2) | Informed search — A* and greedy best-first | `A__search.ipynb`, `solution.ipynb` |
| [`lab-3/`](./lab-3) | Adversarial search — minimax and alpha-beta pruning | `Minimax and alpha beta.ipynb`, `Volcano_game.ipynb` |
| [`lab-4/`](./lab-4) | Local search and genetic algorithms (4-city TSP) | Hill-climbing and GA notebooks |
| [`lab-5/`](./lab-5) | Constraint satisfaction — 8 queens | `8_Queens_CSP.ipynb` |
| [`lab-6/`](./lab-6) | CSP solvers — map colouring, DFS-backtracking vs min-conflicts | Python package + report |
| [`lab-7/`](./lab-7) | Prolog — family and weather knowledge bases | `weather.pl`, `greek_philosopher.pl` |
| [`lab-8/`](./lab-8) | Prolog — philosophers and scholars | `philosopher_scholars.pl` |
| [`lab-9/`](./lab-9) | Automated planning with PDDL | Domain, problem, plan, and report |

## Group assignments

- [`Group_assignement/`](./Group_assignement) — GA-1, with iteration and final versions.
- [`Group_assignment_2/ai_ga2/`](./Group_assignment_2/ai_ga2) — GA-2: Bayesian networks,
  PDDL planning, and a Prolog proof. The PDFs and source are included.

## Project

[`Project/`](./Project) contains **Monopoly AI**, a browser game with an
expectiminimax-style decision engine, a Three.js board, a 2D board, and a decision-tree
visualizer. See [`Project/README.md`](./Project/README.md) for the algorithm and setup.

```bash
cd Project
npm install
npm run dev      # development server
npm test         # search-depth tests
node test_sim.js # headless game and tournament demo
```

## Revision material

- [`AI_LAB_EXAM_MASTER_PREPARATION_GUIDE.md`](./AI_LAB_EXAM_MASTER_PREPARATION_GUIDE.md) —
  pseudocode, exam hotspots, and MCQ traps for Labs 1–9.
- [`THEORY_LOGIC_PLANNING_AND_MOCK_EXAM.md`](./THEORY_LOGIC_PLANNING_AND_MOCK_EXAM.md) —
  theory, logic, planning, and a mock exam.
- [`lecture/`](./lecture) — lecture slides and reference PDFs.
