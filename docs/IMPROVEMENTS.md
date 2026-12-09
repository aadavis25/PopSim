# PopSim: Improvements, Test Plan, and Gaps

Current review of remaining findings and test gaps; resolved findings have been removed. Last checked against the merged working tree: 80 tests pass and `ruff check .` is clean. Design intent and current prototype rules are in `game-philosophy.md`; keep it in step with changes here.

**Evidence levels**
- **Reproduced**: verified by running a throwaway script against the code, using a temporary directory where needed to avoid side effects.
- **Read**: found by reading the code, not run.
- **Inferred**: extrapolation. The reasoning is stated.

Findings are ordered by severity. Fixes are the smallest ones I can see. Anything that changes architecture or adds a dependency is marked **ask first**.

---

## 1. Bugs

### 1.1 Reproduced

| # | Where | Problem | Status |
|---|---|---|---|
| F1 | `Human` footprint vs world bounds | A 2×2 Human on the last row or column pushed `World.update` past the grid and raised `IndexError`. Reproduced at tick 0 of `World(300, 300, 200)` with seed 1. | **Fixed.** `human_dim = [1, 1]` (`const.py`). Tests: `test_human_in_last_row_and_column_ticks_inside_the_grid`, `test_humans_stay_inside_world_bounds_while_moving`. |
| F3 | Human arrival at target | A Human that reached its target kept it, so it never moved again while the target stayed. About 50 "still for 300 ticks" events per 20 000-tick run. | **Fixed.** Arrival releases the target. Test: `test_arriving_at_target_releases_it`. |
| W7 | `World.put_entity` when nothing fits | Raised `AttributeError` on `None` from `find_first_neighbor`. | **Fixed.** Raises `ValueError` naming the entity and world size. |
| C2 | Call expiry during a conversation | `do_something()` returned during a conversation and did not interrupt it. | **Resolved by removal.** The call is gone; see §2.1. |

### 1.2 Read, not reproduced

| # | Where | Problem |
|---|---|---|
| R4 | Human resource behavior | A hungry human targets a visible `FoodNode`; interacting refills food and leaves the node in the world. House-construction resource pickup/deposit remains unimplemented. **Deferred** until resource-driven construction (`roadmap.md` Phase 2). |
| R5 | Human resource behavior | No carry/build threshold logic exists for house construction. **Deferred** with R4. |
| R6 | Human resource behavior | Hunger-driven food target selection is implemented; resource targets for house construction are not. **Deferred** with R4. |

S2 (removing an entity that is not in a square) is not reachable from the simulation: `World._discard` checks membership first. No change.

---

## 2. Performance

### 2.1 Changes made

1. **Sparse grid.** `World._squares` is a dict of `(x, y) → WorldSquare`, stored only while a square holds an entity. `get_at` creates a square on write and raises `IndexError` outside the world. Reads use `_square_at`. `get_nodes_within` yields only occupied squares.
2. **Vision refresh per step.** `Human.tick` calls `look_around` only when the Human's position differs from where it last looked.
3. **Humans 1×1.** `human_dim = [1, 1]`. Fixes F1.
4. **RNG seam.** `World(…, rng=)` and `Human(…, rng=)` take a `random.Random`. Seed flag `--seed` passes it through `Game` (`main.py`).
5. **Per-world entity key.** `Entity` hashes by a key the world assigns at registration, so set iteration order repeats for the same seed.
6. **Arrival rule.** A Human standing on its target releases it. See F3.
7. **Obelysk rules** (this round):
   - Within `near_obelysk_dist` (5 tiles outside the footprint), conversations cost no energy.
   - Standing on the footprint with energy below maximum rests like sleeping at home (`nap()`).
   - An idle human seeks an available visible person; with no such person, it wanders. Exhausted humans still return home or to their obelisk.
   - The call (`max_call`, `calling()`, `_the_call`) is removed. The call-expiry rule and the `calling` marker in the renderer are gone.
   - **Devotion**: a second meter, drains 1 per tick away from the obelysk, refills 5 per tick within range. A zero devotion shows the yellow marker. Nothing else depends on it yet.
