# AI Lab Exam Master Preparation Guide: Pseudocodes, Questions & MCQ Cheatsheet

> **Exam Focus**: Written / Physical Lab Exam (MCQs, Algorithm Tracing, Write Pseudocode, Complete the Pseudocode).  
> **Course Scope**: Lab 1 through Lab 9 + High-Yield Assignment Highlights (IIT Bhilai AI Lab).

---

## Master Quick-Reference Summary Table

| Lab | Core Topic | Primary Problem / Question Asked | Key Data Structure | Core Algorithm / Heuristic | Time Complexity | Space Complexity | Optimality & Completeness |
|---|---|---|---|---|---|---|---|
| **Lab 1** | Uninformed Search | Graph Traversal (Input graph, print order) | FIFO Queue / LIFO Stack | BFS & DFS | $O(V + E)$ | BFS: $O(V)$ / DFS: $O(V)$ | BFS: Optimal (unweighted), Complete. DFS: Neither. |
| **Lab 2** | Informed Search | Romania Map (Arad $\to$ Bucharest, 418 km), Inadmissible heuristic, GBFS vs A* | Min-Heap (Priority Queue) | A* ($f = g + h$), Greedy BFS ($f = h$) | $O(b^d)$ (worst case $O(b^m)$) | $O(b^d)$ (keeps all nodes in memory) | A*: Optimal if $h$ is admissible ($h \le h^*$). GBFS: Not optimal, incomplete if cycles. |
| **Lab 3** | Adversarial Search | Volcano Countdown ($N \in [1, 30]$, remove 1, 2, or 3 to hit 0) | Recursion Tree (Call Stack) | Minimax & Alpha-Beta Pruning ($\alpha \ge \beta$ cutoff) | Minimax: $O(b^m)$<br>Alpha-Beta: $O(b^{m/2})$ best | $O(m)$ (linear in depth) | Optimal against optimal opponent. Complete for finite trees. |
| **Lab 4** | Local Search & GA | 4-City Delivery Route (TSP: A $\to$ B, C, D $\to$ A, min cost) | Permutation array, Population list | Normal HC, Random-Restart HC, Genetic Algorithm (OX Crossover) | HC: $O(\text{steps} \cdot \binom{n}{2})$<br>GA: $O(G \cdot P \cdot n)$ | $O(n)$ (HC) / $O(P \cdot n)$ (GA) | HC: Not complete/optimal (gets stuck in local optima). Random Restart: Complete as $R \to \infty$. |
| **Lab 5** | CSP: Backtracking & AC-3 | 8-Queens CSP ($Q_1 \dots Q_8$, rows $1 \dots 8$, no shared row/diagonal) | Variable-Domain Map, Arc Queue | Plain Backtracking, MRV + LCV, AC-3 Arc Consistency | $O(d^n)$ worst case ($8^8$) | $O(n)$ | Complete for finite domains. MRV+LCV+AC-3 drastically reduces search steps. |
| **Lab 6** | CSP: Map Coloring & Min-Conflicts | 3-Coloring Map ($R, G, B$, adjacent nodes different) | Adjacency List, Domain Map | DFS-Backtracking with Forward Checking vs Min-Conflicts Local Search | Backtrack: $O(d^n)$<br>Min-Conflicts: $O(k \cdot n)$ | $O(n \cdot d)$ (FC)<br>$O(n)$ (Min-Conflicts) | Backtracking: Complete. Min-Conflicts: Incomplete (can get stuck in local minima, but fast). |
| **Lab 7** | Logic & Prolog Basics | Greek Philosopher (Socrates) & Weather Knowledge Base | Prolog Predicate / Clause Lists | 8-Step First-Order Logic (FOL) $\to$ CNF $\to$ Resolution Refutation | Exponential in worst case | Linear in proof depth | Sound and refutation complete. |
| **Lab 8** | Advanced FOL Resolution | Philosopher & Scholars Problem (Aristotle is knowledgeable) | Clause Sets, Unification bindings | Resolution Refutation deriving Empty Clause ($\Box$) | Exponential in worst case | Linear in resolvent clauses | Derives contradiction $\Box \implies$ original goal proved. |
| **Lab 9** | Classical Planning | Campus Cleaning Robot (Classroom $\leftrightarrow$ Cafeteria $\leftrightarrow$ Dustbin) | STRIPS State Sets, Action Schemas | PDDL Domain & Problem (Preconditions, Add/Delete lists) | PSPACE-complete | Dependent on planner (A*, GBFS) | Depends on planner search engine (A* with admissible heuristic is optimal). |

---

# Lab 1: Uninformed Graph Search — BFS & DFS

### 1. Tutorial Question Summary
- **Input**: Undirected/directed graph represented as an adjacency list, starting node $S$.
- **Task**: 
  1. Implement **Breadth-First Search (BFS)** to traverse and print nodes level-by-level.
  2. Implement **Depth-First Search (DFS)** to traverse and print nodes going deep along each branch.
  3. Maintain a `visited` set to prevent infinite loops in cyclic graphs.

---

### 2. Core Pseudocodes

#### (A) Breadth-First Search (BFS)
```python
def BFS(graph, start_node):
    visited = set()
    queue = deque([start_node])          # FIFO Queue
    visited.add(start_node)              # Mark visited on enqueue!

    while queue:
        current = queue.popleft()        # Dequeue front node
        print(current)                   # Process / visit node

        for neighbor in graph[current]:
            if neighbor not in visited:
                visited.add(neighbor)    # Mark visited immediately
                queue.append(neighbor)   # Enqueue neighbor
```

#### (B) Depth-First Search (DFS — Recursive)
```python
def DFS_recursive(graph, current, visited):
    visited.add(current)                 # Mark current as visited
    print(current)                       # Process node

    for neighbor in graph[current]:
        if neighbor not in visited:
            DFS_recursive(graph, neighbor, visited)
```

#### (C) Depth-First Search (DFS — Iterative using LIFO Stack)
```python
def DFS_iterative(graph, start_node):
    visited = set()
    stack = [start_node]                 # LIFO Stack

    while stack:
        current = stack.pop()            # Pop top of stack
        if current not in visited:
            visited.add(current)
            print(current)

            # Push unvisited neighbors (reverse order if left-to-right order needed)
            for neighbor in reversed(graph[current]):
                if neighbor not in visited:
                    stack.append(neighbor)
```

