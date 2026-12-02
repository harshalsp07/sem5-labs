# Theory Guide: Logic (Prolog / FOL) & Automated Planning (PDDL) + Full Model Lab Exam

> **Context**: Tomorrow's AI Lab Exam is a written physical exam.  
> **Key Exam Rules from TAs**:
> 1. **Midsem Portion forms the majority**: Focus on understanding problem logic, tracing algorithms, and explaining functions theoretically rather than writing code.
> 2. **Endsem Portion is 1 theoretical question**: Focuses on **Logic (Prolog / FOL)** and **Planning (PDDL)**. Requires a theoretical explanation of the approach rather than memorizing syntax. No direct coding questions!
> 3. **Preparation Goal**: Master the *why* and *how* behind each algorithm and problem representation.

---

# PART I: First-Order Logic (FOL) & Prolog — The Conceptual Theory

### 1. The Big Picture: Why do we need Logic and Resolution?
In AI, we want a computer to take a set of facts and rules about the world (a **Knowledge Base** or **KB**) and automatically deduce whether a new conclusion (**Goal**) is true or false.

Instead of writing custom `if-else` code for every problem, logic gives us a **universal reasoning engine**:
- If you represent your knowledge as logical sentences, an algorithm called **Resolution Refutation** can mechanically prove *any* valid conclusion without human intervention.

---

### 2. How Prolog Works Under the Hood
Prolog stands for *Programming in Logic*. It is a **declarative language**:
- In imperative languages (Python, C++), you tell the computer **how** to solve the problem step-by-step.
- In Prolog, you tell the computer **what** is true (Facts and Rules), and you ask a question (**Query**). The Prolog engine figures out **how** to prove it using **Backward Chaining** and **Unification**.

#### Key Components in Prolog:
1. **Facts**: Statements that are unconditionally true.
   - Example: `philosopher(aristotle).` ("Aristotle is a philosopher.")
   - In Prolog, constants and predicates start with **lowercase** letters.
2. **Rules**: Conditional statements ($A \implies B$).
   - Example: `thinker(X) :- philosopher(X).`
   - Read this as: "*$X$ is a thinker IF $X$ is a philosopher.*"
   - Variables start with **Uppercase** letters (`X`, `Y`).
   - The left side (`thinker(X)`) is the **Head**; the right side (`philosopher(X)`) is the **Body**.
3. **Horn Clause Form**:
   - A Horn clause is a clause with **at most one positive literal**.
   - `thinker(X) :- philosopher(X)` is logically equivalent to $\neg \text{philosopher}(X) \lor \text{thinker}(X)$.
   - Prolog restricts knowledge to Horn clauses because resolution on Horn clauses (called **SLD Resolution**) is linear and efficient!
4. **Queries & Execution**:
   - When you ask `?- thinker(aristotle).`, Prolog searches for a rule whose Head matches the query, substitutes $X = \text{aristotle}$ (**Unification**), and sets up a new subgoal: `philosopher(aristotle)`.
   - It finds this fact in the KB $\implies$ succeeds and outputs `true`.

---

### 3. The 8 Transformation Steps to Conjunctive Normal Form (CNF)
Computers cannot run resolution on arbitrary English or complex First-Order Logic formulas containing $\implies$, $\iff$, $\forall$, and $\exists$.  
Before resolution can run, every sentence must be converted into **Conjunctive Normal Form (CNF)** — an `AND` of `OR`s (a set of clauses where each clause is a disjunction of literals).

Here are the **8 universal steps** (a favorite written exam question):

```mermaid
flowchart TD
    S1["Step 1: First-Order Logic (FOL) Formulation"] --> S2["Step 2: Negate the Goal (¬Goal)"]
    S2 --> S3["Step 3: Eliminate Implications (A → B ≡ ¬A ∨ B)"]
    S3 --> S4["Step 4: Move Negations Inward (De Morgan's / NNF)"]
    S4 --> S5["Step 5: Standardize Variables Apart (Unique variable names)"]
    S5 --> S6["Step 6: Skolemization (Eliminate ∃)"]
    S6 --> S7["Step 7: Drop Universal Quantifiers (∀) & Form CNF"]
    S7 --> S8["Step 8: Resolution Refutation (Derive Empty Clause ⊥)"]
```

#### Step-by-Step Conceptual Breakdown:

