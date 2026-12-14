#!/usr/bin/env python3
"""Explain the next logical step in a Sudoku puzzle, the way a person would.

This script is meant to be read. Each solving technique has its own function,
named after the technique, with comments that explain:

    - the idea behind it, in plain words
    - how to spot it on a real board with your pencil marks
    - why the conclusion is safe

The techniques are listed in TECHNIQUES near the bottom, from simplest to
hardest. That is also a good order to learn them in, and a good order to look
for them when you are stuck on a real puzzle.

Usage:
    python3 scripts/hint_solver.py GRID [--notes FILE] [--solve]

GRID is 81 characters read row by row, with 0 or . for an empty cell.
Spaces, newlines and | are ignored, so a 9-line grid works too.

--notes FILE  JSON object of your pencil marks, such as {"r1c3": "789"}.
              Your marks are intersected with the computed candidates, so
              eliminations you already made are kept.
--solve       Keep applying hints until the puzzle is solved or stuck.

Without --solve, the script prints the next hint only.

Words used throughout:

    cell        One of the 81 squares. Named rXcY: row X, column Y, both
                counted from 1 at the top left. r1c1 is the top-left corner.
    unit        A row, a column or a 3x3 box. Every unit must contain each
                digit 1-9 exactly once.
    peer        Two cells are peers if they share a unit, so they "see" each
                other and can never hold the same digit.
    candidate   A digit that could still go in an empty cell: your pencil
                marks.
    strong link Two places where, if one is false, the other must be true.
                Either a cell with exactly two candidates ("it's 3 or 7"), or
                a digit with exactly two places in a unit ("the 5 in row 4 is
                in r4c2 or r4c8").
    weak link   Two places that can't both be true. Either two candidates in
                the same cell, or the same digit in two cells that see each
                other.
"""

import argparse
import json
import sys
from collections import deque
from itertools import combinations

DIGITS = range(1, 10)

# Cells are numbered 0-80, row by row: 0-8 is row 1, 9-17 is row 2, and so on.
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
    """Return the human name of cell number i, such as r1c3."""
    return f"r{i // 9 + 1}c{i % 9 + 1}"


def names(cells):
    """Return a comma-separated list of cell names."""
    return ", ".join(name(i) for i in cells)


def unit_name(unit):
    """Return a human name for a unit: row 4, column 7 or box 5.

    Boxes are numbered 1-9 left to right, top to bottom, so box 1 is the
    top-left box and box 5 is the centre box.
    """
    k = UNITS.index(unit)
    if k < 9:
        return f"row {k + 1}"
    if k < 18:
        return f"column {k - 8}"
    return f"box {k - 17}"


def index(cell_name):
    """Return the cell number for a name such as r1c3."""
    r, c = cell_name.lower().lstrip("r").split("c")
    return (int(r) - 1) * 9 + int(c) - 1


def sees(a, b):
    """True if cells a and b share a row, column or box."""
    return b in PEERS[a]


class Hint:
    """One logical step: a placement or some eliminations, with the reason."""

    def __init__(self, technique, reason, place=None, remove=()):
        self.technique = technique
        self.reason = reason
        self.place = place  # (cell, digit), or None
        self.remove = sorted(set(remove))  # [(cell, digit), ...]

    def __str__(self):
        if self.place:
            cell, digit = self.place
            result = f"{name(cell)} = {digit}"
        else:
            result = "remove " + ", ".join(
                f"{d} from {name(c)}" for c, d in self.remove
            )
        return f"[{self.technique}] {self.reason}\n  -> {result}"


class Board:
    """The placed digits, plus the candidates (pencil marks) of empty cells."""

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
        """Write a digit in a cell and erase it from the cell's peers."""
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
        """Return the empty cells in a unit that can still hold digit."""
        return [i for i in unit if i in self.cand and digit in self.cand[i]]

    def bivalue_cells(self):
        """Return the empty cells that have exactly two candidates."""
        return [i for i in sorted(self.cand) if len(self.cand[i]) == 2]

    def removals(self, cells, digit, keep=()):
        """Return (cell, digit) for each cell that still has digit."""
        return [
            (i, digit)
            for i in sorted(cells)
            if i not in keep and i in self.cand and digit in self.cand[i]
        ]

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


# =============================================================================
# Level 1: singles
# These place a digit directly. Always look for them first, and again after
# every other step, because each placement can create new ones.
# =============================================================================


def naked_single(b):
    """A cell with only one candidate left must hold that digit.

    Idea:
        Every other digit already appears in the cell's row, column or box,
        so only one digit is left for it.

    How to spot it:
        Scan your pencil marks for a cell with a single small digit in it.
        Without pencil marks, pick an empty cell and count which digits its
        row, column and box already contain. If eight are taken, the ninth
        goes here.
    """
    for i in sorted(b.cand):
        if len(b.cand[i]) == 1:
            d = next(iter(b.cand[i]))
            return Hint(
                "naked single",
                f"every digit except {d} is already in the row, column or "
                f"box of {name(i)}",
                place=(i, d),
            )
    return None


def hidden_single(b):
    """A digit with only one possible place in a unit must go there.

    Idea:
        Every unit needs each digit once. If a digit fits in only one cell of
        a row, column or box, that cell gets it, even if the cell itself has
        other candidates too. The digit is "hidden" among them.

    How to spot it:
        Pick a digit, say 7. Look at one box. Cross out every cell that
        already has a digit, and every cell whose row or column already has
        a 7. If only one cell is left, it's the 7. Repeat for every box, then
        every row and column. This "cross-hatching" finds most early moves.
    """
    for unit in UNITS:
        for d in DIGITS:
            spots = b.places(unit, d)
            if len(spots) == 1:
                return Hint(
                    "hidden single",
                    f"{name(spots[0])} is the only place left for {d} in "
                    f"{unit_name(unit)}",
                    place=(spots[0], d),
                )
    return None


# =============================================================================
# Level 2: box and line interactions
# These erase pencil marks. They rarely place a digit by themselves, but they
# often create a single straight away.
# =============================================================================


def pointing(b):
    """A digit confined to one row or column inside a box clears that line.

    Idea:
        Say that in box 5, the only places for 1 are all in column 5. The box
        must have a 1 somewhere, so column 5's 1 is inside box 5. No other
        cell in column 5, outside the box, can be 1. The box "points" along
        the line.

    How to spot it:
        For each box and digit, look at where the digit can go. If all of
        those cells are in one row (or all in one column), erase that digit
        from the rest of the row (or column), outside the box.
    """
    for box in BOXES:
        for line in ROWS + COLS:
            overlap = set(box) & set(line)
            if len(overlap) != 3:
                continue
            for d in DIGITS:
                spots = b.places(box, d)
                if spots and set(spots) <= overlap:
                    rm = b.removals(line, d, keep=overlap)
                    if rm:
                        return Hint(
                            "pointing",
                            f"in {unit_name(box)}, {d} can only go in "
                            f"{unit_name(line)}, so the rest of "
                            f"{unit_name(line)} can't be {d}",
                            remove=rm,
                        )
    return None


