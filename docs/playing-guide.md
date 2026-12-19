# How I play, and how to play faster

This guide has two parts:

1. **[Game review](#part-1-game-review)**: how I play now, in standard Sudoku terms, based on a
   screen recording of one Diabolical game. Footnotes point out places where I
   could have played faster.
2. **[Playbook](#part-2-playbook)**: a step-by-step method for solving with fewer taps and
   less time.

The terms used throughout are defined in the [glossary](#glossary) at the end.

## Part 1: Game review

### The game

The recording covers the first 4 minutes of a Diabolical puzzle, from the
start to the first position that needs an advanced technique.

![The starting position, with every single available at 0:00](images/opening-singles.png)

Blue: singles I placed in the first 34 seconds. Orange: r8c3 = 8, which waited 85 seconds. Red: r8c5 = 5, a naked single that waited until 2:46.

| Measure | Value |
| --- | --- |
| Givens | 24 |
| Placements before getting stuck | 36, all correct |
| Time to the stuck position | about 4:00 on the game clock |
| Time spent in notes mode | about 2:45, roughly two thirds of the game |
| Pencil marks written | about 200 |
| Number-button selections | about 130 |

Every move was read from the recording frame by frame and checked against the
solution. The counts of pencil marks and button selections are estimates,
because highlighting and animations make some frames hard to read. The
placement times are from the recording, which runs a few seconds ahead of the game clock.

### How I play now

**1. Reading the givens map.** Each number button has a small 3×3 icon showing
which boxes already contain that digit. I look for shapes in those icons that
force a placement. The "L-shape missing the corner" is the classic one. When a
digit is already in the other two boxes of a band *and* the other two boxes of
a stack, only one row and one column are left for it in the corner box. Where
that row and column cross is usually the only cell left. This is
**cross-hatching** (also called slicing and slotting).

My first placement was this pattern. At 0:03, the 6 was already in boxes 8 and
9 (the bottom band) and in boxes 1 and 4 (the left stack). That left box 7's 6
only one cell, r7c2.

**2. Starting with the most common digits.** I go first to the digits with the
most givens. In this game that was the 6, with five givens, and my first two
placements were 6s. This is standard advice: a digit with more givens has fewer
open places, so its hidden singles are easier to find.

**3. Cycling through the digits.** I select each number in turn and let the
app highlight it, then look for a box, row or column with only one place left.
That's **digit-first cross-hatching**, the search for **hidden singles**. I do
it mostly box by box[^lines].

**4. Writing notes digit by digit.** When the easy placements run out, I switch
to notes mode and mark, box by box, the places where a digit can only go in two
spots. Writing only these two-place marks is called **Snyder notation**. Two
places for one digit in a box is a **conjugate pair**, or **strong link**. It
isn't a hidden pair[^hiddenpair]. It cascades well because when one of the two
cells is filled or ruled out, the other is forced.

**5. Placing in bursts.** My placements came in bursts. Most often a long notes
phase ended with a run of quick placements:

| Game time | What happened |
| --- | --- |
| 0:00 to 0:34 | 6 placements (6s, 4s, 5s) |
| 0:34 to 1:12 | 38 seconds of notes, no placements[^gap1] |
| 1:12 to 1:25 | 7s and an 8 |
| 1:39 to 1:54 | burst of 8 placements: 9s, 6s, 4s, a 1 |
| 2:03 to 2:09 | a 4 and two 3s |
| 2:09 to 2:29 | 20 seconds, no placements |
| 2:29 to 2:47 | burst of 10 placements: 2s, 9, 1s, 7, 5s |
| 2:47 to 3:14 | 26 seconds, no placements |
| 3:14 to 3:20 | four 9s |
| 3:20 to 4:01 | 41 seconds of notes, no placements[^gap2] |
| 4:01 to 4:03 | a 7 and a 3, then stuck[^stuck] |

### What I could have done faster

**The whole game up to the stuck position needed no notes.** All 36 placements
were naked or hidden singles. Three passes through the digits, looking for
hidden singles in boxes, rows and columns, reach the same position with no
pencil marks at all: about 27 number selections and 36 cell taps. My game used
about 130 selections and about 200 pencil marks[^nonotes].

**Singles that waited a long time.** Each of these could have been placed at
least 20 seconds before I placed it:

| Cell | Digit | Why it's forced | Available from | Placed | Waited |
| --- | --- | --- | --- | --- | --- |
| r8c5 | 5 | naked single[^r8c5] | 0:00 | 2:46 | 166 s |
| r2c5 | 9 | hidden single, column 5 | 1:39 | 3:19 | 100 s |
| r6c2 | 9 | hidden single, column 2 | 0:03 | 1:39 | 96 s |
| r8c3 | 8 | hidden single, column 3[^r8c3] | 0:00 | 1:25 | 85 s |
| r5c3 | 1 | naked single | 1:16 | 2:38 | 83 s |
| r6c9 | 7 | hidden single, column 9 | 0:06 | 1:12 | 66 s |
| r5c1 | 7 | hidden single, row 5 | 1:46 | 2:39 | 53 s |
| r1c3 | 7 | hidden single, box 1 | 0:27 | 1:16 | 48 s |
| r7c5 | 7 | hidden single, column 5[^gap2] | 3:19 | 4:01 | 42 s |
| r7c8 | 9 | naked single | 2:38 | 3:14 | 36 s |
| r5c8 | 5 | hidden single, row 5 | 0:00 | 0:34 | 34 s |
| r3c1 | 5 | hidden single, column 1 | 0:00 | 0:32 | 32 s |
| r7c3 | 2 | hidden single, column 3 | 2:09 | 2:33 | 25 s |
| r9c2 | 4 | hidden single, column 2 | 1:39 | 2:03 | 23 s |
| r4c1 | 2 | hidden single, box 4 | 2:09 | 2:29 | 21 s |
| r1c8 | 4 | hidden single, column 8 | 0:00 | 0:20 | 20 s |

Two patterns stand out:

- **Rows and columns.** 11 of the 16 were hidden singles in a row or column,
  and only 2 were in a box. My box scanning is strong, but I don't scan lines
  as carefully[^lines].
- **Naked singles.** 3 were naked singles: cells with only one possible digit.
  Digit-first scanning can't see these, because no single digit looks special
  there. They need a different kind of look[^r8c5].

[^lines]: Hidden singles hide in rows and columns as often as in boxes. When a
    digit is highlighted, check each row and column that's missing it, not just
    each box. In this game, 11 of the 16 delayed placements were row or column
    singles.

[^hiddenpair]: A **hidden pair** is two *different* digits that can each only
    go in the same two cells of a unit, so those two cells must hold that pair.
    One digit with two places in a unit is a conjugate pair. When two of my
    Snyder marks land in the same two cells (say, the 3 and the 8 each fit only
    in r2c4 and r2c6), that *is* a hidden pair, and I can erase every other mark
    from those cells.

[^gap1]: During this gap, three hidden singles were waiting: r6c9 = 7 (column
    9), r8c3 = 8 (column 3) and r6c2 = 9 (column 2). There was also a naked
    single, r8c5 = 5. Any one of them would have ended the gap.

[^gap2]: For all 41 seconds, r7c5 = 7 was a hidden single in column 5, the
    only place left for 7 in that column. It ended the gap when I found it.

[^stuck]: The stuck position needs a finned X-wing on the 8s (rows 1 and 4,
    with the fin in r4c8). The same pattern can be seen as a skyscraper. This is
    the first point in the game where notes are actually needed.

[^nonotes]: Checked with `scripts/hint_solver.py` using only naked and hidden
    singles. Sweeping the digits from most to least givens (6, 8, 7, 5, 4, 9, 2, 3,
    1), three passes reach the stuck position. Pass 1 places 11 digits, pass
    2 places 17 and pass 3 places 8.

[^r8c5]: r8c5 was a naked single from the first second. Column 5 already had 1,
    4, 2 and 6, row 8 had 7, 6 and 3, and box 8 had 8, 2 and 9. That leaves only
    5. A quick way to catch these is to look where a crowded row meets a crowded
    column, and count what's missing.

[^r8c3]: At 0:27 I placed r2c3 = 4. That's only forced once r8c3 is 8: column
    3's 4 can only go in r2c3 or r8c3. So I probably knew r8c3 = 8 in my head,
    but didn't write it in until 1:25. Write a digit in as soon as you know it.
    That frees your memory and lets the app highlight it.

## Part 2: Playbook

The goal is to make every tap count. Place everything the singles give you
before writing a single note. Then write only the notes the next technique
needs.

### Before you start

- **Use digit-first entry.** Select a number, then tap every cell where it
  goes. Stay on that number until it's done, instead of switching back and
  forth.
- **Let the app highlight.** With a number selected, every row, column and box
  that already has it is visually blocked out. The cells that are left are
  your candidates.

### Phase 1: Sweep the singles (no notes)

Repeat this sweep until a full pass places nothing:

1. **Order the digits by how many are placed**, most first. Use the button
   icons to judge this at a glance. Digits with 6 to 8 placed are almost
   always the fastest.
2. **For each digit:**
   1. **Boxes:** for each box missing the digit, see if only one cell is left.
      Look for the L-shape: the digit is in both other boxes of the band and
      both other boxes of the stack.
   2. **Rows and columns:** for each row and column missing the digit, see if
      only one cell is left. Don't skip this step: lines hide singles as often
      as boxes do.
   3. **Follow the digit:** when you place one, look at the box, row and
      column it just blocked. They often create the next single for the same
      digit straight away.
3. **Full houses and naked singles**, once per pass:
   - Any row, column or box with only one empty cell gets its missing digit.
   - Glance at cells where a crowded row meets a crowded column or box. If 8
     different digits are visible around a cell, the 9th goes there.
4. **Write it the moment you see it.** Don't hold placements in your head.

**Stop rule:** a pass through all nine digits that places nothing means the
singles are done. Only then go to Phase 2.

### Phase 2: Targeted notes

Notes are expensive: each mark is a tap, and every mark is something to keep
up to date. Write the fewest that will help.

1. **Snyder notation first.** For each digit, mark it only in boxes where it
   has exactly two places. Two cells per box, at most. This is fast and catches
   most of the patterns you need:
   - **Pointing:** if both marks are in one row or column, the digit is ruled
     out from the rest of that line.
   - **Hidden pairs:** if two different digits share the same two cells, those
     cells hold only that pair.
   - **X-wings and skyscrapers:** these are built from two-place marks.
2. **Full notes only where needed.** When Snyder marks run dry, fill in all the
   candidates for the busiest area: a box or band with few empty cells. Two-
   and three-candidate cells there are what wings and chains are made of.
3. **Stay in notes mode while noting.** Write every mark for one digit, then
   the next digit. Switching between notes and placing for each cell doubles
   the taps.
4. **Go back to Phase 1 after every placement.** One new digit can open a
   cascade of singles. Check the placed digit's box, row and column first.

### Phase 3: Advanced techniques, in order

When Phase 2 stalls, look for these in this order. Each one is in
`scripts/hint_solver.py`, which explains how to spot it.

| Order | Technique | What to look for |
| --- | --- | --- |
| 1 | Pointing and claiming | A digit's places in a box all on one line, or a line's places all in one box |
| 2 | Naked and hidden pairs | Two cells with the same two candidates, or two digits sharing the same two cells |
| 3 | X-wing and finned X-wing | Two rows with a digit in the same two columns; a fin is an extra place in one box |
| 4 | Skyscraper and 2-string kite | Two conjugate pairs for one digit, joined at one end |
| 5 | XY-wing and W-wing | Cells with two candidates that link up |
| 6 | Unique rectangle | Three corners of a rectangle with the same two candidates |
| 7 | Colouring and Medusa | Following strong links in two colours until two of the same colour clash |
| 8 | Chains | A short "if this, then that" run, ideally fewer than 8 steps |

### Habits that save the most time

1. **Sweep lines, not just boxes.** In this game, 11 of the 16 delayed
   placements were row or column singles.
2. **No notes until the singles are done.** In this game, that would have saved
   about 200 taps and much of the time spent in notes mode.
3. **One number at a time.** Fewer button switches, and the highlight keeps
   doing the work for you.
4. **Look at crowded crossings.** That's where naked singles hide.
5. **After stalling for 20 seconds, change how you look.** If you've been
   scanning boxes, scan rows and columns. If you've been scanning digits, scan
   cells.

### Drills

- **Line sweep:** pick a digit and, with it highlighted, check only rows and
  columns. Time how long one full pass of all nine digits takes.
- **Crowded crossings:** at the start of a puzzle, find every cell where 7 or
  more digits are already visible in its row, column and box. Count the
  missing digits.
- **No-notes start:** play the first phase of every puzzle without notes until
  a full pass places nothing. See how far you get.
- **Snyder only:** in the next puzzle, write only two-place marks. Note how
  often that's enough to finish.

## Glossary

| Term | Meaning |
| --- | --- |
| Cell | One of the 81 squares, named rXcY (row X, column Y, counted from the top left) |
| Given | A digit printed in the puzzle at the start |
| Unit | A row, column or box: each must hold 1 to 9 once |
| Band | Three boxes side by side (rows 1 to 3, 4 to 6 or 7 to 9) |
| Stack | Three boxes stacked vertically (columns 1 to 3, 4 to 6 or 7 to 9) |
| Candidate | A digit that could still go in a cell: a pencil mark |
| Cross-hatching | Scanning a digit's rows and columns to find where it can go in a box |
| Hidden single | A digit with only one place left in a unit |
| Naked single | A cell with only one possible digit left |
| Full house | The last empty cell in a unit |
| Conjugate pair (strong link) | A digit with exactly two places in a unit: if one isn't it, the other is |
| Snyder notation | Writing a digit's pencil marks only where it has two places in a box |
| Pointing / claiming | A digit confined to where a box and a line overlap, ruling it out from the rest |
| Hidden pair | Two digits that both fit only in the same two cells of a unit |
| Naked pair | Two cells in a unit with the same two candidates |
| Fin | An extra place that stops a pattern from being clean (see finned X-wing) |
