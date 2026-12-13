#!/usr/bin/env python3
"""Explain the next logical step in a Sudoku puzzle, the way a person would.

Standalone hint tool, written in plain Python with no dependencies. It is a
reference for the human-style solving logic; the Go app does not call it.

Cells are named rXcY: row X, column Y, both counted from 1 at the top left.

Usage:
    python3 scripts/hint_solver.py GRID [--notes FILE] [--solve]

GRID is 81 characters read row by row, with 0 or . for an empty cell.
Spaces, newlines and | are ignored, so a 9-line grid works too.

--notes FILE  JSON object of your pencil marks, such as {"r1c3": "789"}.
              Your marks are intersected with the computed candidates, so
              eliminations you already made are kept.
--solve       Keep applying hints until the puzzle is solved or stuck.

Without --solve, the script prints the next hint only.

Techniques, tried from simplest to hardest:
    naked single, hidden single, pointing, claiming, naked subset (2-4),
    hidden pair, X-wing, swordfish, XY-wing, W-wing,
    alternating inference chain (AIC), "what if" contradiction.
"""

import argparse
import json
import sys
from collections import deque
from itertools import combinations

DIGITS = range(1, 10)

# Every cell index is 0-80, row by row.
ROWS = [[r * 9 + c for c in range(9)] for r in range(9)]
COLS = [[r * 9 + c for r in range(9)] for c in range(9)]
BOXES = [
    [(br + r) * 9 + bc + c for r in range(3) for c in range(3)]
    for br in (0, 3, 6)
    for bc in (0, 3, 6)
]
UNITS = ROWS + COLS + BOXES
PEERS = [
    {p for unit in UNITS if i in unit for p in unit} - {i} for i in range(81)
]


def name(i):
    """Return the human name of cell index i, such as r1c3."""
    return f"r{i // 9 + 1}c{i % 9 + 1}"


def unit_name(unit):
    """Return a human name for a row, column or box."""
    k = UNITS.index(unit)
    if k < 9:
        return f"row {k + 1}"
    if k < 18:
        return f"column {k - 8}"
    return f"box {k - 17}"


def index(cell_name):
    """Return the cell index for a name such as r1c3."""
    r, c = cell_name.lower().lstrip("r").split("c")
    return (int(r) - 1) * 9 + int(c) - 1


class Hint:
    """One logical step: a placement or a set of eliminations, with a reason."""

    def __init__(self, technique, reason, place=None, remove=()):
        self.technique = technique
        self.reason = reason
        self.place = place  # (cell, digit) or None
        self.remove = list(remove)  # [(cell, digit), ...]

    def __str__(self):
        if self.place:
            cell, digit = self.place
            result = f"{name(cell)} = {digit}"
        else:
            result = "remove " + ", ".join(
                f"{d} from {name(c)}" for c, d in sorted(self.remove)
            )
        return f"[{self.technique}] {self.reason}\n  -> {result}"


class Board:
    """A grid of placed digits plus the candidates of every empty cell."""

    def __init__(self, grid):
        self.grid = list(grid)
        self.cand = {}
        for i in range(81):
            if not self.grid[i]:
                used = {self.grid[p] for p in PEERS[i]}
                self.cand[i] = set(DIGITS) - used

    def copy(self):
        b = Board.__new__(Board)
        b.grid = self.grid[:]
        b.cand = {i: set(c) for i, c in self.cand.items()}
        return b

    def place(self, cell, digit):
        self.grid[cell] = digit
        del self.cand[cell]
        for p in PEERS[cell]:
            if p in self.cand:
                self.cand[p].discard(digit)

    def apply(self, hint):
        if hint.place:
            self.place(*hint.place)
        for cell, digit in hint.remove:
            if cell in self.cand:
                self.cand[cell].discard(digit)

    def places(self, unit, digit):
        """Return the empty cells in unit that can still hold digit."""
        return [i for i in unit if i in self.cand and digit in self.cand[i]]

    def broken(self):
        """Return a reason if the board has a contradiction, else None."""
        for i, c in self.cand.items():
            if not c:
                return f"{name(i)} has no candidates left"
        for unit in UNITS:
            placed = [self.grid[i] for i in unit if self.grid[i]]
            if len(placed) != len(set(placed)):
                return f"{unit_name(unit)} has a repeated digit"
            for d in set(DIGITS) - set(placed):
                if not self.places(unit, d):
                    return f"{unit_name(unit)} has nowhere for a {d}"
        return None

    def removals(self, cells, digit, keep=()):
        """Return (cell, digit) pairs for cells that still have digit."""
        return [
            (i, digit)
            for i in cells
            if i not in keep and i in self.cand and digit in self.cand[i]
        ]