def claiming(b):
    """A digit confined to one box inside a row or column clears that box.

    Idea:
        The reverse of pointing. Say that in column 4, the only places for 6
        are all inside box 8. Column 4's 6 is in box 8, which means box 8's
        6 is in column 4. No other cell of box 8 can be 6. The line "claims"
        the digit for its part of the box.

    How to spot it:
        For each row and column and each digit, look at where the digit can
        go. If all those cells are in one box, erase that digit from the rest
        of the box.
    """
    for line in ROWS + COLS:
        for box in BOXES:
            overlap = set(box) & set(line)
            if len(overlap) != 3:
                continue
            for d in DIGITS:
                spots = b.places(line, d)
                if spots and set(spots) <= overlap:
                    rm = b.removals(box, d, keep=overlap)
                    if rm:
                        return Hint(
                            "claiming",
                            f"in {unit_name(line)}, {d} can only go in "
                            f"{unit_name(box)}, so the rest of "
                            f"{unit_name(box)} can't be {d}",
                            remove=rm,
                        )
    return None


# =============================================================================
# Level 3: subsets
# A group of cells and a group of digits that are locked together.
# =============================================================================


def _naked_subset(b, size, label):
    """Shared logic for naked pairs, triples and quads (see those functions)."""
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
                return Hint(
                    label,
                    f"{names(cells)} in {unit_name(unit)} only hold "
                    f"{sorted(digits)} between them, so those digits are "
                    f"used up there",
                    remove=rm,
                )
    return None


def naked_pair(b):
    """Two cells in a unit with the same two candidates own those two digits.

    Idea:
        If r2c2 and r2c4 are both {1,5}, one of them is 1 and the other is 5.
        We don't know which way round, but the 1 and the 5 of row 2 are used
        up. No other cell in row 2 can be 1 or 5.

    How to spot it:
        Look for two cells in the same row, column or box whose pencil marks
        are the same two digits. Erase those two digits from every other cell
        in that unit. If the two cells also share a box, clear the box too.
    """
    return _naked_subset(b, 2, "naked pair")


def naked_triple(b):
    """Three cells in a unit with only three candidates between them.

    Idea:
        Same as a naked pair, with three cells and three digits. The cells
        don't each need all three digits: {1,2}, {2,3}, {1,3} is a triple,
        because together they only use 1, 2 and 3. Three cells, three digits,
        so those digits are used up in the unit.

    How to spot it:
        In a unit, look for three cells whose pencil marks, put together,
        are only three different digits. Erase those digits from the other
        cells in the unit.
    """
    return _naked_subset(b, 3, "naked triple")


def naked_quad(b):
    """Four cells in a unit with only four candidates between them.

    Idea:
        The same again, with four cells and four digits. Quads are rare and
        hard to see. A useful trick: a unit with eight empty cells that has a
        naked quad also has a hidden quad in the other four cells, which can
        be easier to notice.

    How to spot it:
        In a unit, look for four cells whose pencil marks together use only
        four different digits.
    """
    return _naked_subset(b, 4, "naked quad")


def hidden_pair(b):
    """Two digits that fit only in the same two cells of a unit own those cells.

    Idea:
        If in row 4 the 4 can only go in r4c5 or r4c6, and the 9 can also
        only go in r4c5 or r4c6, then those two cells hold the 4 and the 9.
        Any other candidates in those two cells can be erased. The pair is
        "hidden" among the other pencil marks in those cells.

    How to spot it:
        In a unit, for each digit, note the cells where it can go. If two
        digits have exactly the same two cells, erase every other digit from
        those two cells. After that, they form a naked pair.
    """
    for unit in UNITS:
        for x, y in combinations(DIGITS, 2):
            spots = b.places(unit, x)
            if len(spots) == 2 and spots == b.places(unit, y):
                rm = [(i, d) for i in spots for d in b.cand[i] - {x, y}]
                if rm:
                    return Hint(
                        "hidden pair",
                        f"in {unit_name(unit)}, {x} and {y} can only go in "
                        f"{names(spots)}, so those cells hold only {x} and "
                        f"{y}",
                        remove=rm,
                    )
    return None


def _hidden_subset(b, size, label):
    """Shared logic for hidden triples and quads (see those functions)."""
    for unit in UNITS:
        missing = [d for d in DIGITS if b.places(unit, d)]
        for digits in combinations(missing, size):
            cells = sorted({i for d in digits for i in b.places(unit, d)})
            if len(cells) != size:
                continue
            rm = [(i, d) for i in cells for d in b.cand[i] - set(digits)]
            if rm:
                return Hint(
                    label,
                    f"in {unit_name(unit)}, {list(digits)} can only go in "
                    f"{names(cells)}, so those cells hold only those digits",
                    remove=rm,
                )
    return None


def hidden_triple(b):
    """Three digits that fit only in the same three cells of a unit.

    Idea:
        Same as a hidden pair, with three digits and three cells. In a row,
        if 2, 5 and 7 can only go in r3c1, r3c4 and r3c8 (not every digit
        needs all three cells, but together they use only those three),
        then those three cells hold 2, 5 and 7. Erase every other digit from
        them.

    How to spot it:
        In a unit, list where each still-missing digit can go. Look for three
        digits whose places, put together, are only three cells. Hidden
        triples are hard to see, because the cells look busy. Checking
        digits with only two or three places is a good start.
    """
    return _hidden_subset(b, 3, "hidden triple")


def hidden_quad(b):
    """Four digits that fit only in the same four cells of a unit.

    Idea:
        The same again, with four digits and four cells. Every naked subset
        has a matching hidden subset in the rest of the unit, so a hidden
        quad in a unit with eight empty cells is the same thing as a naked
        quad in the other four. Look for whichever is smaller.

    How to spot it:
        In a unit, look for four digits whose places, put together, are only
        four cells.
    """
    return _hidden_subset(b, 4, "hidden quad")


# =============================================================================
# Level 4: single-digit patterns
# Look at one digit at a time and how its possible places connect.
# =============================================================================


def _fish(b, size, label):
    """Shared logic for X-wings and swordfish (see those functions)."""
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
                rm = [x for u in covers for x in b.removals(u, d, keep=cells)]
                if rm:
                    return Hint(
                        label,
                        f"{d} in {', '.join(unit_name(l) for l, _ in group)} "
                        f"can only go in {', '.join(map(unit_name, covers))}, "
                        f"so those {size} lines' {d}s fill those "
                        f"{size} {'columns' if base is ROWS else 'rows'}",
                        remove=rm,
                    )
    return None