| Step | Operation | Formula Rule / Explanation | Example |
|---|---|---|---|
| **1. FOL Representation** | Convert English sentences into predicate logic with quantifiers ($\forall, \exists$). | All philosophers are thinkers. | $\forall x (\text{philosopher}(x) \implies \text{thinker}(x))$ |
| **2. Negate the Goal** | **Proof by Contradiction**: Assume the opposite of what you want to prove and add it to the KB. | Goal: Aristotle is knowledgeable.<br>Negated Goal: $\neg \text{knowledgeable}(\text{aristotle})$ | $\neg G$ is added to our clause set. |
| **3. Implication Elimination** | Replace all $\implies$ and $\iff$ with basic $\neg$ and $\lor$. | $P \implies Q \equiv \neg P \lor Q$<br>$P \iff Q \equiv (\neg P \lor Q) \land (\neg Q \lor P)$ | $\forall x (\neg \text{philosopher}(x) \lor \text{thinker}(x))$ |
| **4. Move Negations Inward (NNF)** | Push $\neg$ directly onto atomic predicates using De Morgan's laws and quantifier negation. | $\neg(P \land Q) \equiv \neg P \lor \neg Q$<br>$\neg(P \lor Q) \equiv \neg P \land \neg Q$<br>$\neg(\forall x P(x)) \equiv \exists x \neg P(x)$<br>$\neg(\exists x P(x)) \equiv \forall x \neg P(x)$<br>$\neg\neg P \equiv P$ | $\neg \exists x \text{Happy}(x) \equiv \forall x \neg \text{Happy}(x)$ |
| **5. Standardize Variables** | If two different quantifiers use the same variable name $x$, rename one so each quantifier has a unique variable. | Prevent accidental variable collision. | $(\forall x P(x)) \lor (\forall x Q(x)) \implies (\forall x_1 P(x_1)) \lor (\forall x_2 Q(x_2))$ |
| **6. Skolemization** | Eliminate existential quantifiers ($\exists$) by replacing the variable with a constant or function. | • If $\exists$ is **not** inside any $\forall$: replace with **Skolem Constant** $C$.<br>• If $\exists$ is inside $\forall x$: replace with **Skolem Function** $f(x)$ (depends on $x$). | • $\exists x \text{King}(x) \implies \text{King}(K)$<br>• $\forall x \exists y \text{Mother}(y, x) \implies \forall x \text{Mother}(m(x), x)$ |
| **7. Drop $\forall$ & Form CNF** | Since all remaining variables are universally quantified, drop all $\forall$ symbols. Distribute $\lor$ over $\land$ to leave a list of clauses. | Each clause is written as a list of literals: $[L_1, L_2, \dots]$ | $[\neg \text{philosopher}(X_1), \text{thinker}(X_1)]$ |
| **8. Resolution Refutation** | Pick two clauses containing **complementary literals** (e.g., $P$ and $\neg P$), unify their variables, cancel them, and combine the rest. | Repeat until an **Empty Clause ($\Box$ or `[]`)** is generated. | Empty clause derived $\implies$ Contradiction $\implies$ Original Goal is TRUE! |

---

### 4. How Resolution Refutation Proves a Problem (Exam Proof Walkthrough)

#### Problem Statement (Lab 8: Philosopher & Scholars Problem):
- Given:
  1. All philosophers are thinkers: $\forall x (\text{philosopher}(x) \implies \text{thinker}(x))$
  2. All thinkers are scholars: $\forall x (\text{thinker}(x) \implies \text{scholar}(x))$
  3. All scholars are knowledgeable: $\forall x (\text{scholar}(x) \implies \text{knowledgeable}(x))$
  4. Aristotle is a philosopher: $\text{philosopher}(\text{aristotle})$
- **Goal to Prove**: Aristotle is knowledgeable ($\text{knowledgeable}(\text{aristotle})$).

#### Theoretical Proof Walkthrough (What you write in an exam):
1. **Negate the goal**: Assume $\neg \text{knowledgeable}(\text{aristotle})$.
2. **Write clauses in CNF**:
   - Clause 1 ($C_1$): $\neg \text{philosopher}(X_1) \lor \text{thinker}(X_1)$
   - Clause 2 ($C_2$): $\neg \text{thinker}(X_2) \lor \text{scholar}(X_2)$
   - Clause 3 ($C_3$): $\neg \text{scholar}(X_3) \lor \text{knowledgeable}(X_3)$
   - Clause 4 ($C_4$): $\text{philosopher}(\text{aristotle})$
   - Clause 5 ($C_5$): $\neg \text{knowledgeable}(\text{aristotle})$ *(Negated Goal)*
3. **Perform Resolution Steps**:
   - **Step 1**: Resolve $C_4$ ($\text{philosopher}(\text{aristotle})$) with $C_1$ ($\neg \text{philosopher}(X_1) \lor \text{thinker}(X_1)$).
     - Unification: $\{X_1 / \text{aristotle}\}$
     - Resolvent $C_6$: $\text{thinker}(\text{aristotle})$
   - **Step 2**: Resolve $C_6$ ($\text{thinker}(\text{aristotle})$) with $C_2$ ($\neg \text{thinker}(X_2) \lor \text{scholar}(X_2)$).
     - Unification: $\{X_2 / \text{aristotle}\}$
     - Resolvent $C_7$: $\text{scholar}(\text{aristotle})$
   - **Step 3**: Resolve $C_7$ ($\text{scholar}(\text{aristotle})$) with $C_3$ ($\neg \text{scholar}(X_3) \lor \text{knowledgeable}(X_3)$).
     - Unification: $\{X_3 / \text{aristotle}\}$
     - Resolvent $C_8$: $\text{knowledgeable}(\text{aristotle})$
   - **Step 4**: Resolve $C_8$ ($\text{knowledgeable}(\text{aristotle})$) with $C_5$ ($\neg \text{knowledgeable}(\text{aristotle})$).
     - Complementary pair cancels completely!
     - Resolvent: **$\Box$ (Empty Clause / Contradiction)**.
4. **Conclusion**: Since assuming the goal was false led to an unavoidable logical contradiction ($\Box$), the goal **"Aristotle is knowledgeable" must be TRUE**. $\blacksquare$

---

# PART II: Classical Planning & PDDL — The Conceptual Theory

### 1. What is Automated Planning?
In search algorithms (like A\*), a node is an opaque "black box" state, and actions are transitions.  
In **Classical Planning**, states and actions are represented **explicitly in logic**:
- An agent knows *what facts are true in the world* (predicates).
- Actions explicitly declare *what conditions must exist to execute* (**Preconditions**) and *what specific facts change after execution* (**Effects**).
- This allows planners to reason about subgoals, reorder actions, and solve multi-step problems without brute-force pathfinding.

---

### 2. Why PDDL is Split into Two Files (Essential Theory Concept!)
PDDL (**Planning Domain Definition Language**) separates the problem into:
1. **Domain File** (`domain.pddl`) — *The Physics of the World*:
   - Defines **Types** (e.g., `robot`, `location`).
   - Defines **Predicates** (e.g., `(at ?r ?loc)`, `(dirty ?loc)`).
   - Defines generic **Action Schemas** (e.g., `MOVE`, `SWEEP`, `MOP`).
   - *Crucial property*: The Domain File is **reusable**! It does not change whether there are 2 rooms or 100 rooms.