---

### 3. "Complete the Pseudocode" Exam Hotspots
```python
# SPOT 1: Data structure choice
BFS -> queue = deque([start])    |   DFS -> stack = [start]

# SPOT 2: Extracting next element
BFS -> current = queue.popleft() |   DFS -> current = stack.pop()

# SPOT 3: Neighbor addition
BFS -> if neighbor not in visited:
           visited.add(neighbor)
           queue.append(neighbor)

# SPOT 4: Path reconstruction tracking
parent[neighbor] = current
```

---

### 4. Written & MCQ Exam Traps
1. **BFS vs DFS Frontier Data Structure**: BFS uses a **FIFO queue**; DFS uses a **LIFO stack**.
2. **When to mark visited in BFS**: In graph search BFS, mark a node visited **at the time of enqueueing**, NOT when dequeuing. Marking on dequeue causes multiple redundant entries of the same node in the queue, exploding memory.
3. **Optimality**: BFS is **optimal** for finding the shortest path (fewest edges) in **unweighted graphs**. DFS is **not optimal** and may find an arbitrarily long path.
4. **Memory Comparison**:
   - BFS stores the entire current frontier level: Space = $O(b^d)$ (Exponential, memory bottleneck).
   - DFS stores only the current active path: Space = $O(b \cdot m)$ (Linear in maximum depth $m$).

---

# Lab 2: Informed Search — A* & Greedy Best-First Search

### 1. Tutorial Question Summary
- **Domain**: Romania Map with straight-line heuristic distances $h(n)$ to Bucharest.
- **Task 1 (A* Baseline)**: Find the shortest path from Arad to Bucharest.
  - Expected Path: `Arad -> Sibiu -> Rimnicu Vilcea -> Pitesti -> Bucharest`. Total Cost = **418 km**.
- **Task 2 (Admissible vs Inadmissible)**: Create a scenario where A* returns a **suboptimal path** by inflating heuristic values ($h(n) > h^*(n)$).
  - *Example*: Overestimating $h(\text{Rimnicu Vilcea})$ causes A* to pick `Arad -> Sibiu -> Fagaras -> Bucharest` (Cost = 450 km).
- **Task 3 (Greedy Best-First Search)**: Modify A* to evaluate using only $f(n) = h(n)$.
  - *Complete scenario*: Finds a path (e.g. Timisoara $\to$ Bucharest).
  - *Incomplete scenario*: Graph with cycles and no visited/closed set, or misleading heuristic leading into an infinite loop / dead-end.

---

### 2. Core Mathematical Formulations
- **A* Evaluation Function**:
  $$f(n) = g(n) + h(n)$$
  - $g(n)$: Actual path cost from start node to node $n$.
  - $h(n)$: Estimated heuristic cost from $n$ to the goal.
- **Greedy Best-First Search (GBFS)**:
  $$f(n) = h(n)$$
- **Admissibility Condition (Tree & Graph Search)**:
  $$0 \le h(n) \le h^*(n) \quad \forall n$$
  Heuristic never overestimates the true cost to reach the goal.
- **Consistency / Monotonicity Condition (Graph Search)**:
  $$h(n) \le c(n, a, n') + h(n') \quad \text{(Triangle Inequality)}$$
  Ensures $f(n)$ is monotonically non-decreasing along any path.

---

### 3. Core Pseudocodes

#### (A) A* Search Algorithm
```python
import heapq

def astar_search(graph, start, goal, h_table):
    # Priority Queue stores: (f_score, g_score, current_node, path)
    frontier = []
    heapq.heappush(frontier, (h_table[start], 0, start, [start]))
    
    visited = set()                      # Closed list

    while frontier:
        f, g, current, path = heapq.heappop(frontier)

        # Goal test upon popping (NOT upon generating!)
        if current == goal:
            return path, g

        if current in visited:
            continue
        visited.add(current)

        for neighbor, edge_cost in graph[current].items():
            if neighbor not in visited:
                new_g = g + edge_cost
                new_f = new_g + h_table[neighbor]
                new_path = path + [neighbor]
                heapq.heappush(frontier, (new_f, new_g, neighbor, new_path))

    return None, float('inf')            # Path not found
```

#### (B) Greedy Best-First Search (GBFS)
```python
def greedy_best_first_search(graph, start, goal, h_table):
    # Frontier ordered ONLY by h(n)
    frontier = []
    heapq.heappush(frontier, (h_table[start], start, [start]))
    visited = set()

    while frontier:
        h, current, path = heapq.heappop(frontier)

        if current == goal:
            return path

        if current in visited:
            continue
        visited.add(current)

        for neighbor in graph[current]:
            if neighbor not in visited:
                heapq.heappush(frontier, (h_table[neighbor], neighbor, path + [neighbor]))

    return None
```

---

### 4. "Complete the Pseudocode" Exam Hotspots
```python
# SPOT 1: A* priority evaluation
new_g = g + edge_cost
new_f = new_g + h_table[neighbor]
heapq.heappush(frontier, (new_f, new_g, neighbor, path + [neighbor]))

# SPOT 2: Greedy BFS priority evaluation
heapq.heappush(frontier, (h_table[neighbor], neighbor, path + [neighbor]))

# SPOT 3: Goal condition position
# In A*, goal check MUST happen when node is POPPED from PQ, not when inserted!
current = heapq.heappop(frontier)
if current == goal:
    return path, g
```

---

### 5. Written & MCQ Exam Traps
1. **Why must the goal check be on POP for A*?**  
   A goal node might be generated along a suboptimal path with a high $f$-cost. Only when it is popped is it guaranteed that no other node in the frontier has a lower $f$-cost.
2. **What happens if $h(n) = 0$ everywhere?**  
   $f(n) = g(n) + 0 = g(n)$. A* becomes **Dijkstra's Algorithm (Uniform Cost Search)**.
3. **What happens if $h(n)$ is inadmissible ($h(n) > h^*(n)$)?**  
   The optimal path's $f$-score gets falsely inflated, causing A* to explore and terminate on an inferior path first $\implies$ **Optimality is lost**.
