"""Candidate filtering and guess selection.

After guessing g and seeing distance d, the answer c must satisfy
    |D[g, c] - d| <= tol
Guesses are chosen to minimise the expected number of candidates left,
where a correct guess leaves zero.
"""

import numpy as np

from .data import World

DEFAULT_TOL_KM = 5.0


def group_sizes(values: np.ndarray, tol: float) -> np.ndarray:
    """Split sorted distances into groups the game can't tell apart.

    Two answers are treated as indistinguishable when their distances from
    the guess differ by no more than `tol`, chained along the sorted list.
    """
    if values.size == 0:
        return np.zeros(0, dtype=int)
    v = np.sort(values)
    breaks = np.flatnonzero(np.diff(v) > tol) + 1
    edges = np.concatenate(([0], breaks, [v.size]))
    return np.diff(edges)


def score_guess(world: World, g: int, cands: np.ndarray, tol: float) -> float:
    """Expected number of candidates remaining after guessing g."""
    others = cands[cands != g]
    sizes = group_sizes(world.dist[g, others], tol)
    return float((sizes ** 2).sum()) / cands.size


class Solver:
    def __init__(self, world: World, tol: float = DEFAULT_TOL_KM):
        self.world = world
        self.tol = tol
        self.reset()

    def reset(self):
        self.history = []  # list of (guess_index, distance_km)
        self.candidates = np.arange(len(self.world.names))
        self.relaxed = False

    # ---- updating -------------------------------------------------------
    def _recompute(self):
        n = len(self.world.names)
        guessed = {g for g, _ in self.history}
        pool = np.array([i for i in range(n) if i not in guessed])
        if not self.history:
            self.candidates, self.relaxed = pool, False
            return
        errs = np.max(
            [np.abs(self.world.dist[g, pool] - d) for g, d in self.history], axis=0
        )
        exact = pool[errs <= self.tol]
        if exact.size:
            self.candidates, self.relaxed = exact, False
        else:
            # Nothing fits within tolerance (data mismatch or typo):
            # keep the best-fitting countries instead of giving up.
            best = errs.min()
            self.candidates = pool[errs <= best + self.tol]
            self.relaxed = True

    def add(self, guess: int, distance_km: float):
        self.history.append((guess, float(distance_km)))
        self._recompute()

    def undo(self):
        if self.history:
            self.history.pop()
            self._recompute()

    # ---- choosing ---------------------------------------------------------
    def ranked_guesses(self, top: int = 5):
        cands = self.candidates
        if cands.size <= 2:
            return [(int(c), (cands.size - 1) / cands.size) for c in cands][:top]
        guessed = {g for g, _ in self.history}
        cand_set = set(cands.tolist())
        scored = []
        for g in range(len(self.world.names)):
            if g in guessed:
                continue
            s = score_guess(self.world, g, cands, self.tol)
            # Tie-break: prefer guesses that could win outright.
            scored.append((s, g not in cand_set, self.world.names[g], g))
        scored.sort()
        return [(g, s) for s, _, _, g in scored[:top]]

    def best_guess(self) -> int:
        return self.ranked_guesses(1)[0][0]
