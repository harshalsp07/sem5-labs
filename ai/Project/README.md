# Monopoly AI

A Monopoly-style game with a Three.js board, a classic 2D view, and an interactive AI decision tree. Play **Human vs AI**, spectate **AI vs AI**, or run a **4-Agent AI Royale**. Players start with $1,500. A player wins by reaching $4,000 in cash or becoming the last player standing.

Select a property on either board to inspect its deed, rents, and management actions. You can also propose cash and property trades to an AI player.

## Run locally

Use Node.js 20.19+ on the 20.x line, or Node.js 22.12+, with npm. From the directory containing this README, run the following commands and open the URL Vite prints.

```bash
npm install
npm run dev
```

Run the search-depth tests with `npm test` and the headless game and tournament demo with `node test_sim.js`.

## Core AI algorithm

The `ExpectiminimaxEngine` uses an **expectiminimax-style search** for the Buy or Pass decision. It copies the game state for each action. **Buy** pays the price and adds the deed. **Pass** keeps the current cash and ownership. The engine simulates future rolls from each copy, then picks the action with the higher expected value (EV). If the AI cannot afford the deed it passes immediately. A tie goes to Buy.

### Decision tree at 2 ply

The AI lands on Illinois Avenue with $600. The deed costs $240. The opponent is on GO with $1,500, every deed is unowned, and the next Chance and Community Chest cards both pay $50. All other state and weights use the defaults.

```mermaid
flowchart TD
    root["MAX · Buy Illinois Avenue?"]
    buy["BUY · EV 451.56"]
    pass["PASS · EV 370.78"]
    buySix["Leaf · 182"]
    buySeven["Leaf · 432"]
    buyOther["9 more leaves"]
    passSix["Leaf · −10"]
    passSeven["Leaf · 480"]
    passOther["9 more leaves"]

    root --> buy
    root --> pass
    buy -->|"Roll 6 · 5/36"| buySix
    buy -->|"Roll 7 · 6/36"| buySeven
    buy -.-> buyOther
    pass -->|"Roll 6 · 5/36"| passSix
    pass -->|"Roll 7 · 6/36"| passSeven
    pass -.-> passOther

    classDef chosen fill:#e0f1e3,stroke:#387448,color:#153b24,stroke-width:2px
    class buy chosen
```

Read the tree down to see what can happen, then back up to see how the scores combine. **MAX** picks between Buy and Pass. Each action is a **chance node** with 11 possible rolls. The solid arrows show two of those rolls and their probabilities. The dotted arrows group the other nine. Each **leaf** is a score for the resulting board state, measured in heuristic points.

### How the tree grows with lookahead

A ply is one step in the search. Buy or Pass is the first ply, and each simulated roll adds another. This is one path through the 4-ply tree. Each of the three chance nodes branches into all totals from 2 to 12.

```text
MAX · Buy or Pass                          ply 1
├── BUY
│   └── CHANCE · AI rolls                  ply 2
│       ├── Roll 7
│       │   └── CHANCE · opponent rolls    ply 3
│       │       ├── Roll 8
│       │       │   └── CHANCE · AI rolls  ply 4
│       │       │       ├── Roll 6 → score the state
│       │       │       └── Other roll totals → one score each
│       │       └── Other roll totals → same continuation
│       └── Other roll totals → same continuation
└── PASS → same three roll stages starting from the Pass state
```

| Lookahead | Last step before scoring | Maximum scored leaves across Buy and Pass |
| --- | --- | ---: |
| 1 ply (engine and AI Lab) | Buy or Pass | 2 |
| 2 ply | AI roll | 22 |
| 3 ply (live default) | Opponent roll | 242 |
| 4 ply | Second AI roll | 2,662 |

The maximum is `2 × 11^(depth − 1)`. The search scores a state early if the game has a winner, the AI is bankrupt, or an opponent response is due and nobody is left to respond.

The visualizer can label an AI roll's continuation **MIN**, after the engine's `evaluateMinNode` method. It averages the first living opponent's dice outcomes using their probabilities. The opponent follows a fixed purchase rule. In four-player games, the leaf score still uses all living opponents for rent estimates and net-worth comparisons.