4. **Why is Greedy BFS incomplete in graph search without a visited set?**  
   It can get trapped in infinite loops between two nodes that have low heuristic values but no path to the goal.

---

# Lab 3: Adversarial Search — Minimax & Alpha-Beta Pruning

### 1. Tutorial Question Summary
- **Problem Statement: Volcano Countdown Game**
  - Initial countdown integer $N$ ($1 \le N \le 30$).
  - Two players: **MAX** plays first, then **MIN** alternates.
  - Legal moves: On each turn, remove **1, 2, or 3** units.
  - Terminal condition: The player who reduces $N$ to **0** wins!
    - Utility: $+1$ if MAX wins (MIN faced with 0), $-1$ if MIN wins (MAX faced with 0).
  - Move exploration order: strictly $1 \to 2 \to 3$.
  - Tie-breaking: choose the **smallest move**.
  - Output required: Optimal Value ($+1$ or $-1$), Best Move, and **Alpha-Beta terminal states evaluated**.
- **Mathematical Winning Strategy**:
  - $N \pmod 4 \ne 0 \implies$ Position is a **forced win for MAX**. Optimal move is $N \pmod 4$.
  - $N \pmod 4 == 0 \implies$ Position is a **forced win for MIN**. Any move leaves a winning state for MIN. (MAX picks move 1 by tie-breaker).

---

### 2. Core Mathematical Formulations
- **Minimax Value**:
  $$V(s) = \begin{cases} 
  \text{Utility}(s) & \text{if } \text{Terminal}(s) \\
  \max_{a \in \text{Actions}(s)} V(\text{Result}(s, a)) & \text{if Player}(s) = \text{MAX} \\
  \min_{a \in \text{Actions}(s)} V(\text{Result}(s, a)) & \text{if Player}(s) = \text{MIN}
  \end{cases}$$
- **Alpha-Beta Cutoff Conditions**:
  - $\alpha$: Best already explored option along the path to the root for **MAX** (lower bound, starts at $-\infty$).
  - $\beta$: Best already explored option along the path to the root for **MIN** (upper bound, starts at $+\infty$).
  - **Pruning occurs when**:
    $$\alpha \ge \beta \quad (\text{or } \beta \le \alpha)$$

---

### 3. Core Pseudocodes

#### (A) Minimax Algorithm (Volcano Game)
```python
def minimax(state, is_maximizing):
    # Terminal check
    if state == 0:
        # If it is MAX's turn at 0, MIN just made the winning move -> -1
        # If it is MIN's turn at 0, MAX just made the winning move -> +1
        return -1 if is_maximizing else 1

    if is_maximizing:
        max_val = float('-inf')
        for move in [1, 2, 3]:
            if state - move >= 0:
                val = minimax(state - move, False)
                max_val = max(max_val, val)
        return max_val
    else:
        min_val = float('inf')
        for move in [1, 2, 3]:
            if state - move >= 0:
                val = minimax(state - move, True)
                min_val = min(min_val, val)
        return min_val
```

#### (B) Alpha-Beta Pruning with Terminal State Counter
```python
terminal_eval_count = 0

def alpha_beta(state, is_maximizing, alpha, beta):
    global terminal_eval_count

    # Terminal check
    if state == 0:
        terminal_eval_count += 1
        return -1 if is_maximizing else 1

    if is_maximizing:
        value = float('-inf')
        for move in [1, 2, 3]:
            if state - move >= 0:
                value = max(value, alpha_beta(state - move, False, alpha, beta))
                alpha = max(alpha, value)
                if beta <= alpha:        # Beta cutoff (prune MIN's ancestor branch)
                    break
        return value
    else:
        value = float('inf')
        for move in [1, 2, 3]:
            if state - move >= 0:
                value = min(value, alpha_beta(state - move, True, alpha, beta))
                beta = min(beta, value)
                if beta <= alpha:        # Alpha cutoff (prune MAX's ancestor branch)
                    break
        return value
```

#### (C) Root Decision: Finding the Best Move
```python
def find_best_move(N):
    best_move = None
    best_val = float('-inf')
    alpha = float('-inf')
    beta = float('inf')

    for move in [1, 2, 3]:
        if N - move >= 0:
            val = alpha_beta(N - move, False, alpha, beta)
            if val > best_val:           # Strictly greater preserves smallest move on tie
                best_val = val
                best_move = move
            alpha = max(alpha, best_val)

    return best_val, best_move
```

---

### 4. "Complete the Pseudocode" Exam Hotspots
```python
# SPOT 1: Terminal evaluation in Volcano Game
if state == 0:
    return -1 if is_maximizing else 1

# SPOT 2: Alpha and Beta updates
In MAX:  alpha = max(alpha, value)
In MIN:  beta  = min(beta, value)

# SPOT 3: Pruning condition
if beta <= alpha:
    break                                # Cut off remaining siblings
```

---

### 5. Written & MCQ Exam Traps
1. **Does Alpha-Beta pruning change the minimax value?**  
   **No!** Alpha-Beta returns the **exact same value** as standard Minimax; it only prunes branches that cannot influence the final decision.
2. **Time Complexity**:
   - Standard Minimax: $O(b^m)$
   - Alpha-Beta (Best-case with optimal move ordering): $O(b^{m/2})$ $\implies$ doubles the searchable depth!
   - Alpha-Beta (Worst-case with worst move ordering): $O(b^m)$
3. **Space Complexity**: Both use $O(m)$ auxiliary stack space.

---

# Lab 4: Local Search & Genetic Algorithms — 4-City Route (TSP)

### 1. Tutorial Question Summary
- **Problem Statement**: Delivery route starting and ending at city **A**, visiting **B, C, D** exactly once.
- **Cost Matrix**:
  | From / To | A | B | C | D |
  |---|---|---|---|---|
  | **A** | 0 | 12 | 18 | 10 |
  | **B** | 12 | 0 | 20 | 15 |
  | **C** | 18 | 20 | 0 | 25 |
  | **D** | 10 | 15 | 25 | 0 |
- **Sample Route Cost**: `A -> B -> C -> D -> A` = $12 + 20 + 25 + 10 = 67$.
- **Algorithms Implemented**:
  1. **Normal Hill Climbing**: Steepest-ascent using pairwise swap neighbor generation.
  2. **Random-Restart Hill Climbing**: Multiple runs with randomly shuffled initial routes to escape local minima.
  3. **Genetic Algorithm (GA)**: Chromosome representation, Fitness evaluation, Tournament selection, Order Crossover (OX), Swap mutation.

