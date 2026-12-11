# Globletrotter

A solver for [Globle](https://globle-game.com) that uses only the distance reported after each guess.

## Quick start

```bash
pip install -r requirements.txt
python -m globletrotter            # play
python -m globletrotter --tol 10   # looser matching if readings drift
python scripts/simulate.py         # benchmark against every possible answer
```

In the prompt, type the distance Globle shows (no commas):

```
Guess #1: Taiwan
> 9123                 # distance for the suggested guess
> Italy 1355           # or name your own guess, then the distance
> win | undo | list | top | new | quit | help
```

## How it works

**Distances match the game.** `scripts/build_matrix.py` reproduces Globle's
`polygonDistance` from its open-source code (`src/util/distance.ts`):

- Points: the outer-ring vertices of every polygon in `country_data.json`
  (territories live in a separate file and are excluded).
- Distance: the minimum haversine distance over all vertex pairs, using an
  Earth radius of 6,378,137 m (the `spherical-geometry-js` default).
- Hard-coded zeros: Lesotho–South Africa, Vatican–Italy, San Marino–Italy.

**Filtering.** After guess *g* with reading *d*, a country *c* stays a
candidate if |D[g][c] − d| ≤ tol (default 5 km). If nothing fits, for example
after a typo or a data mismatch, the solver keeps the best-fitting countries
and labels them "Best fit".

**Choosing a guess.** Every unguessed country is scored by the expected number
of candidates left after guessing it. A correct guess leaves 0, and answers
whose distances differ by ≤ tol count as indistinguishable. Ties go to guesses
that could be the answer.

## Results (exact distances, tol = 5)

Opening guess **Taiwan**. Average **2.04** guesses, worst case **3**, over all 197 answers.
With ±10 km noise added and tol = 15: average 2.16, worst case 3.

## Layout

```
globletrotter/
├── README.md
├── requirements.txt
├── globletrotter/          # package
│   ├── __init__.py
│   ├── __main__.py         # python -m globletrotter
│   ├── cli.py              # interactive loop and input parsing
│   ├── data.py             # loads matrix, resolves country names/aliases
│   └── solver.py           # candidate filter and guess scoring
├── scripts/
│   ├── build_matrix.py     # raw/ -> data/ (rebuild if Globle's data changes)
│   └── simulate.py         # benchmark over all answers
├── data/
│   ├── distances_km.npy    # 197x197 distance matrix (km)
│   └── countries.json      # canonical names + accepted spellings
└── raw/                    # from github.com/the-abe-train/globle
    ├── country_data.json
    ├── alternate_names.json
    └── GLOBLE_LICENSE      # CC BY-NC-SA 4.0
```

## Caveat

The geometry comes from the public Globle repository. If the live site uses
different data, readings may be off by a few km; raise `--tol` if the solver
reports "Best fit" on a reading you entered correctly.