def x_wing(b):
    """A digit with two places in each of two rows, lined up in two columns.

    Idea:
        Say the 4 in row 2 can only go in column 3 or column 7, and the 4 in
        row 8 can also only go in column 3 or column 7. Those four cells form
        a rectangle. Row 2's 4 and row 8's 4 must sit in opposite corners, so
        between them they fill column 3's 4 and column 7's 4. No other cell
        in column 3 or column 7 can be 4.
        The same works with columns and rows swapped.

    How to spot it:
        Pick a digit. Find rows where it has exactly two places. If two of
        those rows have their two places in the same two columns, you have
        an X-wing. Erase the digit from the rest of those two columns.
    """
    return _fish(b, 2, "X-wing")


def swordfish(b):
    """An X-wing with three rows and three columns.

    Idea:
        Find three rows where a digit has two or three places, and all of
        those places fall in the same three columns. The three rows need
        three of that digit, and they can only put them in those three
        columns, so those columns' copies of the digit are all used. Erase
        the digit from the rest of those three columns.

    How to spot it:
        Pick a digit. List the rows where it has two or three places, and
        note the columns. Look for three rows that only use three columns
        between them. Swordfish are uncommon, so check X-wings first.
    """
    return _fish(b, 3, "swordfish")


def _finned_fish(b, size, label):
    """Shared logic for finned X-wings and finned swordfish (see those)."""
    for d in DIGITS:
        for base, cover in ((ROWS, COLS), (COLS, ROWS)):
            lines = [line for line in base if 2 <= len(b.places(line, d)) <= 5]
            for group in combinations(lines, size):
                spots = [i for line in group for i in b.places(line, d)]
                spot_covers = sorted(
                    {k for i in spots for k, u in enumerate(cover) if i in u}
                )
                for covers in combinations(spot_covers, size):
                    cover_cells = {i for k in covers for i in cover[k]}
                    fins = [i for i in spots if i not in cover_cells]
                    if not fins:
                        continue  # no fin: that's a plain X-wing or swordfish
                    fin_boxes = [box for box in BOXES if set(fins) <= set(box)]
                    if not fin_boxes:
                        continue  # fins must all sit in one box
                    if any(
                        not set(b.places(line, d)) & cover_cells
                        for line in group
                    ):
                        continue
                    base_cells = {i for line in group for i in line}
                    targets = [
                        i for i in cover_cells & set(fin_boxes[0])
                        if i not in base_cells
                    ]
                    rm = b.removals(targets, d)
                    if rm:
                        return Hint(
                            label,
                            f"{d} in "
                            f"{', '.join(unit_name(l) for l in group)} would be "
                            f"a {'X-wing' if size == 2 else 'swordfish'} on "
                            f"{', '.join(unit_name(cover[k]) for k in covers)}, "
                            f"except for the fin {names(fins)}; cells that "
                            f"lose {d} either way",
                            remove=rm,
                        )
    return None


def finned_x_wing(b):
    """An X-wing with one or two extra cells (the fin) in a corner's box.

    Idea:
        Say the 3 in row 2 can only go in column 4 or column 8, and the 3 in
        row 6 can go in column 4, column 8, or one extra cell r6c9. Without
        r6c9 it would be an X-wing, clearing columns 4 and 8. With it, there
        are two cases:
          - the fin r6c9 is 3, or
          - it isn't, and the X-wing works, so columns 4 and 8 lose their
            other 3s.
        A cell in column 8 that's also in r6c9's box loses its 3 either way:
        it sees the fin, and it's in an X-wing column.

    How to spot it:
        When an X-wing almost works but one row has an extra place or two,
        check whether the extras are all in one box, next to a corner. If
        so, look only in that box, in the X-wing's columns, outside the two
        rows. Those cells lose the digit.
    """
    return _finned_fish(b, 2, "finned X-wing")


def finned_swordfish(b):
    """A swordfish with extra cells (the fin) all in one box.

    Idea:
        Same as the finned X-wing, with three lines. Either the fin holds
        the digit, or the swordfish works. Cells in the swordfish's cover
        lines that also share the fin's box lose the digit either way.

    How to spot it:
        Rarely by eye. Look for it when a swordfish almost works except for
        one or two extra places, all in one box.
    """
    return _finned_fish(b, 3, "finned swordfish")


def two_string_kite(b):
    """A row pair and a column pair for one digit, joined in a box.

    Idea:
        Pick a digit, say 5. Suppose:
          - in column 7, the 5 can only go in r1c7 or r5c7 (string 1)
          - in row 4, the 5 can only go in r4c5 or r4c8 (string 2)
          - r5c7 and r4c8 share a box (the "knot")
        Each string has a 5 at one end. The two knot ends can't both be 5,
        because they share a box. So at least one 5 is at a far end: r1c7 or
        r4c5. Any cell that sees both far ends can't be 5. Here that's r1c5,
        which shares row 1 with r1c7 and column 5 with r4c5.

    How to spot it:
        Pick a digit. Find a row where it has exactly two places, and a
        column where it has exactly two places. If one end of each sits in
        the same box (but not the same cell), look at where the other two
        ends cross. The cell(s) seeing both of those ends lose the digit.
    """
    for d in DIGITS:
        row_pairs = [b.places(r, d) for r in ROWS if len(b.places(r, d)) == 2]
        col_pairs = [b.places(c, d) for c in COLS if len(b.places(c, d)) == 2]
        for row_pair in row_pairs:
            for col_pair in col_pairs:
                if set(row_pair) & set(col_pair):
                    continue
                for r_knot, r_end in (row_pair, row_pair[::-1]):
                    for c_knot, c_end in (col_pair, col_pair[::-1]):
                        same_box = any(
                            r_knot in box and c_knot in box for box in BOXES
                        )
                        if not same_box:
                            continue
                        rm = b.removals(PEERS[r_end] & PEERS[c_end], d)
                        if rm:
                            return Hint(
                                "2-string kite",
                                f"{d} in a row is {name(r_knot)} or "
                                f"{name(r_end)}, and in a column is "
                                f"{name(c_knot)} or {name(c_end)}; "
                                f"{name(r_knot)} and {name(c_knot)} share a "
                                f"box, so {name(r_end)} or {name(c_end)} is "
                                f"{d}",
                                remove=rm,
                            )
    return None


