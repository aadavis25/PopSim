# PopSim Game Philosophy

## Core experience

PopSim is a fishtank-style simulation about humans living and interacting in four tribes. The focus is observing population behavior: humans encounter one another, form relationships, respond to their surroundings, and stay close to their tribe. Think Dwarf Fortress but less input.

The code currently represents tribes as `Race` objects named Blue, Red, Yellow, and Pearl. Each tribe has its own obelisk, placed in a corner of the world 10 pixels from the nearest edges. Obelisks are the tribe's gathering point: a human with nothing else to do heads for its own obelisk, and time spent near it is restorative.

## Time and energy

A `World.tick()` is the unit of simulation time. Durations, waits, and cooldowns belong in ticks, not wall-clock time. The tick rate is set by `TICKS_PER_SECOND` in `src/const.py` (currently 30).

Humans move one tile every five ticks (`Human._ticks_per_move`, currently 5). The fastest movement cadence is one tile per tick. The cadence is a tuning value.

Activities have activity-specific durations and energy costs. Energy should be spent on activities, not passively because ticks pass; rest can restore energy. This is the intended model even where the current implementation has not caught up.

Current prototype rules:

- A conversation costs one energy per active tick, except within `near_obelysk_dist` tiles of the human's own obelisk. Near the obelisk, conversations are free.
- Standing on the obelisk's footprint, a human with energy below maximum rests as it does at home: energy rises by 5 per tick until full, and it does not talk or move while resting.
- When energy reaches zero, humans return to their home, or to their tribe's obelisk if they have no home. At home, they rest. Without a home, the obelisk is the place to rest.

### Devotion

Devotion is a second meter, separate from energy. It does not need to be restored by sleep.

- Devotion drains by 1 per tick when the human is farther than `near_obelysk_dist` tiles from its obelisk.
- Devotion refills by 5 per tick within that range.
- A human at zero devotion shows a yellow marker in the view.

Devotion has no other effect yet. What it should change is not decided; it will be decided later. Do not add behavior that depends on devotion before that decision (see `docs/roadmap.md`).

## Human behavior

Preserve the human decision loop:

1. `Human.tick()` observes surroundings through `look_around()`. In the current prototype this runs only when the human has moved since its last look, so a stationary human keeps its earlier view.
2. It handles interactions through `interact()`, using nearby entities and the current target.
3. `do_something()` chooses or advances goals using surroundings and the current target.

Current goals are to rest on the tribe's obelisk when energy is below maximum, return home or to the obelisk when exhausted, seek visible food when hungry, and approach an available visible person. With no goal, a human wanders one bounded random step at its movement cadence. Conversations pause movement and preserve existing targets, which resume afterward unless already reached. Interacting with a `FoodNode` refills food; the node remains in the world.

Humans stack: any number can share a cell. Every other entity blocks movement, except a human's own obelisk and the entity it is currently targeting. A blocked step falls back to a sidestep; a human with no free option stays put for that move. A human already inside an obstacle (for example, spawned under one) can still move, so it is not trapped.

A goal ends when the human reaches its target. The human releases the target and picks its next goal on the following decision.

Memory is minimal: a human remembers an entity and the tick of the last interaction. It is a prototype foundation, not a complete account of a human's past.

## Social life and homes

Humans have gender and personality, can interact, form relationships, marry, and share homes. These systems should support observable social behavior without making today's prototype rules permanent design constraints.

Current prototype details:

- Humans are assigned one of two gender values (`M`, `F`) and one of twelve personality values (`A`, `a`, `B`, `b`, `C`, `c`, `D`, `d`, `E`, `e`, `F`, `f`).
- Each conversation that starts between two humans adds one relationship point to the pair. Points are kept on both humans and never decay.
- At 3 points the pair becomes friends, whatever their tribe or personality.
- At 6 points the pair may marry. Marriage also requires the initiating human to be `M`-coded, the pair to be opposite genders with the same tribe and personality, and both to be unmarried. A pair that reaches 6 points but is not eligible keeps its points and does not marry.
- Marriage creates a shared house on a grid of house-sized slots anchored at the tribe obelisk's origin. The house takes the free slot closest to the obelisk, never on top of it. Slots are spaced `house_gap` (1) cells apart and keep that clearance from the obelisk, so humans can walk between houses and reach the obelisk.
- A human with no home rests at its obelisk when exhausted. Whether that should stay the rule is not yet decided.

House-building is an intended activity. The current prototype does not model a separate resource-gathering and construction process; it creates the shared house when humans marry. Do not describe resource-driven construction as implemented until it exists.

## Reproducibility

Given the same seed, a run reproduces exactly. Run with `--seed N` to choose the seed; without it, a seed is picked and printed at startup so the run can be repeated. Simulation randomness comes from the world's random generator (`World(..., rng=...)`). Entities hash by a per-world key assigned at registration, so set iteration order does not depend on memory addresses. Keep this property when adding sets or other unordered containers that the simulation iterates.

## Evolving the simulation

Goals and relationships are expected to grow beyond their current prototype behavior. Prefer clear, incremental changes that preserve the tick-based simulation and human decision loop. Document current behavior separately from design intent; do not overstate unfinished mechanics or turn incidental rules into permanent requirements.