8. **Relationship points** (this round). Friendship and marriage replace the chance rolls. Each conversation start adds 1 point to the pair (`points_per_conversation`). At `friend_points` = 3 the pair are friends, regardless of tribe or personality. At `marry_points` = 6 an eligible pair marries (same as before: opposite genders, same tribe and personality, the initiator is `M`-coded, both unmarried). `can_be_friends()` and `marry_chance` are removed. Each side also records a memory when points are gained, so a friend is never missing a memory (this crashed the friend-revisit step during the first attempt; test added).
   - The invariant script counts only new marriages, not repeat `get_married` calls.
   - Results, 60×60, 50 Humans, 20 000 ticks, cadence 5, per-step vision, seeds 1–3: marriages 9, 10, 7 (the old chance rule gave about 10–12 on the same settings). Talks fell from about 70 000 to about 37 000 per run. I did not trace that drop.

### 2.2 Measured

Environment: macOS arm64, Python 3.11.11 via `uv run --locked`, 30 TPS, `_ticks_per_move = 5`, fresh world, 150 ticks.

| Scenario | Build | Tick median / p95 | RSS after build |
|---|---|---|---|
| 300 × 300, 200 Humans | 0.00 s | 1.2 / 2.8 ms | 22 MB |
| 300 × 300, 800 Humans | 0.00 s | 3.2 / 6.4 ms | 23 MB |
| 2000 × 2000, 200 Humans | 0.00 s | 1.1 / 4.5 ms | 22 MB |

Budget: the frame budget is **33.3 ms** (`TICKS_PER_SECOND = 30`). The measured p95 is well inside it up to 800 Humans. These numbers are from fresh worlds; the obelysk rules change crowding over long runs, which the Z runs in §2.3 cover.

### 2.3 Z results (after obelysk rules)

Throwaway script, 60×60, 50 Humans, 20 000 ticks, `max_call`, `max_energy`, and `talking_to_max` patched small for speed. Seeds 1 and 2, stale vision (per step).

| Seed | Talks | Marriages | Still-300 events | Z2–Z4 violations |
|---|---|---|---|---|
| 1 | 65 001 | 12 | 32 | 0 |
| 2 | 65 237 | 10 | 26 | 0 |

- Z1–Z4 hold: no exceptions, square consistency, talk and spouse symmetry, no napping at full energy.
- **Marriages rose from 0–1 to 10–12 per run** in the historical obelisk-gathering runs, before idle wandering was added. Check the marriage rules (K8) before treating this as balance.
- **Personality values raised from 4 to 8** (`const.py`: adds `C`, `c`, `D`, `d`). Matching personality is required for both friendship and marriage, so more values make matches rarer. Six seeds each, 60×60, 50 Humans, 20 000 ticks, stale vision:

  | Personalities | Marriages per seed (1–6) | Mean |
  |---|---|---|
  | 4 | 11, 13, 11, 11, 10, 11 | 11.2 |
  | 8 | 7, 11, 9, 12, 8, 12 | 9.8 |

  A drop of about 13%, with overlapping ranges. Not a clear effect; more values or a stronger gate would be needed for a large change.
- Z5 (still for 300 ticks) was measured before idle wandering; stationary-at-obelisk counts from that run are historical, not current idle behavior.
- Stale-nearby average rose to about 38 (was 28–42 before), and the maximum to 190. Crowds at the obelisks make the nearby list longer.

### 2.4 Open options

- **Spatial index.** Only if vision cost returns. **Ask first:** architecture change.
- **`get_at` stores squares on read.** Only write paths and `Human.am_at_house` (own square, always occupied) call it. Any new read should use `_square_at`.

---

## 3. Structure and maintainability