def simple_coloring(b):
    """Colour one digit's strong links in two colours, and look for clashes.

    Idea:
        Pick a digit. Wherever it has exactly two places in a unit, exactly
        one of the two is the digit. Join those pairs into a network, and
        colour it in alternating colours, say blue and green: each pair gets
        one of each. In the whole network, either every blue cell is the
        digit or every green cell is.
        Two rules follow:
          1. Colour wrap: if two cells of the same colour see each other,
             that colour can't be the digit (both would be). Erase the digit
             from every cell of that colour.
          2. Colour trap: a cell outside the network that sees a blue cell
             and a green cell can't be the digit, because one of those two is.

    How to spot it:
        Pick a digit with lots of pairs (two places in a row, column or box).
        Start at one cell, mark it blue, mark its partner green, and keep
        going along pairs. Then look for the two rules above.
    """
    for d in DIGITS:
        partners = {}
        for unit in UNITS:
            spots = b.places(unit, d)
            if len(spots) == 2:
                a, c = spots
                partners.setdefault(a, set()).add(c)
                partners.setdefault(c, set()).add(a)
        done = set()
        for start in sorted(partners):
            if start in done:
                continue
            colour = {start: 0}
            todo = [start]
            while todo:
                cell = todo.pop()
                for other in partners[cell]:
                    if other not in colour:
                        colour[other] = 1 - colour[cell]
                        todo.append(other)
            done |= set(colour)
            if len(colour) < 3:
                continue
            groups = [
                sorted(c for c in colour if colour[c] == k) for k in (0, 1)
            ]
            # Rule 1: colour wrap.
            for k, group in enumerate(groups):
                if any(sees(x, y) for x, y in combinations(group, 2)):
                    return Hint(
                        "simple colouring (colour wrap)",
                        f"colouring the {d}s, two cells of one colour see "
                        f"each other, so that colour ({names(group)}) is "
                        f"not {d}",
                        remove=b.removals(group, d),
                    )
            # Rule 2: colour trap.
            rm = [
                (i, d)
                for i in sorted(b.cand)
                if d in b.cand[i]
                and i not in colour
                and any(sees(i, x) for x in groups[0])
                and any(sees(i, x) for x in groups[1])
            ]
            if rm:
                return Hint(
                    "simple colouring (colour trap)",
                    f"colouring the {d}s gives {names(groups[0])} versus "
                    f"{names(groups[1])}; one colour is {d}, so cells that "
                    f"see both colours aren't",
                    remove=rm,
                )
    return None


# =============================================================================
# Level 5: wings
# Patterns built from cells that have exactly two candidates.
# =============================================================================


def xy_wing(b):
    """A pivot {X,Y} with wings {X,Z} and {Y,Z}: one wing must be Z.

    Idea:
        Three cells with two candidates each:
          - the pivot is {X,Y}
          - wing 1 is {X,Z} and sees the pivot
          - wing 2 is {Y,Z} and sees the pivot
        If the pivot is X, wing 1 can't be X, so wing 1 is Z.
        If the pivot is Y, wing 2 can't be Y, so wing 2 is Z.
        Either way one wing is Z, so a cell that sees both wings can't be Z.

    How to spot it:
        Pick a two-candidate cell as the pivot, say {6,8}. Look along its row,
        column and box for a cell like {6,7} and another like {8,7}: each
        shares one digit with the pivot, and both share a third digit (7)
        with each other. Then find cells that see both wings and erase 7.
    """
    pairs = b.bivalue_cells()
    for pivot in pairs:
        x, y = sorted(b.cand[pivot])
        wings = [i for i in pairs if sees(pivot, i)]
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
                        f"pivot {name(pivot)} is {x} or {y}; wings "
                        f"{name(w1)} {sorted(b.cand[w1])} and {name(w2)} "
                        f"{sorted(b.cand[w2])}; whichever the pivot is, one "
                        f"wing is {z}",
                        remove=rm,
                    )
    return None


def xyz_wing(b):
    """Like an XY-wing, but the pivot also has Z: {X,Y,Z}.

    Idea:
        The pivot is {X,Y,Z}, wing 1 is {X,Z}, wing 2 is {Y,Z}, and both
        wings see the pivot. Whatever the pivot is:
          - X: wing 1 is Z
          - Y: wing 2 is Z
          - Z: the pivot itself is Z
        So Z is in one of the three cells. A cell that sees all three can't
        be Z. Because it has to see the pivot too, the eliminations are
        usually in the pivot's box.

    How to spot it:
        Find a cell with three candidates. Look for two cells it sees with
        two candidates each, covering its three digits and sharing one digit
        (Z). Erase Z from cells that see all three.
    """
    pairs = b.bivalue_cells()
    for pivot in sorted(b.cand):
        if len(b.cand[pivot]) != 3:
            continue
        wings = [i for i in pairs if sees(pivot, i)]
        for w1, w2 in combinations(wings, 2):
            if b.cand[w1] == b.cand[w2]:
                continue
            if b.cand[w1] | b.cand[w2] != b.cand[pivot]:
                continue
            shared = b.cand[w1] & b.cand[w2]
            if len(shared) != 1:
                continue
            z = next(iter(shared))
            rm = b.removals(PEERS[pivot] & PEERS[w1] & PEERS[w2], z)
            if rm:
                return Hint(
                    "XYZ-wing",
                    f"pivot {name(pivot)} {sorted(b.cand[pivot])} with wings "
                    f"{name(w1)} {sorted(b.cand[w1])} and {name(w2)} "
                    f"{sorted(b.cand[w2])}; {z} is in one of the three",
                    remove=rm,
                )
    return None


def w_wing(b):
    """Two {X,Y} cells that don't see each other, joined by a strong link on X.

    Idea:
        Say r1c1 and r3c6 are both {1,7}, and in row 2 the 1 can only go in
        r2c2 or r2c4. r2c2 sees r1c1, and r2c4 sees r3c6.
        Suppose r1c1 isn't 7. Then it's 1, so r2c2 isn't 1, so r2c4 is 1,
        so r3c6 isn't 1, so r3c6 is 7. So at least one of r1c1 and r3c6 is
        7, and a cell that sees both can't be 7.

    How to spot it:
        Find two cells with the same two candidates that are far apart (not
        in the same row, column or box). Pick one of the two digits. Look for
        a unit where that digit has exactly two places, with one place seeing
        each of your cells. If you find one, the other digit can be erased
        from cells that see both of your cells.
    """
    pairs = b.bivalue_cells()
    for a, c in combinations(pairs, 2):
        if b.cand[a] != b.cand[c] or sees(a, c):
            continue
        for x in sorted(b.cand[a]):
            y = next(iter(b.cand[a] - {x}))
            for unit in UNITS:
                spots = b.places(unit, x)
                if len(spots) != 2 or set(spots) & {a, c}:
                    continue
                for p, q in (spots, spots[::-1]):
                    if sees(p, a) and sees(q, c):
                        rm = b.removals(PEERS[a] & PEERS[c], y)
                        if rm:
                            return Hint(
                                "W-wing",
                                f"{name(a)} and {name(c)} are both "
                                f"{{{x},{y}}}; the {x} in {unit_name(unit)} "
                                f"is {name(p)} or {name(q)}, which see them, "
                                f"so one of them is {y}",
                                remove=rm,
                            )
    return None