# --- Basic techniques -------------------------------------------------------


def naked_single(b):
    for i, c in sorted(b.cand.items()):
        if len(c) == 1:
            d = next(iter(c))
            return Hint("naked single", f"{name(i)} has only one candidate",
                        place=(i, d))
    return None


def hidden_single(b):
    for unit in UNITS:
        for d in DIGITS:
            spots = b.places(unit, d)
            if len(spots) == 1:
                return Hint(
                    "hidden single",
                    f"{d} has only one place in {unit_name(unit)}",
                    place=(spots[0], d),
                )
    return None


def pointing_and_claiming(b):
    """A digit confined to one box-line overlap clears the rest of the other."""
    for box in BOXES:
        for line in ROWS + COLS:
            overlap = set(box) & set(line)
            if len(overlap) != 3:
                continue
            for d in DIGITS:
                in_box = b.places(box, d)
                in_line = b.places(line, d)
                if in_box and set(in_box) <= overlap:
                    rm = b.removals(line, d, keep=overlap)
                    if rm:
                        return Hint(
                            "pointing",
                            f"in {unit_name(box)}, {d} is only in "
                            f"{unit_name(line)}",
                            remove=rm,
                        )
                if in_line and set(in_line) <= overlap:
                    rm = b.removals(box, d, keep=overlap)
                    if rm:
                        return Hint(
                            "claiming",
                            f"in {unit_name(line)}, {d} is only in "
                            f"{unit_name(box)}",
                            remove=rm,
                        )
    return None


def naked_subset(b):
    """N cells in a unit with only N candidates between them own those digits."""
    for size in (2, 3, 4):
        for unit in UNITS:
            empty = [i for i in unit if i in b.cand]
            for cells in combinations(empty, size):
                digits = set().union(*(b.cand[i] for i in cells))
                if len(digits) != size:
                    continue
                rm = [
                    (i, d)
                    for i in empty
                    if i not in cells
                    for d in b.cand[i] & digits
                ]
                if rm:
                    label = {2: "pair", 3: "triple", 4: "quad"}[size]
                    return Hint(
                        f"naked {label}",
                        f"{', '.join(map(name, cells))} in {unit_name(unit)} "
                        f"hold only {sorted(digits)}",
                        remove=rm,
                    )
    return None


def hidden_pair(b):
    """Two digits that fit only in the same two cells own those cells."""
    for unit in UNITS:
        for x, y in combinations(DIGITS, 2):
            spots = b.places(unit, x)
            if len(spots) == 2 and spots == b.places(unit, y):
                rm = [(i, d) for i in spots for d in b.cand[i] - {x, y}]
                if rm:
                    return Hint(
                        "hidden pair",
                        f"{x} and {y} fit only in {name(spots[0])} and "
                        f"{name(spots[1])} in {unit_name(unit)}",
                        remove=rm,
                    )
    return None


# --- Pattern techniques -----------------------------------------------------


def fish(b):
    """X-wing (2 lines) and swordfish (3 lines)."""
    for size, label in ((2, "X-wing"), (3, "swordfish")):
        for d in DIGITS:
            for base, cover in ((ROWS, COLS), (COLS, ROWS)):
                lines = [
                    (line, b.places(line, d))
                    for line in base
                    if 2 <= len(b.places(line, d)) <= size
                ]
                for group in combinations(lines, size):
                    cells = {i for _, spots in group for i in spots}
                    covers = [u for u in cover if set(u) & cells]
                    if len(covers) != size:
                        continue
                    rm = [
                        x for u in covers for x in b.removals(u, d, keep=cells)
                    ]
                    if rm:
                        names = ", ".join(unit_name(line) for line, _ in group)
                        return Hint(
                            label,
                            f"{d} in {names} is confined to "
                            f"{', '.join(map(unit_name, covers))}",
                            remove=rm,
                        )
    return None