2. **Problem File** (`problem.pddl`) — *The Specific Mission*:
   - Defines specific **Objects** (e.g., `bot1`, `classroom`, `cafeteria`, `dustbin`).
   - Defines the **Initial State** (what is currently true at time $t=0$).
   - Defines the **Goal State** (what conditions must be made true).

---

### 3. The STRIPS Action Representation (Preconditions & Effects)
Every action in classical planning is defined by three components:
$$\text{Action}(a) = \langle \text{Parameters}, \text{Precondition}, \text{Effect} \rangle$$

- **Precondition**: A conjunction of predicates that must be true in the current state to execute the action.
- **Effect**: Changes made to the world:
  - **Add List**: Predicates that become **true** after execution.
  - **Delete List** (`not (...)`): Predicates that become **false** after execution.
- **The STRIPS Frame Assumption**: Anything not explicitly listed in the Add or Delete list **remains unchanged**. (Solves the infamous Frame Problem in AI!).

#### Example: Campus Cleaning Robot (Lab 9)
Look at how each action is formulated theoretically:

```
Action: SWEEP(?robot, ?loc)
  • Preconditions: (at ?robot ?loc) AND (dirty ?loc)
  • Effects: 
      ADD:    (swept ?loc)
      DELETE: (dirty ?loc)

Action: MOP(?robot, ?loc)
  • Preconditions: (at ?robot ?loc) AND (swept ?loc)
  • Effects:
      ADD:    (mopped ?loc)
      DELETE: (swept ?loc)

Action: PICK-TRASH(?robot, ?loc)
  • Preconditions: (at ?robot ?loc) AND (has-trash ?loc) AND NOT (carrying-trash ?robot)
  • Effects:
      ADD:    (carrying-trash ?robot)
      DELETE: (has-trash ?loc)

Action: DROP-TRASH(?robot, ?dustbin)
  • Preconditions: (at ?robot ?dustbin) AND (is-dustbin ?dustbin) AND (carrying-trash ?robot)
  • Effects:
      DELETE: (carrying-trash ?robot)
```

Notice the logical dependencies:
- You cannot `MOP` a room unless it is already `swept`.
- You cannot `PICK-TRASH` if you are already `carrying-trash` (enforces the single-unit capacity constraint!).

---

### 4. How Planners Find a Plan: Forward vs Backward Search
A written exam question will often ask you to explain the **planning approach**:

1. **Forward State-Space Planning (Progression)**:
   - Starts at the **Initial State** $S_0$.
   - Identifies all actions whose **Preconditions are satisfied** in $S_0$.
   - Generates successor states by applying the Add and Delete lists:
     $$S' = (S \setminus \text{DeleteList}(a)) \cup \text{AddList}(a)$$
   - Searches forward (using A\*, Greedy Best-First Search, or BFS) until reaching a state where the **Goal formula is satisfied**.
2. **Backward State-Space Planning (Regression)**:
   - Starts at the **Goal State** $G$.
   - Searches backwards to find actions that have an effect that achieves one of the goal conditions (**relevant actions**) without deleting another goal condition (**consistent actions**).
   - Inverts the state until the initial state is reached.

---

### 5. Template: How to Answer an Endsem PDDL Theoretical Question
If the exam asks: *"Formulate a planning approach for [Scenario X] using PDDL/classical planning":*

Follow this exact **4-step theoretical answer structure**:
1. **Objects & Types**: List the physical entities (e.g., `Vehicles`, `Locations`, `Packages`).
2. **State Predicates**: List the fluents that describe world state (e.g., `at(vehicle, loc)`, `in(pkg, vehicle)`, `free(loc)`).
3. **Action Specifications**: For each action, write:
   - **Name & Parameters**
   - **Preconditions**: What must be true to perform it.
   - **Effects (Add & Delete)**: What becomes true and what is no longer true.
4. **Initial and Goal Description**:
   - Initial state: Explicit list of starting facts.
   - Goal state: Conjunction of required facts at completion.
   - Planning search: Mention whether progression (forward search from initial state) or regression is used with heuristic search (like Fast Downward) to output the sequenced action plan.

---

# PART III: Full Mock Exam Paper & Detailed Solutions

> **Format**: Designed strictly to match the TA announcement:  
> - **Section A (10 Marks)**: Conceptual & MCQ Check (Midsem + Endsem fundamentals).  
> - **Section B (25 Marks)**: Midsem Problem-Solving & Algorithm Tracing (Theoretical, no coding).  
> - **Section C (15 Marks)**: Endsem Theoretical Question on Logic & Planning.  
> **Total**: 50 Marks (Standard 2-Hour Written Exam).

---

## 📝 MOCK QUESTION PAPER

### SECTION A: Conceptual & Objective Check (10 × 1 = 10 Marks)

1. In A\* search, if the heuristic function $h(n)$ overestimates the true cost to reach the goal ($h(n) > h^*(n)$), what property is lost?
   - (A) Completeness  
   - (B) Optimality  
   - (C) Time efficiency  
   - (D) Space efficiency  

2. In Alpha-Beta pruning, a cutoff occurs when:
   - (A) $\alpha < \beta$  
   - (B) $\alpha \ge \beta$  
   - (C) $\alpha = 0$  
   - (D) $\beta = \infty$  

3. In the 8-Queens CSP, the Minimum Remaining Values (MRV) heuristic is known as:
   - (A) Succeed-First principle  
   - (B) Fail-First principle  
   - (C) Least-Constraining principle  
   - (D) Arc-Consistency principle  