Simulated moves apply landing effects such as GO salary, rent, taxes, and the next card from each copied deck. The simulated AI buys an unowned deed when it can pay the price and keep at least $100. The simulated opponent keeps at least $50. The search moves pieces by dice totals. The live game handles doubles, jail-release rolls, and updates to the stored dice faces.

In the **AI Decision Tree** panel, change **Lookahead** to 2, 3, or 4 ply. The setting applies to the next AI purchase and survives a match reset. Select a dice outcome and choose **Explore continuation** to go deeper or **Back to decision** to return. **Expand tree** keeps the displayed decision in place while the game continues.

### How to calculate expected value (EV)

**1. Find the probability of each roll.** Two six-sided dice have 36 equally likely pairs. Six pairs add up to 7, so the chance of rolling 7 is `6 ÷ 36 ≈ 16.7%`.

```text
Probability of roll r = number of pairs that add to r ÷ 36
                      = (6 − |7 − r|) ÷ 36   for r from 2 to 12
```

**2. Multiply each outcome score by its probability and add the results.** This is a weighted average. At 3 or 4 ply, a child score can itself be the weighted average of another set of rolls. Work from the deepest roll back toward Buy and Pass. Every leaf is scored from the deciding AI's perspective.

```text
EV = (probability of 2 × score after 2)
   + (probability of 3 × score after 3)
   + …
   + (probability of 12 × score after 12)
```

In the Illinois Avenue tree, rolling 6 after buying contributes `5/36 × 182 ≈ 25.28` points to Buy EV. Across two rolls, multiply the branch probabilities. An AI roll of 7 followed by an opponent roll of 8 has probability `(6/36) × (5/36)`.

<details>
<summary>See all 11 outcomes in the Illinois Avenue example</summary>

| Roll | Probability | Score after Buy | Score after Pass |
| ---: | ---: | ---: | ---: |
| 2 | 1/36 | 740 | 448 |
| 3 | 2/36 | 740 | 448 |
| 4 | 3/36 | 552 | 360 |
| 5 | 4/36 | 432 | 464 |
| 6 | 5/36 | 182 | −10 |
| 7 | 6/36 | 432 | 480 |
| 8 | 5/36 | 432 | 480 |
| 9 | 4/36 | 502 | 310 |
| 10 | 3/36 | 432 | 496 |
| 11 | 2/36 | 592 | 400 |
| 12 | 1/36 | 502 | 310 |

</details>

**3. Compare the two EVs.** The AI buys if `Buy EV − Pass EV ≥ 0` and it can afford the deed.

| Action | Weighted sum | EV |
| --- | --- | ---: |
| **Buy** | `(1×740 + 2×740 + … + 1×502) ÷ 36` | **451.56** |
| Pass | `(1×448 + 2×448 + … + 1×310) ÷ 36` | 370.78 |

Buy leads by about **80.78 points**. The engine compares full-precision values. The visualizer displays **452** for Buy, **371** for Pass, and **+81** for the difference.

## How a leaf gets its score

The evaluator adds three groups of points for the deciding AI. A weight controls how much each factor counts.

```text
State score = cash and assets + rent outlook + other adjustments

Cash and assets = cash × cash weight − low-cash penalty
                + deed value × property weight
                + development value × development weight
                + group bonuses

Rent outlook = expected rent income × income weight
             − expected rent owed × hazard weight

Other adjustments = jail points + 40 × jail cards + 0.4 × net-worth gap
```