def xy_wing(b):
    """Pivot XY sees wings XZ and YZ: one wing is Z, so cells seeing both lose Z."""
    pairs = [i for i, c in b.cand.items() if len(c) == 2]
    for pivot in pairs:
        x, y = sorted(b.cand[pivot])
        wings = [i for i in pairs if i in PEERS[pivot]]
        for w1, w2 in combinations(wings, 2):
            for z in DIGITS:
                if z in (x, y):
                    continue
                if not (b.cand[w1] == {x, z} and b.cand[w2] == {y, z}
                        or b.cand[w1] == {y, z} and b.cand[w2] == {x, z}):
                    continue
                rm = b.removals(PEERS[w1] & PEERS[w2], z, keep={pivot})
                if rm:
                    return Hint(
                        "XY-wing",
                        f"pivot {name(pivot)} {{{x},{y}}} with wings "
                        f"{name(w1)} and {name(w2)}: one wing is {z}",
                        remove=rm,
                    )
    return None


def strong_links(b, d):
    """Pairs of cells that are the only two places for d in some unit."""
    links = []
    for unit in UNITS:
        spots = b.places(unit, d)
        if len(spots) == 2:
            links.append((tuple(spots), unit))
    return links


def w_wing(b):
    """Two XY cells that can't see each other, joined by a strong link on X."""
    pairs = [i for i, c in b.cand.items() if len(c) == 2]
    for a, c in combinations(pairs, 2):
        if b.cand[a] != b.cand[c] or c in PEERS[a]:
            continue
        for x in b.cand[a]:
            y = next(iter(b.cand[a] - {x}))
            for (s1, s2), unit in strong_links(b, x):
                for p, q in ((s1, s2), (s2, s1)):
                    if p in PEERS[a] and q in PEERS[c] and {p, q} & {a, c} == set():
                        rm = b.removals(PEERS[a] & PEERS[c], y)
                        if rm:
                            return Hint(
                                "W-wing",
                                f"{name(a)} and {name(c)} are both "
                                f"{{{x},{y}}}; {x} in {unit_name(unit)} is "
                                f"{name(p)} or {name(q)}, so one of them is {y}",
                                remove=rm,
                            )
    return None


# --- Chains -----------------------------------------------------------------
#
# A node is (cell, digit), meaning "cell holds digit".
# Strong link: if one node is false, the other must be true
#   (a cell with two candidates, or a digit with two places in a unit).
# Weak link: if one node is true, the other must be false
#   (two candidates in one cell, or one digit in two peer cells).
# A chain that starts and ends with strong links proves at least one end is
# true, so anything that contradicts both ends can be removed.


def strong_neighbours(b, node):
    cell, d = node
    out = []
    if len(b.cand[cell]) == 2:
        out.append((cell, next(iter(b.cand[cell] - {d}))))
    for unit in UNITS:
        if cell in unit:
            spots = b.places(unit, d)
            if len(spots) == 2:
                other = spots[0] if spots[1] == cell else spots[1]
                out.append((other, d))
    return out


def weak_neighbours(b, node):
    cell, d = node
    out = [(cell, x) for x in b.cand[cell] if x != d]
    out += [(p, d) for p in PEERS[cell] if p in b.cand and d in b.cand[p]]
    return out


def chain_removals(b, start, end):
    """Candidates removed when start or end must be true."""
    (c1, d1), (c2, d2) = start, end
    if start == end:
        return []
    if d1 == d2:
        return b.removals(PEERS[c1] & PEERS[c2], d1)
    if c1 == c2:
        return [(c1, x) for x in b.cand[c1] if x not in (d1, d2)]
    rm = []
    if c2 in PEERS[c1]:
        if d2 in b.cand[c1]:
            rm.append((c1, d2))
        if d1 in b.cand[c2]:
            rm.append((c2, d1))
    return rm


def describe_chain(path):
    parts = [f"{name(path[0][0])}={path[0][1]}"]
    for k in range(1, len(path)):
        link = "=" if k % 2 else "-"
        parts.append(f" {link}{link} {name(path[k][0])}={path[k][1]}")
    return "".join(parts)


def aic(b, max_nodes=12):
    """Shortest alternating inference chain that removes something."""
    best = None
    for start in [(c, d) for c in sorted(b.cand) for d in sorted(b.cand[c])]:
        queue = deque([[start]])
        seen = {(start, 0)}
        while queue:
            path = queue.popleft()
            if len(path) > max_nodes or (best and len(path) >= len(best[0])):
                break
            if len(path) % 2:  # next link must be strong
                for n in strong_neighbours(b, path[-1]):
                    if n in path:
                        continue
                    new = path + [n]
                    rm = [x for x in chain_removals(b, start, n) if x not in new]
                    if rm and (best is None or len(new) < len(best[0])):
                        best = (new, rm)
                    if (n, 1) not in seen:
                        seen.add((n, 1))
                        queue.append(new)
            else:  # next link must be weak
                for n in weak_neighbours(b, path[-1]):
                    if n not in path and (n, 0) not in seen:
                        seen.add((n, 0))
                        queue.append(path + [n])
    if best:
        path, rm = best
        return Hint(
            "chain",
            f"{describe_chain(path)} (== one must be true, -- not both), "
            f"so {name(path[0][0])}={path[0][1]} or "
            f"{name(path[-1][0])}={path[-1][1]}",
            remove=rm,
        )
    return None