4. Why is Order Crossover (OX) preferred over standard two-point crossover for Traveling Salesperson Problems (TSP)?
   - (A) It executes in $O(1)$ time  
   - (B) It preserves the validity of the permutation without creating duplicate or missing cities  
   - (C) It guarantees reaching the global optimum  
   - (D) It eliminates the need for mutation  

5. What is the difference between Forward Checking (FC) and the AC-3 algorithm in CSPs?
   - (A) FC operates on variables; AC-3 operates on domains  
   - (B) FC checks only arcs between unassigned variables and the *just assigned* variable; AC-3 propagates constraints across *all* unassigned variables  
   - (C) AC-3 is a local search method; FC is systematic  
   - (D) FC detects all future dead-ends; AC-3 detects only immediate dead-ends  

6. In a graph with cycles, Breadth-First Search (BFS) is guaranteed to find the shortest path if:
   - (A) All edge weights are negative  
   - (B) All edge weights are equal (or unweighted) and a visited set is maintained  
   - (C) A LIFO stack is used  
   - (D) DFS is run first  

7. What is the result of resolving the two propositional clauses $[P, \neg Q]$ and $[\neg P]$?
   - (A) $[P, \neg P]$  
   - (B) $[\neg Q]$  
   - (C) $\Box$ (Empty Clause)  
   - (D) Cannot be resolved  

8. What is the purpose of Skolemization in First-Order Logic?
   - (A) To eliminate universal quantifiers ($\forall$)  
   - (B) To eliminate existential quantifiers ($\exists$)  
   - (C) To convert implications into disjunctions  
   - (D) To standardize variable names  

9. Under the STRIPS assumption in classical planning, what happens to predicates that are NOT listed in an action's Add or Delete list?
   - (A) They automatically become False  
   - (B) They automatically become True  
   - (C) They remain unchanged in the world  
   - (D) They must be re-evaluated by the planner  

10. In Min-Conflicts local search for CSPs, what is the initial state?
    - (A) An empty board with 0 assigned variables  
    - (B) A complete assignment of all variables, possibly containing constraint violations  
    - (C) A partial assignment that is strictly conflict-free  
    - (D) A tree structured constraint graph  

---

### SECTION B: Midsem Problem-Solving & Function Tracing (25 Marks)

#### Question 1: A\* vs Greedy Best-First Search Tracing (8 Marks)
Consider the following graph where nodes represent locations. The starting node is **S** and the goal node is **G**.  
- **Edges and actual costs $g$**:
  - $S \to A: 2$
  - $S \to B: 5$
  - $A \to C: 4$
  - $A \to D: 7$
  - $B \to D: 2$
  - $C \to G: 6$
  - $D \to G: 3$
- **Heuristic values $h(n)$ to goal G**:
  - $h(S) = 8, \quad h(A) = 6, \quad h(B) = 3, \quad h(C) = 5, \quad h(D) = 2, \quad h(G) = 0$

**(a)** Trace **A\* Search** step-by-step. At each step, show:
- The node popped from the priority queue.
- Its $g(n)$, $h(n)$, and $f(n) = g(n) + h(n)$.
- The path returned and its total cost. *(4 Marks)*

**(b)** Trace **Greedy Best-First Search** ($f(n) = h(n)$) on the same graph from $S$ to $G$. State the path found and its cost. *(2 Marks)*

**(c)** Explain why Greedy Best-First Search found a different path from A\*. Is the heuristic $h$ admissible? Justify. *(2 Marks)*

---

#### Question 2: Adversarial Search — Volcano Countdown Game (8 Marks)
In the Volcano Countdown game (from Lab 3), two players (**MAX** and **MIN**) start with an integer countdown value $N$. MAX moves first. On each turn, a player must choose to remove **1, 2, or 3** units. The player who reduces the countdown to **0** wins (Terminal Utility: $+1$ if MAX wins, $-1$ if MIN wins). Moves are explored strictly in order $1 \to 2 \to 3$.

**(a)** Draw the full game tree for $N = 4$. Compute the Minimax value at every node and identify MAX's optimal first move. *(4 Marks)*

**(b)** Trace **Alpha-Beta Pruning** on this tree. State the $(\alpha, \beta)$ values at each step and indicate which branch(es) get pruned and why. *(3 Marks)*

**(c)** State the general mathematical rule for whether MAX or MIN has a forced win for any initial value $N$. *(1 Mark)*

---

#### Question 3: Local Search & Genetic Algorithm Mechanics (5 Marks)
A delivery route optimization problem (TSP) visits 4 cities: Start at $A$, visit intermediate cities $B, C, D$, and return to $A$.

**(a)** In **Normal Hill Climbing**, explain the condition under which the search loop terminates. Why does it frequently fail to find the global minimum? *(2 Marks)*

**(b)** Given two parent route chromosomes for intermediate cities:
- $\text{Parent 1} = [D, B, C, E, A]$
- $\text{Parent 2} = [C, A, D, B, E]$
Demonstrate **Order Crossover (OX)** with a selected crossover slice between index 1 and index 3 (inclusive). Show the resulting Child chromosome step-by-step. *(3 Marks)*

---

#### Question 4: CSP & Arc Consistency (4 Marks)
Consider three variables $X, Y, Z$, each with domain $\{1, 2, 3\}$.
The binary constraints are:
- $X < Y$
- $Y < Z$

Trace the **AC-3 (Arc Consistency)** algorithm:
**(a)** List the initial directed arcs placed in the queue. *(1 Mark)*
**(b)** Show how the domains of $X, Y,$ and $Z$ are pruned after running AC-3. *(3 Marks)*

---