---

### 2. Core Pseudocodes

#### (A) Normal Hill Climbing
```python
def route_cost(route, cost_matrix):
    full = ['A'] + route + ['A']
    return sum(cost_matrix[full[i]][full[i+1]] for i in range(len(full)-1))

def get_neighbors(route):
    neighbors = []
    # Generate all pairwise swaps (2-opt neighbor operator)
    for i in range(len(route)):
        for j in range(i + 1, len(route)):
            nbr = route.copy()
            nbr[i], nbr[j] = nbr[j], nbr[i]
            neighbors.append(nbr)
    return neighbors

def normal_hill_climbing(start_route, cost_matrix):
    current = start_route.copy()
    while True:
        neighbors = get_neighbors(current)
        best_neighbor = min(neighbors, key=lambda r: route_cost(r, cost_matrix))

        # Strict improvement condition (minimization)
        if route_cost(best_neighbor, cost_matrix) >= route_cost(current, cost_matrix):
            break                        # Local minimum reached
        current = best_neighbor

    return current, route_cost(current, cost_matrix)
```

#### (B) Random-Restart Hill Climbing
```python
import random

def random_restart_hill_climbing(cities, cost_matrix, num_restarts):
    global_best_route = None
    global_min_cost = float('inf')

    for _ in range(num_restarts):
        start = cities.copy()
        random.shuffle(start)
        sol_route, sol_cost = normal_hill_climbing(start, cost_matrix)

        if sol_cost < global_min_cost:
            global_min_cost = sol_cost
            global_best_route = sol_route

    return global_best_route, global_min_cost
```

#### (C) Genetic Algorithm (Tournament Selection, Order Crossover, Mutation)
```python
# 1. Tournament Selection
def tournament_selection(population, cost_matrix, k=2):
    selected = random.sample(population, k)
    selected.sort(key=lambda r: route_cost(r, cost_matrix))
    return selected[0]

# 2. Order Crossover (OX) for Permutations
def order_crossover(parent1, parent2):
    size = len(parent1)
    start, end = sorted(random.sample(range(size), 2))
    
    child = [None] * size
    # Copy slice from Parent 1
    child[start:end+1] = parent1[start:end+1]
    
    # Fill remaining from Parent 2 preserving order
    fill_genes = [gene for gene in parent2 if gene not in child]
    idx = 0
    for i in range(size):
        if child[i] is None:
            child[i] = fill_genes[idx]
            idx += 1
    return child

# 3. Swap Mutation
def mutate(route, mutation_rate=0.2):
    mutated = route.copy()
    if random.random() < mutation_rate:
        i, j = random.sample(range(len(mutated)), 2)
        mutated[i], mutated[j] = mutated[j], mutated[i]
    return mutated

# 4. Main GA Loop
def genetic_algorithm(cities, cost_matrix, pop_size=10, generations=20):
    # Initialize population with random valid permutations
    population = [random.sample(cities, len(cities)) for _ in range(pop_size)]
    best_overall = min(population, key=lambda r: route_cost(r, cost_matrix))

    for gen in range(generations):
        new_pop = []
        for _ in range(pop_size):
            p1 = tournament_selection(population, cost_matrix)
            p2 = tournament_selection(population, cost_matrix)
            child = order_crossover(p1, p2)
            child = mutate(child)
            new_pop.append(child)

        population = new_pop
        gen_best = min(population, key=lambda r: route_cost(r, cost_matrix))
        if route_cost(gen_best, cost_matrix) < route_cost(best_overall, cost_matrix):
            best_overall = gen_best

    return best_overall, route_cost(best_overall, cost_matrix)
```

---

### 3. "Complete the Pseudocode" Exam Hotspots
```python
# SPOT 1: Hill climbing stopping condition
if route_cost(best_neighbor) >= route_cost(current):
    break

# SPOT 2: Order Crossover (preserving permutation)
fill_genes = [gene for gene in parent2 if gene not in child]

# SPOT 3: Swap mutation
if random.random() < mutation_rate:
    mutated[i], mutated[j] = mutated[j], mutated[i]
```

---

### 4. Written & MCQ Exam Traps
1. **Problems of Hill Climbing**:
   - **Local Maxima / Minima**: Peaks that are lower than the highest peak.
   - **Plateaux / Shoulders**: Flat regions where all neighbors have the same cost.
   - **Ridges**: Slopes leading to a crest where moves in coordinate directions lead down.
2. **Order Crossover (OX) Purpose**: Standard single-point or two-point crossover produces duplicate cities and missing cities in TSP. **OX preserves permutation validity** without duplicate visits.
3. **Exploitation vs Exploration**: Selection and crossover provide **exploitation** (recombining good existing routes); mutation provides **exploration** (injecting genetic diversity to avoid premature convergence).

---

# Lab 5: Constraint Satisfaction Problems — 8-Queens Problem

### 1. Tutorial Question Summary
- **CSP Representation of 8-Queens**:
  - Variables: $Q_1, Q_2, \dots, Q_8$ (one variable per column $1 \dots 8$).
  - Domain: $D_i = \{1, 2, 3, 4, 5, 6, 7, 8\}$ (row chosen for queen in column $i$).
  - Constraints: No two queens share row or diagonal:
    $$Q_i \ne Q_j \quad \text{and} \quad |Q_i - Q_j| \ne |i - j| \quad (\forall i \ne j)$$
- **Required Comparison**:
  1. Plain Backtracking.
  2. Backtracking + MRV + LCV.
  3. Backtracking + MRV + LCV + AC-3.
- **Search Steps Comparison**: Plain Backtracking explores hundreds of states; adding MRV + LCV dramatically cuts steps; AC-3 detects dead-ends early through arc pruning.

---

### 2. Core Heuristic & Algorithm Definitions
- **MRV (Minimum Remaining Values / "Fail-First")**:
  Choose the unassigned variable with the **fewest legal values** remaining in its domain.
- **LCV (Least Constraining Value / "Succeed-First")**:
  Order values such that the chosen value leaves the **maximum number of available choices** for remaining neighboring variables (rules out fewest choices).
