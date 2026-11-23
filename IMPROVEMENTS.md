# PopSim: Improvements, Test Plan, and Gaps

Current review of remaining findings and test gaps; resolved findings have been removed.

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
| B5 | `World` state used by Humans | `_world_dim` and `_entities` remain class attributes. | Move mutable world state to each `World` instance. |

### 1.2 Read, not reproduced

| # | Where | Problem |
|---|---|---|
| R3 | `Human.get_married`, `Human.build_house` | `get_married()` only sets spouse links; `build_house()` has no callers. Marriage currently creates no shared house, and repeated direct calls could create orphans. **Open:** connect marriage to one-time shared-house creation and test world registration. |
| R4 | Human resource behavior | No resource pickup/deposit logic currently exists in `Human`; the previously reported unconditional pickup is not present. **Deferred** until resource-driven construction is implemented. |
| R5 | Human resource behavior | No carry/build threshold logic currently exists in `Human`. **Deferred** until resource-driven construction is implemented. |
| R6 | Human resource behavior | No resource-target selection currently exists in `Human`. **Deferred** until that activity is implemented. |
| R12 | `world.py:101-109` | `do_tick`→`update` runs `remove` then `append` on every entity every tick, including static ones. For multi-tile entities only the origin square is touched, which works by accident. |
| R16 | `entity.py`/`house.py` | `House._dim = const.house_dim` aliases a module-level list. Mutating one house's dim changes all. Use tuples. |
| R17 | `human.py`, `world.py`, `main.py` | Exact `type(x) is …` checks appear 13 times across the three files. Subclasses silently fail every check. Prefer `isinstance`. |

---

## 2. Performance

Measured: 300×300 world, 200 humans, from-scratch build, 150 ticks.

| Metric | Result |
|---|---|
| World build (no cache) | 9.6 s |
| Tick median / p95 | 6.3 ms / 8.5 ms (budget at 60 Hz: 16.7 ms) |
| Peak RSS | about 0.62 GB |

- Memory and build time scale with W×H: 900×900 is 9× the squares. Linear extrapolation gives about 5.6 GB and about 90 s [inferred]. Every `WorldSquare` stores three collections (about 8 neighbors, about 13 interact squares, about 317 see squares).

Optional (**ask first**, it changes the world representation):
- Current grid storage is still a dense two-dimensional list; replacing it with `dict[(x, y)] → set[Entity]` remains an optional redesign if profiling justifies it.

---

## 3. Structure and maintainability

- **Make `World` testable**: accept an `rng: random.Random` rather than calling module-level `random`. Seedable runs also allow determinism tests and a `--seed` flag.
- **Remove dead code** (each name has no callers except its own definition):
  - `len_minus_one`, `get_all_nodes_within` (`const.py`)
  - `get_max_dim`, `get_world_dim` (`world.py`)
  - `Entity.set_nearby`, `Human.set_can_see`
  - unused constants `max_interactions_per_tick`, `max_hunger`
  - commented blocks in `human.py` (timing, hunger, friend-summon) and `world.py:64, 103-104`
- **Constants**: mixed `snake_case` and `UPPER_CASE` in `const.py`. Typo "rezourses". `FOOD_NODES` now builds `ResourceNode`s.
- **HumanTarget fields:** Human targets use `HumanTarget(entity, age)` instead of positional target indexes. Use the named fields, not array indexing, when changing Human target behavior.
- **Getters/setters**: some fields are public (`House.resource`, `.built`, `.items`), others use `get_*`. Pick one. Prefer plain attributes, which is idiomatic Python.

---

## 4. Repository hygiene and docs

- `requirements.txt` is unpinned. The venv has `pygame 2.6.0` and `scipy 1.14.1`. `typing.Self` requires Python ≥ 3.11 (`.python-version` is 3.12.2); document it. `.python-version` is untracked.
- `setup.sh` is fine. It does not install test or dev tools.
- No CI.
- No `--seed`, no headless run mode, no way to run N ticks without opening a window.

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
| W3 | All entities, across many seeds | footprint fully inside `[0,w) × [0,h)` |
| W4 | Every race has an obelysk after construction | true |
| W5 | Two `World`s in one process | independent entity sets and obelysks. **(currently fails, B5)** |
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
| T3 | After `tick()`, a static multi-tile entity | still present on all its squares |

**Human movement**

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
| K6 | Conversation timing | Memory is recorded after the countdown; verify the intended `talking_to_max` boundary and symmetric acquaintance update. **Needs verification.** |
| K8 | Marriage requires: friends, same personality, same race, different genders, `self` is `marry_gender`, **both** unmarried, roll hit | implementation checks these eligibility rules; full condition-matrix regression coverage remains open. |
| K10 | Marriage | spouses symmetric; both reference the same house; house is in the world; the previous houses are not left orphaned. **Open (R3; house-building deferred).** |
| K11 | `want_to_talk` boundary | `interaction_delay` ticks ago is rejected and `+1` accepted. **Delay-boundary test remains unverified.** |

**Call behavior**

| ID | Case | Expected |
|---|---|---|
| C2 | At call 0 during a conversation | A call-expired human should stop talking and target its own obelisk. **Open:** `do_something()` returns while talking and does not interrupt the conversation. |

**Houses and resources**

| ID | Case | Expected |
|---|---|---|
| H1 | Marriage and house-building | Marriage should create one shared house at the tribe obelisk. **Open (R3):** `build_house()` has no caller. |
| H2 | Resource pickup | No resource pickup activity is implemented; defer this case until resource activities exist. |
| H3 | Pickup when house is built or absent | No resource pickup activity is implemented; defer this case until resource activities exist. |
| H4 | Deposit | No resource deposit activity is implemented; defer this case until resource activities exist. |
| H5 | `HOUSE_BUILT_RESOURCE / RESOURCE_MAX_CARRY` deposits | No resource construction activity is implemented; defer this case until resource activities exist. |
| H6 | Carry overshoot | No resource construction activity is implemented; defer this case until resource activities exist. |
| H7 | Several resource nodes visible | No resource target selection is implemented; defer this case until that activity exists. |

**Entities and constants**

| ID | Case | Expected |
|---|---|---|
| X1 | `Entity` default dim | `[1, 1]` |
| X2 | `House` pos | copied, not aliased to the obelysk's pos |
| X3 | Mutating one house's dim | does not affect others. **(currently fails, R16)** |


**Simulation and property tests** (seeded; patch `max_call`, `max_energy`, `talking_to_max` small so every state is reached quickly)

| ID | Case | Expected |
|---|---|---|
| Z1 | 60×60 world, 50 humans, 20 000 ticks | no exception |
| Z2 | Invariant, checked every N ticks | every human is in bounds and in exactly the square matching its pos |
| Z3 | Invariant | `_talking_to` and spouse links are symmetric |
| Z4 | Invariant | no human is `napping` with `energy >= max_energy` |
| Z5 | Progress | over a window, no human is stuck napping or targeting the same tile without moving |
| Z6 | Determinism | same seed → identical state hash after N ticks (needs the `rng` seam) |
| Z7 | Benchmark (report only, not a pass/fail gate) | tick time at 300×300/200 humans vs the 16.7 ms budget |

---

## 6. Suggested order

1. Finish conversation/call behavior (C2), then verify conversation timing and the marriage eligibility matrix (K6/K8).
2. Move mutable `World` state to each instance (B5), then reassess remaining world findings against the current grid implementation.
3. Keep regression tests in `tests/` and add focused coverage for each remaining behavior.
4. Update documentation and dead-code findings only if they still apply to the current tree.
