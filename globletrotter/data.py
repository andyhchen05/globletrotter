"""Loading the distance matrix and resolving country names."""

import difflib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def normalise(name: str) -> str:
    return " ".join(name.strip().lower().replace("&", "and").split())


@dataclass
class World:
    names: list          # canonical names, index order of the matrix
    dist: np.ndarray     # (n, n) distances in km
    aliases: dict        # normalised spelling -> canonical name

    @property
    def index(self):
        return {name: i for i, name in enumerate(self.names)}

    def resolve(self, text: str):
        """Return (index, None) for a known country, or (None, suggestions)."""
        key = normalise(text)
        if key.startswith("st "):
            key = "st. " + key[3:]
        name = self.aliases.get(key) or self.aliases.get(key.replace(".", ""))
        if name:
            return self.index[name], None
        close = difflib.get_close_matches(key, list(self.aliases), n=5, cutoff=0.6)
        return None, sorted({self.aliases[c] for c in close})


def load_world(data_dir: Path = DATA_DIR) -> World:
    meta = json.loads((data_dir / "countries.json").read_text(encoding="utf-8"))
    dist = np.load(data_dir / "distances_km.npy")
    return World(meta["names"], dist, meta["aliases"])
