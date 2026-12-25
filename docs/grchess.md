# `grchess` — GordonChess

> A full-screen C chess game for the shell, run as `run grchess`. It is a port of
> the public-domain `cc65-Chess` engine to the GordonOS custom-glyph text layer,
> with keyboard and Commodore 1351 mouse play, four AI levels, undo/redo and
> fixed-cell piece glyphs — no `gfx.lib`, no `stdio.lib`.

| | |
|---|---|
| **Binary** | `grchess.tsk` — relocatable C task (`kind: tsk`), no arguments |
| **Start** | `run grchess` |
| **Input** | keyboard; Commodore 1351 mouse on control port 2 (`mouse 1351`) |
| **Display** | its own 40 × 25 hires bitmap surface; board, labels, menus and log use the cell-glyph layer |
| **Files** | `grchess.ovl` (three REU overlays); `pointer.spr` (the two-sprite pointer) |
| **Libraries** | `sprite.lib` (eager, 1 page) + `mouse.lib` (eager, 1 page) + `overlay.lib` (lazy, 5 pages) |
| **Footprint** | 108 code + `sprite.lib` 1 + `mouse.lib` 1 + `overlay.lib` 5 = **115 of the pool's 115 pages** (zero margin, accepted with the budget gate's warning) |
| **Source** | `src/c/grchess/` — C port with three overlay sources and a small resident platform file |

**Provenance and licence.** The portable engine files (`board`, `cpu`, `engine`, `eval`,
`frontend`, `globals`, `human`, `main`, `search`, `types`, `undo`, `plat.h`) and the C64
piece-glyph data (`pieces.c`/`pieces.h`) come from the public-domain `cc65-Chess` project,
originally written by **Stefan Wessels** (2014 C64 work) and reworked upstream in 2026:
<https://github.com/StewBC/cc65-Chess>, commit `6568d72f73cff8a3f30964bcf173f361705bfb73`.
Upstream is released under the **Unlicense**; the full text is in
`src/c/grchess/LICENSE`, the provenance note is `src/c/grchess/UPSTREAM.md`, and the
acknowledgement is in [`NOTICE`](../NOTICE). The GordonOS platform layer (`platGordon.c`, the overlay sources,
`gosshim.s`, the manifest entry and build wiring) is GordonOS's own.

![the GordonChess main menu with the 1351 pointer over the board](img/grchess-menu.png)

![a game in progress: 1.e4 e5, with the move log and the 1351 pointer](img/grchess-play.png)

---

## How to use it

### Starting it

```
run grchess
```

It takes **no arguments**. The welcome screen says **GordonChess**, credits
`cc65 Chess` and Stefan Wessels, and waits for a key or mouse click. The main menu
then offers:

| Item | Does |
|---|---|
| **1 Human player** | asks for **Play White** or **Play Black**, then a skill level |
| **2 Human players** | both sides are played at the keyboard/mouse; no skill menu |
| **Both players AI** | the engine plays both sides; asks for a skill level |
| **Quit Game** | asks **Absolutely!** / **Not so much**; confirming exits first time |
| **Resume Game** | shown while a game is in progress; returns straight to the board without asking for a skill level again |

`RUN/STOP`, the **right mouse button** or `M` opens the same menu during play. Selecting
**Resume Game** after interrupting the computer continues the interrupted turn — the AI
picks its search up again rather than treating its own side as a human turn.

### Controls

| Key / mouse | Does |
|---|---|
| **cursor keys** | move the board cursor (CRSR down/up/left/right; the shifted cursor keys are the other pair on a C64) |
| **RETURN** / **left click** | select a piece, move to a highlighted square, play a move, or confirm a menu item |
| **RUN/STOP** / **right click** | back out of a menu; deselect a piece; otherwise open the menu; while the AI is thinking it interrupts the search and opens the menu |
| **`M`** | open the menu |
| **`A`** | show the attackers of the cursor square for the side to move |
| **`D`** | show the defenders of the cursor square |
| **`B`** | toggle the attack/defence board overlay |
| **`U`** / **`R`** | undo / redo (128-move ring) |
| **mouse movement** | moves the pointer sprite; in a menu, moving over a row hovers the selection; left click chooses it |

The mouse pointer is the two-sprite arrow from `pointer.spr` (a filled body and an
outline), positioned in screen pixels from the 1351's signed deltas. The mouse is read
once per displayed frame while a human is waiting and on every search node while the AI
thinks — the frame check keeps the hardware read to 50 Hz without turning the pointer
into a sequence of jumps. Left-click selects/moves; right-click is the STOP key. Keyboard
play works with the mouse absent or unplugged.

Menus use the cursor keys (up/down move the `>` marker), RETURN selects and
RUN/STOP/right-click goes back. A tiny scrolling credit line under the menu cycles the
attribution message at 20 displayed frames per character. When a pawn reaches the far
rank, a **Promotion** menu offers Queen (default), Rook, Bishop or Knight.

### Game rules and the log

The board starts in the standard position. White moves first; legal moves are checked by
the engine, including castling, en passant, promotion, check, checkmate, stalemate and
draw/repetition handling. The move log occupies the right-hand column (rows 21-22 show
the latest entries, newest at the bottom); the side to move is shown top right. There is
no saved game and no hi-score file: a new game starts from the initial position and
resets the undo ring.

Undo/redo stores **128 entries** in the task's 4 KB REU workspace (8 bytes per entry).
Against a human opponent one entry is one move; against the AI an undo/redo steps both
the AI reply and the human move (two plies) as one action, so the position returns to the
human's turn.