- **AC-3 (Arc Consistency 3)**:
  An arc $(X_i, X_j)$ is consistent if for every value $x \in D_i$, there exists some legal value $y \in D_j$. If not, remove $x$ from $D_i$.

---

### 3. Core Pseudocodes

#### (A) Consistency Check for 8-Queens
```python
def is_consistent(assignment, var, val):
    col_i = int(var[1:])                 # e.g., 'Q3' -> 3
    row_i = val

    for other_var, other_val in assignment.items():
        col_j = int(other_var[1:])
        row_j = other_val

        # Same row constraint
        if row_i == row_j:
            return False
        # Diagonal constraint: |row_i - row_j| == |col_i - col_j|
        if abs(row_i - row_j) == abs(col_i - col_j):
            return False

    return True
```

#### (B) Plain Backtracking
```python
def backtrack_plain(assignment, variables, domains):
    if len(assignment) == len(variables):
        return assignment                # Complete assignment found

    # Fixed variable ordering: pick first unassigned variable
    var = next(v for v in variables if v not in assignment)

    for val in domains[var]:
        if is_consistent(assignment, var, val):
            assignment[var] = val
            result = backtrack_plain(assignment, variables, domains)
            if result is not None:
                return result
            del assignment[var]          # Backtrack

    return None                          # Failure
```

#### (C) MRV and LCV Heuristics
```python
def select_mrv_variable(assignment, variables, domains):
    # Pick unassigned variable with smallest remaining domain
    unassigned = [v for v in variables if v not in assignment]
    return min(unassigned, key=lambda v: len(domains[v]))

def order_lcv_values(var, assignment, variables, domains):
    # Count how many choices this value would eliminate from unassigned neighbors
    col_i = int(var[1:])
    
    def conflicts_caused(val):
        count = 0
        for other in variables:
            if other not in assignment and other != var:
                col_j = int(other[1:])
                for other_val in domains[other]:
                    if val == other_val or abs(val - other_val) == abs(col_i - col_j):
                        count += 1
        return count

    # Sort values ascending by conflicts caused (least constraining first)
    return sorted(domains[var], key=conflicts_caused)
```

#### (D) AC-3 (Arc Consistency Algorithm)
```python
from collections import deque

def REVISE(domains, Xi, Xj):
    revised = False
    col_i = int(Xi[1:])
    col_j = int(Xj[1:])

    for x in domains[Xi][:]:
        # Does there exist any y in domains[Xj] consistent with (Xi=x)?
        has_support = any(y != x and abs(x - y) != abs(col_i - col_j) for y in domains[Xj])
        if not has_support:
            domains[Xi].remove(x)        # Prune unsupported value
            revised = True

    return revised

def AC3(variables, domains, constraints_graph):
    # Queue initially contains all directed arcs (Xi, Xj)
    queue = deque([(Xi, Xj) for Xi in variables for Xj in constraints_graph[Xi]])

    while queue:
        Xi, Xj = queue.popleft()
        if REVISE(domains, Xi, Xj):
            if len(domains[Xi]) == 0:
                return False             # Domain wipeout -> Failure!
            # If domain reduced, re-add all arcs (Xk, Xi) where Xk != Xj
            for Xk in constraints_graph[Xi]:
                if Xk != Xj:
                    queue.append((Xk, Xi))

    return True                          # Arc consistent
```

---

### 4. "Complete the Pseudocode" Exam Hotspots
```python
# SPOT 1: 8-Queens diagonal constraint
if abs(row_i - row_j) == abs(col_i - col_j):
    return False

# SPOT 2: MRV selection
var = min(unassigned, key=lambda v: len(domains[v]))

# SPOT 3: AC-3 arc re-insertion
if REVISE(domains, Xi, Xj):
    if len(domains[Xi]) == 0:
        return False
    for Xk in neighbors[Xi]:
        if Xk != Xj:
            queue.append((Xk, Xi))
```

---

### 5. Written & MCQ Exam Traps
1. **MRV vs LCV Roles**:
   - **MRV selects the variable**: It picks the variable most likely to cause failure early (**Fail-First Principle**).
   - **LCV selects the value**: It orders values to leave maximal freedom for remaining variables (**Succeed-First Principle**).
2. **AC-3 Time Complexity**:
   For a CSP with $n$ variables, domain size $d$, and binary constraints ($c$ arcs):
   - Worst-case time complexity: $O(c \cdot d^3)$.
3. **Does AC-3 guarantee a solution without backtracking?**  
   **No!** AC-3 is only **arc consistent** (2-consistent). A problem can be arc consistent and still have no global solution (e.g., 3-coloring an odd cycle or 4-queens partial states). Backtracking is still required.

---

# Lab 6: CSP — Map Coloring & Min-Conflicts Local Search

### 1. Tutorial Question Summary
- **Map Coloring CSP**:
  - Variables: Map regions (e.g. Australian states / arbitrary graph).
  - Domain: $\{\text{Red}, \text{Green}, \text{Blue}\}$.
  - Constraints: Adjacent regions cannot share the same color ($A \ne B$).
- **Approaches Compared**:
  1. **DFS-Backtracking with Forward Checking (FC) + MRV + LCV**.
  2. **Min-Conflicts Local Search**: Heuristic repair starting from a complete (but conflicting) random assignment.

---

### 2. Core Pseudocodes

#### (A) Backtracking with Forward Checking (FC)
```python
def forward_check(var, val, assignment, domains, neighbors):
    pruned = {neighbor: [] for neighbor in neighbors[var] if neighbor not in assignment}

    for neighbor in neighbors[var]:
        if neighbor not in assignment:
            if val in domains[neighbor]:
                domains[neighbor].remove(val)
                pruned[neighbor].append(val)
                # Early failure detection: domain wipeout
                if len(domains[neighbor]) == 0:
                    return False, pruned

    return True, pruned

def restore_domains(domains, pruned):
    for neighbor, values in pruned.items():
        domains[neighbor].extend(values)

def backtrack_with_fc(assignment, domains, neighbors, variables):
    if len(assignment) == len(variables):
        return assignment

    var = select_mrv_variable(assignment, variables, domains)

    for val in domains[var]:
        assignment[var] = val
        success, pruned = forward_check(var, val, assignment, domains, neighbors)

        if success:
            result = backtrack_with_fc(assignment, domains, neighbors, variables)
            if result is not None:
                return result

        # Backtrack: restore domains and unassign
        restore_domains(domains, pruned)
        del assignment[var]

    return None
```