### SECTION C: Endsem Theoretical Question — Logic & Classical Planning (15 Marks)

> *(Note: The TA announcement guarantees one question from the Endsem portion focusing on a theoretical explanation of the approach rather than code!)*

#### Option 1 (Logic & Prolog Approach): Royal Archive Security Verification (15 Marks)
A royal archive uses an automated reasoning system to verify whether an individual is entitled to inspect sealed historical documents. You are given the following facts and rules:
1. Every scholar who is certified is trusted:  
   $$\forall x ((\text{Scholar}(x) \land \text{Certified}(x)) \implies \text{Trusted}(x))$$
2. Anyone who is trusted and has clearance is permitted access:  
   $$\forall x ((\text{Trusted}(x) \land \text{Clearance}(x)) \implies \text{Permitted}(x))$$
3. Hypatia is a scholar: $\text{Scholar}(\text{hypatia})$
4. Hypatia is certified: $\text{Certified}(\text{hypatia})$
5. Hypatia has clearance: $\text{Clearance}(\text{hypatia})$

**Your Task**: Explain theoretically how an automated theorem prover (or Prolog's resolution engine) proves that **Hypatia is permitted access** ($\text{Permitted}(\text{hypatia})$).

**(a)** State the principle of **Resolution Refutation** and explain why we must negate the goal statement. *(3 Marks)*  
**(b)** Convert the Knowledge Base and the negated goal into a set of standard **CNF clauses**. Show your work for eliminating implications and distributing. *(4 Marks)*  
**(c)** Construct a **step-by-step Resolution Derivation Table** showing which pairs of clauses are resolved, the variable substitutions (unifications) applied, and the resolvent produced at each step, ending with the empty clause ($\Box$). *(6 Marks)*  
**(d)** Explain theoretically how Prolog uses **backward chaining** and **SLD resolution** on Horn clauses to answer this query. *(2 Marks)*

---
*(OR)*
---

#### Option 2 (Classical Planning & PDDL Approach): Autonomous Delivery Drone (15 Marks)
An autonomous delivery drone operates across three connected campus locations:  
$$\text{Depot} \longleftrightarrow \text{Engineering Building} \longleftrightarrow \text{Hostel}$$
The drone must deliver medical supplies from the Depot to the Hostel.
- **Constraints**:
  - The drone starts at the Depot.
  - The supplies package starts at the Depot.
  - The drone can carry at most one package at a time.
  - Flying between directly connected buildings consumes 1 hop.
  - Goal: The package is delivered at the Hostel, and the drone returns to the Depot.

**Your Task**: Provide a complete theoretical formulation of this planning problem using classical planning / PDDL concepts without worrying about exact syntax.

**(a)** **Domain vs. Problem Separation**: Explain the conceptual difference between the *Domain File* and the *Problem File* in PDDL. Why is this separation useful? *(3 Marks)*  
**(b)** **State Representation**: Define the object types and all state predicates needed to fully describe any world state in this domain. *(3 Marks)*  
**(c)** **Action Schemas (STRIPS)**: Define the actions:
  - $\text{FLY}(?drone, ?from, ?to)$
  - $\text{LOAD}(?drone, ?pkg, ?loc)$
  - $\text{UNLOAD}(?drone, ?pkg, ?loc)$  
  For each action, specify the **Parameters**, **Preconditions**, and **Effects** (clearly distinguishing between the **Add List** and **Delete List**). *(6 Marks)*  
**(d)** **Search Strategy**: Explain how a forward state-space planner (progression) explores the state space starting from the initial state to find a valid sequence of actions achieving the goal. *(3 Marks)*

---

# PART IV: Detailed Solutions & Marking Scheme

### Solutions to Section A (MCQs)
1. **(B) Optimality** — If $h(n) > h^*(n)$, A\* overestimates the cost of the optimal path, causing it to prematurely terminate on an inferior path.
2. **(B) $\alpha \ge \beta$** — When the current node's value exceeds $\beta$ (the minimum guarantee for the ancestor MIN node), the parent MIN node will never choose this branch; hence it is pruned.
3. **(B) Fail-First principle** — MRV chooses the variable with the fewest remaining legal values so that if a branch is going to fail, it fails immediately.
4. **(B) Preserves permutation validity** — Standard crossover duplicates cities and leaves other cities unvisited; Order Crossover (OX) preserves the permutation constraint.
5. **(B) Arc coverage difference** — Forward Checking checks only arcs directed from unassigned neighbors to the currently assigned variable ($Y \to X$). AC-3 propagates across all unassigned variable arcs ($Y \to Z$).
6. **(B) Unweighted graph with visited set** — BFS expands layer by layer ($d = 0, 1, 2 \dots$), finding the path with the fewest edges.
7. **(B) $[\neg Q]$** — $P$ and $\neg P$ are complementary literals that cancel each other, leaving the remaining literal $\neg Q$.
8. **(B) Eliminate existential quantifiers ($\exists$)** — Skolemization replaces $\exists$ with a Skolem constant or Skolem function.
9. **(C) They remain unchanged in the world** — This is the fundamental STRIPS assumption solving the Frame Problem.
10. **(B) Complete assignment with possible conflicts** — Min-Conflicts is a local search repair technique that begins with all variables assigned.

---

### Solutions to Section B (Midsem Tracing)

#### Solution to Question 1: A\* vs Greedy Best-First Search
**(a) A\* Search Tracing**:
- Frontier Priority Queue stores tuples ordered by $f(n) = g(n) + h(n)$:
  1. Start: $S$, $g(S)=0, h(S)=8 \implies f(S) = 8$. Frontier: $\{ (S, f=8, g=0) \}$.
  2. **Pop S** ($f=8$): Expand neighbors $A$ and $B$:
     - $A: g = 0 + 2 = 2, \quad f = 2 + h(A) = 2 + 6 = 8$
     - $B: g = 0 + 5 = 5, \quad f = 5 + h(B) = 5 + 3 = 8$
     - Frontier: $\{ (A, f=8, g=2), (B, f=8, g=5) \}$
  3. **Pop A** ($f=8$): Expand neighbors $C$ and $D$:
     - $C: g = 2 + 4 = 6, \quad f = 6 + h(C) = 6 + 5 = 11$
     - $D: g = 2 + 7 = 9, \quad f = 9 + h(D) = 9 + 2 = 11$
     - Frontier: $\{ (B, f=8, g=5), (C, f=11, g=6), (D, f=11, g=9) \}$
  4. **Pop B** ($f=8$): Expand neighbor $D$:
     - $D: g = 5 + 2 = 7, \quad f = 7 + h(D) = 7 + 2 = 9$ (Better path to $D$ found!)
     - Frontier: $\{ (D, f=9, g=7), (C, f=11, g=6), (D, f=11, g=9) \}$
  5. **Pop D** ($f=9, g=7$ via $B$): Expand neighbor $G$:
     - $G: g = 7 + 3 = 10, \quad f = 10 + h(G) = 10 + 0 = 10$
     - Frontier: $\{ (G, f=10, g=10), (C, f=11, g=6), (D, f=11, g=9) \}$
  6. **Pop G** ($f=10$): Goal reached!
- **Optimal Path**: $S \to B \to D \to G$. **Total Cost = 10**.

**(b) Greedy Best-First Search Tracing ($f = h$)**:
1. Start at $S$ ($h=8$). Expand $A (h=6)$ and $B (h=3)$.
2. **Pop B** (since $h(B) = 3 < h(A) = 6$). Expand $D (h=2)$.
3. **Pop D** (since $h(D) = 2$). Expand $G (h=0)$.
4. **Pop G** ($h=0$). Goal reached!
- Path found: $S \to B \to D \to G$. Cost = $5 + 2 + 3 = 10$.

**(c) Admissibility Check**:
- True shortest path costs to $G$:
  - $h^*(S) = 10 \implies h(S) = 8 \le 10$ (True)
  - $h^*(A) = 10 \implies h(A) = 6 \le 10$ (True)
  - $h^*(B) = 5 \implies h(B) = 3 \le 5$ (True)
  - $h^*(C) = 6 \implies h(C) = 5 \le 6$ (True)
  - $h^*(D) = 3 \implies h(D) = 2 \le 3$ (True)
- Since $h(n) \le h^*(n)$ for all nodes, the heuristic is **Admissible**. Therefore, A\* is guaranteed to return an optimal path.

---

#### Solution to Question 2: Adversarial Search (Volcano Game)
**(a) Game Tree for $N = 4$**:
```
                        MAX (N=4) [Value: -1]
                       /        |        \
                   (move 1)  (move 2)  (move 3)
                     /          |          \
             MIN (N=3)      MIN (N=2)      MIN (N=1)
             [Val: -1]      [Val: -1]      [Val: -1]
             /   |   \        /   \            |
           (1)  (2)  (3)    (1)   (2)         (1)
           /     |     \    /       \          |
        MAX(2) MAX(1)  (0) MAX(1)   (0)       (0)
       [+1]    [+1]   [-1]  [+1]   [-1]      [-1]
```
- From terminal node 0: When MIN reduces countdown to 0, MIN wins $\implies$ Utility = $-1$.
- At depth 1, MIN can choose move 3 (from $N=3$), move 2 (from $N=2$), or move 1 (from $N=1$) to reach 0 immediately.
- Thus, all three children of the root have value $-1$ for MIN.
- The root MAX node has children with values $\{-1, -1, -1\}$.
- Minimax Value at Root = $\max(-1, -1, -1) = \mathbf{-1}$.
- By tie-breaker rule (smallest move), MAX chooses **Move 1**.

**(b) Alpha-Beta Pruning Tracing**:
1. At root MAX: $\alpha = -\infty, \beta = +\infty$.
2. Explore first branch: Move 1 $\to$ MIN ($N=3$).
3. At MIN ($N=3$): $\alpha = -\infty, \beta = +\infty$.
   - Explore Move 1 $\to$ MAX ($N=2$) $\to \dots \to +1$.
   - Explore Move 2 $\to$ MAX ($N=1$) $\to \dots \to +1$.
   - Explore Move 3 $\to$ reaches 0 $\implies$ returns $-1$.
   - MIN updates $\beta = \min(+\infty, -1) = -1$.
   - MIN ($N=3$) returns $-1$.
4. Root MAX updates $\alpha = \max(-\infty, -1) = -1$.
5. Next branch: Move 2 $\to$ MIN ($N=2$) with $\alpha = -1, \beta = +\infty$.
   - Move 1 $\to$ MAX ($N=1$) $\to +1$.
   - Move 2 $\to$ reaches 0 $\implies$ returns $-1$.
   - MIN updates $\beta = \min(+\infty, -1) = -1$.
   - Here $\beta \le \alpha$ ($-1 \le -1$) holds! Cutoff occurs.
6. Optimal move remains **Move 1**, Optimal value is **$-1$**.

**(c) General Mathematical Rule**:
- If $N \pmod 4 \ne 0$: **MAX has a guaranteed forced win**. Optimal first move is $N \pmod 4$.
- If $N \pmod 4 == 0$: **MIN has a guaranteed forced win**. All MAX moves lead to a losing state (MAX picks move 1 by default).

---

#### Solution to Question 3: Local Search & Genetic Algorithms
**(a) Normal Hill Climbing Termination**:
- Terminates when for all generated neighbors $n' \in \text{Neighbors}(n)$, $\text{Cost}(n') \ge \text{Cost}(n)$ (no strictly improving neighbor exists).
- It fails to find global optima because it is purely greedy and gets stuck in **local minima** (suboptimal points better than all neighbors), **plateaux** (flat areas where gradients vanish), and **ridges**.

