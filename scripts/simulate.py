"""Play every possible answer with exact distances and report guess counts.

Usage: python scripts/simulate.py [--tol 5] [--noise 0]
--noise adds uniform +/- error (km) to each reported distance to test robustness.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from globletrotter import Solver, load_world  # noqa: E402


def play(world, answer, tol, noise, rng, first=None, limit=20):
    solver = Solver(world, tol=tol)
    for turn in range(1, limit + 1):
        g = first if (turn == 1 and first is not None) else solver.best_guess()
        if g == answer:
            return turn
        d = world.dist[g, answer] + (rng.uniform(-noise, noise) if noise else 0.0)
        solver.add(g, round(max(d, 0.0)))
    return limit + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tol", type=float, default=5.0)
    ap.add_argument("--noise", type=float, default=0.0)
    args = ap.parse_args()

    world = load_world()
    rng = np.random.default_rng(0)
    first = Solver(world, tol=args.tol).best_guess()
    print(f"Opening guess: {world.names[first]}")
    results = {a: play(world, a, args.tol, args.noise, rng, first) for a in range(len(world.names))}
    counts = Counter(results.values())
    total = np.array(list(results.values()))
    print(f"Average guesses: {total.mean():.3f}   worst: {total.max()}")
    for k in sorted(counts):
        print(f"  {k:>2} guesses: {counts[k]:>3}")
    worst = sorted(results, key=results.get, reverse=True)[:5]
    print("Hardest:", ", ".join(f"{world.names[a]} ({results[a]})" for a in worst))


if __name__ == "__main__":
    main()