#### (B) Min-Conflicts Local Search for CSP
```python
def min_conflicts(variables, domains, neighbors, max_steps=10000):
    # Step 1: Start with an initial complete assignment (random or greedy)
    current = {v: random.choice(domains[v]) for v in variables}

    def count_conflicts(var, val):
        return sum(1 for nbr in neighbors[var] if current[nbr] == val)

    for step in range(max_steps):
        # Step 2: Identify all currently conflicted variables
        conflicted = [v for v in variables if count_conflicts(v, current[v]) > 0]
        
        # If no conflicts, solution is found!
        if not conflicted:
            return current

        # Step 3: Pick a conflicted variable at random
        var = random.choice(conflicted)

        # Step 4: Reassign to value that MINIMIZES conflicts (break ties randomly)
        min_c = float('inf')
        best_vals = []
        for val in domains[var]:
            c = count_conflicts(var, val)
            if c < min_c:
                min_c = c
                best_vals = [val]
            elif c == min_c:
                best_vals.append(val)

        current[var] = random.choice(best_vals)

    return None                          # Failed to solve within max_steps
```

---

### 3. "Complete the Pseudocode" Exam Hotspots
```python
# SPOT 1: Forward checking domain check
if len(domains[neighbor]) == 0:
    return False                         # Domain wipeout!

# SPOT 2: Min-Conflicts value choice
best_val = min(domains[var], key=lambda val: count_conflicts(var, val))
```

---

### 4. Written & MCQ Exam Traps
1. **Difference between Forward Checking (FC) and AC-3**:
   - **Forward Checking** checks only arcs pointing from unassigned variables to the *just assigned* variable ($Y \to X$).
   - **AC-3** propagates constraints between *all unassigned variables* ($Y \to Z$). FC detects immediate dead-ends; AC-3 detects cascading future dead-ends.
2. **Min-Conflicts Efficiency**:
   - For almost all random CSPs and the $n$-queens problem, Min-Conflicts solves the problem in **$O(1)$ expected steps** independent of problem size!
   - Drawback: It is **incomplete**; it can get trapped in local minima (cycles of assignments).

---

# Lab 7 & 8: First-Order Logic (FOL) Resolution Refutation in Prolog

### 1. Tutorial Questions Summary
- **Lab 7 (Greek Philosopher & Weather KB)**:
  - Socrates: "All men are mortal. All Greeks are men. Socrates is Greek." $\implies$ Prove: "Socrates is mortal."
  - Weather: "Sunny and warm implies enjoy. Raining implies wet." $\implies$ Prove: "wet."
- **Lab 8 (Philosopher & Scholars Problem)**:
  - Statements:
    1. All philosophers are thinkers: $\forall x (\text{philosopher}(x) \to \text{thinker}(x))$
    2. All thinkers are scholars: $\forall x (\text{thinker}(x) \to \text{scholar}(x))$
    3. All scholars are knowledgeable: $\forall x (\text{scholar}(x) \to \text{knowledgeable}(x))$
    4. Aristotle is a philosopher: $\text{philosopher}(\text{aristotle})$
  - Goal to Prove: Aristotle is knowledgeable ($\text{knowledgeable}(\text{aristotle})$).

---

### 2. The 8 Mandatory FOL $\to$ CNF $\to$ Resolution Steps (Crucial Written Exam Question!)

```mermaid
flowchart TD
    S1["1. First-Order Logic Representation"] --> S2["2. Negate the Goal (KB ∧ ¬Goal)"]
    S2 --> S3["3. Implication Elimination (A → B ≡ ¬A ∨ B)"]
    S3 --> S4["4. Negation Movement Inward (De Morgan's / NNF)"]
    S4 --> S5["5. Variable Standardization (Unique names per quantifier)"]
    S5 --> S6["6. Skolemization (Replace ∃ with Skolem constant/function)"]
    S6 --> S7["7. Drop Universal Quantifiers & Form CNF Clauses"]
    S7 --> S8["8. Resolution Refutation (Derive Empty Clause ⊥)"]
```

#### Detailed Step-by-Step for Philosopher & Scholars Problem:
1. **FOL Representation**:
   - $F_1: \forall x (\text{philosopher}(x) \to \text{thinker}(x))$
   - $F_2: \forall x (\text{thinker}(x) \to \text{scholar}(x))$
   - $F_3: \forall x (\text{scholar}(x) \to \text{knowledgeable}(x))$
   - $F_4: \text{philosopher}(\text{aristotle})$
   - Goal $G: \text{knowledgeable}(\text{aristotle})$
2. **Negate the Goal**:
   - $\neg G: \neg \text{knowledgeable}(\text{aristotle})$
3. **Eliminate Implications ($A \to B \equiv \neg A \lor B$)**:
   - $F_1: \forall x (\neg \text{philosopher}(x) \lor \text{thinker}(x))$
   - $F_2: \forall x (\neg \text{thinker}(x) \lor \text{scholar}(x))$
   - $F_3: \forall x (\neg \text{scholar}(x) \lor \text{knowledgeable}(x))$
4. **Move Negations Inward (NNF)**:
   - Already in Negation Normal Form (negations apply only to atomic predicates).
5. **Standardize Variables Apart**:
   - $C_1: \neg \text{philosopher}(X_1) \lor \text{thinker}(X_1)$
   - $C_2: \neg \text{thinker}(X_2) \lor \text{scholar}(X_2)$
   - $C_3: \neg \text{scholar}(X_3) \lor \text{knowledgeable}(X_3)$
6. **Skolemization**:
   - No existential quantifiers ($\exists$) present. Drop all universal quantifiers ($\forall$).
7. **CNF Clauses**:
   - $C_1: [\neg \text{philosopher}(X_1), \text{thinker}(X_1)]$
   - $C_2: [\neg \text{thinker}(X_2), \text{scholar}(X_2)]$
   - $C_3: [\neg \text{scholar}(X_3), \text{knowledgeable}(X_3)]$
   - $C_4: [\text{philosopher}(\text{aristotle})]$
   - $C_5: [\neg \text{knowledgeable}(\text{aristotle})]$
