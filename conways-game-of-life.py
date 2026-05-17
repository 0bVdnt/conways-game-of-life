#!/usr/bin/env python3
"""
Conway's Game of Life — Python Port
Original C++ implementation by Vedant Neve:
    https://github.com/0bVdnt/ConwaysGameOfLife-CLI

Ported and extended for the LFX Mentorship Coding Challenge:
  "Broadening the RISC-V High Precision Code Base and Reach"

-----------------------------------------------------------------
  ITERATION  — the simulation loop applies the four
               rules of Life to every cell, every
               generation. See: Grid.next_generation()

  RECURSION  — demonstrated in count_neighbors_recursive(),
               which reduces the 8-neighbor check to a
               base case (empty offset list) plus one
               check + the recursive result of the rest.
               The production path uses the faster
               iterative version; the recursive form is
               included to demonstrate the concept.
------------------------------------------------------------------
"""

from __future__ import annotations

import copy
import sys
import time
from typing import Sequence

# -- Constants --------------------------------------------------
LIVE = "O"
DEAD = "."
DELAY_MS = 200  # milliseconds between generations
HISTORY = 10  # generations to remember for oscillation detection

# All 8 neighbour offsets (row_delta, col_delta)
_NEIGHBOUR_OFFSETS: list[tuple[int, int]] = [
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
]


# -- Grid class --------------------------------------------------
class Grid:
    """
    Represents one generation of the Game of Life universe.

    Internally stored as a list[list[bool]] — same structure as the
    original C++ implementation, just idiomatic Python.
    """

    def __init__(
        self, rows: int, cols: int, data: list[list[bool]] | None = None
    ) -> None:
        self.rows = rows
        self.cols = cols
        # Initialise from existing data or create a blank grid
        self._cells: list[list[bool]] = (
            data if data is not None else [[False] * cols for _ in range(rows)]
        )

    # -- Cell access --------------------------------------------

    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.rows and 0 <= col < self.cols

    def is_alive(self, row: int, col: int) -> bool:
        if not self.in_bounds(row, col):
            raise IndexError(f"Cell ({row}, {col}) is outside the grid.")
        return self._cells[row][col]

    def set_alive(self, row: int, col: int, state: bool = True) -> None:
        if not self.in_bounds(row, col):
            raise IndexError(f"Cell ({row}, {col}) is outside the grid.")
        self._cells[row][col] = state

    # -- Neighbour counting — ITERATIVE (production path) -------

    def count_neighbors_iterative(self, row: int, col: int) -> int:
        """
        ITERATION: loops over the fixed list of 8 neighbour offsets,
        accumulating a count of live neighbours.
        This is O(1) per cell (constant 8 checks) and is the path
        used by next_generation().
        """
        count = 0
        for dr, dc in _NEIGHBOUR_OFFSETS:  # <-- ITERATION over offsets
            nr, nc = row + dr, col + dc
            if self.in_bounds(nr, nc) and self._cells[nr][nc]:
                count += 1
        return count

    # -- Neighbour counting — RECURSIVE (demonstration) --------

    def count_neighbors_recursive(
        self,
        row: int,
        col: int,
        offsets: Sequence[tuple[int, int]] = _NEIGHBOUR_OFFSETS,
    ) -> int:
        """
        RECURSION: counts live neighbours by processing one offset per
        call and delegating the rest to a recursive call.

        Base case  : offset list is empty → 0 neighbours found.
        Recursive  : check the first offset, add its contribution,
                     then recurse on the remaining offsets (tail).

        The call stack depth is bounded by len(offsets) == 8,
        so this never risks a stack overflow.
        """
        # BASE CASE — nothing left to check
        if not offsets:
            return 0

        # Check the first offset
        dr, dc = offsets[0]
        nr, nc = row + dr, col + dc
        here = 1 if (self.in_bounds(nr, nc) and self._cells[nr][nc]) else 0

        # RECURSIVE CALL on the remaining offsets (problem shrinks by 1 each time)
        return here + self.count_neighbors_recursive(row, col, offsets[1:])

    # -- Simulation step --------------------------------------

    def next_generation(self) -> Grid:
        """
        ITERATION: applies the four rules of Conway's Game of Life
        to every cell in the grid, producing the next generation.

        Rules:
          1. Live cell, < 2 live neighbours  → dies (underpopulation)
          2. Live cell, 2 or 3 live neighbours → survives
          3. Live cell, > 3 live neighbours  → dies (overpopulation)
          4. Dead cell, exactly 3 neighbours → becomes alive (reproduction)
        """
        next_gen = Grid(self.rows, self.cols)

        # ITERATION over every cell in the grid
        for row in range(self.rows):  # <-- outer ITERATION
            for col in range(self.cols):  # <-- inner ITERATION
                alive = self._cells[row][col]
                neighbors = self.count_neighbors_iterative(row, col)

                # Apply the rules
                if alive:
                    next_gen.set_alive(row, col, neighbors in (2, 3))
                else:
                    next_gen.set_alive(row, col, neighbors == 3)

        return next_gen

    # -- Rendering -------------------------------------------

    def render(self, generation: int = 0) -> str:
        """
        ITERATION: builds the display string row by row, cell by cell.
        Returns a string so the caller controls when to flush to stdout.
        """
        header = (
            f"  Conway's Game of Life  |  Generation {generation}  (Ctrl+C to quit)\n"
        )
        border = "  " + "-" * (self.cols * 2) + "\n"
        lines = [header, border]

        # ITERATION over rows and columns to build the display
        for row in self._cells:  # <-- ITERATION
            lines.append("  " + " ".join(LIVE if cell else DEAD for cell in row) + "\n")

        lines.append(border)
        return "".join(lines)

    # -- Equality (for stable-state detection) --------------

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Grid):
            return NotImplemented
        return self._cells == other._cells

    def __hash__(self) -> int:
        # Needed to store Grid in a set for oscillation detection
        return hash(tuple(tuple(row) for row in self._cells))

    def clone(self) -> Grid:
        return Grid(self.rows, self.cols, copy.deepcopy(self._cells))


