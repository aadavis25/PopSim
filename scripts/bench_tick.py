"""Time World construction and ticks for one world size.

Usage:
    uv run --locked python scripts/bench_tick.py --size 300 --humans 200 --ticks 150

Run each size in its own process so peak memory is not shared between sizes.
Prints build time, tick median and p95 in milliseconds, and peak RSS in MB.
"""

import argparse
import os
import random
import resource
import statistics
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.world import World  # noqa: E402


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--size", type=int, default=300, help="square world side")
    parser.add_argument("--humans", type=int, default=200)
    parser.add_argument("--ticks", type=int, default=150)
    parser.add_argument("--seed", type=int, default=1)
    return parser.parse_args(argv)


def peak_rss_mb():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # ru_maxrss is bytes on macOS and kilobytes on Linux.
    return peak / (1024 * 1024) if sys.platform == "darwin" else peak / 1024


def main(argv=None):
    args = parse_args(argv)
    start = time.perf_counter()
    world = World(args.size, args.size, args.humans, rng=random.Random(args.seed))
    build_s = time.perf_counter() - start
    build_rss = peak_rss_mb()

    tick_ms = []
    for _ in range(args.ticks):
        start = time.perf_counter()
        world.tick()
        tick_ms.append((time.perf_counter() - start) * 1000)
    tick_ms.sort()
    p95 = tick_ms[max(0, int(len(tick_ms) * 0.95) - 1)]

    print(
        f"{args.size}x{args.size} humans={args.humans} build_s={build_s:.2f} "
        f"tick_median_ms={statistics.median(tick_ms):.2f} tick_p95_ms={p95:.2f} "
        f"rss_after_build_mb={build_rss:.0f} rss_end_mb={peak_rss_mb():.0f}"
    )


if __name__ == "__main__":
    main()