def follow_singles(b, limit=25):
    """Place forced singles until stuck or broken. Return (steps, reason)."""
    steps = []
    while len(steps) < limit:
        reason = b.broken()
        if reason:
            return steps, reason
        hint = naked_single(b) or hidden_single(b)
        if not hint:
            return steps, None
        b.apply(hint)
        steps.append(hint.place)
    return steps, None


def what_if(b, limit=25):
    """Try each value of every two-candidate cell; keep the shortest failure."""
    best = None
    for cell in sorted(b.cand):
        if len(b.cand[cell]) != 2:
            continue
        for d in sorted(b.cand[cell]):
            trial = b.copy()
            trial.place(cell, d)
            steps, reason = follow_singles(trial, limit)
            if reason and (best is None or len(steps) < len(best[2])):
                best = (cell, d, [(cell, d)] + steps, reason)
    if best:
        cell, d, steps, reason = best
        trail = " -> ".join(f"{name(c)}={v}" for c, v in steps)
        return Hint(
            "what if",
            f"if {name(cell)}={d}: {trail}, then {reason}",
            remove=[(cell, d)],
        )
    return None


TECHNIQUES = [
    naked_single,
    hidden_single,
    pointing_and_claiming,
    naked_subset,
    hidden_pair,
    fish,
    xy_wing,
    w_wing,
    aic,
    what_if,
]


def next_hint(b):
    for technique in TECHNIQUES:
        hint = technique(b)
        if hint:
            return hint
    return None


# --- Brute force, used only to check the puzzle and the notes ---------------


def brute_force(grid, limit=2):
    """Return up to limit solutions by backtracking."""
    grid = list(grid)
    solutions = []

    def fits(i, d):
        return all(grid[p] != d for p in PEERS[i])

    def search():
        if len(solutions) >= limit:
            return
        try:
            i = grid.index(0)
        except ValueError:
            solutions.append(grid[:])
            return
        for d in DIGITS:
            if fits(i, d):
                grid[i] = d
                search()
                grid[i] = 0

    search()
    return solutions


# --- Command line -----------------------------------------------------------


def parse_grid(text):
    chars = [ch for ch in text if ch not in " \n\t|-+"]
    if len(chars) != 81:
        raise ValueError(f"expected 81 cells, got {len(chars)}")
    return [0 if ch in ".0" else int(ch) for ch in chars]


def main():
    parser = argparse.ArgumentParser(
        description="Explain the next logical Sudoku step."
    )
    parser.add_argument("grid", help="81 digits, 0 or . for empty")
    parser.add_argument("--notes", help="JSON file of pencil marks")
    parser.add_argument("--solve", action="store_true",
                        help="apply hints until solved or stuck")
    args = parser.parse_args()

    board = Board(parse_grid(args.grid))

    solutions = brute_force(board.grid)
    if not solutions:
        sys.exit("This puzzle has no solution.")
    if len(solutions) > 1:
        print("Warning: this puzzle has more than one solution.")
    solution = solutions[0]

    if args.notes:
        with open(args.notes, encoding="utf-8") as f:
            notes = json.load(f)
        for cell_name, marks in notes.items():
            i = index(cell_name)
            if i in board.cand:
                board.cand[i] &= {int(m) for m in str(marks)}
        wrong = [name(i) for i in board.cand if solution[i] not in board.cand[i]]
        if wrong:
            print("Warning: your notes remove the correct digit from "
                  + ", ".join(wrong))

    while board.cand:
        hint = next_hint(board)
        if not hint:
            print("Stuck: no technique in this script applies.")
            return
        print(hint)
        board.apply(hint)
        if not args.solve:
            return
    print("Solved:")
    for r in range(9):
        print(" ".join(str(d) for d in board.grid[r * 9:r * 9 + 9]))


if __name__ == "__main__":
    main()