8. **Resolution Refutation Table**:
   | Step | Resolve Clause A | Resolve Clause B | Unification / Substitution | Resolvent Produced |
   |---|---|---|---|---|
   | **R1** | $C_4: [\text{philosopher}(\text{aristotle})]$ | $C_1: [\neg \text{philosopher}(X_1), \text{thinker}(X_1)]$ | $\{X_1 / \text{aristotle}\}$ | $C_6: [\text{thinker}(\text{aristotle})]$ |
   | **R2** | $C_6: [\text{thinker}(\text{aristotle})]$ | $C_2: [\neg \text{thinker}(X_2), \text{scholar}(X_2)]$ | $\{X_2 / \text{aristotle}\}$ | $C_7: [\text{scholar}(\text{aristotle})]$ |
   | **R3** | $C_7: [\text{scholar}(\text{aristotle})]$ | $C_3: [\neg \text{scholar}(X_3), \text{knowledgeable}(X_3)]$ | $\{X_3 / \text{aristotle}\}$ | $C_8: [\text{knowledgeable}(\text{aristotle})]$ |
   | **R4** | $C_8: [\text{knowledgeable}(\text{aristotle})]$ | $C_5: [\neg \text{knowledgeable}(\text{aristotle})]$ | None (identical literals) | **$\Box$ (Empty Clause / Contradiction!)** |

**Conclusion**: The derivation of the empty clause ($\Box$ or `[]`) proves by refutation that Aristotle is knowledgeable.

---

### 3. Core Prolog Code for Resolution Refutation
```prolog
% Complementary Literals Definition
complementary(not(P), P).
complementary(P, not(P)).

% Resolution Rule: Resolve two clauses C1 and C2 on complementary literals
resolve(C1, C2, Resolvent) :-
    select(L1, C1, R1),
    select(L2, C2, R2),
    complementary(L1, L2),
    append(R1, R2, Temp),
    sort(Temp, Resolvent).

% Proving the Philosopher & Scholars Problem
prove :-
    C1 = [not(philosopher(X1)), thinker(X1)],
    C2 = [not(thinker(X2)), scholar(X2)],
    C3 = [not(scholar(X3)), knowledgeable(X3)],
    C4 = [philosopher(aristotle)],
    C5 = [not(knowledgeable(aristotle))],

    % Step R1: Resolve C4 and C1 -> [thinker(aristotle)]
    resolve(C4, C1, R1),
    write('Resolvent 1: '), writeln(R1),

    % Step R2: Resolve R1 and C2 -> [scholar(aristotle)]
    resolve(R1, C2, R2),
    write('Resolvent 2: '), writeln(R2),

    % Step R3: Resolve R2 and C3 -> [knowledgeable(aristotle)]
    resolve(R2, C3, R3),
    write('Resolvent 3: '), writeln(R3),

    % Step R4: Resolve R3 and C5 -> [] (Empty clause!)
    resolve(R3, C5, R4),
    write('Resolvent 4 (Empty Clause): '), writeln(R4),

    % Check if empty clause was obtained
    R4 == [],
    writeln('Goal Successfully Proved by Refutation!').
```

---

### 4. Written & MCQ Exam Traps
1. **Skolem Constant vs Skolem Function**:
   - If $\exists x$ is **not** inside the scope of any $\forall y$: replace $x$ with a **Skolem Constant** $A$.
     - *Example*: $\exists x \text{King}(x) \implies \text{King}(K)$
   - If $\exists x$ is inside the scope of a universal quantifier $\forall y$: replace $x$ with a **Skolem Function** $f(y)$.
     - *Example*: $\forall y \exists x \text{Heart}(x, y) \implies \forall y \text{Heart}(f(y), y)$
2. **Refutation Completeness**:
   Resolution is **refutation complete**: if a set of sentences is unsatisfiable, resolution will always be able to derive a contradiction (empty clause).
3. **Soundness**:
   Resolution is **sound**: whatever is derived by resolution is logically entailed by the knowledge base.

---

# Lab 9: Classical Planning with PDDL

### 1. Tutorial Question Summary
- **Domain**: Campus Cleaning Robot (Obstacle-free, battery-free).
- **Environment**:
  $$\text{Classroom} \longleftrightarrow \text{Cafeteria} \longleftrightarrow \text{Dustbin}$$
- **Initial State**:
  - Robot starts in Classroom (`classroom`).
  - Both `classroom` and `cafeteria` are **DIRTY** and contain **TRASH**.
  - Dustbin has space; robot is **NOT carrying trash**.
- **Robot Constraints**:
  - Robot can carry **at most 1 unit of trash** at a time.
  - Cleaning sequence: A room must be **SWEPT** before it can be **MOPPED**.
- **Goal State**:
  - Classroom and Cafeteria are both **MOPPED**.
  - All trash disposed of in Dustbin (`dustbin`).
  - Robot is **NOT carrying trash**.

---

### 2. PDDL Architecture & Key Concepts
- **Two-File Architecture**:
  1. **Domain File** (`cleaning_domain.pddl`): Defines object types, predicates, and parameterized action schemas (preconditions & effects).
  2. **Problem File** (`cleaning_problem.pddl`): Defines specific objects, the initial state, and the goal formula.
- **STRIPS Action Semantics**:
  - **Parameters**: Variables acted upon (`?r - robot`, `?from ?to - location`).
  - **Preconditions**: Logical condition that must hold true in current state for the action to be applicable.
  - **Effects**: State transitions defined by:
    - **Add List**: Predicates that become `true`.
    - **Delete List**: Predicates that become `false` (written as `(not (predicate))`).

---

### 3. PDDL Code Implementations