- **Make `World` testable** (done). `World` and `Human` take `rng`. `World` defaults to an unseeded `random.Random()`; `Human` defaults to the `random` module.
- **Determinism** (done). Same seed gives the same run, including across worlds in one process. Tests: `test_same_seed_gives_the_same_humans_after_ticks`, `test_same_seed_builds_the_same_world`.
- **Dead code** (done). Removed: `len_minus_one`, `Entity.set_nearby`, `Human.set_can_see`, `Human._inventory`, `Human.walkabout`, `World.get_random_entity` and its cache, `World.get_world_dim`, `World.get_max_dim`, the unused `max_interactions_per_tick` and `friend_chance` constants, the `max_call` constant, and the commented ThreadPool lines. `Human.move_randomly` now handles idle movement. `Entity` no longer imports an unused `Self`.
- **Constants**: still mixed `snake_case` and `UPPER_CASE` in `const.py` (`max_energy` vs `NANOSECONDS_PER_SECOND`). Low priority.
- **HumanTarget fields**: done. `HumanTarget(entity, age)` is a `NamedTuple` and all call sites use it.
- **Getters/setters**: still mixed (`get_pos`, `get_target`, `set_target` alongside public `.talking_to`). Pick one. Prefer plain attributes, which is idiomatic Python.
- **Lint**: `ruff check .` is clean. The unused `World` import in `tests/test_main.py` is removed.

---

## 4. Repository hygiene and docs

- Dependencies are declared in `pyproject.toml` and pinned in `uv.lock`. `requirements.txt` and `.python-version` are no longer in the tree. The Python floor is `requires-python = ">=3.11"`. Resolved.
- `setup.sh` runs `uv sync --locked`. `justfile` provides `setup`, `run`, `test`, `lint`, `format`, `check`.
- **`--seed`** (done): `main.py --seed N` makes the run reproducible. Without it, a seed is picked and printed at startup.
- **Headless run mode** (done): `--ticks N` runs N ticks without opening a window and prints the final tick and entity count.
- **No CI**: no `.github/` directory. Still open, needs approval.
- **Docs rule**: `AGENTS.md` requires relevant docs to stay aligned with behavior and design.

---

## 5. Test plan

### 5.1 Current state

Tests live in `tests/`: `test_human.py`, `test_main.py`, `test_setup.py`, `test_world.py`. `uv run --locked pytest`: 80 passed. The table below is the plan; entries marked covered have focused regression tests.

### 5.2 Infrastructure

Run tests with `just test` or `uv run --locked pytest`. Pure-logic tests need no pygame display; for `Game` smoke tests set `SDL_VIDEODRIVER=dummy`.

Two tools live in `scripts/`: `sim_invariants.py` runs the Z2–Z5 checks (§5.3) at a reduced size, and `bench_tick.py` produces the numbers in §2.2. Both are for measurement; neither runs in `pytest` or `just check`.

### 5.3 Cases

**Bounds and footprint**

| ID | Case | Expected |
|---|---|---|
| F1 | Human in the last row and column, one tick | Footprint inside the grid; no `IndexError`. **Covered.** |
| F2 | 60×60 world, 40 Humans, 300 ticks | Every Human footprint inside the grid. **Covered.** |

**World construction**

| ID | Case | Expected |
|---|---|---|
| W1 | `World(w, h, n)` | `get_dim() == [w, h]`; `n` humans. **Covered.** |
| W2 | After construction | `FOOD_NODES` resource nodes plus one obelysk per race are in `get_entities()` |
| W3 | All entities, across many seeds | footprint fully inside `[0,w) × [0,h)`. **Covered for Humans** by F1 and F2. |
| W4 | Every race has an obelysk after construction | true |
| W5 | Two `World`s in one process | independent entity sets and obelysks. **(fixed: B5)** |
| W6 | Non-square world (e.g. 30×50) | indexing and spawning never raise |
| W7 | World too small for the obelysks and food | `ValueError` naming the entity. **Fixed**; no test yet pins the message. |
| W8 | Sparse storage | Only occupied squares are stored; no `(x, y)` outside the world. **Covered.** |
| W9 | Same seed, same run | identical Human positions after 300 ticks, run twice in one process. **Covered.** |
| W10 | Seed flag | `--seed` parses; two `Game`s with the same seed build the same world. **Covered.** |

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
| L6 | No free location anywhere | defined error (`ValueError`), see W7 |
| L8 | Collision check is symmetric | A over B is rejected, and B over A is rejected |

**Tick and update**

| ID | Case | Expected |
|---|---|---|
| T1 | `tick()` | `get_time()` increases by 1 |
| T2 | Human moves | removed from the old square, added to the new one, and the emptied old square is removed from storage. **Covered.** |
| T3 | After `tick()`, a static multi-tile entity | still present on all its squares **(fixed: R12)** |

