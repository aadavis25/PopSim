"""Run the simulation with reduced constants and check its invariants.

Usage:
    uv run --locked python scripts/sim_invariants.py --seed 1 --ticks 20000
    uv run --locked python scripts/sim_invariants.py --seed 1 --vision per-tick

Checks every 10 ticks: each Human sits in exactly the square matching its position,
talk and spouse links are symmetric, and no Human naps at full energy. Also counts
conversations, marriages, and humans still for 300 ticks while not napping or talking,
plus how many nearby entries lie beyond interaction range (stale vision).

`--vision per-tick` rescans vision every tick, as the game did before the
move-based refresh. Constants `max_energy` and `talking_to_max` are reduced so states
are reached quickly. The counts are test-setup values, not balance data.
"""

import argparse
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import human as human_module  # noqa: E402
from src.const import interact_dist  # noqa: E402
from src.human import Human  # noqa: E402
from src.world import World  # noqa: E402

STILL_LIMIT = 300
CHECK_EVERY = 10


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--ticks", type=int, default=20000)
    parser.add_argument("--size", type=int, default=60, help="square world side")
    parser.add_argument("--humans", type=int, default=50)
    parser.add_argument(
        "--vision", choices=["per-step", "per-tick"], default="per-step"
    )
    return parser.parse_args(argv)


def per_tick_tick(self):
    self.look_around()
    self.interact()
    self.do_something()
    self._update_devotion()


def check_invariants(world, humans, violations):
    occupancy = {}
    for key, square in world._squares.items():
        for entity in square.get_entities():
            occupancy.setdefault(id(entity), []).append(key)
    for human in humans:
        if occupancy.get(id(human)) != [tuple(human.get_pos())]:
            violations["square"] += 1
        partner = human.talking_to[0]
        if partner and partner.talking_to[0] is not human:
            violations["talk"] += 1
        if human._spouse and human._spouse._spouse is not human:
            violations["spouse"] += 1
        if human._napping and human._energy >= human_module.max_energy:
            violations["nap"] += 1


def run(args):
    human_module.max_energy = 100
    human_module.talking_to_max = 5
    if args.vision == "per-tick":
        Human.tick = per_tick_tick

    counts = {"talks": 0, "marriages": 0}
    stop_and_talk, get_married = Human.stop_and_talk, Human.get_married

    def count_talk(self, other):
        counts["talks"] += 1
        return stop_and_talk(self, other)

    def count_marriage(self, other):
        if not self._spouse and not other._spouse:
            counts["marriages"] += 1
        return get_married(self, other)

    Human.stop_and_talk, Human.get_married = count_talk, count_marriage

    rng = random.Random(args.seed)
    world = World(args.size, args.size, args.humans, rng=rng)
    humans = [e for e in world.get_entities() if isinstance(e, Human)]
    for human in humans:
        human._energy = rng.randint(0, 200)

    violations = {"square": 0, "talk": 0, "spouse": 0, "nap": 0}
    last_move = {h: (tuple(h.get_pos()), 0) for h in humans}
    stuck_events = 0
    nearby_total = 0
    nearby_max = 0

    for tick in range(1, args.ticks + 1):
        world.tick()
        for human in humans:
            pos = tuple(human.get_pos())
            last_pos, since = last_move[human]
            if pos != last_pos:
                last_move[human] = (pos, tick)
            elif (
                tick - since == STILL_LIMIT
                and not human._napping
                and not human.talking_to[0]
            ):
                stuck_events += 1
        stale = 0
        for human in humans:
            hx, hy = human.get_pos()
            for other in human._nearby:
                ox, oy = other.get_pos()
                if (ox - hx) ** 2 + (oy - hy) ** 2 > interact_dist**2:
                    stale += 1
        nearby_total += stale
        nearby_max = max(nearby_max, stale)
        if tick % CHECK_EVERY == 0 or tick == args.ticks:
            check_invariants(world, humans, violations)

    Human.stop_and_talk, Human.get_married = stop_and_talk, get_married
    return {
        "violations": violations,
        "talks": counts["talks"],
        "marriages": counts["marriages"],
        "still_300_events": stuck_events,
        "stale_nearby_avg": nearby_total / args.ticks,
        "stale_nearby_max": nearby_max,
    }


def main(argv=None):
    args = parse_args(argv)
    stats = run(args)
    print(
        f"vision={args.vision} seed={args.seed} ticks={args.ticks} "
        f"violations={stats['violations']} talks={stats['talks']} "
        f"marriages={stats['marriages']} still_300_events={stats['still_300_events']} "
        f"stale_nearby_avg={stats['stale_nearby_avg']:.2f} "
        f"stale_nearby_max={stats['stale_nearby_max']}"
    )


if __name__ == "__main__":
    main()
