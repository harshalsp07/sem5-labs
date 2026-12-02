import React, { useState, useMemo } from 'react';
import {
  BookOpen,
  Cpu,
  Database,
  Calculator,
  FileText,
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  AlertTriangle,
  Layers,
  GitBranch,
  ArrowRight,
  Table,
  BarChart3,
  Eye,
  EyeOff,
  Award,
  Search,
  Sparkles,
  Terminal,
  Scale,
  Clock
} from 'lucide-react';

// ============================================================================
// DATA: WRITTEN END-SEMESTER EXAM QUESTION BANK (NON-MCQ, FULL SOLUTIONS)
// ============================================================================
const EXAM_QUESTIONS = [
  {
    id: 'Q1',
    lecture: 'Lecture 27',
    topic: 'BNLJ vs. Grace Hash Join',
    marks: 10,
    difficulty: 'Core Numerical',
    question:
      'Table R has M = 5,000 pages and Table S has N = 20,000 pages. The DBMS allocates B = 102 buffer pool frames (so B - 2 = 100) for the join operator. (a) Compute the disk I/O cost of Block Nested Loop Join (BNLJ) with R as the outer relation. (b) Verify if a 2-pass Grace Hash Join is feasible and compute its total disk I/O cost. (c) How many times faster is Grace Hash Join than BNLJ for this query? (d) What would happen to BNLJ cost if S were mistakenly chosen as the outer relation?',
    solution: [
      {
        heading: '(a) Block Nested Loop Join (R as Outer)',
        body: 'Formula: Cost_BNLJ = M + ⌈M / (B - 2)⌉ × N.\nNumber of outer chunks of R = ⌈5,000 / 100⌉ = 50 chunks.\nFor each chunk, S (20,000 pages) is scanned once.\nCost = 5,000 + (50 × 20,000) = 5,000 + 1,000,000 = 1,005,000 disk I/Os.'
      },
      {
        heading: '(b) Grace Hash Join Feasibility & Cost',
        body: 'Memory condition for 2-pass Grace Hash Join: B > √min(M, N).\nHere, min(M, N) = M = 5,000, and √5,000 ≈ 70.71.\nSince B = 102 > 70.71, Grace Hash Join IS feasible!\n• Partitioning Phase (read & write both R and S): 2(M + N) = 2(5,000 + 20,000) = 50,000 I/Os.\n• Probing Phase (read all buckets of R and S): M + N = 25,000 I/Os.\n• Total Cost = 3(M + N) = 3 × 25,000 = 75,000 disk I/Os.'
      },
      {
        heading: '(c) Speedup Factor',
        body: 'Speedup = Cost_BNLJ / Cost_GraceHash = 1,005,000 / 75,000 = 13.4× faster.'
      },
      {
        heading: '(d) If S is Chosen as Outer (Violating the Golden Rule)',
        body: 'Outer chunks of S = ⌈20,000 / 100⌉ = 200 chunks.\nCost = N + ⌈N / (B - 2)⌉ × M = 20,000 + (200 × 5,000) = 1,020,000 I/Os.\nThis wastes 15,000 extra I/Os compared to choosing the smaller relation R as outer.'
      }
    ]
  },
  {
    id: 'Q2',
    lecture: 'Lecture 27',
    topic: 'Sort-Merge Join & Duplicate Degradation',
    marks: 8,
    difficulty: 'Conceptual + Analytical',
    question:
      'Explain the two phases of Sort-Merge Join (SMJ) and state its memory requirement for 2-pass execution. Why does Sort-Merge Join degrade severely in performance when there are massive numbers of duplicate join keys in both relations? Also state two scenarios where SMJ is strictly preferred over Grace Hash Join.',
    solution: [
      {
        heading: '1. Two Phases of Sort-Merge Join',
        body: '• Phase 1 (Sort Phase): Sort relation R on join attribute A and relation S on join attribute B using External Merge Sort. Cost = Sort(R) + Sort(S). (Zero if already sorted via clustered B+trees.)\n• Phase 2 (Merge Phase): Maintain two cursors p_R and p_S. Scan both sorted relations simultaneously; advance the cursor pointing to the smaller key. When p_R.A == p_S.B, emit the Cartesian product of all matching duplicate tuples.\n• Total Cost (normal case): Sort(R) + Sort(S) + (M + N).\n• 2-Pass Memory Requirement: B > √max(M, N) (so both relations can be sorted in 2 passes).'
      },
      {
        heading: '2. Why Massive Duplicates Cause Degradation',
        body: 'When a join key k appears many times in both R and S, the merge phase must emit every pair (r, s) where r.A = s.B = k. For each matching tuple r in R, the cursor p_S must be rewound (backed up) to the start of the duplicate group in S. If the duplicate group in S is larger than the available RAM buffer, rewinding p_S forces repeated disk re-reads of those pages. In the extreme worst case (all tuples share the same join key), SMJ degrades from linear O(M + N) merge cost to quadratic O(M × N) disk I/Os.'
      },
      {
        heading: '3. Two Scenarios Where SMJ Beats Grace Hash Join',
        body: '1. Pre-Sorted Inputs: If R and S already have clustered B+tree indexes on the join keys, Sort(R) = Sort(S) = 0, giving a total cost of M + N (3× cheaper than Grace Hash Join\'s 3(M + N)).\n2. Downstream Ordering Requirements: SMJ outputs tuples sorted on the join key. If the query contains ORDER BY R.A or GROUP BY R.A, downstream operators receive sorted input for free, whereas Hash Join produces pseudo-random output requiring an extra external sort.'
      }
    ]
  },
  {
    id: 'Q3',
    lecture: 'Lecture 27',
    topic: 'Hybrid Hash Join & Non-Equijoin Limitation',
    marks: 8,
    difficulty: 'Conceptual',
    question:
      '(a) Derive the memory bound B > √M for Grace Hash Join. (b) Explain how Hybrid Hash Join improves upon Grace Hash Join when buffer memory B is moderately larger than √M. (c) Why can the PostgreSQL optimizer NOT use a Hash Join for the query: SELECT * FROM R JOIN S ON R.val < S.val?',
    solution: [
      {
        heading: '(a) Derivation of Grace Hash Join Memory Bound',
        body: 'During the Partitioning Phase, 1 frame is used as the input buffer and (B - 1) frames are used as output buffers, creating (B - 1) disk partitions of R.\nAssuming uniform hashing, the average size of each partition R_i is ≈ M / (B - 1) pages.\nDuring the Probing Phase, an entire partition R_i must fit into the in-memory hash table buffer (at most B - 2 frames, leaving 1 frame for streaming S_i and 1 for output).\nTherefore: M / (B - 1) ≤ B - 2  ⇒  (B - 1)(B - 2) ≥ M  ⇒  B² ≈ M  ⇒  B > √M (specifically B > √min(M, N)).'
      },
      {
        heading: '(b) How Hybrid Hash Join Saves Disk I/Os',
        body: 'When B is moderately larger than √M (i.e., √M < B < M), Grace Hash Join wastes extra RAM by writing ALL partitions to disk and reading them back.\nHybrid Hash Join allocates only as many output buffers as needed for disk partitions (say k partitions) and dedicates the remaining memory frames to build an in-memory hash table for Partition 0 (R_0) immediately during the partitioning pass.\nThen, while partitioning S, any tuple hashing to Partition 0 probes R_0 immediately in RAM and emits results without ever writing R_0 or S_0 to disk! This eliminates 2 × (|R_0| + |S_0|) disk I/Os.'
      },
      {
        heading: '(c) Why Hash Join Fails for R.val < S.val',
        body: 'Hash functions are designed to destroy value ordering and scatter keys uniformly across buckets. Hashing only guarantees the equality implication: r.A == s.B ⇒ h(r.A) == h(s.B).\nFor a range/inequality condition (R.val < S.val or R.val ≠ S.val), knowing h(r.val) tells us nothing about which buckets contain larger or smaller values in S—a matching tuple could reside in ANY bucket. Thus, the optimizer must fall back to Block Nested Loop Join (or Sort-Merge/Index-based methods where applicable).'
      }
    ]
  },
  {
    id: 'Q4',
    lecture: 'Lecture 27',
    topic: 'Index Nested Loop Join (Clustered vs. Unclustered)',
    marks: 8,
    difficulty: 'Numerical + Conceptual',
    question:
      'Relation R has M = 200 pages with m = 2,000 tuples. Relation S has N = 5,000 pages with n = 500,000 tuples and has a B+tree index of height H = 3 on join attribute S.B. On average, each tuple of R matches 5 tuples in S. Compute the I/O cost of Index Nested Loop Join (INLJ) with R as outer if: (a) S.B has a Clustered B+tree index, and (b) S.B has an Unclustered B+tree index. (c) Compare both against Block Nested Loop Join (BNLJ) with B = 52 buffer frames.',
    solution: [
      {
        heading: '(a) INLJ with Clustered B+tree Index',
        body: 'Formula: Cost_INLJ = M + m × C_probe.\nFor a Clustered B+tree, matching records for a key are stored contiguously on the same leaf/data page(s), so C_probe ≈ Height + 1 = 3 + 1 = 4 I/Os per outer tuple.\nCost = 200 + (2,000 × 4) = 200 + 8,000 = 8,200 disk I/Os.'
      },
      {
        heading: '(b) INLJ with Unclustered B+tree Index',
        body: 'For an Unclustered B+tree, each of the 5 matching records may reside on a different random data page.\nC_probe ≈ Height + (matching records × 1) = 3 + 5 = 8 I/Os per outer tuple.\nCost = 200 + (2,000 × 8) = 200 + 16,000 = 16,200 disk I/Os.'
      },
      {
        heading: '(c) Comparison with BNLJ (B = 52 ⇒ B - 2 = 50)',
        body: 'BNLJ (R outer): Cost = M + ⌈M / (B - 2)⌉ × N = 200 + ⌈200 / 50⌉ × 5,000 = 200 + (4 × 5,000) = 20,200 I/Os.\nConclusion: Because outer R is very small (only 2,000 tuples) while inner S is huge (5,000 pages), BOTH Clustered INLJ (8,200 I/Os) and Unclustered INLJ (16,200 I/Os) outperform BNLJ (20,200 I/Os). However, if m were larger (e.g., 10,000 tuples), Unclustered INLJ would rapidly become worse than BNLJ.'
      }
    ]
  },
  {
    id: 'Q5',
    lecture: 'Lecture 27',
    topic: 'Naive NLJ vs. BNLJ & The Golden Rule',
    marks: 6,
    difficulty: 'Analytical',
    question:
      'Prove mathematically why the "Golden Rule of Nested Loop Joins" states that the smaller relation (in disk pages) should always be chosen as the outer relation in Block Nested Loop Join (BNLJ). Also state the best-case condition and cost for BNLJ.',
    solution: [
      {
        heading: '1. Mathematical Proof',
        body: 'Let M < N be the page counts of R and S, and let K = B - 2 be the outer buffer capacity.\n• Option 1 (R outer, S inner): Cost_1 = M + ⌈M / K⌉ · N ≈ M + (M·N)/K.\n• Option 2 (S outer, R inner): Cost_2 = N + ⌈N / K⌉ · M ≈ N + (M·N)/K.\nNotice that the second term (M·N)/K is identical (modulo ceiling rounding) in both cases, while the first term is M vs. N.\nSince M < N, Cost_1 < Cost_2! Furthermore, when ceiling effects occur, ⌈M/K⌉ results in fewer outer chunks and less wasted partial-block padding.'
      },
      {
        heading: '2. Best-Case Condition & Cost',
        body: 'If the smaller relation fits completely into the outer buffer frames (i.e., M ≤ B - 2), then ⌈M / (B - 2)⌉ = 1.\nTotal Cost = M + 1 · N = M + N page reads — each relation is read from disk only once!'
      }
    ]
  },
  {
    id: 'Q6',
    lecture: 'Lecture 28',
    topic: 'PostgreSQL Cost Model & SSD Tuning',
    marks: 8,
    difficulty: 'Numerical + Conceptual',
    question:
      '(a) A table orders has P = 4,000 disk pages and T = 250,000 tuples. Using PostgreSQL\'s default cost parameters (seq_page_cost = 1.0, cpu_tuple_cost = 0.01, cpu_operator_cost = 0.0025), compute the exact estimated cost of a Sequential Scan for: SELECT * FROM orders WHERE total_amt > 500 AND status = \'SHIPPED\'; (note: 2 comparison operators per row). (b) Why does PostgreSQL default random_page_cost to 4.0, and why should a DBA reduce it to ≈ 1.1 on NVMe SSDs?',
    solution: [
      {
        heading: '(a) Step-by-Step Sequential Scan Cost Calculation',
        body: '1. Disk I/O Cost = P × seq_page_cost = 4,000 × 1.0 = 4,000.0 cost units.\n2. CPU Tuple Processing Cost = T × cpu_tuple_cost = 250,000 × 0.01 = 2,500.0 cost units.\n3. CPU Operator Evaluation Cost: There are 2 comparison operators evaluated per tuple (total_amt > 500 and status = \'SHIPPED\').\n   Worst-case operator cost = 250,000 × 2 × 0.0025 = 1,250.0 cost units.\n   (Note: If short-circuiting is ignored in standard worst-case estimation, we count all filter ops; for 1 op it would be 625.0.)\n4. Total Estimated Cost = 4,000.0 + 2,500.0 + 1,250.0 = 7,750.0 cost units.'
      },
      {
        heading: '(b) random_page_cost on HDD vs. NVMe SSD',
        body: '• Default 4.0 (HDD Justification): Mechanical hard disk drives have spinning platters and physical read/write arms. Random I/O requires mechanical head repositioning (seek time + rotational latency), making random page reads 4× to 10× slower than sequential scans.\n• Tuning to 1.1 (NVMe SSD): Solid-state drives have no moving mechanical parts; random page access latency is nearly identical to sequential access. Leaving random_page_cost = 4.0 artificially penalizes Index Scans, tricking the optimizer into choosing slow Full Table Sequential Scans. Lowering it to ≈ 1.1 encourages the optimizer to utilize B+tree index scans effectively.'
      }
    ]
  },
  {
    id: 'Q7',
    lecture: 'Lecture 28',
    topic: 'Selectivity & Cardinality Estimation',
    marks: 8,
    difficulty: 'Core Numerical',
    question:
      'Table R contains T(R) = 1,000,000 tuples stored across 20,000 pages. Column A is an integer ranging from min(A) = 1 to max(A) = 1,000 with V(A, R) = 500 distinct values. Under uniformity and independence assumptions, compute the selectivity and estimated output rows for:\n(a) WHERE A = 400\n(b) WHERE A > 750\n(c) WHERE A = 400 OR A > 750\n(d) WHERE NOT (A > 750)',
    solution: [
      {
        heading: '(a) Equality Predicate: WHERE A = 400',
        body: 'sel(A = 400) = 1 / V(A, R) = 1 / 500 = 0.002.\nEstimated Rows = 1,000,000 × 0.002 = 2,000 tuples.'
      },
      {
        heading: '(b) Range Predicate: WHERE A > 750',
        body: 'sel(A > 750) = (max(A) - 750) / (max(A) - min(A)) = (1,000 - 750) / (1,000 - 1) = 250 / 999 ≈ 0.25025.\nEstimated Rows = 1,000,000 × (250 / 999) ≈ 250,250 tuples.\n(Note: Approximating the denominator as 1,000 gives 0.25 ⇒ 250,000 tuples; state the exact formula first in exams!)'
      },
      {
        heading: '(c) Disjunction: WHERE A = 400 OR A > 750',
        body: '• Using the standard Independence Inclusion-Exclusion formula:\n  sel(P1 ∨ P2) = sel(P1) + sel(P2) - sel(P1) × sel(P2)\n  = 0.002 + 0.25025 - (0.002 × 0.25025) = 0.25225 - 0.0005005 = 0.25175.\n  Estimated Rows ≈ 251,750 tuples.\n• Bonus Insight (Mutual Exclusion): Because A = 400 and A > 750 are logically disjoint (cannot both be true simultaneously), a smart optimizer recognizes P1 ∧ P2 = ∅, giving sel = 0.002 + 0.25025 = 0.25225 ⇒ 252,250 tuples.'
      },
      {
        heading: '(d) Negation: WHERE NOT (A > 750)',
        body: 'sel(¬P) = 1 - sel(P) = 1 - 0.25025 = 0.74975.\nEstimated Rows ≈ 749,750 tuples.'
      }
    ]
  },
  {
    id: 'Q8',
    lecture: 'Lecture 28',
    topic: 'Equi-Width vs. Equi-Height Histograms',
    marks: 10,
    difficulty: 'Constructive + Conceptual',
    question:
      'Construct (a) an Equi-Width histogram and (b) an Equi-Height (Equi-Depth) histogram, each with B = 4 buckets, for the sorted dataset: [2, 2, 2, 2, 3, 3, 4, 10, 20, 100]. (c) Explain clearly why modern DBMSs prefer Equi-Height histograms over Equi-Width histograms, and how MCV lists complement them in PostgreSQL.',
    solution: [
      {
        heading: '(a) Equi-Width Histogram (4 Buckets)',
        body: 'Total range = [min, max] = [2, 100].\nBucket Width = (100 - 2) / 4 = 98 / 4 = 24.5.\n• Bucket 1 [2.0, 26.5): contains {2, 2, 2, 2, 3, 3, 4, 10, 20} ⇒ 9 tuples\n• Bucket 2 [26.5, 51.0): contains {} ⇒ 0 tuples\n• Bucket 3 [51.0, 75.5): contains {} ⇒ 0 tuples\n• Bucket 4 [75.5, 100.0]: contains {100} ⇒ 1 tuple\nNotice the severe flaw: 90% of the data is crammed into Bucket 1, while Buckets 2 and 3 are completely wasted because of the single outlier 100!'
      },
      {
        heading: '(b) Equi-Height (Equi-Depth) Histogram (4 Buckets)',
        body: 'Total tuples T = 10. Target tuples per bucket = 10 / 4 = 2.5 tuples (so 2 or 3 tuples per bucket).\nPartitioning the sorted list evenly by count:\n• Bucket 1: {2, 2, 2} ⇒ Range [2, 2] (3 tuples)\n• Bucket 2: {2, 3} ⇒ Range [2, 3] (2 tuples)\n• Bucket 3: {3, 4, 10} ⇒ Range [3, 10] (3 tuples)\n• Bucket 4: {20, 100} ⇒ Range [10, 100] (2 tuples)\n(Boundary thresholds stored as histogram_bounds = {2, 2, 3, 10, 100}.)'
      },
      {
        heading: '(c) Why Equi-Height is Superior + Role of MCV Lists',
        body: '• Superiority: Equi-Height dynamically allocates narrow, high-resolution bucket boundaries to dense regions ([2, 3, 4]) while isolating sparse regions and extreme outliers (100) into a single wide bucket without distorting the rest of the distribution.\n• MCV Complement: In PostgreSQL, the top frequent values (e.g., 2 occurring 40% of the time) are extracted into a Most Common Values (MCV) list (most_common_vals & most_common_freqs) for exact equality lookups, while the Equi-Height histogram models only the remaining long-tail values.'
      }
    ]
  },
  {
    id: 'Q9',
    lecture: 'Lecture 28',
    topic: 'Range Interpolation on Equi-Height Histograms',
    marks: 8,
    difficulty: 'Core Numerical',
    question:
      'A table has T = 2,000 tuples and an Equi-Height histogram on column score with 4 buckets defined by boundaries: Bucket 0: [0, 40], Bucket 1: [40, 65], Bucket 2: [65, 85], Bucket 3: [85, 100]. Estimate the number of tuples matching the query: SELECT * FROM exam WHERE score BETWEEN 50 AND 90;',
    solution: [
      {
        heading: '1. Tuples per Bucket',
        body: 'Since it is an Equi-Height histogram with 4 buckets and 2,000 tuples:\nTuples per bucket = 2,000 / 4 = 500 tuples.'
      },
      {
        heading: '2. Bucket-by-Bucket Overlap Calculation for [50, 90]',
        body: '• Bucket 0 [0, 40]: No overlap ⇒ 0 tuples.\n• Bucket 1 [40, 65]: Partial overlap is [50, 65].\n  Fraction = (65 - 50) / (65 - 40) = 15 / 25 = 0.60.\n  Estimated rows = 0.60 × 500 = 300 tuples.\n• Bucket 2 [65, 85]: Completely contained within [50, 90]!\n  Fraction = 1.0.\n  Estimated rows = 1.0 × 500 = 500 tuples.\n• Bucket 3 [85, 100]: Partial overlap is [85, 90].\n  Fraction = (90 - 85) / (100 - 85) = 5 / 15 = 1/3 ≈ 0.3333.\n  Estimated rows = (1/3) × 500 ≈ 166.7 tuples.'
      },
      {
        heading: '3. Total Estimated Cardinality',
        body: 'Total Estimated Rows = 0 + 300 + 500 + 166.7 = 966.7 ≈ 967 tuples.'
      }
    ]
  },
  {
    id: 'Q10',
    lecture: 'Lecture 28',
    topic: 'Attribute Independence Failure, Error Cascade & Extended Statistics',
    marks: 8,
    difficulty: 'Scenario + Conceptual',
    question:
      'Explain the "Catastrophic Error Cascade" in query optimization. Using a concrete example (such as make and model in a vehicle table), demonstrate mathematically how the Attribute Independence Assumption causes severe cardinality underestimation and bad join plan selection. How do PostgreSQL Extended Multi-Column Statistics solve this problem?',
    solution: [
      {
        heading: '1. The Catastrophic Error Cascade',
        body: 'Because join cost formulas are non-linear and depend on input cardinalities from child operators, a 10× estimation error at a base table scan compounds across joins: 10× at level 1 → 100× at level 2 → 10,000× at the root. This causes the optimizer to select catastrophic physical plans (e.g., picking an Index Nested Loop Join expecting 10 outer rows when there are actually 100,000 rows, causing hours of random disk seeks).'
      },
      {
        heading: '2. Failure of Independence (Concrete Example)',
        body: 'Consider a cars table with 1,000,000 rows, V(make) = 100, V(model) = 1,000.\nQuery: WHERE make = \'Audi\' AND model = \'R8\'.\n• Optimizer (Independence Assumption): sel = (1/100) × (1/1,000) = 0.00001 ⇒ Estimates 1,000,000 × 10⁻⁵ = 10 cars.\n• Physical Reality: Every \'R8\' is manufactured by \'Audi\' (functional dependency model → make). Actual matching rows ≈ 1,000 cars.\n• Result: 100× underestimation!'
      },
      {
        heading: '3. PostgreSQL Remedy: Extended Multi-Column Statistics',
        body: 'DBAs define multi-column statistics explicitly:\nCREATE STATISTICS car_make_model_stat (dependencies, mcv) ON make, model FROM cars;\nANALYZE cars;\n• Functional Dependencies (dependencies): Computes correlation coefficients (0.0 to 1.0) measuring how strongly one column determines another.\n• Multivariate MCV (mcv): Builds joint frequency tables for pairs/combinations of column values, eliminating independence errors.'
      }
    ]
  },
  {
    id: 'Q11',
    lecture: 'Lecture 28',
    topic: 'Logical vs. Physical Plans & System Catalogs',
    marks: 6,
    difficulty: 'Short Answer / Diagram',
    question:
      '(a) Trace the complete Query Optimization Pipeline from a SQL string to execution. (b) Distinguish clearly between a Logical Query Plan and a Physical Query Plan using an example. (c) In PostgreSQL, which system catalog stores table-level page/tuple counts, which view stores column-level histograms/MCVs, and how are they kept updated?',
    solution: [
      {
        heading: '(a) Query Optimization Pipeline',
        body: '1. SQL Query String → 2. Parser & Lexer (produces Abstract Syntax Tree / AST) → 3. Logical Query Plan (Relational Algebra Tree) → 4. Query Rewriter (Heuristic rules, predicate pushdown, view expansion) → 5. Cost-Based Optimizer (evaluates join orders, access paths, and physical algorithms using Catalog Statistics) → 6. Physical Execution Plan (executed by the Volcano Iterator Engine).'
      },
      {
        heading: '(b) Logical vs. Physical Query Plan',
        body: '• Logical Plan: Tree of relational algebra operators (σ, π, ⋈, γ) stating WHAT operations happen, independent of indexes or memory. Example: π_name(σ_{sal>80k}(instructor) ⋈ department).\n• Physical Plan: Concrete algorithmic operators stating HOW data is accessed and combined (e.g., Index Scan on inst_salary_idx, Seq Scan on department, Hash Join with Build: dept, Probe: inst). One logical plan maps to many candidate physical plans.'
      },
      {
        heading: '(c) PostgreSQL System Catalogs',
        body: '• Table-level statistics: Stored in pg_class (reltuples for live row count, relpages for 8 KB page count).\n• Column-level statistics: Exposed via pg_stats (null_frac, avg_width, n_distinct, most_common_vals, most_common_freqs, histogram_bounds).\n• Maintenance: Populated and refreshed asynchronously by background AUTOVACUUM / manual ANALYZE commands via periodic row sampling (never scanned live during optimization).'
      }
    ]
  },
  {
    id: 'Q12',
    lecture: 'Lecture 27 & 28',
    topic: 'Integrated Optimizer Decision Problem',
    marks: 10,
    difficulty: 'End-Sem Synthesis',
    question:
      'You are designing the cost-based optimizer for a database with B = 60 buffer frames. You need to execute: SELECT * FROM Student S JOIN Enrollment E ON S.sid = E.sid ORDER BY S.sid;\nGiven: Student S has M = 1,000 pages (50,000 tuples), Enrollment E has N = 4,000 pages (200,000 tuples). Neither table fits in memory. Analyze the following three scenarios and justify which physical join algorithm wins in each:\n(a) Both S and E have clustered B+tree indexes on sid.\n(b) Neither table has any index on sid, and the ORDER BY clause is removed.\n(c) The query has an additional filter WHERE S.sid = 42 (yielding 1 student row) and E has an unclustered B+tree index on sid (avg 5 enrollments per student).',
    solution: [
      {
        heading: '(a) Both Clustered on sid + ORDER BY S.sid',
        body: 'Winner: Sort-Merge Join (SMJ).\n• Because both relations are already presorted via clustered B+trees on sid, Sort(S) = 0 and Sort(E) = 0.\n• Merge Cost = M + N = 1,000 + 4,000 = 5,000 I/Os.\n• Bonus: SMJ emits tuples already sorted by S.sid, satisfying ORDER BY S.sid for free! (Grace Hash Join would cost 3(M+N) = 15,000 I/Os PLUS an extra external sort for ORDER BY.)'
      },
      {
        heading: '(b) No Indexes & No ORDER BY',
        body: 'Winner: Grace Hash Join.\n• First check memory feasibility: B = 60 > √min(1,000, 4,000) = √1,000 ≈ 31.62 (Feasible!).\n• Grace Hash Join Cost = 3(M + N) = 3(5,000) = 15,000 I/Os.\n• Compare with BNLJ (S outer, B - 2 = 58): 1,000 + ⌈1,000/58⌉ × 4,000 = 1,000 + (18 × 4,000) = 73,000 I/Os.\n• Compare with SMJ: Even if 2-pass sort were feasible (note: √max = √4,000 = 63.2 > 60, so E needs 3 passes!), sorting + merging would cost ≥ 5(M + N) = 25,000+ I/Os.\n• Thus, Grace Hash Join wins decisively.'
      },
      {
        heading: '(c) Selective Outer Filter (1 row) + Index on Inner E',
        body: 'Winner: Index Nested Loop Join (INLJ) with filtered S as outer.\n• After predicate pushdown (σ_{sid=42}(S)), the outer input has only m = 1 tuple!\n• Probing the unclustered B+tree on E (height ≈ 3 + 5 matching records) costs C_probe ≈ 8 I/Os.\n• Total join cost is tiny (just a few dozen I/Os including fetching S), avoiding scanning E\'s 4,000 pages completely!'
      }
    ]
  }
];

