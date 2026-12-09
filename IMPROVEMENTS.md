# PopSim: Improvements, Test Plan, and Gaps

Updated review of remaining findings and test gaps; completed findings are marked below.

**Evidence levels**
- **Reproduced**: verified by running a throwaway script against the code, using a temporary directory where needed to avoid side effects.
- **Read**: found by reading the code, not run.
- **Inferred**: extrapolation. The reasoning is stated.

Findings are ordered by severity. Fixes are the smallest ones I can see. Anything that changes architecture or adds a dependency is marked **ask first**.

---

## 1. Bugs

### 1.1 Reproduced

| # | Where | Problem | Remaining work |
|---|---|---|---|

### 1.2 Read, not reproduced

| # | Where | Problem |
|---|---|---|
| R4 | Human resource behavior | Interacting with a `FoodNode` refills a human's food store. House-construction resource pickup/deposit logic is not implemented. **Deferred.** |
| R5 | Human resource behavior | No carry/build threshold logic for house construction exists. **Deferred.** |
| R6 | Human resource behavior | Hungry humans target and move toward a visible `FoodNode`; regression tests cover hunger gating, movement, and refilling on interaction. |
---

## 2. Performance

Measured on Python 3.14.10: 300×300 world, 200 humans, default food-node count.

| Metric | Result |
|---|---|
| World build | 0.240 s; 33.7 MiB Python heap peak under `tracemalloc` |
| Tick median / p95 | 16.4 ms / 23.8 ms (150 warm-up ticks, 150 measured; 16.7 ms budget) |

- A `WorldSquare` stores its position and entity set; visibility/interact neighborhoods are calculated when requested, not stored per square. The earlier three-collection and 5.6 GB extrapolation is stale.

Grid representation investigated; no redesign made. The current measurement does not justify changing the dense grid. A larger-world profile is still needed before drawing a 900×900 memory conclusion.

---

## 3. Structure and maintainability

- **Seeded world and headless runs:** `World` accepts a `random.Random`; `--seed` seeds both GUI and headless runs, and `--ticks N` runs without a window. Same-seed state regression coverage now includes several ticks.
- **Dead code:** removed `len_minus_one`, `get_max_dim`, `get_world_dim`, `Entity.set_nearby`, `Human.set_can_see`, the unused friendship-chance constant, and obsolete commented thread-pool code. `get_all_nodes_within` and `max_hunger` were not present in the current tree.
- **Constants:** simulation constants now use `UPPER_CASE`. The spelling `rezourses` was not present. `FOOD_NODES` creates `FoodNode`s, not `ResourceNode`s.
- **HumanTarget fields:** already use named fields (`entity`, `age`); no change needed.
- **Getters/setters:** the noted `House.resource` and `House.built` fields do not exist in the current tree; `House.items` is public. Existing entity accessors are used throughout the current API, so a broad conversion to public attributes remains outside these focused fixes.

---

## 4. Repository hygiene and docs

The project pins dependencies in `uv.lock`; `pyproject.toml` declares Python `>=3.11`, now documented in the README. No `requirements.txt` is present in the repository. Dev tools are declared in the `dev` dependency group. No CI workflow is configured.
- `--seed` and `--ticks` are implemented and documented. Zero ticks is accepted and still constructs the world.

---

## 5. Test plan

### 5.1 Current state

Tests live in `tests/`, use `src.*` imports, and do not construct a `World` at import time.

### 5.2 Infrastructure

Run tests with `just test` or `uv run --locked pytest`. Pure-logic tests need no pygame display; for `Game` smoke tests set `SDL_VIDEODRIVER=dummy`.

### 5.3 Cases


**WorldSquare / const helpers**

| ID | Case | Expected |
|---|---|---|
| S1 | `append`/`remove` | entity present then absent |
| S2 | `remove` of an absent entity | defined behaviour (currently `KeyError`) |
| S3 | `find_first_neighbor` on a small hand-built graph | returns the BFS-nearest match |
| S4 | No node matches | `None` |
| S5 | Cyclic graph | terminates |
| S6 | Start node matches | not returned (document it) |

**World construction**

| ID | Case | Expected |
|---|---|---|
| W1 | `World(w, h, n)` | `get_dim() == [w, h]`; `n` humans |
| W2 | After construction | `FOOD_NODES` resource nodes plus one obelysk per race are in `get_entities()` |
| W3 | All entities, across many seeds | footprint fully inside `[0,w) × [0,h)`. **(fixed and regression tested)** |
| W4 | Every race has an obelysk after construction | true |
| W5 | Two `World`s in one process | independent entity sets and obelysks. **(fixed: B5)** |
| W6 | Non-square world (e.g. 30×50) | indexing and spawning never raise |
| W7 | World smaller than `obelysk_dim` | clear error, not a bare `randint` `ValueError` |