#### (A) Domain File (`cleaning_domain.pddl`)
```lisp
(define (domain campus_cleaning)
  (:requirements :strips :typing)

  (:types
    location - object
    robot - object
  )

  (:predicates
    (at ?r - robot ?loc - location)
    (connected ?l1 - location ?l2 - location)
    (dirty ?loc - location)
    (swept ?loc - location)
    (mopped ?loc - location)
    (has-trash ?loc - location)
    (carrying-trash ?r - robot)
    (is-dustbin ?loc - location)
  )

  ;; Action 1: Move between connected locations
  (:action MOVE
    :parameters (?r - robot ?from - location ?to - location)
    :precondition (and (at ?r ?from) (connected ?from ?to))
    :effect (and (at ?r ?to) (not (at ?r ?from)))
  )

  ;; Action 2: Sweep a dirty area
  (:action SWEEP
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (dirty ?loc))
    :effect (and (swept ?loc) (not (dirty ?loc)))
  )

  ;; Action 3: Mop a swept area
  (:action MOP
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (swept ?loc))
    :effect (and (mopped ?loc) (not (swept ?loc)))
  )

  ;; Action 4: Pick up trash (Single-capacity constraint)
  (:action PICK-TRASH
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (has-trash ?loc) (not (carrying-trash ?r)))
    :effect (and (carrying-trash ?r) (not (has-trash ?loc)))
  )

  ;; Action 5: Drop trash at the dustbin
  (:action DROP-TRASH
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (is-dustbin ?loc) (carrying-trash ?r))
    :effect (not (carrying-trash ?r))
  )
)
```

#### (B) Problem File (`cleaning_problem.pddl`)
```lisp
(define (problem clean_campus_task)
  (:domain campus_cleaning)

  (:objects
    bot - robot
    classroom cafeteria dustbin - location
  )

  (:init
    (at bot classroom)

    ;; Topology connections (symmetric)
    (connected classroom cafeteria)
    (connected cafeteria classroom)
    (connected cafeteria dustbin)
    (connected dustbin cafeteria)

    ;; Dustbin identification
    (is-dustbin dustbin)

    ;; Initial cleanliness states
    (dirty classroom)
    (has-trash classroom)

    (dirty cafeteria)
    (has-trash cafeteria)
  )

  (:goal
    (and
      (mopped classroom)
      (mopped cafeteria)
      (not (has-trash classroom))
      (not (has-trash cafeteria))
      (not (carrying-trash bot))
    )
  )
)
```

---

### 4. "Complete the Pseudocode" Exam Hotspots
```lisp
;; SPOT 1: Action Preconditions
:precondition (and (at ?r ?loc) (swept ?loc))

;; SPOT 2: Add and Delete List Effects
:effect (and (mopped ?loc) (not (swept ?loc)))

;; SPOT 3: Capacity constraint on pickup
:precondition (and (at ?r ?loc) (has-trash ?loc) (not (carrying-trash ?r)))
```

---

### 5. Written & MCQ Exam Traps
1. **STRIPS Assumption / Frame Problem**:
   An action affects **only** the literals explicitly listed in its effects (Add/Delete list). All other facts in the world remain unchanged.
2. **Progression vs Regression**:
   - **Forward Search (Progression)**: Starts at initial state $I$, applies applicable actions forward to reach goal $G$.
   - **Backward Search (Regression)**: Starts at goal $G$, reasons backwards over relevant actions to reach initial state $I$.
3. **Difference between Domain and Problem Files**:
   - The **domain file** contains universal dynamics (types, predicates, generic action schemas) and does not change between different initial setups.
   - The **problem file** instantiates specific objects, an initial state, and a goal.

---

# High-Yield Bonus: Bayesian Networks & d-Separation (From Group Assignments)

### 1. Bayesian Network Factorization Formula
For variables $X_1, X_2, \dots, X_n$:
$$P(X_1, X_2, \dots, X_n) = \prod_{i=1}^n P(X_i \mid \text{Parents}(X_i))$$

---

### 2. d-Separation Rules (Independence in DAGs)
A path between variables $X$ and $Y$ is **blocked** given evidence set $E$ if:
1. **Linear Chain ($X \to Z \to Y$)**: Blocked if $Z \in E$ (observed).
2. **Common Cause / Fork ($X \leftarrow Z \to Y$)**: Blocked if $Z \in E$ (observed).
3. **Common Effect / Collider / V-Structure ($X \to Z \leftarrow Y$)**:
   - Path is **BLOCKED** if neither $Z$ nor any of its descendants is in $E$.
   - Path is **ACTIVE (unblocked)** if $Z \in E$ OR any descendant of $Z$ is in $E$ (**Explaining Away phenomenon**).

---

### 3. Sampling in Bayesian Networks
- **Ancestral Sampling (Prior Sampling)**:
  1. Topologically sort nodes such that parents appear before children.
  2. For each node $X_i$, sample a value from $P(X_i \mid \text{sampled values of Parents}(X_i))$.
  3. Guarantees samples follow the true joint distribution $P(X_1, \dots, X_n)$.

---

## 🎯 Final Quick Exam Checklist
- [ ] **BFS**: Queue (`popleft`), $O(b^d)$, optimal for unweighted shortest path.
- [ ] **DFS**: Stack (`pop`), $O(b \cdot m)$, low memory $O(b \cdot m)$, not optimal.
- [ ] **A***: $f = g + h$, Min-Heap, optimal if $h$ is admissible ($h \le h^*$), goal check on pop.
- [ ] **Greedy BFS**: $f = h$, ignores $g$, prone to cycles, not optimal.
- [ ] **Minimax**: $O(b^m)$ time, $+1 / -1$ utility, Max takes max, Min takes min.
- [ ] **Alpha-Beta**: $\alpha \ge \beta$ cutoff, best-case $O(b^{m/2})$, same value as Minimax.
- [ ] **Hill Climbing**: Local search, fails at local maxima/plateaux/ridges, Random Restart escapes.
- [ ] **Genetic Algorithm**: Chromosome, Tournament Selection, Order Crossover (OX) for TSP, Swap Mutation.
- [ ] **CSP / 8-Queens**: MRV = smallest domain (Fail-First); LCV = least constraining value (Succeed-First).
- [ ] **AC-3**: Binary arc consistency, $O(c \cdot d^3)$, removes unsupported domain values.
- [ ] **Min-Conflicts**: Local search for CSP, repairs conflicted variables to min-conflict values.
- [ ] **FOL Resolution**: 8 steps to CNF, negate goal, resolve complementary pairs to empty clause $\Box$.
- [ ] **PDDL**: Domain (types, predicates, actions) + Problem (objects, init, goal), Preconditions & Effects.