### AI levels

| Menu level | Search depth cap | Node budget per move | Notes |
|---|---:|---:|---|
| **Very Easy** | 3 | 400 | beats a bare king; ~11 s/move on a stock C64 |
| **Easy** | 4 | 1,200 | ~40 s/move on a stock C64 |
| **Harder** | 5 | 18,000 | for accelerated emulators / C64 Ultimate |
| **Very Hard** | 6 | 65,000 | the full level; longest think times |

The search is iterative-deepening alpha-beta with quiescence and move ordering; its
opening moves come from a small opening table, and tie-breaking is seeded once per game
from the frame counter/random source. The budget is a **node ceiling** (the search stops
early if the user interrupts), not a wall-clock limit. **Very Easy** is the level
exercised end-to-end in the automated py65 suite; deeper levels share the same code and
stack capacity, with progressively longer searches.

While the AI is thinking the message area shows `Think`; `RUN/STOP`, the right mouse
button or `M` interrupts the search and opens the menu, where **Resume Game** continues
the same side's search. **Quit Game** with confirmation exits immediately on the first
attempt, whether or not a game is being played.

---

## How it works

### Display: glyph cells instead of `gfx.lib`

GordonOS's display is all bitmap, and the kernel already blits 8 × 8 glyph cells through
`kPrintGlyphAt` and `kPrintCharAt`. GordonChess uses that layer directly:

- The 8 × 8 board is **8 files × 8 ranks**, each square a **4 × 3 cell block**, so the
  board occupies columns 4-35 and rows 2-23 of the 40 × 25 surface; row 0 carries the
  A-H file labels and column 0 the rank labels.
- Every square cell is an 8-byte glyph handed to `kPrintGlyphAt`. The piece art is the
  deduplicated 84-glyph table in `pieces.c` (816 bytes including the 144-byte index
  table); the square background is black/white by the square parity, with edge/highlight
  colouring through `kSetTextColor`.
- Menus, side labels, messages and the move log use `kPrintCharAt` screen codes and the
  same cell layer. `kClearScreen`/`kDisableCursor` prepare the surface.

There is **no `gfx.lib` dependency** and no hires bitmap drawing loop: the task never
plots a pixel itself. The cell-glyph layer also keeps the code small enough to fit the
pool once the UI is split into overlays.

### Overlays, memory and REU storage

`grchess` has **three REU overlays** in `grchess.ovl`, loaded through `overlay.lib` into
one 2,304-byte window:

| Overlay | Holds |
|---|---|
| 0 — board | board/square drawing, labels, highlights, messages, move log |
| 1 — menu | welcome screen and the scrolling main/sub-menu |
| 2 — board logic | `board_Init`, legal moves, attack queries, move application, move lookup |

The resident part (`platGordon.c`, `cpu.c`, engine/eval/search, `undo.c`) holds input,
the pointer, the wrapper stubs and the chess search. The normal C instance stack is
`dataSize: 255` (the header maximum) and was measured at **224/255 bytes** during a Very
Easy search, so the search runs on a **1 KB alternate C stack** taken from the idle tail
of the 2,304-byte overlay window (`gos_ov_window + 1280 .. 2303`). A tiny assembly entry,
`_grRunSearchOnAltStack` in `gosshim.s`, saves `c_sp`, switches to it, calls
`grSearchBody` and restores the original stack. The overlay bytes that the stack
overwrites are first saved to the task's **REU workspace at offset 2048** (1,024 bytes)
and restored afterwards with `kReuFromC64`/`kReuToC64`, so the loaded overlay stays
intact; the undo ring lives at workspace offset 0 (128 × 8 = 1,024 bytes). Using the REU
this way works because the REU is DMA-backed and cannot serve as a directly addressable
CPU stack — the alternate stack stays in main RAM and the REU preserves the overlay
image across the switch.

The task links only `sprite.lib`, `mouse.lib` and `overlay.lib`. A local `_gos_sys` and
`grSpriteSheet` in `gosshim.s` replace the shared `stdio.lib` wrappers, and the task
carries no `stdio.lib` bit. Build flags in `tools/tasks.json` are the size-oriented
`whole-program`, `gos-stack-opt`, `gos-peephole` and `codesize-100` set. The final
footprint is **115 of 115 pool pages** (108 code + 7 library pages), which the budget
gate reports as exactly full.

### The engine

The portable engine is the upstream cc65-Chess code: a 0x88 board representation with
ray-cast attack queries, incremental evaluation/phase/endgame terms, Zobrist hashing for
repetition, alpha-beta search with quiescence, move ordering (captures, killers, history
when enabled) and iterative deepening. The GordonOS changes are deliberately the platform
seam: `PLAT_CURSOR_JUMP` in `types.h` maps the mouse pointer to the board cursor, and
`plat.h` is implemented by `platGordon.c`. The opening tables and search tuning are the
upstream engine's own.

### Tests and build

`tests/py65/grchess.py` runs the built `grchess.tsk` under py65 with traps for the text
layer, pointer sprites, mouse, keyboard and REU workspace DMA, and covers the custom-glyph
board, a keyboard two-human game (`E2-E4`, `E7-E5`), mouse drag `E2-E4`, pointer sprite
positions, menu hover, right-click menu, first-attempt Quit, the REU undo ring, a Very
Easy AI reply (`D7-D5`) and escaping/resuming during the AI's turn. The REU image is
rebuilt by `tools/build-reu.ps1` with `grchess.tsk` and `grchess.ovl` included.
