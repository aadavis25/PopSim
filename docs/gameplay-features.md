# PopSim Gameplay Features

Player-facing features for PopSim: what the player can see, control, and learn from a run. This is a feature plan. Simulation rules belong in `docs/game-philosophy.md`; the phased engineering plan is in `docs/roadmap.md`; open bugs and tests are in `IMPROVEMENTS.md`.

Items marked **ask first** change scope or the player's role, so they need a decision before work starts.

## Current state

- The player watches a Pygame grid. Input handling is limited to closing the window (`main.py`, `grid_loop`).
- Rendering draws every entity: humans in their tribe colour, obelisks, food nodes, wood nodes (dark green, no behavior yet), and houses (`src/renderer.py`).
- There are no controls, no selection, and no readouts beyond what the grid shows.
- The run is configured by world size and population (`-w`, `--height`, `-p`), the seed (`--seed`), and optionally a fixed headless tick count (`--ticks`). The seed is printed at startup.

## Principles

1. **Observation first.** The game is a fishtank. The player watches and steers the view, not the outcome. No win or lose state is planned.
2. **Input never changes results.** Controls only change what is shown and how fast time passes. The same seed must give the same run whether or not the player touched anything. This relies on the determinism in `IMPROVEMENTS.md` §3.
3. **Ticks are the clock.** Time controls, readouts, and logs use simulation ticks, not wall-clock seconds, so a paused or sped-up run reports the same tick numbers.
4. **Explain what the player sees.** Anything drawn should be traceable to a rule in the philosophy doc. Avoid decorative state that the simulation does not produce.

## Feature set

### Tier 1: Watching the run

These are the smallest features that make the existing view usable.

1. **Pause and resume.** Space toggles pause. The tick counter keeps showing the last tick while paused.
2. **Single-step.** While paused, one key advances exactly one tick. This is the fastest way to see why a human is stuck.
3. **Speed control.** Keys change the tick rate, for example 0.5×, 1×, 2×, 4×. The base rate stays `TICKS_PER_SECOND` in `src/const.py`.
4. **Tick counter and population readout.** Show the current tick, humans alive, and humans per tribe. Counts come from `World` directly.

### Tier 2: Reading individuals

1. **Click to select a human.** Selection shows the human's tribe, energy, devotion, current target, spouse, friends, and home, with values taken from `Human` fields and accessors.
2. **Selection highlight.** Draw the selected human's vision radius (`see_dist`) and interaction radius (`interact_dist`). This shows why it chose a target.
3. **Click to select an obelisk or house.** Shows its tribe, occupants, and spouse pairs living there.
4. **Follow mode.** Keep the selected human centred while the run continues.

### Tier 3: Reading the population

1. **Tribe filter.** Show one tribe at a time, or dim the others. Uses the four `Race` objects.
2. **Relationship filter.** Show only married humans, only friends of the selected human, or only humans with no home.
3. **Event feed.** A scrolling list of tick-stamped events: conversations that completed, friendships formed, marriages, house creation. Events come from the simulation's own state changes, so the feed cannot invent events.
4. **Idle indicator.** Mark humans with no target for longer than a set number of ticks. This helps distinguish expected resting or conversations from idle wandering that stopped.

### Tier 4: Scale and presets

1. **Camera pan and zoom.** The sparse grid lets worlds grow past the current 300×300 window. Pan and zoom are needed before larger worlds are useful. **Ask first:** it changes the view code and the default window layout.
2. **Scenario presets.** Named starts such as "small tribe", "crowded tribe", "large sparse world", set from the command line or a menu. Presets are just sets of `-w`, `--height`, and `-p` values plus a seed, using the `--seed` flag that already exists.
3. **Export a snapshot.** Save the current frame or a text summary of the population at a chosen tick. Use it to share results.

### Tier 5: Player-facing experiments

Only after Tier 3 is in place. These are **ask first**: each one turns the view into a tool, which changes what the game is for.

1. **Run from a saved seed and tick.** Replay a run from a chosen tick to inspect what happened before it.
2. **Compare two seeds side by side.** Show two runs next to each other with the same metrics.
3. **Parameter panel.** Adjust constants such as `max_devotion` or `marry_chance` during a run. Changes would break the determinism rule above, so they need a new seed or a restart.

## What is not planned

- **Win or lose conditions.** Outside the fishtank design.
- **Player-directed humans.** The player does not choose targets or orders for any human.
- **Combat or resource theft.** No conflict mechanics are in the philosophy doc.
- **Audio.** Not in scope for the current prototype.

## Test and verification notes

- Each Tier 1 control gets a test that drives the loop with scripted events and checks the tick counter and the state of the world. Pausing must not change tick numbers or world state.
- A determinism test runs the same seed twice, once with scripted input and once without, and checks that the final world state matches.
- Visual changes are checked by running the game in a window, as `AGENTS.md` requires for graphical changes.

## Keeping this current

Update this file when a feature ships, changes scope, or is dropped. Keep the "Current state" section accurate, since it is the baseline the other sections rely on.
