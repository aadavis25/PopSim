# PopSim Feature Roadmap

Suggestions for what to build next. Design intent and current rules live in `docs/game-philosophy.md`; open bugs, tests, and cleanup live in `docs/IMPROVEMENTS.md`. This document orders feature work. Items marked **ask first** need a design or scope decision before work starts.

Each phase builds on the one before it. Within a phase, items are roughly ordered by value.

## Phase 1: Finish the core loop

Done: the call is removed, touching the obelisk rests the human, conversations near the obelisk are free, and humans with no target head for their obelisk. This closes the homeless-rest question and the idle-human branch. See `docs/game-philosophy.md`.

1. **Marriage eligibility and conversation timing.** Verify conversation timing and the marriage eligibility matrix (IMPROVEMENTS K6, K8, K11) with focused tests. Marriages rose to 10–12 per 20 000 ticks after the obelisk change, so the matrix matters more now.
2. **Devotion meaning (deferred).** Devotion is tracked and drawn, but nothing depends on it. The decision is deferred, as recorded in `docs/game-philosophy.md`.

## Phase 2: Give humans reasons to act

The philosophy says resource-driven construction is intended but not built. This phase builds it.

1. **Resource nodes as goals.** `FoodNode` entities already exist. Add a gather goal: a human picks a node, walks to it, and carries a resource back. Carry limit and gather duration live in `const.py`, in ticks.
2. **Shared house built from resources.** Replace the instant house creation at marriage with construction from carried resources. Marriage then sets a build goal, and the house completes when enough resources arrive. Deferred cases R4–R6 and H3–H7 in IMPROVEMENTS become testable here.
3. **Energy spent on activities.** The philosophy says energy should go to activities, not to passing ticks. Start with gathering and building costing energy, then check that the population does not collapse.

Gate: Phase 2 should be checked against the obelisk rules from Phase 1, since humans now gather there by default.

## Phase 3: Observability and experiments

Once runs are reproducible, make them easy to compare.

1. **Headless runs.** A CLI mode that runs N ticks without a window, for experiments and CI. Needs approval because it adds a build step (IMPROVEMENTS §4).
2. **Population metrics.** Record per-tick counts: humans by tribe, marriages, friendships, conversations, energy distribution, devotion, time spent idle. Write to a file. This makes questions like "does stale vision change marriage rates" answerable with more than three seeds.
3. **Multi-seed experiment script.** Run K seeds with a fixed config and summarize the metrics. Replaces the throwaway Z scripts with something the repo can keep.

Done: the `--seed` flag, which prints the seed at startup so a run can be repeated.

## Phase 4: Scale and structure

Do these only when a measurement shows a need.

1. **Spatial index for vision.** Current tick cost is about 1 ms at 200 humans (IMPROVEMENTS §2). Move to a spatial index only if vision cost returns as the population grows. **Ask first**: it changes the world's data structures.
2. **Getters and setters cleanup** (IMPROVEMENTS §3). Do this with any feature that touches the same classes, not as a separate change.

Done: the dead-code removal listed in IMPROVEMENTS §3.

## Phase 5: Social depth

The philosophy calls out current social rules as prototype details, not permanent constraints. This phase tests them against behavior.

1. **Relationship points (done).** Friendship and marriage now come from relationship points gained in conversation. Next, decide whether friendship should also depend on tribe or personality. **Ask first.**
2. **Relax marriage initiation** (**ask first**). Only `M`-coded humans initiate marriage today. Decide whether either gender can propose, and whether the same-tribe and same-personality rules stay.
3. **Friendship decay.** Memory records only the last interaction tick. Let friendships fade when two humans stop meeting, using the same tick-based timing as `want_to_see_ticks`.

## Phase 6: Richer memory

Memory is a prototype foundation today: one entry per entity, with the last interaction tick.

1. **Memory of places.** Let a human remember where it last saw a friend, a spouse, or its obelisk, and walk there. This gives the existing `want_to_see_ticks` rule a target location.
2. **Capped memory size.** Forget the oldest entries once a human has too many, so memory cost stays bounded as the population grows.
3. **Shared knowledge.** Let a conversation pass on what one human knows about others. Keep it optional behind a constant, so the baseline can still be measured.

## Phase 7: Tuning and balance

With experiments in place, tune the constants rather than guessing.

1. **Parameter sweeps.** Use the Phase 3 experiment script to vary `max_devotion`, `max_energy`, `talking_to_max`, `interaction_delay`, `near_obelysk_dist`, and `marry_chance`. Record how each changes talks, marriages, and idle time.
2. **Set balance targets.** Write down what a healthy population looks like (for example, a minimum marriage rate per 10 000 ticks) and tune toward it. Targets go in `docs/game-philosophy.md`, not in code.
3. **Tests for chosen constants.** Keep the chosen values under a test that fails if a change moves the population outside the target range. Use wide bounds; the goal is to catch collapses, not to pin exact numbers.

Note: the constants above are patched small in the throwaway Z runs. Tuning must use the real values.

## Phase 8: Terrain and obstacles

The world is currently open ground, apart from placed entities.

1. **Obstacles.** Add impassable tiles (water, rock) as a new entity type. Movement routes around them, which needs a path step beyond `move_toward`.
2. **Terrain costs** (**ask first**). Slower movement through rough terrain. Changes the movement model and the cadence in `const.py`.
3. **Tribe regions.** Place obelisks in distinct areas of the map, so tribes interact across borders rather than in one crowd. Affects `World` construction and the seed-independent layout.

Obstacles change the world representation; keep the sparse grid unless a measurement shows it is the bottleneck.

## Phase 9: Inspection tools

The earlier roadmap said no UI beyond the grid. This phase adds a small, optional set of tools so a run is easier to read. **Ask first**: confirm this is in scope before starting.

1. **Pause, step, and speed controls.** Single-tick stepping makes stuck states visible when they happen.
2. **Click to inspect a human.** Show its tribe, energy, devotion, target, spouse, friends, and memory size.
3. **Overlay toggles.** Show vision radius and the obelisk range for the selected human.

Keep these outside the simulation loop, so they never change simulation results.

## Phase 10: Hardening and release

Do this once the core loop, experiments, and tools are stable.

1. **CI** (**ask first**). Run the tests and `ruff` on each change. Adds a build step, so it needs approval (IMPROVEMENTS §4).
2. **Type checks** on `src/`. Start with the simulation modules. Add only if they catch real issues on the current code.
3. **Docs sweep.** Check that `README.md`, `docs/game-philosophy.md`, and `docs/IMPROVEMENTS.md` agree with the code, and that the test plan matches the tests that exist.
4. **Versioned releases** (**ask first**). Tag a version when a phase is complete, so experiments can cite the code they used.

## Not on the roadmap yet

- **UI beyond the grid and the Phase 9 tools.** No menus, settings screens, or game-style controls are planned.
- **Persistence and save/load.** Seeds plus `--seed` cover reproduction for now. Add saving only when a run needs to be resumed.
- **Multiplayer or external input.** The simulation runs alone.

## Keeping this current

Update this file when a phase item is finished, dropped, or changed. Record behavior changes in `docs/game-philosophy.md` as well, per `AGENTS.md`.