| Factor | How to calculate it |
| --- | --- |
| Low-cash penalty | `8 × (100 − cash)` when cash is below $100. Otherwise zero. |
| Deed value | Add the purchase price of each unmortgaged deed and the listed mortgage value of each mortgaged deed. Streets, railroads, and utilities all count. |
| Development value | For each unmortgaged deed, use `development level × build cost per level`. Multiply that result by 1.3 for exactly three houses. A hotel counts as level 5. |
| Group bonuses | A complete group earns `completion bonus × group multiplier`. The multipliers are orange 1.35, red 1.25, yellow 1.15, and 1 everywhere else. A group of at least three deeds earns the partial bonus when it is one deed short. Mortgaged deeds count toward ownership. |
| Jail points | Use the phase's jail score while the AI is in jail. Otherwise zero. |
| Net-worth gap | `AI net worth − average net worth of living opponents`. Use zero when there are no living opponents. Net worth is `cash + deed value + half the cost of existing development on unmortgaged deeds`. A bankrupt player's net worth is zero. |

**Where the 182 came from.** In the Buy branch, a 6 sends the AI to jail. It has $360 cash, a $240 deed, and $600 net worth. The early-game property weight is `1.2 × 1.5 = 1.8`. Its only nonzero terms are

```text
360 cash + (240 × 1.8) property points − 250 jail points
         + 0.4 × (600 − 1500) net-worth points
= 182
```

Terminal states use fixed scores in place of the formula. Bankruptcy is checked first.

| State | Score |
| --- | ---: |
| AI is bankrupt | `−10 × bankruptcy penalty` (−50,000 by default) |
| AI wins | +100,000 |
| Another player wins | −100,000 |

### Expected rent income and rent owed

For each roll, the direct landing square is `(current position + roll) mod 40`. This wraps the position around the 40-square board.

```text
Expected rent = add up (roll probability × rent on the landing square)
```

- **Expected rent income** adds the chance-weighted rent on the AI's properties for every living opponent who is outside jail.
- **Expected rent owed** adds the chance-weighted rent the AI would pay on other players' properties. This is zero while the AI is in jail.

For example, if an opponent reaches a property that pays the AI $100 on a roll of 7, add `6/36 × $100 ≈ $16.67` to expected income. The evaluator then applies the income weight from the score formula above. The rent estimate uses direct landings. The tree itself also simulates effects such as card movement and taxes.

| Deed type | Rent calculation |
| --- | --- |
| Undeveloped street | Base rent × 2 for a complete color group, otherwise base rent |
| Developed street | The deed's rent-table entry for the development level (5 for a hotel) |
| Railroad | $25, $50, $100, or $200 for one, two, three, or four owned railroads |
| Utility | Stored dice total × 4 for one owned utility, or × 10 for two |
| Unowned deed, mortgaged deed, or non-property square | $0 |

Utility rent uses the dice faces already stored in the state (fallback total 7). Hypothetical rolls in the search and rent estimate leave those faces unchanged.

### How the weights change

Each profile starts with its own weights. The evaluator multiplies those weights based on the number of unowned deeds, including railroads and utilities. The phase sets the jail score directly.

| Phase | Unowned deeds | Weight changes | Jail score |
| --- | ---: | --- | ---: |
| Early | 11 or more | Property ×1.5, partial group bonus ×1.4, development ×0.8 | −250 |
| Mid | 3–10 | Complete group bonus ×1.5, development ×1.8, income ×1.5 | 0 |
| Late | 0–2 | Cash ×1.4, hazard ×2, income ×1.8 | +350 |

Two additional multipliers stack with the phase changes.

- **Cash above 75% of a positive win target** multiplies the cash weight by 2.5 and the hazard weight by 3.
- **Cash below $150** multiplies the cash weight by 2 and the hazard weight by 2.5. The separate low-cash penalty starts below $100.

<details>
<summary>See the starting weights for every AI profile</summary>

| Code key | Grandmaster (default) | Aggressive | Cautious | Transit Baron | Novice |
| --- | ---: | ---: | ---: | ---: | ---: |
| `cash` | 1.0 | 0.6 | 2.2 | 1.0 | 1.0 |
| `propertyValue` | 1.2 | 1.6 | 0.9 | 1.4 | 1.0 |
| `monopolyComplete` | 900 | 1,400 | 700 | 1,100 | 400 |
| `monopolyPartial` | 250 | 400 | 180 | 300 | 100 |
| `houseValue` | 1.6 | 2.2 | 1.1 | 1.6 | 1.0 |
| `expectedIncome` | 3.5 | 3.5 | 3.5 | 4.5 | 1.0 |
| `expectedHazard` | 2.8 | 1.5 | 4.5 | 2.5 | 1.0 |
| `jailValue` | −100 | −100 | −100 | −100 | 0 |
| `bankruptcyPenalty` | 5,000 | 3,000 | 9,000 | 5,000 | 2,000 |