// ============================================================================
// SUB-COMPONENTS
// ============================================================================

function SectionCard({ title, subtitle, icon: Icon, badge, children, accent = 'indigo' }) {
  const accentMap = {
    indigo: 'border-indigo-200 bg-indigo-50/60 text-indigo-800',
    emerald: 'border-emerald-200 bg-emerald-50/60 text-emerald-800',
    amber: 'border-amber-200 bg-amber-50/60 text-amber-800',
    rose: 'border-rose-200 bg-rose-50/60 text-rose-800',
    slate: 'border-slate-200 bg-slate-50/60 text-slate-800'
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 shadow-sm overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3 bg-slate-50/50">
        <div className="flex items-center gap-3">
          {Icon && (
            <div className={`p-2 rounded-xl border ${accentMap[accent] || accentMap.indigo}`}>
              <Icon className="w-5 h-5" />
            </div>
          )}
          <div>
            <h3 className="text-lg font-bold text-slate-900 leading-snug">{title}</h3>
            {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
          </div>
        </div>
        {badge && (
          <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
            {badge}
          </span>
        )}
      </div>
      <div className="p-5 sm:p-6">{children}</div>
    </div>
  );
}

function FormulaBox({ label, formula, note, color = 'indigo' }) {
  const styles = {
    indigo: 'bg-indigo-50/70 border-indigo-200 text-indigo-950',
    emerald: 'bg-emerald-50/70 border-emerald-200 text-emerald-950',
    amber: 'bg-amber-50/70 border-amber-200 text-amber-950',
    rose: 'bg-rose-50/70 border-rose-200 text-rose-950'
  };
  return (
    <div className={`rounded-xl border p-4 ${styles[color] || styles.indigo}`}>
      {label && <div className="text-xs font-bold uppercase tracking-wider opacity-75 mb-1">{label}</div>}
      <div className="font-mono text-sm sm:text-base font-bold break-words">{formula}</div>
      {note && <div className="text-xs opacity-85 mt-1.5 leading-relaxed">{note}</div>}
    </div>
  );
}

// ============================================================================
// TAB 1: OVERVIEW & CHEAT SHEET
// ============================================================================
function OverviewTab({ setActiveTab }) {
  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <div className="rounded-2xl bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 text-white p-6 sm:p-8 shadow-lg">
        <div className="flex flex-wrap items-center gap-2 mb-3">
          <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-indigo-500/20 border border-indigo-400/30 text-indigo-200">
            CSL303 / MAL505 • IIT Bhilai
          </span>
          <span className="px-2.5 py-1 text-xs font-semibold rounded-full bg-emerald-500/20 border border-emerald-400/30 text-emerald-200">
            Module III: DBMS Internals
          </span>
        </div>
        <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
          End-Semester Mastery Guide: Lectures 27 &amp; 28
        </h2>
        <p className="text-slate-300 mt-2 max-w-3xl text-sm sm:text-base leading-relaxed">
          Complete, structured study notes covering physical <strong className="text-white">Join Algorithms</strong> (Nested Loop, Sort-Merge, Hash Joins),{' '}
          <strong className="text-white">Query Plans, Cost Models, Cardinality Estimation &amp; Histograms</strong>, interactive cost/selectivity simulators, and a 12-question{' '}
          <strong className="text-white">written exam bank</strong> with full step-by-step solutions.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <button
            onClick={() => setActiveTab('l27')}
            className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold transition flex items-center gap-2 cursor-pointer"
          >
            <Layers className="w-4 h-4" /> Study Lecture 27
          </button>
          <button
            onClick={() => setActiveTab('l28')}
            className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white text-sm font-semibold border border-white/15 transition flex items-center gap-2 cursor-pointer"
          >
            <BarChart3 className="w-4 h-4" /> Study Lecture 28
          </button>
          <button
            onClick={() => setActiveTab('exam')}
            className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold transition flex items-center gap-2 cursor-pointer"
          >
            <Award className="w-4 h-4" /> Practice Written Exam Bank
          </button>
        </div>
      </div>

      {/* Comprehensive Join Cost Matrix */}
      <SectionCard
        title="Comprehensive Join Cost Matrix (Lecture 27)"
        subtitle="Notation: R (Outer, M pages, m tuples), S (Inner, N pages, n tuples), B buffer frames"
        icon={Table}
        badge="Must Memorize for Exam"
      >
        <div className="overflow-x-auto -mx-2 px-2">
          <table className="w-full text-left border-collapse text-sm min-w-[680px]">
            <thead>
              <tr className="border-b-2 border-slate-200 bg-slate-50 text-slate-700">
                <th className="py-3 px-3 font-bold">Join Algorithm</th>
                <th className="py-3 px-3 font-bold">Disk Page I/O Cost</th>
                <th className="py-3 px-3 font-bold">Min Memory</th>
                <th className="py-3 px-3 font-bold">Best Use Case</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr className="hover:bg-slate-50/80">
                <td className="py-3 px-3 font-semibold text-slate-900">Simple Nested Loop</td>
                <td className="py-3 px-3 font-mono text-rose-700 font-semibold">M + m · N</td>
                <td className="py-3 px-3 font-mono">≥ 2 pages</td>
                <td className="py-3 px-3 text-slate-600">Tiny tables only (M &lt; 5 pages); disastrous otherwise</td>
              </tr>
              <tr className="hover:bg-slate-50/80">
                <td className="py-3 px-3 font-semibold text-slate-900">Block Nested Loop (BNLJ)</td>
                <td className="py-3 px-3 font-mono text-indigo-700 font-semibold">M + ⌈M / (B - 2)⌉ · N</td>
                <td className="py-3 px-3 font-mono">B pages</td>
                <td className="py-3 px-3 text-slate-600">Non-equijoins (&lt;, ≤, ≠), no indexes; pick smaller table as outer</td>
              </tr>
              <tr className="hover:bg-slate-50/80">
                <td className="py-3 px-3 font-semibold text-slate-900">Index Nested Loop (INLJ)</td>
                <td className="py-3 px-3 font-mono text-indigo-700 font-semibold">M + m · C_probe</td>
                <td className="py-3 px-3 font-mono">≥ 2 pages</td>
                <td className="py-3 px-3 text-slate-600">Outer R is very small, inner S has B+tree index on join key</td>
              </tr>
              <tr className="hover:bg-slate-50/80">
                <td className="py-3 px-3 font-semibold text-slate-900">Sort-Merge Join (SMJ)</td>
                <td className="py-3 px-3 font-mono text-indigo-700 font-semibold">Sort(R) + Sort(S) + (M + N)</td>
                <td className="py-3 px-3 font-mono">B &gt; √max(M, N)</td>
                <td className="py-3 px-3 text-slate-600">Presorted inputs (M + N cost), downstream ORDER BY / GROUP BY</td>
              </tr>
              <tr className="hover:bg-slate-50/80">
                <td className="py-3 px-3 font-semibold text-slate-900">In-Memory Hash Join</td>
                <td className="py-3 px-3 font-mono text-emerald-700 font-semibold">M + N</td>
                <td className="py-3 px-3 font-mono">M ≤ B - 2</td>
                <td className="py-3 px-3 text-slate-600">Smaller relation fits completely in RAM (equijoins only)</td>
              </tr>
              <tr className="hover:bg-slate-50/80">
                <td className="py-3 px-3 font-semibold text-slate-900">Grace Hash Join</td>
                <td className="py-3 px-3 font-mono text-emerald-700 font-semibold">3(M + N)</td>
                <td className="py-3 px-3 font-mono">B &gt; √min(M, N)</td>
                <td className="py-3 px-3 text-slate-600">Large unindexed tables, equijoins (R.A = S.B)</td>
              </tr>
            </tbody>
          </table>
        </div>
      </SectionCard>

      {/* Optimizer Decision Flowchart + Lecture 28 Formula Quick Sheet */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <SectionCard
          title="Optimizer Decision Guide: Which Join Wins?"
          subtitle="Step-by-step decision tree from Lecture 27"
          icon={GitBranch}
          accent="emerald"
        >
          <div className="space-y-3 text-sm">
            <div className="p-3.5 rounded-xl border border-rose-200 bg-rose-50/60 flex items-center justify-between gap-3">
              <div>
                <div className="font-bold text-slate-900">1. Is it an Equijoin (R.A = S.B)?</div>
                <div className="text-xs text-slate-600 mt-0.5">If No (&lt;, &gt;, ≠) → Cannot use Hash Join</div>
              </div>
              <span className="shrink-0 px-2.5 py-1 rounded-lg bg-slate-800 text-white text-xs font-bold">
                No → BNLJ
              </span>
            </div>
            <div className="flex justify-center text-slate-400 text-xs font-semibold">↓ Yes</div>
            <div className="p-3.5 rounded-xl border border-amber-200 bg-amber-50/60 flex items-center justify-between gap-3">
              <div>
                <div className="font-bold text-slate-900">2. Inner indexed &amp; outer small?</div>
                <div className="text-xs text-slate-600 mt-0.5">Avoids full scan of large inner table</div>
              </div>
              <span className="shrink-0 px-2.5 py-1 rounded-lg bg-amber-700 text-white text-xs font-bold">
                Yes → INLJ
              </span>
            </div>
            <div className="flex justify-center text-slate-400 text-xs font-semibold">↓ No</div>
            <div className="p-3.5 rounded-xl border border-indigo-200 bg-indigo-50/60 flex items-center justify-between gap-3">
              <div>
                <div className="font-bold text-slate-900">3. Both relations presorted (or ORDER BY)?</div>
                <div className="text-xs text-slate-600 mt-0.5">Clustered B+tree gives M + N cost</div>
              </div>
              <span className="shrink-0 px-2.5 py-1 rounded-lg bg-indigo-700 text-white text-xs font-bold">
                Yes → SMJ
              </span>
            </div>
            <div className="flex justify-center text-slate-400 text-xs font-semibold">↓ No</div>
            <div className="p-3.5 rounded-xl border-2 border-emerald-500 bg-emerald-50 text-center">
              <div className="font-extrabold text-emerald-900">
                Grace Hash Join (or In-Memory Hash Join if M ≤ B - 2)
              </div>
              <div className="text-xs text-emerald-700 mt-0.5">Default powerhouse for large unindexed equijoins</div>
            </div>
          </div>
        </SectionCard>

        <SectionCard
          title="Query Cost & Selectivity Formula Bank"
          subtitle="Core equations from Lecture 28"
          icon={Sparkles}
          accent="amber"
        >
          <div className="space-y-3">
            <FormulaBox
              label="PostgreSQL Cost Equation"
              formula="Cost = (N_seq · 1.0) + (N_rand · 4.0) + (N_tup · 0.01) + (N_ops · 0.0025)"
              note="Base unit 1.0 = 1 sequential 8 KB disk page read. On NVMe SSD, set random_page_cost ≈ 1.1."
              color="indigo"
            />
            <FormulaBox
              label="Uniform Selectivity Formulas"
              formula="sel(A = c) = 1 / V(A, R)    |    sel(A > c) = (max(A) - c) / (max(A) - min(A))"
              note="Output Cardinality = T(R) × sel(predicate)"
              color="emerald"
            />
            <FormulaBox
              label="Boolean Predicates (Independence Assumption)"
              formula="AND: s₁ · s₂   |   OR: s₁ + s₂ - (s₁ · s₂)   |   NOT: 1 - s"
              note="Warning: Fails severely on correlated columns (e.g., make='Audi' AND model='R8')."
              color="amber"
            />
          </div>
        </SectionCard>
      </div>
    </div>
  );
}

// ============================================================================
// TAB 2: LECTURE 27 — JOIN ALGORITHMS
// ============================================================================
function Lecture27Tab() {
  return (
    <div className="space-y-6">
      {/* Intro & Problem Formulation */}
      <SectionCard
        title="1. Problem Formulation & Cost Metrics"
        subtitle="Why physical join algorithms make the difference between 200 ms and 5 days"
        icon={Database}
        badge="Slides 2–4"
      >
        <div className="space-y-4 text-sm text-slate-700 leading-relaxed">
          <p>
            Relational databases normalize data across multiple tables to eliminate update anomalies. Queries reconstruct
            business entities via <strong>Joins</strong>: mathematically, a join is a Cartesian cross-product followed by
            a filter: <span className="font-mono font-bold text-indigo-800 bg-indigo-50 px-2 py-0.5 rounded">R ⋈_(R.A = S.B) S = σ_(R.A = S.B)(R × S)</span>.
            Naively joining two tables of 100,000 rows requires <strong>10¹⁰ comparisons</strong>!
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-mono font-bold text-indigo-700 text-base">R (Outer Relation)</div>
              <div className="text-xs text-slate-600 mt-1"><strong>M</strong> disk pages, <strong>m = |R|</strong> total tuples</div>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-mono font-bold text-emerald-700 text-base">S (Inner Relation)</div>
              <div className="text-xs text-slate-600 mt-1"><strong>N</strong> disk pages, <strong>n = |S|</strong> total tuples</div>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-mono font-bold text-amber-700 text-base">B (Buffer Pool RAM)</div>
              <div className="text-xs text-slate-600 mt-1"><strong>B</strong> memory frames allocated to the join operator</div>
            </div>
          </div>
          <div className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-200 text-xs sm:text-sm text-amber-950">
            <strong>Cost Metric Convention:</strong> We count total <strong>Disk Page I/Os</strong> (page reads + page
            writes between disk and RAM). We ignore the cost of writing the final join output, because it is identical across
            all join algorithms.
          </div>
        </div>
      </SectionCard>

      {/* Nested Loop Joins */}
      <SectionCard
        title="2. Nested Loop Joins: Simple, Block (BNLJ) & Index (INLJ)"
        subtitle="From 5.8 days of disk I/O down to seconds via block buffering and B+tree probing"
        icon={Layers}
        badge="Slides 5–9"
      >
        <div className="space-y-6">
          {/* Simple NLJ */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
            <div>
              <h4 className="font-bold text-slate-900 mb-2 flex items-center gap-2">
                <span className="w-6 h-6 rounded-full bg-rose-100 text-rose-700 text-xs flex items-center justify-center font-bold">A</span>
                Simple (Naive) Nested Loop Join
              </h4>
              <pre className="bg-slate-900 text-slate-100 p-3.5 rounded-xl text-xs font-mono overflow-x-auto leading-relaxed">
{`for each tuple r in R:       # m outer tuples
  for each tuple s in S:     # scans ALL N pages of S!
    if r.A == s.B:
      emit(r, s)`}
              </pre>
            </div>
            <div className="space-y-2.5">
              <FormulaBox
                label="Simple NLJ Disk I/O Cost"
                formula="Cost = M + m · N"
                note="Disastrous Example: M = 1,000 (m = 100,000), N = 500 ⇒ 1,000 + (100,000 × 500) = 50,001,000 I/Os. At 10 ms/HDD seek ≈ 5.8 DAYS!"
                color="rose"
              />
            </div>
          </div>

          <hr className="border-slate-100" />

          {/* Block Nested Loop Join */}
          <div className="space-y-4">
            <h4 className="font-bold text-slate-900 flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-indigo-100 text-indigo-700 text-xs flex items-center justify-center font-bold">B</span>
              Block Nested Loop Join (BNLJ)
            </h4>
            <p className="text-sm text-slate-700">
              <strong>Core Insight:</strong> Do not read <em>S</em> once per tuple of <em>R</em> — read <em>S</em> once per{' '}
              <strong>block of (B - 2) pages</strong> of <em>R</em>!
            </p>
            {/* Visual Buffer Pool Diagram */}
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2.5">
                Buffer Pool Allocation (B Frames Total)
              </div>
              <div className="grid grid-cols-12 gap-2 text-center text-xs font-bold">
                <div className="col-span-12 sm:col-span-8 p-3 rounded-lg bg-indigo-100 border-2 border-indigo-400 text-indigo-900">
                  Block of Outer Relation R<br />
                  <span className="font-mono font-semibold text-indigo-700">(B - 2) Frames</span>
                </div>
                <div className="col-span-6 sm:col-span-2 p-3 rounded-lg bg-emerald-100 border-2 border-emerald-400 text-emerald-900">
                  Inner S<br />
                  <span className="font-mono font-semibold text-emerald-700">1 Frame</span>
                </div>
                <div className="col-span-6 sm:col-span-2 p-3 rounded-lg bg-amber-100 border-2 border-amber-400 text-amber-900">
                  Output<br />
                  <span className="font-mono font-semibold text-amber-700">1 Frame</span>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <FormulaBox
                label="BNLJ Cost Formula"
                formula="Cost_BNLJ = M + ⌈M / (B - 2)⌉ · N"
                note="R is read once (M). S is scanned once per outer chunk ⌈M/(B-2)⌉. Best Case: If M ≤ B - 2, Cost = M + N!"
                color="indigo"
              />
              <div className="p-4 rounded-xl bg-emerald-50/70 border border-emerald-200 text-xs sm:text-sm text-emerald-950">
                <div className="font-bold text-emerald-900 mb-1">The Golden Rule of Nested Loop Joins</div>
                <p>
                  <strong>Always choose the smaller relation as the outer loop!</strong> Example (M = 1,000, N = 500, B = 102 ⇒ B-2 = 100):
                </p>
                <ul className="list-disc ml-4 mt-1.5 space-y-1 font-mono text-xs">
                  <li>R outer: 1,000 + (10 × 500) = 6,000 I/Os</li>
                  <li>S outer: 500 + (5 × 1,000) = <strong>5,500 I/Os (Wins!)</strong></li>
                </ul>
              </div>
            </div>
          </div>

          <hr className="border-slate-100" />

          {/* Index Nested Loop Join */}
          <div className="space-y-3">
            <h4 className="font-bold text-slate-900 flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-amber-100 text-amber-700 text-xs flex items-center justify-center font-bold">C</span>
              Index Nested Loop Join (INLJ)
            </h4>
            <p className="text-sm text-slate-700">
              If inner relation <em>S</em> has an index (e.g., B+tree) on join attribute <em>B</em>, we never scan <em>S</em>{' '}
              sequentially. For every outer tuple <em>r ∈ R</em>, probe the index on <em>S</em>.
            </p>
            <FormulaBox
              label="INLJ Cost Formula"
              formula="Cost_INLJ = M + m · C_probe"
              note="Clustered B+tree: C_probe ≈ Height + 1 (≈ 3 + 1 = 4 I/Os).  |  Unclustered B+tree: C_probe ≈ Height + (matching records × 1)."
              color="amber"
            />
          </div>
        </div>
      </SectionCard>

      {/* Sort-Merge Join */}
      <SectionCard
        title="3. Sort-Merge Join (SMJ)"
        subtitle="Synchronized linear merge scan — unbeatable for presorted inputs or ORDER BY queries"
        icon={GitBranch}
        badge="Slides 10–12"
        accent="emerald"
      >
        <div className="space-y-4 text-sm text-slate-700">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-bold text-slate-900 mb-1">Phase 1: Sort Phase</div>
              <p className="text-xs leading-relaxed">
                Sort <em>R</em> on attribute <em>A</em> and <em>S</em> on attribute <em>B</em> using External Merge Sort.
                <strong> Cost is ZERO</strong> if relations are already sorted via clustered B+trees!
              </p>
            </div>
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-bold text-slate-900 mb-1">Phase 2: Merge Phase</div>
              <p className="text-xs leading-relaxed">
                Maintain cursors <span className="font-mono font-bold">p_R</span> and <span className="font-mono font-bold">p_S</span>.
                Advance smaller cursor; on match, emit cross-product of duplicate group. Cost = <strong>M + N</strong> (if duplicates fit in RAM).
              </p>
            </div>
          </div>

          {/* Visual Trace */}
          <div className="p-4 rounded-xl bg-slate-900 text-slate-100 font-mono text-xs overflow-x-auto">
            <div className="text-slate-400 mb-2 font-sans font-bold uppercase tracking-wider text-[11px]">
              Merge Phase Trace Example
            </div>
            <div className="flex items-center gap-2 mb-2">
              <span className="w-24 text-indigo-300 font-bold">R (sorted):</span>
              {[10, 20, 20, 30, 40].map((v, i) => (
                <span
                  key={i}
                  className={`px-3 py-1.5 rounded border ${
                    v === 20 ? 'bg-rose-500/20 border-rose-400 text-rose-200 font-bold' : 'bg-slate-800 border-slate-600'
                  }`}
                >
                  {v}
                </span>
              ))}
            </div>
            <div className="flex items-center gap-2 mb-3">
              <span className="w-24 text-emerald-300 font-bold">S (sorted):</span>
              {[20, 20, 35, 40, 50].map((v, i) => (
                <span
                  key={i}
                  className={`px-3 py-1.5 rounded border ${
                    v === 20 ? 'bg-rose-500/20 border-rose-400 text-rose-200 font-bold' : 'bg-slate-800 border-slate-600'
                  }`}
                >
                  {v}
                </span>
              ))}
            </div>
            <div className="text-slate-300 font-sans text-xs space-y-1">
              <div>• Step 1: p_R(10) &lt; p_S(20) ⇒ advance p_R.</div>
              <div>• Step 2: p_R(20) == p_S(20) ⇒ Match! Emit cross-product of all four (20, 20) pairs.</div>
              <div>• Step 3: Advance past duplicates ⇒ p_R(30) &lt; p_S(35) ⇒ advance p_R to 40, match (40, 40).</div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <FormulaBox
              label="Total SMJ Cost & 2-Pass Memory"
              formula="Cost_SMJ = Sort(R) + Sort(S) + (M + N)"
              note="Memory for 2-Pass Sort-Merge: B > √max(M, N)."
              color="emerald"
            />
            <div className="p-4 rounded-xl bg-rose-50/70 border border-rose-200 text-xs text-rose-950">
              <div className="font-bold text-rose-900 mb-1 flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" /> Exam Trap: Massive Duplicates
              </div>
              If a duplicate key group spans more pages than RAM, rewinding cursor <em>p_S</em> causes repeated disk reads,
              degrading SMJ toward <strong>O(M · N)</strong>!
            </div>
          </div>
        </div>
      </SectionCard>

      {/* Hash Joins */}
      <SectionCard
        title="4. Hash Joins: In-Memory, Grace & Hybrid"
        subtitle="The Equijoin Specialist (R.A = S.B) — joining gigabytes with kilobytes of RAM"
        icon={Cpu}
        badge="Slides 13–16"
        accent="indigo"
      >
        <div className="space-y-4 text-sm text-slate-700">
          <p>
            <strong>Fundamental Property:</strong> Applies <em>exclusively to equijoins</em> because{' '}
            <span className="font-mono font-bold bg-indigo-50 text-indigo-800 px-1.5 py-0.5 rounded">r.A == s.B ⇒ h(r.A) == h(s.B)</span>.
            Cannot evaluate range conditions (<code>&lt;, &gt;</code>) or inequalities (<code>≠</code>).
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-bold text-slate-900 mb-1">1. Simple In-Memory Hash Join</div>
              <div className="text-xs font-mono text-indigo-700 font-semibold mb-1.5">Condition: M ≤ B - 2</div>
              <p className="text-xs leading-relaxed">
                <strong>Build Phase:</strong> Read R (M pages), build in-memory hash table on A.<br />
                <strong>Probe Phase:</strong> Stream S (N pages), hash s.B and probe.<br />
                <strong>Cost: M + N I/Os.</strong>
              </p>
            </div>
            <div className="p-4 rounded-xl bg-indigo-50/60 border border-indigo-200">
              <div className="font-bold text-indigo-950 mb-1">2. Grace Hash: Partition Phase</div>
              <div className="text-xs font-mono text-indigo-700 font-semibold mb-1.5">Hash Function h₁</div>
              <p className="text-xs leading-relaxed">
                Partition both R and S onto disk into <strong>(B - 1)</strong> matching buckets (R_i, S_i) using h₁.
                Guaranteed: matching tuples land in the same bucket pair.<br />
                <strong>Cost: 2(M + N) I/Os</strong> (read + write both).
              </p>
            </div>
            <div className="p-4 rounded-xl bg-emerald-50/60 border border-emerald-200">
              <div className="font-bold text-emerald-950 mb-1">3. Grace Hash: Probe Phase</div>
              <div className="text-xs font-mono text-emerald-700 font-semibold mb-1.5">Hash Function h₂ ≠ h₁</div>
              <p className="text-xs leading-relaxed">
                For each bucket i = 1…B-1: Load R_i into RAM, build hash table with <strong>h₂</strong> (different from h₁!),
                stream S_i and probe.<br />
                <strong>Cost: M + N I/Os.</strong>
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <FormulaBox
              label="Grace Hash Join Total Cost & Memory Bound"
              formula="Total Cost = 3(M + N)   |   Memory: B > √min(M, N)"
              note="Derivation: Avg bucket size M/(B-1) ≤ B-2 ⇒ B² ≥ M ⇒ B > √M. Example: M = 10,000 pages (40 MB) needs only B > 100 frames (400 KB RAM)!"
              color="indigo"
            />
            <div className="p-4 rounded-xl bg-amber-50/70 border border-amber-200 text-xs text-amber-950 space-y-1.5">
              <div>
                <strong>Hash Skew / Recursive Partitioning:</strong> If a skewed bucket overflows B - 2 frames, recursively
                partition that bucket using another hash function.
              </div>
              <div>
                <strong>Hybrid Hash Join:</strong> When B is moderately larger than √M, keep Bucket 0 resident in RAM during
                partitioning so R₀ and S₀ are joined immediately without disk spill!
              </div>
            </div>
          </div>
        </div>
      </SectionCard>

      {/* PostgreSQL EXPLAIN */}
      <SectionCard
        title="5. PostgreSQL Joins in Practice (EXPLAIN Plans)"
        subtitle="How PostgreSQL chooses between Hash Join, Nested Loop, and Merge Join"
        icon={Terminal}
        badge="Slide 20"
        accent="slate"
      >
        <pre className="bg-slate-900 text-emerald-300 p-4 rounded-xl text-xs font-mono overflow-x-auto leading-relaxed">
{`EXPLAIN SELECT * FROM instructor i JOIN department d ON i.dept_name = d.dept_name;

-> Hash Join (cost=1.25..3.45 rows=12 width=68)
     Hash Cond: (i.dept_name = d.dept_name)
     -> Seq Scan on instructor i
     -> Hash (cost=1.10..1.10 rows=10 width=36)
          -> Seq Scan on department d`}
        </pre>
        <ul className="mt-3 grid grid-cols-1 md:grid-cols-3 gap-3 text-xs text-slate-700">
          <li className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <strong>Hash Join:</strong> Chosen for large, unindexed equijoins.
          </li>
          <li className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <strong>Nested Loop:</strong> Chosen when outer has very few rows or inner has an index probe.
          </li>
          <li className="p-3 rounded-lg bg-slate-50 border border-slate-200">
            <strong>Merge Join:</strong> Chosen when inputs are pre-indexed in sorted order or explicitly requested.
          </li>
        </ul>
      </SectionCard>
    </div>
  );
}

// ============================================================================
// TAB 3: LECTURE 28 — QUERY PLANS, COST MODELS & STATISTICS
// ============================================================================
function Lecture28Tab() {
  return (
    <div className="space-y-6">
      {/* Pipeline & Logical vs Physical */}
      <SectionCard
        title="1. Query Optimization Pipeline & Logical vs. Physical Plans"
        subtitle="Translating declarative SQL (WHAT) into an imperative execution plan (HOW)"
        icon={GitBranch}
        badge="Slides 2–6"
      >
        <div className="space-y-5">
          {/* Pipeline Flow */}
          <div className="flex flex-wrap items-center justify-center gap-2 text-xs font-semibold">
            {[
              'SQL Query String',
              'Parser & Lexer (AST)',
              'Logical Plan (Rel. Algebra)',
              'Query Rewriter (Heuristics)',
              'Cost-Based Optimizer (+ Catalogs)',
              'Physical Plan (Volcano Engine)'
            ].map((step, idx, arr) => (
              <React.Fragment key={step}>
                <div
                  className={`px-3 py-2 rounded-xl border ${
                    idx === 4
                      ? 'bg-rose-50 border-rose-300 text-rose-900 font-bold shadow-sm'
                      : 'bg-slate-50 border-slate-200 text-slate-800'
                  }`}
                >
                  {step}
                </div>
                {idx < arr.length - 1 && <ArrowRight className="w-4 h-4 text-slate-400 shrink-0" />}
              </React.Fragment>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-bold text-slate-900 mb-1.5">Logical Query Plan</div>
              <ul className="list-disc ml-4 space-y-1 text-xs text-slate-700">
                <li>Tree of relational algebra operators (σ, π, ⋈, ∪, γ).</li>
                <li>Specifies <strong>WHAT</strong> relational operations occur, not how.</li>
                <li>Independent of indexes, buffer frames, or file layout.</li>
                <li className="font-mono text-indigo-800 pt-1">π_name(σ_(sal&gt;80k)(inst) ⋈ dept)</li>
              </ul>
            </div>
            <div className="p-4 rounded-xl bg-indigo-50/50 border border-indigo-200">
              <div className="font-bold text-indigo-950 mb-1.5">Physical Query Plan</div>
              <ul className="list-disc ml-4 space-y-1 text-xs text-slate-700">
                <li>Tree of concrete executable algorithmic operators.</li>
                <li>Specifies <strong>HOW</strong> data is accessed (<code>SeqScan</code> vs. <code>IndexScan</code>) and joined (<code>HashJoin</code>, <code>MergeJoin</code>, <code>NestedLoop</code>).</li>
                <li>Directly consumed by the Volcano Iterator Engine.</li>
                <li className="font-mono text-indigo-900 pt-1">HashJoin(IndexScan(inst_sal_idx), SeqScan(dept))</li>
              </ul>
            </div>
          </div>
        </div>
      </SectionCard>

      {/* PostgreSQL Cost Model */}
      <SectionCard
        title="2. Database Cost Models & PostgreSQL Parameters"
        subtitle="Machine-independent deterministic cost units (I/O Cost + CPU Cost)"
        icon={Scale}
        badge="Slides 7–9"
        accent="emerald"
      >
        <div className="space-y-4">
          <p className="text-sm text-slate-700">
            Optimizers do <strong>not</strong> measure wall-clock seconds (which vary with hardware, background load, and OS
            cache). Instead, they use abstract cost units where <strong>1.0 = fetching one 8 KB disk page sequentially</strong>.
          </p>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs sm:text-sm min-w-[540px]">
              <thead>
                <tr className="border-b-2 border-slate-200 bg-slate-50 text-slate-700">
                  <th className="py-2.5 px-3 font-bold">Parameter</th>
                  <th className="py-2.5 px-3 font-bold">Default</th>
                  <th className="py-2.5 px-3 font-bold">Physical Meaning</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                <tr>
                  <td className="py-2.5 px-3 font-mono font-semibold text-indigo-700">seq_page_cost</td>
                  <td className="py-2.5 px-3 font-mono font-bold">1.0</td>
                  <td className="py-2.5 px-3 text-slate-600">Baseline cost of reading 1 disk page sequentially</td>
                </tr>
                <tr>
                  <td className="py-2.5 px-3 font-mono font-semibold text-rose-700">random_page_cost</td>
                  <td className="py-2.5 px-3 font-mono font-bold">4.0</td>
                  <td className="py-2.5 px-3 text-slate-600">Random seek penalty (4× on HDD; tune to <strong>1.1</strong> on NVMe SSD!)</td>
                </tr>
                <tr>
                  <td className="py-2.5 px-3 font-mono font-semibold text-slate-800">cpu_tuple_cost</td>
                  <td className="py-2.5 px-3 font-mono font-bold">0.01</td>
                  <td className="py-2.5 px-3 text-slate-600">CPU cost to process, parse &amp; project 1 in-memory tuple</td>
                </tr>
                <tr>
                  <td className="py-2.5 px-3 font-mono font-semibold text-slate-800">cpu_index_tuple_cost</td>
                  <td className="py-2.5 px-3 font-mono font-bold">0.005</td>
                  <td className="py-2.5 px-3 text-slate-600">CPU cost to process 1 index entry during B+tree traversal</td>
                </tr>
                <tr>
                  <td className="py-2.5 px-3 font-mono font-semibold text-slate-800">cpu_operator_cost</td>
                  <td className="py-2.5 px-3 font-mono font-bold">0.0025</td>
                  <td className="py-2.5 px-3 text-slate-600">CPU cost to evaluate 1 comparison operator in WHERE</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs sm:text-sm">
            <div className="font-bold text-slate-900 mb-1">Worked Example (Slide 9): Sequential Scan</div>
            <p className="text-slate-600 mb-2">
              Table <code>instructor</code>: P = 1,000 pages, T = 100,000 tuples. Query: <code>SELECT * FROM instructor WHERE salary &gt; 75000;</code>
            </p>
            <div className="font-mono text-xs space-y-1 text-slate-800">
              <div>• Disk I/O: 1,000 × 1.0 = 1,000.0</div>
              <div>• CPU Row Extraction: 100,000 × 0.01 = 1,000.0</div>
              <div>• CPU Predicate Check: 100,000 × 0.0025 = 250.0</div>
              <div className="font-bold text-indigo-800 pt-1">Total Estimated Cost = 2,250.0 cost units</div>
            </div>
          </div>
        </div>
      </SectionCard>

      {/* Cardinality Estimation & Independence Failure */}
      <SectionCard
        title="3. Cardinality Estimation, Selectivity & Correlation"
        subtitle="Why cardinality estimation is king — and how errors cascade exponentially"
        icon={AlertTriangle}
        badge="Slides 10–15"
        accent="rose"
      >
        <div className="space-y-4 text-sm text-slate-700">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <FormulaBox
              label="Uniformity Selectivity (V(A, R) = n_distinct)"
              formula="Equality: 1 / V(A, R)   |   Range (A > c): (max - c) / (max - min)"
              note="Output Cardinality = T(R) × sel(predicate)."
              color="indigo"
            />
            <FormulaBox
              label="Complex Predicates (Independence Assumption)"
              formula="P1 ∧ P2: s₁·s₂  |  P1 ∨ P2: s₁+s₂-s₁s₂  |  ¬P: 1-s"
              note="Assumes probability of satisfying P1 is statistically independent of P2."
              color="amber"
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-rose-50/70 border border-rose-200 text-xs sm:text-sm text-rose-950">
              <div className="font-bold text-rose-900 mb-1">The Catastrophic Error Cascade</div>
              <p>
                A <strong>10× error</strong> at the base table cascades into <strong>100×</strong> at the 2nd join and{' '}
                <strong>10,000×</strong> at the root! The optimizer picks INLJ expecting 10 rows, but actual input is
                100,000 rows → query freezes for hours.
              </p>
            </div>
            <div className="p-4 rounded-xl bg-amber-50/70 border border-amber-200 text-xs sm:text-sm text-amber-950">
              <div className="font-bold text-amber-900 mb-1">Failure of Independence (Audi R8 Example)</div>
              <p>
                1,000,000 cars: <code>make='Audi'</code> (1/100) AND <code>model='R8'</code> (1/1000). Optimizer predicts{' '}
                <strong>10 cars</strong> (0.01 × 0.001). Reality: Every R8 is an Audi → <strong>1,000 cars</strong> (100× underestimation!).
              </p>
            </div>
          </div>
        </div>
      </SectionCard>

      {/* Catalogs, Histograms & Extended Statistics */}
      <SectionCard
        title="4. System Catalogs, Histograms & Extended Statistics"
        subtitle="Conquering data skew (Zipfian / Pareto 80-20) and correlated columns"
        icon={BarChart3}
        badge="Slides 16–22"
        accent="indigo"
      >
        <div className="space-y-5 text-sm text-slate-700">
          {/* System Catalogs */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-mono font-bold text-indigo-700 mb-1">pg_class (Table-Level Stats)</div>
              <ul className="list-disc ml-4 text-xs space-y-1">
                <li><code>reltuples</code>: Estimated live rows in the relation.</li>
                <li><code>relpages</code>: Total 8 KB disk pages allocated.</li>
              </ul>
            </div>
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
              <div className="font-mono font-bold text-emerald-700 mb-1">pg_stats (Column-Level Stats View)</div>
              <ul className="list-disc ml-4 text-xs space-y-1">
                <li><code>null_frac</code>, <code>avg_width</code>, <code>n_distinct</code> (&gt;0 count; &lt;0 fraction).</li>
                <li><code>most_common_vals</code> &amp; <code>most_common_freqs</code> (MCV list).</li>
                <li><code>histogram_bounds</code> (Equi-Height quantile boundaries).</li>
              </ul>
            </div>
          </div>

          {/* Equi-Width vs Equi-Height */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 rounded-xl bg-rose-50/50 border border-rose-200">
              <div className="font-bold text-rose-900 mb-1">Equi-Width Histograms</div>
              <div className="font-mono text-xs text-rose-800 mb-1.5">Width = (max(A) - min(A)) / B</div>
              <p className="text-xs leading-relaxed text-slate-700">
                Equal value intervals; stores tuple count per bucket. <strong>Vulnerable to skew &amp; outliers:</strong>{' '}
                hot keys get crammed into 1 bucket, while a single extreme outlier ($10M balance) stretches the range and
                leaves middle buckets empty.
              </p>
            </div>
            <div className="p-4 rounded-xl bg-emerald-50/50 border border-emerald-200">
              <div className="font-bold text-emerald-900 mb-1">Equi-Height (Equi-Depth) Histograms</div>
              <div className="font-mono text-xs text-emerald-800 mb-1.5">Tuples per Bucket = T(R) / B</div>
              <p className="text-xs leading-relaxed text-slate-700">
                Equal tuple counts; bucket widths vary dynamically. <strong>Used by modern DBMSs:</strong> dense regions
                get narrow, high-resolution buckets; outliers sit in a wide bucket without distorting frequent data.
              </p>
            </div>
          </div>

          {/* MCV + Extended Stats */}
          <div className="p-4 rounded-xl bg-slate-900 text-slate-100 text-xs font-mono overflow-x-auto">
            <div className="text-indigo-300 font-sans font-bold mb-1.5">
              PostgreSQL Remedy for Column Correlation: Extended Multi-Column Statistics
            </div>
            <pre className="leading-relaxed text-emerald-300">
{`CREATE STATISTICS car_make_model_stat (dependencies, mcv)
ON make, model FROM cars;
ANALYZE cars;`}
            </pre>
            <p className="font-sans text-slate-300 mt-2">
              Combines <strong>Functional Dependencies</strong> (correlation strength 0.0–1.0) and{' '}
              <strong>Multivariate MCV</strong> (joint frequency tables for column pairs) to cure the independence error!
            </p>
          </div>
        </div>
      </SectionCard>
    </div>
  );
}

// ============================================================================
// TAB 4: INTERACTIVE CALCULATORS (LABS)
// ============================================================================
function InteractiveLabsTab() {
  // Join Calculator State
  const [M, setM] = useState(2000);
  const [mTuples, setMTuples] = useState(200000);
  const [N, setN] = useState(10000);
  const [B, setB] = useState(52);
  const [cProbe, setCProbe] = useState(4);

  // PostgreSQL Seq Scan & Selectivity Calculator State
  const [pagesP, setPagesP] = useState(1000);
  const [tuplesT, setTuplesT] = useState(100000);
  const [numOps, setNumOps] = useState(1);
  const [vDistinct, setVDistinct] = useState(50);
  const [minVal, setMinVal] = useState(1);
  const [maxVal, setMaxVal] = useState(1000);
  const [rangeC, setRangeC] = useState(750);

  const joinResults = useMemo(() => {
    const safeM = Math.max(1, Number(M) || 1);
    const safeN = Math.max(1, Number(N) || 1);
    const safeMTup = Math.max(1, Number(mTuples) || 1);
    const safeB = Math.max(3, Number(B) || 3);
    const safeProbe = Math.max(1, Number(cProbe) || 1);

    const bMinus2 = safeB - 2;
    const simpleNLJ = safeM + safeMTup * safeN;
    const bnljROuter = safeM + Math.ceil(safeM / bMinus2) * safeN;
    const bnljSOuter = safeN + Math.ceil(safeN / bMinus2) * safeM;
    const inlj = safeM + safeMTup * safeProbe;
    const minPages = Math.min(safeM, safeN);
    const graceMinB = Math.sqrt(minPages);
    const graceFeasible = safeB > graceMinB;
    const inMemoryHashFeasible = minPages <= bMinus2;
    const graceCost = inMemoryHashFeasible ? safeM + safeN : 3 * (safeM + safeN);

    return {
      simpleNLJ,
      bnljROuter,
      bnljSOuter,
      inlj,
      graceMinB,
      graceFeasible,
      inMemoryHashFeasible,
      graceCost,
      speedup: graceFeasible ? bnljROuter / graceCost : null
    };
  }, [M, mTuples, N, B, cProbe]);

  const pgResults = useMemo(() => {
    const p = Math.max(1, Number(pagesP) || 1);
    const t = Math.max(1, Number(tuplesT) || 1);
    const ops = Math.max(0, Number(numOps) || 0);
    const v = Math.max(1, Number(vDistinct) || 1);
    const mn = Number(minVal) || 0;
    const mx = Math.max(mn + 1, Number(maxVal) || mn + 1);
    const c = Math.min(mx, Math.max(mn, Number(rangeC) || mn));

    const ioCost = p * 1.0;
    const cpuTup = t * 0.01;
    const cpuOp = t * ops * 0.0025;
    const totalSeqCost = ioCost + cpuTup + cpuOp;

    const eqSel = 1 / v;
    const eqRows = t * eqSel;
    const rangeSel = (mx - c) / (mx - mn);
    const rangeRows = t * rangeSel;
    const andSel = eqSel * rangeSel;
    const orSel = eqSel + rangeSel - andSel;

    return { ioCost, cpuTup, cpuOp, totalSeqCost, eqSel, eqRows, rangeSel, rangeRows, andSel, orSel, t };
  }, [pagesP, tuplesT, numOps, vDistinct, minVal, maxVal, rangeC]);

  return (
    <div className="space-y-6">
      {/* Join Cost Simulator */}
      <SectionCard
        title="Interactive Join Cost & Feasibility Simulator (Lecture 27)"
        subtitle="Plug in any exam problem's M, m, N, B values to verify BNLJ, INLJ, and Grace Hash Join instantly"
        icon={Calculator}
        badge="Live Tool"
      >
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-6">
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">R Pages (M)</label>
            <input
              type="number"
              value={M}
              onChange={(e) => setM(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">R Tuples (m)</label>
            <input
              type="number"
              value={mTuples}
              onChange={(e) => setMTuples(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">S Pages (N)</label>
            <input
              type="number"
              value={N}
              onChange={(e) => setN(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">Buffer Frames (B)</label>
            <input
              type="number"
              value={B}
              onChange={(e) => setB(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">INLJ C_probe</label>
            <input
              type="number"
              value={cProbe}
              onChange={(e) => setCProbe(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-rose-50/70 border border-rose-200">
            <div className="text-xs font-bold text-rose-800 uppercase">Simple Nested Loop</div>
            <div className="text-xl font-mono font-extrabold text-rose-950 mt-1">
              {joinResults.simpleNLJ.toLocaleString()} I/Os
            </div>
            <div className="text-xs text-rose-700 mt-1">M + m · N</div>
          </div>

          <div className="p-4 rounded-xl bg-indigo-50/70 border border-indigo-200">
            <div className="text-xs font-bold text-indigo-800 uppercase">BNLJ (R Outer)</div>
            <div className="text-xl font-mono font-extrabold text-indigo-950 mt-1">
              {joinResults.bnljROuter.toLocaleString()} I/Os
            </div>
            <div className="text-xs text-indigo-700 mt-1">
              {joinResults.bnljROuter <= joinResults.bnljSOuter ? '✓ Optimal outer choice' : 'Suboptimal outer (S is smaller)'}
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
            <div className="text-xs font-bold text-slate-700 uppercase">BNLJ (S Outer)</div>
            <div className="text-xl font-mono font-extrabold text-slate-900 mt-1">
              {joinResults.bnljSOuter.toLocaleString()} I/Os
            </div>
            <div className="text-xs text-slate-600 mt-1">
              {joinResults.bnljSOuter < joinResults.bnljROuter ? '✓ Optimal outer choice' : 'Higher than R outer'}
            </div>
          </div>

          <div className="p-4 rounded-xl bg-amber-50/70 border border-amber-200">
            <div className="text-xs font-bold text-amber-800 uppercase">Index Nested Loop (R Outer)</div>
            <div className="text-xl font-mono font-extrabold text-amber-950 mt-1">
              {joinResults.inlj.toLocaleString()} I/Os
            </div>
            <div className="text-xs text-amber-700 mt-1">M + m · C_probe</div>
          </div>

          <div
            className={`p-4 rounded-xl border sm:col-span-2 ${
              joinResults.graceFeasible
                ? 'bg-emerald-50/80 border-emerald-300'
                : 'bg-rose-50/80 border-rose-300'
            }`}
          >
            <div className="flex items-center justify-between gap-2">
              <div className="text-xs font-bold uppercase text-slate-800">
                {joinResults.inMemoryHashFeasible ? 'In-Memory Hash Join' : 'Grace Hash Join (2-Pass)'}
              </div>
              <span
                className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                  joinResults.graceFeasible ? 'bg-emerald-200 text-emerald-900' : 'bg-rose-200 text-rose-900'
                }`}
              >
                {joinResults.graceFeasible
                  ? `Feasible (B=${B} > √min=${joinResults.graceMinB.toFixed(2)})`
                  : `Not Feasible in 2 Passes (Need B > ${joinResults.graceMinB.toFixed(2)})`}
              </span>
            </div>
            <div className="text-2xl font-mono font-extrabold text-slate-900 mt-1">
              {joinResults.graceFeasible ? `${joinResults.graceCost.toLocaleString()} I/Os` : 'Requires Recursive Partitioning'}
            </div>
            {joinResults.speedup && (
              <div className="text-xs text-emerald-800 mt-1 font-semibold">
                {joinResults.speedup.toFixed(2)}× faster than BNLJ (R outer)!
              </div>
            )}
          </div>
        </div>
      </SectionCard>

      {/* PostgreSQL Cost & Selectivity Simulator */}
      <SectionCard
        title="PostgreSQL Seq Scan Cost & Selectivity Simulator (Lecture 28)"
        subtitle="Test sequential scan cost breakdown and uniform/independence selectivity estimates"
        icon={BarChart3}
        badge="Live Tool"
        accent="emerald"
      >
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 mb-6">
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">Pages (P)</label>
            <input
              type="number"
              value={pagesP}
              onChange={(e) => setPagesP(e.target.value)}
              className="w-full px-2.5 py-2 rounded-xl border border-slate-300 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">Tuples (T)</label>
            <input
              type="number"
              value={tuplesT}
              onChange={(e) => setTuplesT(e.target.value)}
              className="w-full px-2.5 py-2 rounded-xl border border-slate-300 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">WHERE Ops</label>
            <input
              type="number"
              value={numOps}
              onChange={(e) => setNumOps(e.target.value)}
              className="w-full px-2.5 py-2 rounded-xl border border-slate-300 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">V(A, R)</label>
            <input
              type="number"
              value={vDistinct}
              onChange={(e) => setVDistinct(e.target.value)}
              className="w-full px-2.5 py-2 rounded-xl border border-slate-300 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">min(A)</label>
            <input
              type="number"
              value={minVal}
              onChange={(e) => setMinVal(e.target.value)}
              className="w-full px-2.5 py-2 rounded-xl border border-slate-300 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">max(A)</label>
            <input
              type="number"
              value={maxVal}
              onChange={(e) => setMaxVal(e.target.value)}
              className="w-full px-2.5 py-2 rounded-xl border border-slate-300 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">c (A &gt; c)</label>
            <input
              type="number"
              value={rangeC}
              onChange={(e) => setRangeC(e.target.value)}
              className="w-full px-2.5 py-2 rounded-xl border border-slate-300 text-sm font-mono"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1.5 text-xs font-mono">
            <div className="font-sans font-bold text-sm text-slate-900 mb-2">PostgreSQL Seq Scan Cost Breakdown</div>
            <div className="flex justify-between">
              <span>Disk I/O (P × 1.0):</span>
              <span className="font-bold">{pgResults.ioCost.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>CPU Tuple (T × 0.01):</span>
              <span className="font-bold">{pgResults.cpuTup.toFixed(2)}</span>
            </div>
            <div className="flex justify-between">
              <span>CPU Operator (T × ops × 0.0025):</span>
              <span className="font-bold">{pgResults.cpuOp.toFixed(2)}</span>
            </div>
            <div className="border-t border-slate-300 pt-2 mt-2 flex justify-between text-sm text-indigo-800 font-extrabold">
              <span>Total Seq Scan Cost:</span>
              <span>{pgResults.totalSeqCost.toFixed(2)} units</span>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-emerald-50/60 border border-emerald-200 space-y-1.5 text-xs font-mono">
            <div className="font-sans font-bold text-sm text-emerald-950 mb-2">Cardinality &amp; Selectivity Estimates</div>
            <div className="flex justify-between">
              <span>P₁ (A = c): sel = {pgResults.eqSel.toFixed(4)}</span>
              <span className="font-bold">{Math.round(pgResults.eqRows).toLocaleString()} rows</span>
            </div>
            <div className="flex justify-between">
              <span>P₂ (A &gt; c): sel = {pgResults.rangeSel.toFixed(4)}</span>
              <span className="font-bold">{Math.round(pgResults.rangeRows).toLocaleString()} rows</span>
            </div>
            <div className="flex justify-between text-indigo-900">
              <span>P₁ AND P₂: sel = {pgResults.andSel.toFixed(5)}</span>
              <span className="font-bold">{Math.round(pgResults.t * pgResults.andSel).toLocaleString()} rows</span>
            </div>
            <div className="flex justify-between text-emerald-900">
              <span>P₁ OR P₂: sel = {pgResults.orSel.toFixed(4)}</span>
              <span className="font-bold">{Math.round(pgResults.t * pgResults.orSel).toLocaleString()} rows</span>
            </div>
          </div>
        </div>
      </SectionCard>
    </div>
  );
}

// ============================================================================
// TAB 5: END-SEM WRITTEN EXAM BANK
// ============================================================================
function ExamBankTab() {
  const [filterLecture, setFilterLecture] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');
  const [openSolutions, setOpenSolutions] = useState({});

  const filteredQuestions = useMemo(() => {
    return EXAM_QUESTIONS.filter((q) => {
      const matchesLecture =
        filterLecture === 'All' ||
        (filterLecture === 'L27' && q.lecture.includes('27')) ||
        (filterLecture === 'L28' && q.lecture.includes('28'));
      const query = searchQuery.trim().toLowerCase();
      const matchesSearch =
        !query ||
        q.question.toLowerCase().includes(query) ||
        q.topic.toLowerCase().includes(query) ||
        q.id.toLowerCase().includes(query);
      return matchesLecture && matchesSearch;
    });
  }, [filterLecture, searchQuery]);

  const toggleSolution = (id) => {
    setOpenSolutions((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const expandAll = () => {
    const next = {};
    filteredQuestions.forEach((q) => {
      next[q.id] = true;
    });
    setOpenSolutions(next);
  };

  const collapseAll = () => {
    setOpenSolutions({});
  };

  const totalMarks = filteredQuestions.reduce((acc, q) => acc + q.marks, 0);

  return (
    <div className="space-y-5">
      {/* Exam Bank Controls */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 sm:p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-extrabold text-slate-900 flex items-center gap-2">
              <FileText className="w-5 h-5 text-indigo-600" />
              Written End-Semester Exam Question Bank
            </h2>
            <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
              12 subjective/numerical questions (no MCQs) with step-by-step model solutions — covering all lecture exercises &amp; IIT-level exam patterns.
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs font-bold bg-indigo-50 text-indigo-800 px-3 py-1.5 rounded-xl border border-indigo-200">
            <Award className="w-4 h-4" />
            {filteredQuestions.length} Questions • {totalMarks} Total Marks
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
          <div className="flex flex-wrap items-center gap-2">
            {[
              { id: 'All', label: 'All Topics' },
              { id: 'L27', label: 'Lecture 27 (Joins)' },
              { id: 'L28', label: 'Lecture 28 (Cost & Stats)' }
            ].map((btn) => (
              <button
                key={btn.id}
                onClick={() => setFilterLecture(btn.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  filterLecture === btn.id
                    ? 'bg-slate-900 text-white'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                }`}
              >
                {btn.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2 w-full sm:w-auto">
            <div className="relative flex-1 sm:w-56">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Filter by keyword..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-3 py-1.5 rounded-lg border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <button
              onClick={expandAll}
              className="px-3 py-1.5 rounded-lg bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs font-semibold hover:bg-emerald-100 transition flex items-center gap-1 cursor-pointer"
            >
              <Eye className="w-3.5 h-3.5" /> Show All
            </button>
            <button
              onClick={collapseAll}
              className="px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 border border-slate-200 text-xs font-semibold hover:bg-slate-200 transition flex items-center gap-1 cursor-pointer"
            >
              <EyeOff className="w-3.5 h-3.5" /> Hide All
            </button>
          </div>
        </div>
      </div>

      {/* Question Cards */}
      <div className="space-y-4">
        {filteredQuestions.map((item) => {
          const isOpen = !!openSolutions[item.id];
          return (
            <div
              key={item.id}
              className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden transition"
            >
              <div className="p-5">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-md bg-slate-900 text-white text-xs font-bold font-mono">
                      {item.id}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-md bg-indigo-50 text-indigo-800 border border-indigo-200 text-xs font-semibold">
                      {item.lecture}
                    </span>
                    <span className="px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-700 text-xs font-medium">
                      {item.topic}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-slate-500 font-medium">{item.difficulty}</span>
                    <span className="px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-900 text-xs font-bold">
                      {item.marks} Marks
                    </span>
                  </div>
                </div>

                <p className="text-sm sm:text-base font-medium text-slate-900 leading-relaxed whitespace-pre-line">
                  {item.question}
                </p>

                <div className="mt-4">
                  <button
                    onClick={() => toggleSolution(item.id)}
                    className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 transition cursor-pointer ${
                      isOpen
                        ? 'bg-slate-100 text-slate-800 hover:bg-slate-200'
                        : 'bg-indigo-600 text-white hover:bg-indigo-500'
                    }`}
                  >
                    {isOpen ? (
                      <>
                        <ChevronUp className="w-4 h-4" /> Hide Model Solution
                      </>
                    ) : (
                      <>
                        <ChevronDown className="w-4 h-4" /> Reveal Step-by-Step Solution
                      </>
                    )}
                  </button>
                </div>
              </div>

              {isOpen && (
                <div className="border-t border-emerald-200 bg-emerald-50/40 p-5 space-y-3.5">
                  <div className="flex items-center gap-2 text-xs font-extrabold uppercase tracking-wider text-emerald-800">
                    <CheckCircle2 className="w-4 h-4" /> Model Written Solution
                  </div>
                  {item.solution.map((step, sIdx) => (
                    <div key={sIdx} className="bg-white rounded-xl border border-emerald-200/80 p-4">
                      <div className="text-xs sm:text-sm font-bold text-slate-900 mb-1.5">{step.heading}</div>
                      <div className="text-xs sm:text-sm text-slate-700 leading-relaxed whitespace-pre-line font-sans">
                        {step.body}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}

        {filteredQuestions.length === 0 && (
          <div className="text-center py-12 bg-white rounded-2xl border border-slate-200 text-slate-500 text-sm">
            No questions match your search filter. Try clearing the search box!
          </div>
        )}
      </div>
    </div>
  );
}

// ============================================================================
// MAIN APP COMPONENT
// ============================================================================
export default function App() {
  const [activeTab, setActiveTab] = useState('overview');

  const tabs = [
    { id: 'overview', label: 'Cheat Sheet', icon: BookOpen },
    { id: 'l27', label: 'L27: Join Algorithms', icon: Layers },
    { id: 'l28', label: 'L28: Cost & Stats', icon: BarChart3 },
    { id: 'labs', label: 'Calculators', icon: Calculator },
    { id: 'exam', label: 'Written Exam Bank', icon: FileText }
  ];

  const renderContent = () => {
    switch (activeTab) {
      case 'overview':
        return <OverviewTab setActiveTab={setActiveTab} />;
      case 'l27':
        return <Lecture27Tab />;
      case 'l28':
        return <Lecture28Tab />;
      case 'labs':
        return <InteractiveLabsTab />;
      case 'exam':
        return <ExamBankTab />;
      default:
        return <OverviewTab setActiveTab={setActiveTab} />;
    }
  };

  return (
    <div className="min-h-screen bg-slate-100/80 text-slate-900 flex flex-col">
      {/* Sticky Header */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200 shadow-xs">
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between py-3 gap-3">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center shadow-sm">
                <Database className="w-5 h-5" />
              </div>
              <div>
                <h1 className="text-base sm:text-lg font-extrabold text-slate-900 leading-tight">
                  DBMS Internals Study Hub
                </h1>
                <p className="text-[11px] font-medium text-slate-500">
                  CSL303 / MAL505 • IIT Bhilai • Lectures 27 &amp; 28
                </p>
              </div>
            </div>

            {/* Navigation Tabs */}
            <nav className="flex items-center gap-1 overflow-x-auto pb-1 sm:pb-0">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTab(tab.id)}
                    className={`shrink-0 px-3 py-2 rounded-xl text-xs font-bold flex items-center gap-1.5 transition cursor-pointer ${
                      active
                        ? 'bg-indigo-600 text-white shadow-sm'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </nav>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8">
        {renderContent()}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
        Built for CSL303/MAL505 End-Semester Exam Prep • Module III: Join Algorithms, Cost Models &amp; Statistics
      </footer>
    </div>
  );
}