"""Interactive terminal loop for Globletrotter."""

import argparse
import re

from .data import load_world
from .solver import DEFAULT_TOL_KM, Solver

HELP = """\
Enter what Globle told you:
  1355                 distance for the suggested guess
  Italy 1355           distance for a guess of your own
  win                  the last suggestion was correct
  undo                 remove the last entry
  list                 show all remaining candidates
  top                  show the 5 best next guesses
  new                  start a new game
  quit                 exit
"""


def show_candidates(solver, limit=12):
    names = sorted(solver.world.names[c] for c in solver.candidates)
    shown = ", ".join(names[:limit]) + (" ..." if len(names) > limit else "")
    note = "  (no exact fit; showing closest matches)" if solver.relaxed else ""
    print(f"  {len(names)} candidate(s): {shown}{note}")


def parse_entry(line, world, suggested):
    """Return (guess_index, distance) or raise ValueError with a message."""
    m = re.fullmatch(r"(.*?)[\s,]*(\d+(?:\.\d+)?)\s*(?:km)?", line.strip(), re.I)
    if not m:
        raise ValueError("Couldn't read that. Type 'help' for the format.")
    name, dist = m.group(1).strip(), float(m.group(2))
    if not name:
        return suggested, dist
    idx, suggestions = world.resolve(name)
    if idx is None:
        hint = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""
        raise ValueError(f"Unknown country '{name}'.{hint}")
    return idx, dist


def main(argv=None):
    ap = argparse.ArgumentParser(description="Globletrotter: a Globle solver")
    ap.add_argument("--tol", type=float, default=DEFAULT_TOL_KM,
                    help=f"distance tolerance in km (default {DEFAULT_TOL_KM})")
    args = ap.parse_args(argv)

    world = load_world()
    solver = Solver(world, tol=args.tol)
    print("Globletrotter — type 'help' for commands.\n")

    while True:
        guess = solver.best_guess()
        n = solver.candidates.size
        if n == 1:
            label = "Best fit" if solver.relaxed else "Answer"
            print(f"{label}: {world.names[guess]}")
        else:
            print(f"Guess #{len(solver.history) + 1}: {world.names[guess]}")
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        cmd = line.lower()
        if cmd in ("q", "quit", "exit"):
            return
        if cmd in ("h", "help", "?"):
            print(HELP)
        elif cmd in ("w", "win", "y", "yes"):
            print(f"Solved in {len(solver.history) + 1} guess(es)!\n")
            solver.reset()
        elif cmd == "undo":
            solver.undo()
            show_candidates(solver)
        elif cmd == "list":
            show_candidates(solver, limit=len(world.names))
        elif cmd == "top":
            for g, s in solver.ranked_guesses(5):
                print(f"  {world.names[g]:<28} expected left {s:.2f}")
        elif cmd == "new":
            solver.reset()
            print("New game.\n")
        elif line:
            try:
                g, d = parse_entry(line, world, guess)
            except ValueError as e:
                print(f"  {e}")
                continue
            solver.add(g, d)
            show_candidates(solver)


if __name__ == "__main__":
    main()