# =============================================================================
# Level 6: advanced patterns
# Stronger tools that expert solvers use before falling back on long chains.
# =============================================================================


def _unique_rectangles(b):
    """Yield (cells, a, b_digit) for every possible deadly rectangle.

    A rectangle is four empty cells at the corners of two rows and two
    columns, in exactly two boxes, that all still have digits a and b.
    """
    for r1, r2 in combinations(range(9), 2):
        for c1, c2 in combinations(range(9), 2):
            cells = [r1 * 9 + c1, r1 * 9 + c2, r2 * 9 + c1, r2 * 9 + c2]
            if not all(i in b.cand for i in cells):
                continue
            boxes = {(i // 27, i % 9 // 3) for i in cells}
            if len(boxes) != 2:
                continue
            common = set.intersection(*(b.cand[i] for i in cells))
            for a, z in combinations(sorted(common), 2):
                yield cells, a, z


def unique_rectangle_type_1(b):
    """Three corners of a rectangle are {A,B}: the fourth can't be A or B.

    Idea:
        This rule relies on the puzzle having exactly one solution, which
        every proper puzzle does.
        Picture four cells at the corners of a rectangle, spread over two
        rows, two columns and two boxes, all {A,B}. If the answer had A, B /
        B, A in those corners, swapping every A and B would also be a valid
        answer, because each row, column and box would still have one A and
        one B. Two answers is impossible, so this "deadly pattern" can't
        happen.
        So if three corners are exactly {A,B}, the fourth corner must be
        something else. Erase A and B from it.

    How to spot it:
        Look for two cells with the same pair, say {1,5}, in one row (or
        column), within two boxes. Then look in another row, in the same two
        columns: if one cell is {1,5} and the other has 1, 5 and more, that
        last cell isn't 1 or 5.
    """
    for cells, a, z in _unique_rectangles(b):
        extra = [i for i in cells if b.cand[i] != {a, z}]
        if len(extra) == 1:
            return Hint(
                "unique rectangle type 1",
                f"{names(cells)} would be a deadly {a}/{z} rectangle (two "
                f"solutions), so {name(extra[0])} isn't {a} or {z}",
                remove=[(extra[0], a), (extra[0], z)],
            )
    return None


def unique_rectangle_type_2(b):
    """Two corners {A,B}, two corners {A,B,C}: one of those two must be C.

    Idea:
        Relies on the puzzle having one solution (see type 1).
        Two corners of the rectangle are exactly {A,B}. The other two, in
        the same row, column or box as each other, are both {A,B,C}. If
        neither were C, the rectangle would be deadly. So one of them is C,
        and any cell that sees both of them can't be C.

    How to spot it:
        Find a rectangle where two corners are a pair like {1,5} and the
        other two are {1,5,x} with the same x. Erase x from cells that see
        both of those two corners.
    """
    for cells, a, z in _unique_rectangles(b):
        extra = [i for i in cells if b.cand[i] != {a, z}]
        if len(extra) != 2:
            continue
        p, q = extra
        if not sees(p, q):
            continue
        more = (b.cand[p] - {a, z}, b.cand[q] - {a, z})
        if more[0] != more[1] or len(more[0]) != 1:
            continue
        c = next(iter(more[0]))
        rm = b.removals(PEERS[p] & PEERS[q], c)
        if rm:
            return Hint(
                "unique rectangle type 2",
                f"{names(cells)} would be a deadly {a}/{z} rectangle unless "
                f"{name(p)} or {name(q)} is {c}",
                remove=rm,
            )
    return None


def unique_rectangle_type_3(b):
    """The extra digits in two corners act like one cell in a naked subset.

    Idea:
        Relies on the puzzle having one solution (see type 1).
        Two corners of the rectangle are exactly {A,B}. The other two share
        a row, column or box, and have extra digits, say 3 and 7. To avoid
        the deadly pattern, at least one of them holds an extra digit. So,
        within their shared unit, the pair behaves like a single cell whose
        candidates are {3,7}. If that "virtual cell" and another cell such as
        {3,7} form a naked pair, then 3 and 7 are used up in the unit, just
        as with any naked pair. The same works for larger subsets.

    How to spot it:
        Find a rectangle with two {A,B} corners, where the other two
        corners share a unit. Write down their extra digits. Then look in
        that unit for cells that use only those extras (plus at most a few
        more, for a triple or quad). Treat the two corners as one cell and
        check for a naked subset.
    """
    for cells, a, z in _unique_rectangles(b):
        extra = [i for i in cells if b.cand[i] != {a, z}]
        if len(extra) != 2:
            continue
        p, q = extra
        virtual = (b.cand[p] | b.cand[q]) - {a, z}
        for unit in UNITS:
            if p not in unit or q not in unit:
                continue
            others = [i for i in unit if i in b.cand and i not in (p, q)]
            for k in range(1, 4):
                for group in combinations(others, k):
                    digits = virtual.union(*(b.cand[i] for i in group))
                    if len(digits) != k + 1:
                        continue
                    rm = [
                        (i, d)
                        for i in others
                        if i not in group
                        for d in b.cand[i] & digits
                    ]
                    if rm:
                        return Hint(
                            "unique rectangle type 3",
                            f"{names(cells)} would be a deadly {a}/{z} "
                            f"rectangle unless {name(p)} or {name(q)} holds "
                            f"one of {sorted(virtual)}; acting as one cell, "
                            f"they form a naked subset with {names(group)} "
                            f"on {sorted(digits)} in {unit_name(unit)}",
                            remove=rm,
                        )
    return None


def unique_rectangle_type_4(b):
    """Two corners {A,B}; in the other two, A is forced, so B can go.

    Idea:
        Relies on the puzzle having one solution (see type 1).
        Two corners are exactly {A,B}. The other two corners share a row,
        column or box, and in that unit, A can only go in those two corners.
        So one of them is A. If the other were B, the rectangle would be
        deadly. So neither can be B: erase B from both.

    How to spot it:
        Find a rectangle with two {A,B} corners. Look at the unit holding
        the other two corners. If one of the pair digits has no other place
        in that unit, the other pair digit can be erased from both corners.
    """
    for cells, a, z in _unique_rectangles(b):
        extra = [i for i in cells if b.cand[i] != {a, z}]
        if len(extra) != 2:
            continue
        p, q = extra
        for unit in UNITS:
            if p not in unit or q not in unit:
                continue
            for forced, other in ((a, z), (z, a)):
                if set(b.places(unit, forced)) == {p, q}:
                    return Hint(
                        "unique rectangle type 4",
                        f"{names(cells)} would be a deadly {a}/{z} rectangle; "
                        f"{forced} in {unit_name(unit)} must be {name(p)} or "
                        f"{name(q)}, so neither can be {other}",
                        remove=[(p, other), (q, other)],
                    )
    return None


def sue_de_coq(b):
    """Cells where a box and a line cross, shared out between the two.

    Idea:
        Take the two or three empty cells where a box and a row (or column)
        overlap. Say they hold the digits {1,2,5,6}: four digits for two
        cells. Then find:
          - some cells elsewhere in the row whose digits (say {1,5}) are all
            among those four, and
          - some cells elsewhere in the box whose digits (say {2,6}) are all
            among those four, with no digit in common with the row cells.
        If the total number of cells equals the total number of digits,
        every digit is used exactly once among them: each row-side digit
        is somewhere in the row part, and each box-side digit in the box
        part. So:
          - the row-side digits, and any digit only in the overlap, are used
            up in the row: erase them from the rest of the row
          - the box-side digits, and any digit only in the overlap, are used
            up in the box: erase them from the rest of the box

    How to spot it:
        Look for a box-line overlap with two cells and four candidates (or
        three cells and five). Then look for a two-candidate cell in the
        rest of the row that uses two of those digits, and another in the
        rest of the box that uses the other two.
    """
    for box in BOXES:
        for line in ROWS + COLS:
            overlap = [i for i in set(box) & set(line) if i in b.cand]
            if len(overlap) < 2 or len(set(box) & set(line)) != 3:
                continue
            line_rest = [i for i in line if i in b.cand and i not in box]
            box_rest = [i for i in box if i in b.cand and i not in line]
            for n in (2, 3):
                for core in combinations(sorted(overlap), n):
                    v = set().union(*(b.cand[i] for i in core))
                    if len(v) < n + 2:
                        continue
                    for k in (1, 2):
                        for la in combinations(line_rest, k):
                            va = set().union(*(b.cand[i] for i in la))
                            if not va <= v:
                                continue
                            for m in (1, 2):
                                for bx in combinations(box_rest, m):
                                    vb = set().union(*(b.cand[i] for i in bx))
                                    if not vb <= v or va & vb:
                                        continue
                                    if n + k + m != len(v):
                                        continue
                                    only_core = v - va - vb
                                    used = set(core) | set(la) | set(bx)
                                    rm = []
                                    for d in va | only_core:
                                        rm += b.removals(line_rest, d, keep=used)
                                    for d in vb | only_core:
                                        rm += b.removals(box_rest, d, keep=used)
                                    if rm:
                                        return Hint(
                                            "Sue de Coq",
                                            f"{names(core)} (where "
                                            f"{unit_name(box)} meets "
                                            f"{unit_name(line)}) hold "
                                            f"{sorted(v)}; {names(la)} take "
                                            f"{sorted(va)} for the line and "
                                            f"{names(bx)} take {sorted(vb)} "
                                            f"for the box",
                                            remove=rm,
                                        )
    return None


def three_d_medusa(b):
    """Colour every candidate linked by strong links, across all digits.

    Idea:
        Simple colouring looks at one digit. Medusa adds the links inside
        two-candidate cells, so the colouring jumps between digits too. If
        r4c4 is {5,6} and coloured "5 is blue", then "6 is green" in that
        cell. Everything in one network is either all blue-true or all
        green-true. You don't know which, but you can still find clashes:

          1. Twice in a cell: two candidates of one cell share a colour.
             A cell holds one digit, so that colour is false.
          2. Twice in a unit: the same digit appears twice in one unit with
             the same colour. That colour is false.
          3. Two colours in a cell: a cell has one blue and one green
             candidate. One of them is the answer, so erase the cell's
             uncoloured candidates.
          4. Two colours elsewhere: an uncoloured candidate sees the same
             digit in blue and in green. One of those is true, so erase it.
          5. Two colours, unit and cell: an uncoloured candidate X sits in a
             cell with a blue candidate, and sees a green X elsewhere. If
             blue is true the cell is taken; if green is true, X is seen.
             Either way, erase it.
          6. Cell emptied by colour: every candidate of an uncoloured cell
             sees the same digit in one colour. If that colour were true,
             the cell would be left empty, so that colour is false.

        When a colour is false, every candidate of that colour is erased,
        and the other colour's candidates all become true.

    How to spot it:
        Use two coloured pens or two kinds of marks. Start at a pair (a
        two-candidate cell, or a digit with two places in a unit). Colour one
        side blue and the other green, and keep spreading along every pair
        you can reach, across digits. Then check the six rules above. It
        takes patience on paper, but it tracks both answers at once, which
        is a no-guessing way to do what a "what if" does.
    """
    nodes = [(c, d) for c in sorted(b.cand) for d in sorted(b.cand[c])]
    # _strong_links_from is defined in the chains section further down.
    links = {n: _strong_links_from(b, n) for n in nodes}

    def conflict(n, m):
        """True if candidates n and m can't both be true."""
        (c1, d1), (c2, d2) = n, m
        if c1 == c2:
            return d1 != d2
        return d1 == d2 and sees(c1, c2)

    done = set()
    for start in nodes:
        if start in done or not links[start]:
            continue
        colour = {start: 0}
        todo = [start]
        while todo:
            n = todo.pop()
            for m in links[n]:
                if m not in colour:
                    colour[m] = 1 - colour[n]
                    todo.append(m)
        done |= set(colour)
        if len(colour) < 4:
            continue
        group = [[n for n in colour if colour[n] == k] for k in (0, 1)]
        label = ["blue", "green"]

        def false_colour(k, rule):
            return Hint(
                f"3D Medusa ({rule})",
                f"colouring from {name(start[0])}={start[1]}, the "
                f"{label[k]} candidates "
                f"({', '.join(f'{name(c)}={d}' for c, d in group[k])}) "
                f"can't all be true",
                remove=group[k],
            )

        # Rules 1 and 2: the same colour twice in a cell, or twice in a unit.
        for k in (0, 1):
            for n, m in combinations(group[k], 2):
                if conflict(n, m):
                    rule = "twice in a cell" if n[0] == m[0] else "twice in a unit"
                    return false_colour(k, rule)

        # Rule 6: an uncoloured cell emptied by one colour.
        for k in (0, 1):
            for c in sorted(b.cand):
                if any((c, d) in colour for d in b.cand[c]):
                    continue
                if all(any(conflict((c, d), n) for n in group[k])
                       for d in b.cand[c]):
                    return false_colour(k, f"cell {name(c)} emptied")

        # Rules 3, 4 and 5: uncoloured candidates that can't be true.
        rm = []
        for n in nodes:
            if n in colour:
                continue
            cell, d = n
            in_cell = {colour[(cell, x)] for x in b.cand[cell]
                       if (cell, x) in colour}
            seen_by = {colour[m] for m in colour
                       if m[1] == d and m[0] != cell and sees(cell, m[0])}
            if in_cell == {0, 1}:  # rule 3
                rm.append(n)
            elif seen_by == {0, 1}:  # rule 4
                rm.append(n)
            elif in_cell and seen_by and in_cell != seen_by:  # rule 5
                rm.append(n)
        if rm:
            return Hint(
                "3D Medusa (two colours)",
                f"colouring from {name(start[0])}={start[1]}; each of these "
                f"candidates is ruled out by blue and by green, and one "
                f"colour must be true",
                remove=rm,
            )
    return None


def _almost_locked_sets(b, max_size=4):
    """All groups of N cells in one unit with exactly N+1 candidates."""
    found = {}
    for unit in UNITS:
        empty = [i for i in unit if i in b.cand]
        for n in range(1, max_size + 1):
            for cells in combinations(empty, n):
                digits = set().union(*(b.cand[i] for i in cells))
                if len(digits) == n + 1:
                    found.setdefault(frozenset(cells), digits)
    return list(found.items())


def als_xz(b):
    """Two almost locked sets joined by one digit, sharing another digit Z.

    Idea:
        An almost locked set (ALS) is N cells in one unit that hold N+1
        digits between them. Example: r7c4 {1,5} is a 1-cell ALS (one cell,
        two digits); r9c1 {1,6,9} and r9c3 {1,6,9} are a 2-cell ALS with 3
        digits. An ALS is one digit away from being a naked subset: if any
        one of its digits is removed, the rest are locked in.

        Take two ALSs, A and B, that share two digits, X and Z:
          - X is "restricted": every X in A sees every X in B, so at most
            one of the sets can hold X.
          - So at least one set has no X. That set loses a digit and
            becomes locked, so it must contain its Z.
          - So Z is in A or in B. Any cell that sees every Z in both sets
            can't be Z.

    How to spot it:
        This is the hardest pattern to see on a real board. Start from
        small sets: a two-candidate cell is the simplest ALS. Look for two
        such sets, in different units, whose shared digit X can't be in
        both (their X cells see each other). Then look for a second shared
        digit Z and cells that see all the Zs. An XY-wing is in fact an
        ALS-XZ with three one-cell sets.
    """
    sets = _almost_locked_sets(b)
    for (a, da), (c, dc) in combinations(sets, 2):
        if a & c:
            continue
        common = da & dc
        if len(common) < 2:
            continue
        for x in sorted(common):
            ax = [i for i in a if x in b.cand[i]]
            cx = [i for i in c if x in b.cand[i]]
            if not all(sees(p, q) for p in ax for q in cx):
                continue
            for z in sorted(common - {x}):
                zs = [i for i in a | c if z in b.cand[i]]
                targets = [
                    i for i in b.cand
                    if i not in a | c and all(sees(i, p) for p in zs)
                ]
                rm = b.removals(targets, z)
                if rm:
                    return Hint(
                        "ALS-XZ",
                        f"set A {names(sorted(a))} holds {sorted(da)} and set "
                        f"B {names(sorted(c))} holds {sorted(dc)}; they can't "
                        f"both have {x}, so one is locked and has the {z}",
                        remove=rm,
                    )
    return None


# =============================================================================
# Level 7: chains
# The general form behind every pattern above. Use these when nothing simpler
# works.
# =============================================================================


def _strong_links_from(b, node):
    """Nodes that must be true if node is false."""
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


def _weak_links_from(b, node):
    """Nodes that must be false if node is true."""
    cell, d = node
    out = [(cell, x) for x in sorted(b.cand[cell]) if x != d]
    out += [(p, d) for p in sorted(PEERS[cell]) if p in b.cand and d in b.cand[p]]
    return out


def _chain_removals(b, start, end):
    """What can be erased when at least one of start and end is true."""
    (c1, d1), (c2, d2) = start, end
    if start == end:
        return []
    if d1 == d2:
        # Same digit at both ends: cells seeing both ends lose that digit.
        return b.removals(PEERS[c1] & PEERS[c2], d1)
    if c1 == c2:
        # Same cell, two digits: one of them is the answer, erase the rest.
        return [(c1, x) for x in b.cand[c1] if x not in (d1, d2)]
    rm = []
    if sees(c1, c2):
        # Different digits in two cells that see each other: if c1 isn't d1,
        # c2 is d2, so c1 can't be d2 either way (and the same the other way).
        if d2 in b.cand[c1]:
            rm.append((c1, d2))
        if d1 in b.cand[c2]:
            rm.append((c2, d1))
    return rm


def alternating_inference_chain(b, max_nodes=12):
    """Follow strong and weak links in turn; one end of the chain must be true.

    Idea:
        A "node" is a statement such as "r4c1 is 6". Links connect nodes:
          - strong (==): if one is false, the other is true
          - weak (--): if one is true, the other is false
        Build a chain that starts and ends with a strong link, alternating:
            A == B -- C == D
        If A is false, B is true, so C is false, so D is true. So A or D is
        true. Anything that would contradict both A and D can be erased.
        Every pattern in this script (wings, kites, colouring) is a short
        chain like this with a name.

    How to spot it:
        Start from a pencil mark you'd like to get rid of. Ask "if this isn't
        true, what must be?" and follow only the forced answers:
          - a cell with two candidates: if not this one, the other
          - a digit with two places in a unit: if not here, there
        Then switch to "that one is true, so what can't be?" and repeat.
        Keep chains short: 4 to 8 steps is usually enough.

    This function finds the shortest chain that erases something.
    """
    best = None
    starts = [(c, d) for c in sorted(b.cand) for d in sorted(b.cand[c])]
    for start in starts:
        queue = deque([[start]])
        seen = {(start, 0)}
        while queue:
            path = queue.popleft()
            if len(path) > max_nodes or (best and len(path) >= len(best[0])):
                break
            if len(path) % 2:  # odd length: the next link must be strong
                for n in _strong_links_from(b, path[-1]):
                    if n in path:
                        continue
                    new = path + [n]
                    rm = [x for x in _chain_removals(b, start, n) if x not in new]
                    if rm and (best is None or len(new) < len(best[0])):
                        best = (new, rm)
                    if (n, 1) not in seen:
                        seen.add((n, 1))
                        queue.append(new)
            else:  # even length: the next link must be weak
                for n in _weak_links_from(b, path[-1]):
                    if n not in path and (n, 0) not in seen:
                        seen.add((n, 0))
                        queue.append(path + [n])
    if not best:
        return None
    path, rm = best
    text = f"{name(path[0][0])}={path[0][1]}"
    for k in range(1, len(path)):
        link = " == " if k % 2 else " -- "
        text += f"{link}{name(path[k][0])}={path[k][1]}"
    return Hint(
        "alternating inference chain",
        f"{text} (== if one is false the other is true, -- not both true), "
        f"so {name(path[0][0])}={path[0][1]} or "
        f"{name(path[-1][0])}={path[-1][1]}",
        remove=rm,
    )


def _follow_singles(b, limit):
    """Place forced singles until stuck. Return (placements, broken reason)."""
    placed = []
    while len(placed) < limit:
        reason = b.broken()
        if reason:
            return placed, reason
        hint = naked_single(b) or hidden_single(b)
        if not hint:
            return placed, None
        b.apply(hint)
        placed.append(hint.place)
    return placed, b.broken()


def cell_forcing_chain(b, limit=25):
    """Follow every option of one cell; whatever they all agree on is true.

    Idea:
        Pick a cell with two (or three) candidates, say r5c6 = {1,6}. Follow
        each option separately, making only forced moves (singles):
          - if r5c6 = 1, then ... r2c4 = 8
          - if r5c6 = 6, then ... r2c4 = 8
        One of the options is the real answer, and both lead to r2c4 = 8,
        so r2c4 = 8 is true. Nothing was guessed: every option was checked.

    How to spot it:
        Work on paper or with two kinds of marks: write small "a" notes for
        what follows from the first option and "b" notes for the second.
        Follow each a few steps. When a cell gets the same digit from both,
        you can write it in. If one option breaks (a cell or unit runs out
        of digits), that option is wrong: that's the what-if contradiction.

    This function tries every cell with two or three candidates and returns
    the shortest pair of branches that agree on a placement.
    """
    best = None
    for cell in sorted(b.cand):
        if len(b.cand[cell]) > 3:
            continue
        branches = []
        for d in sorted(b.cand[cell]):
            trial = b.copy()
            trial.place(cell, d)
            placed, reason = _follow_singles(trial, limit)
            if reason:
                break  # this option breaks: what_if_contradiction covers it
            branches.append((d, dict(placed)))
        else:
            common = set.intersection(*(set(p.items()) for _, p in branches))
            for target, digit in sorted(common):
                # Steps needed in the longest branch to reach the target.
                steps = max(list(p).index(target) + 1 for _, p in branches)
                if best is None or steps < best[0]:
                    best = (steps, cell, target, digit, branches)
    if not best:
        return None
    steps, cell, target, digit, branches = best
    trails = []
    for d, placed in branches:
        path = []
        for c, v in placed.items():
            path.append(f"{name(c)}={v}")
            if c == target:
                break
        trails.append(f"if {name(cell)}={d}: " + " -> ".join(path))
    return Hint(
        "cell forcing chain",
        f"every option of {name(cell)} leads to {name(target)}={digit} ("
        + "; ".join(trails) + ")",
        place=(target, digit),
    )


def what_if_contradiction(b, limit=25):
    """Assume a value, follow only forced singles, and look for a contradiction.

    Idea:
        Pick a cell with two candidates and pretend it's one of them. Then
        make only forced moves: naked and hidden singles. If that leads to a
        contradiction (a cell with no candidates, or a unit with nowhere for
        some digit), the assumption was wrong, so erase it.
        This isn't guessing. Every step after the assumption is forced, so
        the contradiction proves the assumption impossible. Any such
        contradiction can also be written as a chain (see above). Solvers
        call this a forcing chain or a Nishio.

    How to spot it:
        Pick a two-candidate cell that sits in a busy area of the board. Say
        "if this were X", and follow the forced moves in your head. Stop
        after 8 to 10 steps. If nothing breaks, try the other value or
        another cell. When something breaks, check rows, columns and boxes:
        the clash is often a unit with nowhere left for a digit.

    This function tries every two-candidate cell and returns the shortest
    contradiction it finds.
    """
    best = None
    for cell in b.bivalue_cells():
        for d in sorted(b.cand[cell]):
            trial = b.copy()
            trial.place(cell, d)
            steps = [(cell, d)]
            reason = None
            while len(steps) < limit:
                reason = trial.broken()
                if reason:
                    break
                hint = naked_single(trial) or hidden_single(trial)
                if not hint:
                    break
                trial.apply(hint)
                steps.append(hint.place)
            if reason and (best is None or len(steps) < len(best[2])):
                best = (cell, d, steps, reason)
    if not best:
        return None
    cell, d, steps, reason = best
    trail = " -> ".join(f"{name(c)}={v}" for c, v in steps)
    return Hint(
        "what-if contradiction",
        f"if {name(cell)}={d}: {trail}, and then {reason}",
        remove=[(cell, d)],
    )


# Tried in this order, simplest first. This is also a good learning order.
TECHNIQUES = [
    naked_single,
    hidden_single,
    pointing,
    claiming,
    naked_pair,
    hidden_pair,
    naked_triple,
    naked_quad,
    hidden_triple,
    hidden_quad,
    x_wing,
    finned_x_wing,
    two_string_kite,
    xy_wing,
    xyz_wing,
    w_wing,
    swordfish,
    finned_swordfish,
    simple_coloring,
    unique_rectangle_type_1,
    unique_rectangle_type_2,
    unique_rectangle_type_3,
    unique_rectangle_type_4,
    sue_de_coq,
    three_d_medusa,
    als_xz,
    alternating_inference_chain,
    cell_forcing_chain,
    what_if_contradiction,
]


def next_hint(b):
    """Return the simplest hint that applies, or None if stuck."""
    for technique in TECHNIQUES:
        hint = technique(b)
        if hint:
            return hint
    return None


# =============================================================================
# Brute force: only used to check the puzzle has one solution, and to warn if
# your notes have erased a correct digit. It is never used to give hints.
# =============================================================================


def brute_force(grid, limit=2):
    """Return up to limit solutions by trying digits and backing up."""
    grid = list(grid)
    solutions = []

    def search():
        if len(solutions) >= limit:
            return
        try:
            i = grid.index(0)
        except ValueError:
            solutions.append(grid[:])
            return
        for d in DIGITS:
            if all(grid[p] != d for p in PEERS[i]):
                grid[i] = d
                search()
                grid[i] = 0

    search()
    return solutions


# =============================================================================
# Command line
# =============================================================================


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
    parser.add_argument(
        "--solve", action="store_true", help="apply hints until solved or stuck"
    )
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
            print("Warning: your notes erase the correct digit from "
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
