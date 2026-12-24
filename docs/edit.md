# `edit` — the full-screen text editor

> A 25×40 text editor for the REU filesystem, run from the shell as
> `run edit <file>`. It takes a screen of its own, grows a document on demand, and
> saves back to the same name.

| | |
|---|---|
| **Binary** | `edit.tsk` — relocatable, `KF_TAKES_ARGS \| KF_RE_RUNNABLE \| KF_NOT_EVICTABLE` |
| **Start** | `run edit <file>` (opens or creates it) · `run edit` prints a usage line on the shell's screen and exits |
| **Screen** | its own hires surface: rows 0-23 are the document window, row 24 is a reverse-video status bar |
| **Libraries** | `fsread.lib` + `fswrite.lib` (the REU FS holds the files and the editor's working files) |
| **Document** | up to **4,096 lines × 40 columns** and a **65,535-byte** saved file; CR+NUL screen-code text or plain ASCII LF text, filenames of 1-11 characters |
| **Undo** | STOP+U / STOP+R: every change can be undone and redone, a run of typing or a paste as one step |
| **Footprint** | 53 code + `fsread.lib` 2 + `fswrite.lib` 8 + `string.lib` 5 + `screen.lib` 1 (all four lazy) + a 9-page store block = **78 of the pool's 115 pages**, margin 37 |
| **Source** | `src/tasks/dynamic/edit.inc`, wrapped by `edit.asm`, with `edit-store.inc` |

![the editor with a document open](img/edit.png)

The editor is also the OS's best working example of a **long-lived task that keeps a
large document in the REU**: read it alongside the tutorial's §5-§7 and §12 if you want
to see working files, a record cache, a partial redraw and a modal prompt used for real.

---

## How to use it

### Starting it

```
run edit notes          ← opens notes if it is there, else starts blank
run edit notes ascii    ← new notes files start in ASCII mode (an existing file keeps its detected format)
run edit                ← no name: usage line on the shell's screen, then exit
```

`run edit` with no argument does **not** take a screen: it shares the shell's, prints
`? edit <filename>`, and exits. (It draws that line cell by cell with `kPrintCharAt`
rather than `kPrintString`, because `run` does not wait for the task — the shell's prompt
races the cursor, and a string printed at the cursor would start mid-line and wrap.)

A file that exists is **loaded**; a file that is not there is a blank document under that
name, saved to that name when you ask. Names are the filesystem's: 1-11 characters, no
directories.

### The screen

```
row  0 ┐
  ...  │  the document window — lines winTop .. winTop+23, up to 40 columns
row 23 ┘
row 24  notes      l:12   c:7    INS  1234   s(w) sa
        └─ 0-10 ──┘└─ 11-21 ──┘  └23-25┘└27-31┘└33-39┘
```

Row 24 is the status bar, in reverse video, in five fields:

| Columns | Shows |
|---|---|
| 0-10 | the filename, space-padded — `loading...` while the file is still being read, so a long load is not mistaken for a short document |
| 11-21 | `l:NNNN c:NN` — the cursor's line and column, taken from the **document state**, not from the kernel cursor |
| 23-25 | `INS` / `OVR` |
| 27-31 | **the size the file will be** — characters plus one line terminator per line (CR+NUL or ASCII LF), less the trailing blank lines the save stops before |
| 33-39 | a short hint |

Each field is rewritten in full — and space-padded — rather than cleared first: a clear
pass on a reverse-video bar is a solid block, which is exactly what a flashing cursor move
would look like. Prompts and messages are written over **cols 12-39**, so the filename
stays visible while you answer; the position field comes back on the next cursor move,
because it is derived from the document rather than remembered from what was on the screen.

### The keys

| Key | Does |
|---|---|
| any printable key | inserts at the cursor (or overwrites, in OVR) |
| **RETURN** | splits the line at the cursor |
| **DEL** | erases the character to the left |
| **← → ↑ ↓** | move; ↑/↓ keep a *preferred column*, so a short line does not pull the cursor left permanently |
| **HOME** | column 0 |
| **INST** | toggles insert ⇄ overwrite |
| **STOP** | the command prefix: **STOP alone shows the command list**; STOP again, or any other key, cancels it |

The STOP commands:

| Command | Does |
|---|---|
| **STOP+S** | save to the current name — **an empty document deletes the file** |
| **STOP+W** | write as: prompts for a name on the status bar and refuses one that already exists |
| **STOP+X** | save, then exit |
| **STOP+Q** | quit — asks first if the document has been modified |
| **STOP+C** | clear the document (asks for confirmation: press `C` again) and keeps the filename |
| **STOP+M** | mark mode on/off |
| **STOP+Y** | copy the selection to the clipboard |
| **STOP+K** | cut the selection |
| **STOP+P** | paste the clipboard at the cursor (insert semantics) |
| **STOP+U** | undo the last change — `no undo` when there is nothing left to undo |
| **STOP+R** | redo the last undone change — `no redo` when there is nothing to redo |

STOP+U and STOP+R are not in the command list STOP shows.

**Prolog programs.** The shifted keys Prolog uses for `_`, `\`, `|`, `{`, `}` and `@`
(SHIFT + `-`, `=`, `+`, `*`, up-arrow and `@`) are printable keys here too: the editor
stores their codes as typed, and Prolog reads a saved `.pl` file with them. A `.pl`
file opens in `prolog.fnt`, so they show as those characters (see *Fonts* below); the
table is in [prolog.md](prolog.md#the-keyboard-and-the-font).

### Fonts

When the document's name has an extension that `fonts.map` lists, the editor installs
that font while it runs and puts the previous one back when you quit. `fonts.map` is a
hidden, read-only file the image ships with — `dir /h` lists it — made from the build
tree's `charsets/fonts.map` when the image is built. One line per extension:

```
pl prolog
```

That line is the only one today: a `.pl` file opens in `prolog.fnt`. The font is the
machine's, so the shell's screen shows it too while the editor runs (`prolog.fnt` differs
from the OS font only in five codes). An editor stopped with `kill` leaves its font set;
`setfont gordon` puts the OS font back. A new language's font is one more line in
`charsets/fonts.map` (the machine reads the first 96 bytes, about a dozen lines).

**F1/F3/F5/F7** switch the display back to the shell while the editor keeps running —
that is what its display-ownership test is for (below). `kill <id>` is the way to get rid
of it for good; take the id from `ps`.

### Mark mode and the clipboard

STOP+M anchors a selection at the cursor. The cursor keys then extend it, and the
selected characters are drawn in reverse video. With a selection, STOP+Y copies it and
STOP+K cuts it; STOP+P pastes it at the cursor (insert semantics). The clipboard is a
hidden working file in the REU, holding lines separated by CR+NUL exactly as the file
does, so it survives every edit you make after the copy and can hold the whole document;
a new copy replaces the old one, and the file is deleted when the editor exits.

When a cut or a paste carries the cursor out of the window, the window moves to it and is
redrawn whole; a cursor move of one line scrolls one row.

**Both stop at 64 KB.** A selection can hold at most 65,535 bytes, which is the most the
clipboard holds; in mark mode a cursor move that would make it bigger is refused, and the
cursor stays where it is. A paste that would take the saved file past 65,535 bytes is
refused **whole**: the status bar says `too big` and the document does not change. Most such
pastes are caught before anything is inserted, because the clipboard's size is the size it
adds. One that only goes over partway — pasted text that wraps a full line onto a new one
costs the new line's terminator as well (CR+NUL, or LF for ASCII) — is taken back through the undo history. When there is
no undo history to take it back with (the filesystem had no room for it, or the paste was
too big for it), what fitted stays, and the bar says `truncated`.

### Undo and redo

**STOP+U** undoes the last change and **STOP+R** redoes it. Each undo puts the cursor back
where it was before the change; each redo puts it where it was after. A step is:

- **a run of typing** — consecutive characters, in insert or overwrite mode, even when the
  run wraps onto the next line;
- **a run of backspaces**, including the joins at column 0 and the cascade;
- **one RETURN**;
- **one paste** or **one cut**, however large.

Any other key ends a run: a cursor key, INST, HOME, STOP. A copy changes nothing and is not
a step, and the clipboard is not part of the history: undoing a cut does not put back the
clipboard that was there before it. A change made after an undo discards what could have been
redone.

The history goes back about 32 KB of changes, which is several hundred typing runs. When the
next change does not fit, the history starts again from that change, and the older steps can
no longer be undone. **Clear** (STOP+C) starts a new document, so it empties the history and
cannot be undone. An undo or a redo marks the document modified, even when it returns the
document to what was last saved, and it can reach back past a save.

### Files, and what a save does about failure

The editor reads both text formats used in the image. A screen-coded file (CR+NUL line
endings, lowercase letters as screen codes `$01-$1A`, as `boot.bat` and Prolog `.pl` files
use) stays screen-coded. A plain ASCII file (printable ASCII with LF line endings, as
`shell.cfg`, `path.cfg` and `manual.txt` use) is converted to screen codes for editing
and saved back as ASCII with LF line endings; the format is detected from the loaded
bytes, not the extension, and is kept with the document across writes-as. The status
bar's size field counts the actual terminator for the detected format.

A screen-coded save uses CR+NUL line endings: a CR starts a new line, a NUL terminates
the file. An ASCII save uses LF per line. **A save cannot lose the previous file.** The editor measures the new image
first; if it fits the existing file it rewrites in place and NUL-fills the tail; if the
document has *outgrown* the file it writes a temporary name, renames the old file aside,
swaps the temporary into place, and only then drops the backup. A failure leaves the old
file intact and the editor bound to it, with the reason on the status bar.

Saving an empty document deletes the file, which is the only way the editor removes one.

---

## How it works

### The document model — fixed records in the REU

A line is a fixed **41-byte record**: `record[0]` is the length (0-40) and `record[1..40]`
are the screen codes. The records do not live in C64 memory. They are kept in **hidden
working files** in the REU filesystem, named `ed` + the task slot in hex + a tag, and
deleted when the editor exits:

| Working file | Holds | Size |
|---|---|---|
| `ed<slot>i` | the **line index**: a 2-byte record number per line | 8,192 bytes (4,096 lines) |
| `ed<slot>0` .. `ed<slot>3` | the records, 1,024 to a file, made as the document grows | 41,984 bytes each |
| `ed<slot>c` | the clipboard, made on the first copy and grown in 1 KB steps | up to 65,535 bytes |
| `ed<slot>u`, `ed<slot>r` | the undo and the redo history | 32,768 bytes each |

The **line index** is a gap buffer: lines before the gap sit at their own position and
lines after it at the far end, so inserting or deleting a line where the last change
happened moves nothing, and the gap only travels (through a 256-byte buffer) when you
edit somewhere else. A deleted line's record goes on a free list and is reused by the
next new line. Loading, pasting and cutting all work at one place in the document, which
is what keeps a 4,000-line paste from shifting the index 4,000 times.

The editing code works on records in C64 memory, through a **32-record cache** in one
9-page `kMalloc` block (with its tags and two transfer buffers). Asking for a line hands
back a pointer to its cached record; a changed record is written back to the REU when its
slot is reused, and the four records handed out most recently are never the ones reused,
so a routine can hold the pointers it just asked for. `compact` refuses to run while the
editor is alive, so the working files cannot move, and the cache reads and writes them
with direct REU transfers, each split at the 64 KB bank boundary.

**Limits.** A document stops growing at **4,096 lines** or when the file it would save to
passes **65,535 bytes** (the filesystem's largest file); a key, a RETURN or a paste that
would go past either is refused, as a full document was before. A character typed into a
full line pushes the line's last character down to the next line with room; when every
line below is full and no new line fits, the key is refused and the cursor stays. When the
filesystem has no room for the next record file, the line is refused the same way. At *startup* the editor
needs its block and the index file; if either is refused it reports `no space`, waits for
a key and exits — which hands the display over and releases the surface. The two history
files are made at startup too, but a filesystem with no room for them only costs the undo:
the editor runs without it.

The editor's own pool footprint — its code plus that one block — is the same whatever
the size of the document.

Because the document is unsaved work, `edit` is **`KF_NOT_EVICTABLE`**: `dlEvict` never
swaps it out (see `dynamic-libraries.md`). The consequence is worth
knowing: if every resident task is pinned, a load that needs the pool fails with
`? no space in pool` rather than evicting one of them.

### The undo history

Every change reaches the document through three calls of the store: `edRecAddr` (a record
the caller is about to write), `edInsLine` and `edDelLine`. While the editor handles an
editing key, those calls log to the **undo stack**, a working file:

| Entry | Logged by | Size |
|---|---|---|
| `IMG` — a line's 41-byte image before the step first wrote it | `edRecAddr` | 44 bytes |
| `INS` — a line the step inserted | `edInsLine` | 3 bytes |
| `DEL` — a line the step deleted, with its image | `edDelLine` | 44 bytes |
| `ACT` — the step's header: the cursor line and column and the size before it | the first entry of a step | 6 bytes |

Every entry ends in its line number and its kind, so a stack is read backwards from its top.
A set of the lines already imaged in the step — four ranges of lines — keeps a typing run to
one image per line, and a cascade through many full lines to one image of each; the ranges
follow the line numbers through inserts and deletes, and a line the step inserted needs no
image, because undoing the step deletes it. The header is written with the step's first
entry, so a key that changes nothing leaves no step behind, and that first entry is also
what empties the redo stack.

**Undo** replays the newest step backwards: an `IMG` writes the image back, an `INS`
deletes the line, a `DEL` inserts the line and writes its image, and the header restores the
cursor and the size. The replay goes through the same three calls, and their log goes to the
**redo stack**, so it is exactly what a redo replays; a redo is the same routine with the two
stacks swapped. The replay skips the size check of `edInsLine`, because it only passes
through states the document has had, and the line calls keep the line count exact.

The logging costs a load and a branch per record call while no key is being handled, and
editing reaches the REU only at the step's first touch of each line. Loading, saving,
drawing and copying never log.

### Editing at a full line

The interesting case is typing on a **full** (40-column) line, because there is nowhere
for the character to go: the character lands at the cursor and the line's **last**
character cascades to the line below — and when the cursor is in the last column, the
cursor follows the cascade down. At the last column of a *not-full* line the character
simply appends and the cursor wraps to a fresh line. DEL is the mirror image, with a
cascade of its own so a backspace at the start of a line pulls the previous line's tail
down.

### The window, the redraw and the display

Rows 0-23 are a window over `winTop..winTop+23`; scrolling moves `winTop` and the window
is redrawn, so the editor never moves the document in memory to scroll.

Drawing is deliberately **not** the char shadow: the body is blitted with `kBlitChar`
(the status bar with `kBlitCharRev`), and the cursor is the kernel's own, positioned with
`kSetCursor` and refreshed with `kBlinkReset`. Two rules make it survivable on a
multitasking machine:

- **A row-24 write starts at a frame edge** (the status bar is gated on `frameCount`), so
  the bar cannot be caught half-drawn by the raster.
- **Nothing is drawn unless this task's surface is displayed** — the check is
  `kSurfDisplayed`. An F-key that shows the shell instead does not make the editor draw
  into somebody else's screen; it marks the window dirty and redraws when it is shown
  again. That is why the editor keeps running on a screen you are not looking at.

### The modal STOP protocol

STOP switches the editor into a small modal state machine (edit / command / confirm-quit
/ name-input / confirm-clear). While a STOP prompt is up the editor **parks its blinking
cursor** and restores it when editing resumes — otherwise the kernel would blink the text
cursor in the middle of a prompt. Any task that reuses its screen for modal UI should
follow the same rule.

### Directories and saving

`run edit <file>` takes a bare filename of 1-11 characters (no `/`; the name is
cut at the first space or 11 characters). Loading uses `kReuOpen`, the resident
flat unique-name lookup: it returns the first live non-directory entry matching
the name in directory slot order and does not consult the cwd or `path.cfg`.
The v1 filesystem refuses duplicate basenames globally, so normally there is
exactly one match; in a hand-built image with duplicates, the first slot match
is the one loaded.

Where a save goes depends on the path chosen:

- **In place** (`STOP+S` or `STOP+X` when the new image is no larger than the
  file's current size) writes through the existing record, so the file stays in
  the same folder, slot and offset.
- **Growing save** (the image is larger than the old file) creates a temporary
  `ed<slot>n` in the **task cwd** (`taskCwdLo/Hi`, the shell's cwd when `edit`
  was started; it patches the new entry's parent to that directory), renames the
  old entry to a backup in its own folder, renames the temporary into the
  document name (keeping the temporary's cwd parent), and deletes the backup. Run
  `edit` from the same folder as the document and the file stays there; run it
  from another folder (including root) and the grown file lands in that task cwd
  instead.
- **Write-as (`STOP+W`)** checks that the new name is free and creates it in the
  task cwd; the original file stays where it is, so the two names hold separate
  copies.
- **Saving an empty document** deletes the bound file wherever it lives.

**Tip:** `cd` to the folder holding the file before `run edit <file>` so a
growing save or write-as lands back in the same folder instead of the folder the
shell was in when `edit` started. (BASIC's `/basic` rule is separate — see
[gordonbasic.md](gordonbasic.md).) The editor's hidden working files stay at
the filesystem root whatever the cwd.

### Loading

`kReuOpen` gives the record, then the file is streamed in through a **128-byte window**
(`kReuReadAt`), so the code image holds no buffer for the document. The parser treats a
CR followed by a NUL as a line break, a CR followed by anything else as the C64's RETURN
glyph shown literally, and a NUL as a skip. Lines longer than 40 columns are
**hard-wrapped**, and reading stops at 4,096 lines, at a document whose saved file would
pass 65,535 bytes, or when the filesystem has no room for the next record file — the file
is not rejected, so the rest is left unread, and the status line says `truncated` when
that happens (a save then writes the truncated document, which is what the warning is
there to prevent you doing by accident).

---

## Limits

- **4,096 lines × 40 columns, and a 65,535-byte file.** Larger files load truncated and
  the status line reports `truncated`; saving writes what is loaded, so that warning is
  the only thing that says the tail is not there.
- **Speed scales with the document.** A 63 KB, 2,300-line file takes about 30 seconds to
  load and about 20 to save on a C64; typing, moving and scrolling cost the same at any
  size, and inserting or deleting a line far from the last change costs up to about
  20 ms while the index gap moves.
- **Working files.** Each running editor keeps up to about 300 KB of hidden files in the
  REU filesystem while it runs (`dir /h` lists them). They are deleted when the editor
  exits; a deleted file's space comes back when `compact` runs. An editor stopped with
  `kill` leaves its files behind, and the next editor in the same task slot reuses them.
- **One document per instance, but several instances are allowed** (`KF_RE_RUNNABLE`):
  two `run edit` invocations are two independent editors with their own documents,
  cursors and clipboards.
- **No search, no filename completion, no directory listing** — the name is a filesystem
  name of 1-11 characters, and `dir` at the shell is how you list them. Browsing and
  creating in folders is done from the shell (`cd`, `dir`, `rename`, etc.); `edit`
  itself takes a bare name. Note the save destination rules under **Directories and
  saving**: a growing save or write-as lands in the task cwd, so start `edit` from the
  file's folder to keep it there.
- Pinned against eviction, which is what keeps unsaved work safe but also what can make a
  later load report `? no space in pool`.
- **A copy can be refused only by the filesystem.** The clipboard is a working file sized
  to the largest copy so far, so a copy reports `no space` only when the filesystem cannot
  give it room — the copy fails, the document is untouched and the clipboard is empty. A selection cannot grow past
  65,535 bytes, the clipboard's limit: the cursor stops.
- **A paste that does not fit is refused whole** with `too big`. Only when the undo history
  cannot take back a paste that failed partway does part of it stay (`truncated`).
- **Undo goes back about 32 KB of changes.** A step bigger than that — a paste of more than
  about 650 lines, or a typing run on a document of hundreds of consecutive full lines, which
  cascades through all of them — cannot be undone, and the history starts again after it.
  Clear cannot be undone. The clipboard is outside the history.

---

## See also

- `quick-start.md` — `run edit` as a shell command, and `type` for reading a file back
- `dynamic-libraries.md` — eviction, `libMask` and what `KF_NOT_EVICTABLE` costs
- `lib-filesys.md` — the calls a load and a save are built on
- [gordonbasic.md](gordonbasic.md) — the other full-screen application in the image
- [prolog.md](prolog.md) — the keys and the font for editing Prolog programs