**(b) Order Crossover (OX) Step-by-Step**:
- Parent 1: `[D, | B, C, E, | A]`
- Parent 2: `[C, | A, D, B, | E]`
- Selected slice: indices 1 to 3 $\implies$ `[B, C, E]`.
- **Step 1**: Copy slice from Parent 1 directly into Child:
  $$\text{Child} = [\text{\_}, \mathbf{B}, \mathbf{C}, \mathbf{E}, \text{\_}]$$
- **Step 2**: Read Parent 2 starting after the slice (index 4) wrapping around:
  - Parent 2 sequence from index 4: `E -> C -> A -> D -> B`
- **Step 3**: Filter out cities already in Child (`B, C, E`):
  - Remaining cities in order: `A`, then `D`.
- **Step 4**: Place remaining cities into empty slots of Child in order (index 4, then index 0):
  - Index 4 gets `A`
  - Index 0 gets `D`
- **Resulting Child**:
  $$\text{Child} = [\mathbf{D}, \mathbf{B}, \mathbf{C}, \mathbf{E}, \mathbf{A}]$$

---

#### Solution to Question 4: CSP & Arc Consistency (AC-3)
**(a) Initial Queue**:
Arcs for binary constraints $X < Y$ and $Y < Z$:
$$\text{Queue} = \{ (X, Y), (Y, X), (Y, Z), (Z, Y) \}$$