| ID | Case | Expected |
|---|---|---|
| M1 | Target at same pos | no movement |
| M2 | Pure horizontal / vertical / diagonal | one step along that axis (or both) |
| M3 | Shallow ratio (`dx > 2·dy`) and steep ratio | only the dominant axis moves |
| M4 | Repeated `move_toward` at the configured cadence | Moves once per `_ticks_per_move` ticks. **Covered.** |
| M5 | Many steps from random positions | Never leaves the world. **Covered** for Humans by F2. |
| M6 | Arrival | Standing on the target releases it. **Covered** (F3). |
| M7 | No active target and no eligible visible person | The Human wanders within the world bounds; no target is stored. **Covered.** |
| V1 | Vision refresh | A stationary Human does not rescan; after it moves it does. **Covered.** |

**Obelysk rules**

| ID | Case | Expected |
|---|---|---|
| O1 | Standing on the obelysk footprint with energy below max | Energy rises by 5 per tick, like napping at home. **Covered.** |
| O2 | Talking within `near_obelysk_dist` of the obelysk vs outside it | No energy lost inside; 1 energy per active tick outside. **Covered.** |
| O3 | Devotion | Refills by `devotion_refill` within range; drains by `devotion_drain` outside. **Covered.** |

**Talking and relationships**

| ID | Case | Expected |
|---|---|---|
| K6 | Conversation timing | Memory is recorded after the countdown; verify the intended `talking_to_max` boundary and symmetric acquaintance update. **Needs verification.** |
| K8 | Marriage requires: friends, same personality, same race, different genders, `self` is `marry_gender`, **both** unmarried, roll hit | implementation checks these eligibility rules; full condition-matrix regression coverage remains open. Marriage rate has risen (§2.3), so this matters more. |
| K10 | Marriage | spouses symmetric; both reference the same house; house is in the world; the previous houses are not left orphaned. **(fixed: R3)** |
| K11 | `want_to_talk` boundary | `interaction_delay` ticks ago is rejected and `+1` accepted. **Needs verification.** |
| K12 | Conversation interruption | Both humans retain and resume their pre-conversation targets when the conversation ends. **Covered.** |

**Houses and resources**

| ID | Case | Expected |
|---|---|---|
| H1 | Marriage and house-building | Marriage creates one shared house at the tribe obelisk. **(fixed: R3)** |
| H3–H7 | House-construction resource pickup, deposit, construction, carry, and target selection | These remain deferred until `roadmap.md` Phase 2. Hunger-driven `FoodNode` targeting and food refill are implemented and tested. |

**Entities and constants**

| ID | Case | Expected |
|---|---|---|
| X1 | `Entity` default dim | `[1, 1]` |
| X2 | `House` pos | copied, not aliased to the obelysk's pos |
| X3 | Mutating one house's dim | does not affect others. **(fixed: R16)** |

**Simulation and property tests** (60×60, 50 Humans; throwaway script, not in the repo)

| ID | Case | Expected |
|---|---|---|
| Z1 | 60×60 world, 50 humans, 20 000 ticks | no exception. **Run**, 2 seeds: passes. |
| Z2 | Invariant, every 10 ticks | every human is in exactly the square matching its pos. **Run**: 0 violations. |
| Z3 | Invariant | `talking_to` and spouse links are symmetric. **Run**: 0 violations. |
| Z4 | Invariant | no human is `napping` with `energy >= max_energy`. **Run**: 0 violations. |
| Z5 | Still for 300+ ticks while not napping or talking | Remains a signal; idle humans now wander, while resting and active-goal behavior can still be stationary. |
| Z6 | Determinism | same seed → identical state after N ticks. **Covered** by W9. |
| Z7 | Benchmark (report only) | Historical baseline: 300×300, 200 Humans, tick median 1.2 ms, p95 2.8 ms (§2.2); not remeasured after the current merge. |

---

## 6. Suggested order

1. Verify K6, K8, and K11 with focused tests. Marriage rates rose after the obelysk change, so K8 needs its full matrix.
2. Devotion's effect is deferred (`game-philosophy.md`). Do not add behavior for it until it is decided.
3. Look at the marriage-rate increase in §2.3. Check whether it is the intended effect of the obelysk default or a side effect to tune.
4. Add tests for W7's error message.
5. CI (§4) still needs approval; headless runs are implemented.