**Neighbors and visibility**

| ID | Case | Expected |
|---|---|---|
| P1 | Neighbor counts | corner 3, edge 5, interior 8, and never includes self |
| P2 | `see` and `interact` sets | equal a brute-force `dist <= radius` scan, including the boundary |

**Placement**

| ID | Case | Expected |
|---|---|---|
| L1 | `put_entity` on a free spot | lands at the requested pos; all `dim` squares reference it |
| L2 | `put_entity` on an occupied spot | relocated to the nearest free spot; original pos unchanged for the other entity |
| L3 | Humans on the target tile | do not block placement |
| L6 | No free location anywhere | defined error, not `AttributeError` on `None` (`world.py:124`) |
| L8 | Collision check is symmetric | A over B is rejected, and B over A is rejected |

**Tick and update**

| ID | Case | Expected |
|---|---|---|
| T1 | `tick()` | `get_time()` increases by 1 |
| T2 | Human moves | removed from the old square, added to the new one |
| T3 | After `tick()`, a static multi-tile entity | still present on all its squares **(fixed: R12)** |

| ID | Case | Expected |
|---|---|---|
| M1 | Target at same pos | no movement |
| M2 | Pure horizontal / vertical / diagonal | one step along that axis (or both) |
| M3 | Shallow ratio (`dx > 2·dy`) and steep ratio | only the dominant axis moves |
| M4 | Repeated `move_toward` | Reaches the target in `max(|dx|, |dy|)` movement steps; at the default cadence that takes two ticks per step. |
| M5 | Many steps from random positions | Never leaves the world. |

**Talking and relationships**

| ID | Case | Expected |
|---|---|---|
| K6 | Conversation timing | Memory and mutual acquaintance are recorded only after the countdown reaches zero and the next interaction tick runs. **(verified)** |
| K8 | Marriage eligibility | Friends, same personality and tribe, different genders, initiating gender, both unmarried, and successful roll are each covered by a condition-matrix regression test. **(verified)** |
| K10 | Marriage | spouses symmetric; both reference the same house; house is in the world; the previous houses are not left orphaned. **(fixed: R3)** |
| K11 | `want_to_talk` boundary | `interaction_delay` ticks ago is rejected and `+1` accepted. **(verified)** |

**Call behavior**

| ID | Case | Expected |
|---|---|---|
| C2 | At call 0 during a conversation | Conversation stops symmetrically and the human targets its own obelisk. **(fixed and tested)** |

**Houses and resources**

| ID | Case | Expected |
|---|---|---|
| H1 | Marriage and house-building | Marriage should create one shared house at the tribe obelisk. **(fixed: R3)** |
| H3 | Construction resource pickup when house is built or absent | No pickup/deposit activity for house construction is implemented; food refills are separate. **Deferred.** |
| H4 | Deposit | No resource deposit activity is implemented; deferred with resource-driven construction. |
| H5 | `HOUSE_BUILT_RESOURCE / RESOURCE_MAX_CARRY` deposits | No resource construction activity is implemented; deferred. |
| H6 | Carry overshoot | No resource construction activity is implemented; deferred. |
| H7 | Visible food target and interaction | A hungry human selects and moves toward a visible `FoodNode`; interacting restores food to 1000. **Tested.** |

**Entities and constants**

| ID | Case | Expected |
|---|---|---|
| X1 | `Entity` default dim | `[1, 1]` |
| X2 | `House` pos | copied, not aliased to the obelysk's pos |
| X3 | Mutating one house's dim | does not affect others. **(fixed: R16)** |


**Simulation and property tests** (seeded; patch `MAX_CALL`, `MAX_ENERGY`, `TALKING_TO_MAX` small so every state is reached quickly)

| ID | Case | Expected |
|---|---|---|
| Z1 | 60×60 world, 50 humans, 20 000 ticks | no exception |
| Z2 | Invariant, checked every N ticks | every human is in bounds and in exactly the square matching its pos |
| Z3 | Invariant | `_talking_to` and spouse links are symmetric |
| Z4 | Invariant | no human is `napping` with `energy >= MAX_ENERGY` |
| Z5 | Progress | over a window, no human is stuck napping or targeting the same tile without moving |
| Z6 | Determinism | same seed → identical state after N ticks. **(covered by a five-tick regression; extend duration/state coverage)** |
| Z7 | Benchmark (report only, not a pass/fail gate) | tick time at 300×300/200 humans vs the 16.7 ms budget. **(measured; over budget)** |

---

## 6. Suggested order

1. Expand long-run invariant/progress tests (Z1–Z5); the short determinism regression is in place, but should cover more state and ticks (Z6).
2. Retain resource pickup/deposit/build behavior as deferred.
3. Re-profile tick performance; median is near budget, but p95 remains over it.