**(b) Pruning Steps**:
1. Pop $(X, Y)$ ($X < Y$):
   - For $x=3 \in D_X$, there is no $y \in \{1, 2, 3\}$ such that $3 < y$.
   - Remove 3 from $D_X \implies D_X = \{1, 2\}$.
2. Pop $(Y, Z)$ ($Y < Z$):
   - For $y=3 \in D_Y$, there is no $z \in \{1, 2, 3\}$ such that $3 < z$.
   - Remove 3 from $D_Y \implies D_Y = \{1, 2\}$.
3. Pop $(Z, Y)$ ($Y < Z$):
   - For $z=1 \in D_Z$, there is no $y \in \{1, 2\}$ such that $y < 1$.
   - Remove 1 from $D_Z \implies D_Z = \{2, 3\}$.
4. Re-check $(X, Y)$ with $D_Y = \{1, 2\}$:
   - For $x=2 \in D_X$, the only $y > 2$ is 3, which is no longer in $D_Y$.
   - Remove 2 from $D_X \implies D_X = \{1\}$.
5. Re-check $(Y, Z)$ with $D_X = \{1\}, D_Z = \{2, 3\}$:
   - For $y=1 \in D_Y$, $y < 2$ (valid).
   - For $y=2 \in D_Y$, $y < 3$ (valid).
   - But for $(Y, X)$, $y$ must be $> x$. Since $D_X = \{1\}$, $y=1$ has no support ($1 > 1$ is false).
   - Remove 1 from $D_Y \implies D_Y = \{2\}$.
6. Re-check $(Z, Y)$ with $D_Y = \{2\}$:
   - For $z=2 \in D_Z$, no $y \in \{2\}$ satisfies $y < 2$.
   - Remove 2 from $D_Z \implies D_Z = \{3\}$.

- **Final Arc-Consistent Domains**:
  $$\mathbf{D_X = \{1\}, \quad D_Y = \{2\}, \quad D_Z = \{3\}}$$
*(AC-3 completely solved the CSP without any backtracking!)*

---

### Solutions to Section C (Endsem Long Question)

#### Solution to Option 1: Logic & Resolution Refutation
**(a) Principle of Resolution Refutation**:
- Resolution Refutation is a proof technique based on **reductio ad absurdum** (Proof by Contradiction).
- To prove that a Knowledge Base entails a goal $G$ ($KB \models G$), we assert $\neg G$ into the knowledge base:
  $$\text{Check if } KB \land \neg G \text{ is unsatisfiable (contradictory).}$$
- If resolving clauses from $KB \cup \{\neg G\}$ derives the empty clause ($\Box$), it is mathematically impossible for $\neg G$ to be true. Therefore, $G$ must be true.

**(b) CNF Conversion**:
- Statement 1: $\forall x ((\text{Scholar}(x) \land \text{Certified}(x)) \implies \text{Trusted}(x))$
  - Implication elimination: $\neg(\text{Scholar}(x) \land \text{Certified}(x)) \lor \text{Trusted}(x)$
  - De Morgan's: $\neg \text{Scholar}(x) \lor \neg \text{Certified}(x) \lor \text{Trusted}(x)$
  - Standardize variable: $C_1 = [\neg \text{Scholar}(X_1), \neg \text{Certified}(X_1), \text{Trusted}(X_1)]$
- Statement 2: $\forall x ((\text{Trusted}(x) \land \text{Clearance}(x)) \implies \text{Permitted}(x))$
  - De Morgan's: $\neg \text{Trusted}(x) \lor \neg \text{Clearance}(x) \lor \text{Permitted}(x)$
  - Standardize variable: $C_2 = [\neg \text{Trusted}(X_2), \neg \text{Clearance}(X_2), \text{Permitted}(X_2)]$
- Facts:
  - $C_3 = [\text{Scholar}(\text{hypatia})]$
  - $C_4 = [\text{Certified}(\text{hypatia})]$
  - $C_5 = [\text{Clearance}(\text{hypatia})]$