</details>

Live matches share the selected **Lookahead** depth across profiles. Headless benchmarks default to one ply for Novice and two for the other built-in profiles.

## Other AI decisions

| Decision | Rule |
| --- | --- |
| Build a house or hotel | Before rolling, try a legal build on the first least-developed deed in each complete buildable group. The cash check is `cash − queued builds × build cost > 250 + build cost`. Queue the build if it improves the state score or the group's minimum development level is below 3. Each trial starts from the current state, and the game checks legality again when applying the queue. |
| Unmortgage | Start with at least $450 in cash. The cost is `mortgage value × 1.10`, rounded down. Queue each deed only if the running cash balance after payment stays above $250. |
| Raise cash to pay rent or fees | Mortgage eligible deeds outside complete groups, sell development, then mortgage remaining eligible deeds. A mortgage pays the listed value. Selling one level refunds half the build cost, rounded down. The player goes bankrupt if they still cannot pay. |
| Leave jail | Use a jail card if available. Otherwise pay $50 in the early phase with at least $100, in the mid phase with more than $200, or in the late phase after at least two jail turns with at least $50. In other cases, roll for doubles. |
| Accept a trade | Apply the offer to a copy. Accept a valid trade when `score after trade − score before trade > 0`. |

## AI Lab

**Tournament** runs 20, 50, or 100 headless matches from the UI and alternates which profile starts. The default limit is 150 turns per game. If the limit is reached, the higher net worth wins, with ties going to the first seat.

```text
Win rate (%)            = wins ÷ games × 100
Average turns           = total turns ÷ games
Average final net worth = total final net worth ÷ games
```

**Evolution Training** starts with the default weights and mutated copies. Each candidate uses one-ply search against Novice. The top half of the population, rounded down, survives each generation. Each child draws two parents from the survivors and has an equal chance of inheriting each weight from either parent.

```text
Fitness = 1000 × win fraction + 0.2 × rounded average final net worth
```

Each weight has a 60% chance to be selected for mutation. Draw a random number `u` uniformly from 0 to 1. Use a mutation scale of 0.25 for initial copies and 0.15 for children.

```text
Mutation factor = 1 + (2 × u − 1) × mutation scale
Mutated weight  = max(0, old weight × mutation factor)
```

The lab applies the best weights from the final generation to the Minimax Grandmaster. **Weight Tuning** lets you adjust the main weights manually.

## Source files

| File | Responsibility |
| --- | --- |
| [`src/ai/expectiminimax.js`](src/ai/expectiminimax.js) | Buy/pass search, chance nodes, and other AI policies |
| [`src/ai/evaluator.js`](src/ai/evaluator.js) | Leaf score, dynamic weights, and expected rent |
| [`src/ai/aiProfiles.js`](src/ai/aiProfiles.js) | Profile weights and headless lookahead depths |
| [`src/ai/trainer.js`](src/ai/trainer.js) | Headless matches, benchmarks, and genetic training |
| [`src/engine/gameState.js`](src/engine/gameState.js) | State cloning, movement, rent, transactions, and win conditions |
| [`src/engine/boardData.js`](src/engine/boardData.js) | Board squares, deed prices and rent tables, card decks, and dice probabilities |
| [`src/main.js`](src/main.js) | Live game loop, AI turn sequencing, and lookahead setting |
| [`src/ui/treeVisualizer.js`](src/ui/treeVisualizer.js) | Canvas rendering and interactive tree inspection |
| [`tests/searchDepth.test.js`](tests/searchDepth.test.js) | Search horizon, dice coverage, terminal cutoffs, and state isolation |
