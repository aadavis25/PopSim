PopSim
======

A fishtank-style population simulation about humans living and interacting in four tribes.

Game philosophy
--------------

See [docs/game-philosophy.md](docs/game-philosophy.md) for design principles, the tick and energy model, the human decision loop, and current prototype behavior. Humans seek food when hungry, approach available visible people, and wander when they have no active goal.

Setup and run
-------------

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [just](https://github.com/casey/just#installation), then run `just setup` from the project root. Launch with `just run`; pass application arguments after the recipe, quoting options that begin with `-`, for example `just run '--width' 80`.

Python 3.11 or newer is required.

Options: `-w`/`--width`, `--height`, and `-p`/`--population` set the world size and population (positive integers). `--seed N` makes a run reproducible; without it, a seed is picked and printed at startup.

`--ticks N` runs N simulation ticks without opening a window and prints the final tick and entity count. For example:

```sh
just run '--seed' 123
just run '--seed' 123 '--ticks' 1000
```

Recipes:

- `just setup`: sync dependencies from `uv.lock`
- `just run`: launch PopSim
- `just test`: run pytest
- `just lint`: run Ruff checks
- `just check`: run lint and tests
- `just format`: format Python files
- `just lock`: update `uv.lock`

Tools (not part of the game or the test suite; run with `uv run --locked python`):

- `scripts/sim_invariants.py --seed N --ticks T [--vision per-tick]`: runs a reduced-size simulation and checks its invariants (square consistency, talk and spouse symmetry, no napping at full energy). Prints conversation, marriage, and stillness counts.
- `scripts/bench_tick.py --size S --humans H --ticks T`: times world construction and ticks, and reports peak memory. Run each size in its own process.