- Negated Goal:
  - $C_6 = [\neg \text{Permitted}(\text{hypatia})]$

**(c) Resolution Derivation Table**:

| Step | Resolve Clause A | Resolve Clause B | Unification / Substitution | Resolvent Produced |
|---|---|---|---|---|
| **R1** | $C_6: [\neg \text{Permitted}(\text{hypatia})]$ | $C_2: [\neg \text{Trusted}(X_2), \neg \text{Clearance}(X_2), \text{Permitted}(X_2)]$ | $\{X_2 / \text{hypatia}\}$ | $C_7: [\neg \text{Trusted}(\text{hypatia}), \neg \text{Clearance}(\text{hypatia})]$ |
| **R2** | $C_7$ | $C_5: [\text{Clearance}(\text{hypatia})]$ | None (identical constant) | $C_8: [\neg \text{Trusted}(\text{hypatia})]$ |
| **R3** | $C_8: [\neg \text{Trusted}(\text{hypatia})]$ | $C_1: [\neg \text{Scholar}(X_1), \neg \text{Certified}(X_1), \text{Trusted}(X_1)]$ | $\{X_1 / \text{hypatia}\}$ | $C_9: [\neg \text{Scholar}(\text{hypatia}), \neg \text{Certified}(\text{hypatia})]$ |
| **R4** | $C_9$ | $C_3: [\text{Scholar}(\text{hypatia})]$ | None | $C_{10}: [\neg \text{Certified}(\text{hypatia})]$ |
| **R5** | $C_{10}: [\neg \text{Certified}(\text{hypatia})]$ | $C_4: [\text{Certified}(\text{hypatia})]$ | None | **$\Box$ (Empty Clause / Contradiction)** |

- **Conclusion**: The derivation of the empty clause ($\Box$) proves that Hypatia is permitted access. $\blacksquare$

**(d) Prolog's Execution**:
- Prolog represents rules as Horn clauses (`Head :- Body`).
- Prolog starts with the goal query `?- permitted(hypatia).` and searches top-down for matching rule heads (**backward chaining**).
- It unifies variables, reduces the query to subgoals `trusted(hypatia), clearance(hypatia)`, recursively proves each subgoal against facts, and backtracks if any branch fails.

---

#### Solution to Option 2: Classical Planning & PDDL
**(a) Domain vs Problem File**:
- **Domain File**: Defines the generic ontology and operational rules of the environment — object types, relational predicates, and parameterized action schemas (preconditions, add/delete effects). It is independent of specific problem instances.
- **Problem File**: Instantiates the domain for a specific scenario by declaring actual objects (e.g. `drone1`, `depot`), the initial state of the world, and the goal condition.
- **Why separate?** Modularity and reusability: the same drone delivery domain can solve hundreds of different delivery tasks without redefining the actions.

**(b) State Representation**:
- **Types**: `drone`, `package`, `location`
- **Predicates**:
  - `(at ?d - drone ?loc - location)`: Drone is at a given location.
  - `(pkg-at ?p - package ?loc - location)`: Package is at a location.
  - `(carrying ?d - drone ?p - package)`: Drone is carrying a package.
  - `(empty-handed ?d - drone)`: Drone is not carrying any package.
  - `(connected ?loc1 ?loc2 - location)`: Bidirectional connectivity between buildings.

**(c) STRIPS Action Schemas**:

1. **$\text{FLY}(?d - \text{drone}, ?from - \text{location}, ?to - \text{location})$**:
   - **Preconditions**: `(at ?d ?from)` $\land$ `(connected ?from ?to)`
   - **Add List**: `(at ?d ?to)`
   - **Delete List**: `(at ?d ?from)`

2. **$\text{LOAD}(?d - \text{drone}, ?p - \text{package}, ?loc - \text{location})$**:
   - **Preconditions**: `(at ?d ?loc)` $\land$ `(pkg-at ?p ?loc)` $\land$ `(empty-handed ?d)`
   - **Add List**: `(carrying ?d ?p)`
   - **Delete List**: `(pkg-at ?p ?loc)`, `(empty-handed ?d)`

3. **$\text{UNLOAD}(?d - \text{drone}, ?p - \text{package}, ?loc - \text{location})$**:
   - **Preconditions**: `(at ?d ?loc)` $\land$ `(carrying ?d ?p)`
   - **Add List**: `(pkg-at ?p ?loc)`, `(empty-handed ?d)`
   - **Delete List**: `(carrying ?d ?p)`

**(d) Forward State-Space Planning (Progression)**:
- Starts at Initial State:
  $$S_0 = \{\text{at}(\text{drone}, \text{depot}), \text{pkg-at}(\text{pkg}, \text{depot}), \text{empty-handed}(\text{drone}), \text{connections}\dots\}$$
- **Step 1**: The planner checks which actions have preconditions satisfied in $S_0$. $\text{LOAD}(\text{drone}, \text{pkg}, \text{depot})$ is applicable.
- **Step 2**: Apply effects: delete `empty-handed` and `pkg-at`, add `carrying`.
- **Step 3**: From the new state, $\text{FLY}(\text{drone}, \text{depot}, \text{eng})$ is applied, followed by $\text{FLY}(\text{drone}, \text{eng}, \text{hostel})$.
- **Step 4**: Apply $\text{UNLOAD}(\text{drone}, \text{pkg}, \text{hostel})$.
- **Step 5**: Apply $\text{FLY}$ actions back to `depot`.
- The planner stops because all goal predicates $\{\text{pkg-at}(\text{pkg}, \text{hostel}), \text{at}(\text{drone}, \text{depot})\}$ are satisfied.
- Output Plan: `[LOAD, FLY, FLY, UNLOAD, FLY, FLY]`.
