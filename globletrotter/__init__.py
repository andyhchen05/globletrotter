"""Globletrotter: solve Globle from reported distances."""

from .data import World, load_world
from .solver import Solver

__all__ = ["World", "load_world", "Solver"]