# -- Terminal helpers --------------------------------------


def clear_screen() -> None:
    """Use ANSI escape codes instead of system("clear")"""
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


# -- Setup -------------------------------------------------


def get_int(prompt: str) -> int:
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("  Please enter a whole number.")


def setup() -> Grid:
    print("\n" + "═" * 50)
    print("   C O N W A Y ' S   G A M E   O F   L I F E")
    print("═" * 50 + "\n")

    cols = get_int("  Grid width  : ")
    rows = get_int("  Grid height : ")
    grid = Grid(rows, cols)

    print("\n  Enter live cell coordinates as  row col  (0-indexed).")
    print(f"  Grid is {rows} rows × {cols} cols.  Enter  -1 -1  to start.\n")

    while True:
        try:
            raw = input("  > ").split()
            if len(raw) != 2:
                raise ValueError
            r, c = int(raw[0]), int(raw[1])
        except ValueError:
            print("  Invalid input. Enter two integers separated by a space.")
            continue

        if r == -1 and c == -1:
            break

        try:
            grid.set_alive(r, c)
            clear_screen()
            print(grid.render())
            print("  Enter next coordinates, or  -1 -1  to start:\n")
        except IndexError as e:
            print(f"  {e}")

    return grid


# -- Main simulation loop ------------------------------------


def run(grid: Grid) -> None:
    """
    ITERATION: the outer while loop drives the simulation forward
    one generation at a time until the pattern stabilises or oscillates.

    Oscillation detection uses a history set: if the current grid state
    has been seen in the last HISTORY generations, the simulation has
    entered a cycle and is considered stable.
    """
    generation = 0
    history: list[Grid] = []

    # ITERATION: each loop iteration is one generation of the simulation
    while True:
        clear_screen()
        print(grid.render(generation))

        # Check for oscillation — has this exact state appeared before?
        if any(grid == past for past in history):  # <-- ITERATION over history
            print(
                f"  Pattern is stable or oscillating. Stopping at generation {
                    generation
                }.\n"
            )
            break

        # Keep a rolling window of recent states
        history.append(grid.clone())
        if len(history) > HISTORY:
            history.pop(0)

        grid = grid.next_generation()
        generation += 1
        time.sleep(DELAY_MS / 1000)


# -- Entry point --------------------------------------------

if __name__ == "__main__":
    try:
        initial_grid = setup()
        run(initial_grid)
    except KeyboardInterrupt:
        print("\n\n  Simulation interrupted. Goodbye!\n")
        sys.exit(0)