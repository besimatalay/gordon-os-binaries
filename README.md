# GordonOS - Binaries

> Preemptive multitasking kernel for the Commodore 64 with REU — **v1.2pr** (preview)

![GordonOS booting, banner and shell prompt](docs/img/boot.png)

*A fresh boot: the banner, `gordonOS v1.2pr`, and the shell's first prompt.*

Prebuilt binaries for **GordonOS**, a preemptive multitasking operating
system kernel for the Commodore 64 with a RAM Expansion Unit (REU). This
repository contains only the binaries needed to *run* GordonOS - source code
is not included here.

### What it is for

The kernel owns the machine, and tasks are expected — and in several places enforced — to
use its interfaces: raster effects go through a frame hook and the kernel's raster splits;
sprite multiplexing is a library; sprites are a shadow that the per-frame commit publishes,
so nothing has to poke `$D000-$D02E` and nothing can tear; graphics and text use the kernel
and its libraries.

The OS's subsystems — preemptive scheduling with REU-swapped contexts, a relocatable loader
with eviction and residency, refcounted shared libraries, a persistent filesystem, 28 bitmap
surfaces, sprites whose state travels with the display, hardware sprite multiplexing, raster
splits and a per-task fine scroll — are reachable from an ordinary task through kernel calls.

Applications ship as ordinary tasks using the same calls any new program would use:
[The tune editor](docs/musedit.md) is a tracker and editor for Sidplayer tunes with a 64 KB
score in the REU, [GordonPaint](docs/gordonpaint.md) is a 1351 paint program with thirteen
tools and an undo ring, and [the editor](docs/edit.md) holds a 4,096-line document in the
REU with undo, redo and a clipboard. The sound library plays the two halves of a six-voice
tune on **two SID chips at once** — one channel per chip, swapped between jiffies through
the REU, with the second chip's address published so the OS can silence a chip whose player
is gone — and it can also mirror one tune onto both chips from a single stream.

**[GordonProlog](docs/prolog.md)** is a full Edinburgh Prolog implementation: unification,
backtracking and cut, a garbage collector, grammar rules, `findall`/`bagof`/`setof`, 32-bit
arithmetic, keyboard input, files of data and programs saved as text, running on a 1 MHz
machine with 64 KB. The interpreter is 17 KB of cold code in ten overlay pieces taking turns
in one 2 KB window, and its clause database is a 64 KB file in the REU that holds thousands
of clauses. `run prolog`, or `run prolog family` to start with a sample program loaded.

**And there is C:** a task can be written in ordinary
cc65 C on the host and compiled into the same relocatable task binary as an assembly task.
Every kernel entry, library call and syscall is bound, including the REU filesystem,
graphics, sprites, SID, IPC, mouse, joystick, overlays and `fp.lib`; the runtime supplies the
I/O hooks, heap and a hand-written 6502 `printf`. <!-- BEGIN GENERATED:c.task_count_title -->29<!-- END GENERATED:c.task_count_title --> C tasks ship in the image
(`hello`, `cgets`, `ctsk`, `cthread`, `csprdm1`, `csprdm2`, `grchess` and one per library) — see the [C guide](docs/c.md) and the
[complete C reference](docs/c-reference.md).

## Screenshots

Captured from a real VICE run of the binaries in this repository - what you see below is
what you get by following the [quick start](quickstart.binaries.md).

| | |
|---|---|
| ![the shell](docs/img/shell-session.png) | ![the task pool](docs/img/pool.png) |
| `ver`, `me` and `ps` at the shell | `pool`: 115 pool pages, the libraries at the top |
| ![GordonPaint on a new canvas](docs/img/grpaint-new.png) | ![the editor](docs/img/edit.png) |
| **GordonPaint**, a new canvas with the band up | the **editor**, status bar and all |
| ![musedit](docs/img/musedit.png) | ![musedit playing](docs/img/musedit-play.png) |
| **musedit**: a tune open, the cursor on its command line | **musedit** playing: the head counts rows |
| ![gortris](docs/img/gortris-play.png) | ![gorkanoid](docs/img/grknoid-play.png) |
| **gortris**: three pieces landed, one falling | **gorkanoid**: a damaged wall, ball in play |
| ![GordonChess menu](docs/img/grchess-menu.png) | ![GordonChess in play](docs/img/grchess-play.png) |
| **GordonChess** (`grchess`): the main menu with the 1351 pointer | **GordonChess**: 1.e4 e5 on the custom-glyph board, with the move log |
| ![gfxdemo](docs/img/gfxdemo.png) | ![spirog](docs/img/spirog.png) |
| **gfxdemo**: a spider-web weave drawn with `kLine` | **spirog**: a hypotrochoid from an integer sine table |
| ![sprdemo](docs/img/sprdemo.png) | ![dir *.com](docs/img/dir-com.png) |
| **sprdemo**: eight sprite balls, per-pixel collision | `dir *.com`: the commands in the image |
| ![sprmult](docs/img/sprmult.png) | ![ticker](docs/img/ticker.png) |
| **sprmult**: sixteen balls on the eight hardware slots | **ticker**: the fine scroll moving a message a pixel a frame |
| ![pan](docs/img/pan.png) | ![bars](docs/img/bars.png) |
| **pan**: a 640×400 picture as a window on the screen | **bars**: demonstrating raster splits — 17 colour bands a frame |
| ![Gordon Basic](docs/img/basic.png) | ![granim](docs/img/granim.gif) |
| **Gordon Basic** ([language reference](docs/gordonbasic.md)) | **granim**: 360 frames at 24 fps out of the REU |
| ![GordonProlog](docs/img/prolog.png) | ![dungeon.pl](docs/img/prolog-dungeon.png) |
| **GordonProlog** sorting lists: quicksort, merge sort and more from the `lists` sample | **dungeon**, the text adventure in Prolog ([its guide](docs/dungeon.md)): a wise man, into the village, into the house, the sword picked up |
| ![bchdemo](docs/img/bchdemo.png) | ![hnydemo](docs/img/hnydemo.png) |
| **bchdemo**: Contrapunctus IV drawn from the player's own clock — four lanes, and the caption the tune writes itself | **hnydemo**: a holiday tree and a greeting, the `fuguegm` fugue on both chips |

## Guides

The guides ship with these binaries, under `docs/` — the programs this image
carries, the language reference, and the reference for moving files in and out of
the image:

| Guide | Covers |
|---|---|
| [quickstart.binaries.md](quickstart.binaries.md) | every command, with example sessions |
| [docs/edit.md](docs/edit.md) | the text editor: every key, the document model, and what a save does about failure |
| [docs/gordonpaint.md](docs/gordonpaint.md) | GordonPaint: the band, the thirteen tiles, the undo ring, and how it works |
| [docs/gortris.md](docs/gortris.md) | Tetris: the screens, the controls, the scoring tables and the hi-score editor |
| [docs/grknoid.md](docs/grknoid.md) | Gorkanoid: the wall, the paddle, the bounce rule, lives and levels |
| [docs/grchess.md](docs/grchess.md) | GordonChess: the menus, keyboard and 1351 mouse controls, AI levels, overlays/REU storage and the port's provenance |
| [docs/musedit.md](docs/musedit.md) | The tune editor: every key, every command the format has, playing and saving tunes |
| [docs/gordonbasic.md](docs/gordonbasic.md) | Gordon Basic: the language, the filesystem and the graphics commands |
| [docs/prolog.md](docs/prolog.md) | GordonProlog: the language, every built-in, grammar rules, the keyboard and font, the memory limits, and how standard it is |
| [docs/dungeon.md](docs/dungeon.md) | `dungeon`, the Prolog text adventure: the commands, the world and its map, a walkthrough, and the port's provenance |
| [docs/sidplay.md](docs/sidplay.md) | The music player: `run sidplay <name>`, the modes, the two-chip pairs and the bundled tunes |
| [docs/reufs.md](docs/reufs.md) | Moving files between your computer and the image: the window, the command line, and every rule the filesystem imposes |
| [docs/c.md](docs/c.md) | Writing C tasks for GordonOS: building, the runtime, the C subset, full examples, demos and rules |
| [docs/c-reference.md](docs/c-reference.md) | The complete C language and GordonOS API reference: keywords, operators, structs, constants and every binding |

## The files

| File | What it is |
|---|---|
| `gordon-os.prg` | The kernel. Autostart it in VICE, or on a real machine with an REU. |
| `REU.bin` | The REU image to boot it with **in VICE**, whose `boot.bat` declares `speed 200` (the 200% fast-forward the launch scripts use) and `mouse 1351` (the pointer is live from the first prompt). |
| `REU-C64U.bin` | The same image built for a **C64 Ultimate** (or any real machine): `speed 100`. Its turbo raises the CPU speed without moving the SID's clock or the video timing, so a real machine must not be told 200%. |
| `reufs-gui.py` | A two-pane **file manager** for the image: your computer on the left, the REU filesystem on the right, with Put / Get / Delete. Needs Python 3 (`tkinter` is included with it). |
| `reufs.py` | The same thing as a command line — `ls`, `get`, `put`, `rm`, `export`, `import` — and the library the window uses. |

The two images differ only in that one declaration, and they are alternatives: boot the
kernel with one of them.

## Getting files out of the image (and in)

Everything GordonOS saves lives **inside the REU image**: there is no disk and no
serial link, so the image file *is* the disk. To move a file to another
machine, take it out of the image; to bring one in, put it back.

```
python3 reufs-gui.py            ← the window
python3 reufs.py ls             ← the command line, shown here against REU.bin
python3 reufs.py get immig.wrk ./immig.wrk
python3 reufs.py put ./mytune.mus --name mytune.mus
python3 reufs.py export ./backup
```

Use `python` instead of `python3` on Windows. Both programs find `REU.bin`
beside themselves, so they need no arguments to start on the image they ship
with; pass a path for `REU-C64U.bin` or a copy.

In the window, click a host file on the left and press **Put into image →**, or
select rows on the right and press **← Get from image**. `Export all` and
`Import all` move a whole directory.

**Close VICE first for anything that changes the image.** The emulator holds the
image mapped, and on Linux and macOS a write would succeed and leave the
emulator running on the old copy — so both tools refuse, and the window says so
in a banner and disables its buttons. Reading is always allowed, so you can pull
a file out of a session that is still running.

Three rules come from the filesystem itself: a name is **1–11 characters
including the extension** (`musedit.tsk` is exactly eleven), a **zero-length file
cannot exist**, and **deleted files keep their space until `compact` runs on the
machine** — so run `compact` at the shell after a lot of deletes before copying
a large file in. A name is no obstacle either: a character the C64 keyboard
cannot type has no glyph in the font, so it is removed (`Axel_F.mus` goes in as
`AxelF.mus`), and a longer name is cut to fit with the extension kept — the
window and the command line both say so.

On a **C64 Ultimate**, the REU contents reach the disk only when you save the REU
memory (see *Persistence* below), so take the files out of the saved image.

## What is GordonOS?

GordonOS is a from-scratch OS kernel for the C64 + REU. Both KERNAL and BASIC
ROMs are banked out, giving the kernel full control of all 64KB of RAM.

Everything is bitmap: the VIC-II stays in hires bitmap mode permanently, and
"text" is an 8x8 glyph layer blitted on top of bitmap surfaces. Every screen
is a 10 KB REU bitmap slot (28 slots in all) with its own cursor position, and each
task can own a slot or share another's, with its own border and background colours.

Fully relocatable, reentrant and re-runnable tasks are a major feature: the
same binary can be loaded into multiple instances at any free address
(reentrant shares one code copy; re-runnable loads a fresh copy per `run`).
The system supports up to 20 concurrent tasks, each with its own full 256-byte
stack and a preserved zero-page region. Cold kernel code ships as sixteen shared `.lib`
binaries loaded on demand (time, fsread, fswrite, gfx, fp, string, sid, ipc, sprite, mouse,
joy, screen, the sprite multiplexer, task overlays, the shared C runtime and directory/path helpers).

Key features:

- Preemptive multitasking - CIA #1 timer interrupts at ~60 Hz, round-robin
  scheduler with per-task priority (0-5)
- Dynamic task loader - `run <name>` loads relocatable + reentrant +
  re-runnable task binaries from the REU filesystem at runtime, with pool
  eviction when the pool is full
- Dynamic kernel libraries - shared `.lib` binaries (time, fsread, fswrite, gfx, fp,
  string, sid, ipc, sprite, mouse, joy, screen, sprmult, overlay, stdio) loaded on demand, eager or lazy,
  each counted while a task holds it and freed when the last one lets go
- Generic kernel heap - task-owned memory blocks preserved across eviction;
  `pool` shows the pool map
- Gordon Basic (derived from EhBASIC) - full floating-point BASIC with
  bitmap-graphics commands (`mode`/`pen0`-`pen3`/`plot`/`line`/`box`/`circle`/
  `ellipse`/`flood`/`gchar`/`gtext`/…), a persistent 64 KB REU working file
  `basicwrk` opened with `run basic` (reused if present, created if absent,
  deleted on `exit`), with `save`/`load`
  to `.bas` files — see the [Gordon Basic language reference](docs/gordonbasic.md)
- GordonProlog - a full Edinburgh Prolog: unification, backtracking, cut,
  if-then-else and negation, a garbage collector, grammar rules with
  `phrase/2,3`, `findall`/`bagof`/`setof`, sorting and the standard order,
  32-bit arithmetic, double-quoted strings, `read/1` and `get_char/1`, the Edinburgh file streams
  (`see`/`tell`/`append`/`told` ...) for files of data, and
  `consult`/`save`/`listing` of `.pl` files. Its 17 KB of cold code is ten
  overlay pieces sharing one 2 KB
  window, and its clauses live in a 64 KB REU database file. Its own font and
  shifted keys supply `_`, `\`, `{`, `}` and `@`; six sample programs ship in
  the image (`run prolog family`), among them `dungeon`, a text adventure ported
  from BENNAYM's `adventure-game-prolog` (MIT — see `NOTICE`): `run prolog
  dungeon`, then `start.` — see the [text adventure's guide](docs/dungeon.md)
- Shared floating-point library - `fp.lib` (the EhBASIC FP core) consumed
  by BASIC and the `fpdemo` task, which draws a sine + cosine wave pixel by
  pixel across the full bitmap
- **C task development** - write a task in ordinary cc65 C on the
  host and compile it into the same relocatable task binary as an assembly task;
  every kernel entry, library call and syscall is bound. Host toolchain: the
  GordonOS cc65 fork (V2.19 base, release `v2.19-gos12`, binaries report `Git d8260a3a6`); no compiler on the C64. <!-- BEGIN GENERATED:c.task_count_title -->29<!-- END GENERATED:c.task_count_title --> C tasks ship (`hello`, `cgets`,
  `ctsk`, `cthread`, `csprdm1`, `csprdm2`, `grchess` and one per library). See the [C guide](docs/c.md) and the
  [complete C reference](docs/c-reference.md)
- REU-accelerated context switches - each task gets its own full 256-byte
  stack, saved/restored by DMA
- Per-task ZP preservation - tasks can preserve their own zero-page (ZP)
  memory across context switches
- Bitmap graphics - REU-backed bitmap surfaces (28 slots) in hires (320x200)
  and multicolor (160x200); `gfx.lib` draws lines/boxes/circles/flood-fill and
  pixel-positioned text, all MC-aware
- **Hardware sprites, and multiplexing** - all eight VIC-II sprites through a 39-byte
  shadow the kernel publishes once a frame in the vertical blank, with per-pixel collision
  masks; each task's sprite state is saved per task and handed over with the display, so
  two sprite tasks coexist. `sprmult.lib` puts **sixteen** virtual sprites on those eight
  slots: it sorts them, splits the ones that overlap into parts, and re-parks the slots
  down the screen behind the beam at the splits it schedules. `run sprdemo` shows the
  sprites, `run sprmult` the multiplexing
- **A frame hook and raster splits** - a task's own code, run from the NMI once per
  displayed frame and again at every raster line it asks for, with no limit on how many.
  The kernel turns a **line number** into a CIA #2 timer-B count against the beam's own
  position, so a split is a line rather than a cycle count, and a line it cannot arm in
  time is called from the same NMI instead of being missed. `run bars` draws 17 colour
  bands a frame with it
- **Per-task fine scroll** - a task sets its own X and Y fine-scroll bits and the kernel
  applies them below the picture once a frame, so a screen moves a pixel at a time with no
  seam; the coarse step (shifting the picture one cell) is the only part that waits for the
  beam. `run ticker` scrolls text, `run pan` a 640×400 picture wider than the screen
- Thread support - tasks can spawn child threads that share the parent's memory
- REU filesystem - `format`/`del`/`rename`/`copy`/`dir`/`type`/`fsinfo`/`compact`/`compact check`/`attrib`,
  an entry can be read-only (`dir` prints `r`, `del` and `rename` refuse it) and hidden
  (`attrib +h`; `dir` leaves it out, `dir /h` lists it — the programs' work files are
  hidden), persists across reboots, and **crosses to the host**: `reufs-gui.py` (a two-pane window) or
  `reufs.py` (a command line) list, copy out and copy in files from Windows, Linux or macOS —
  see *Getting files out of the image* above
- IRQ-driven keyboard - 16-byte ring buffer, key repeat, F-key screen switching
- Interactive shell - line editing, cursor keys, blinking cursor,
  custom-glyph `.bnr` banners (`banner <file> <row> <col>`), and a machine
  speed the OS derives its timings and its music from (`speed <percent>`).
  **100** (the C64 Ultimate image, `REU-C64U.bin`) and **200** (the VICE image,
  `REU.bin`) are what the shipped images declare; higher values are not
  recommended, because the pitch shift is one whole octave per step and one is
  all a 200% machine needs
- Full-screen text editor - the `edit` task: 25×40, insert/overwrite modes,
  two-way scrolling with content-aware cursor movement; the document grows on
  the fly up to 4,096 lines and 64 KB, kept in hidden REU working files behind
  a record cache, so its size costs the pool nothing, and a `.pl` file opens in
  `prolog.fnt` by itself (the image's `fonts.map`). A save cannot lose the
  previous file: it writes a temporary, renames the old file aside and swaps.
  Region editing: `STOP+M` marks a selection (cursor keys extend it, drawn in
  reverse video), `STOP+Y` copies it to the clipboard, `STOP+K` cuts
  it, `STOP+P` pastes at the cursor; `STOP+U` undoes the last change and
  `STOP+R` redoes it, a run of typing or a paste as one step
- Batch file support as .bat files
- Dynamic loading of charsets as .fnt files
- Sprite sheets as .spr files (64-byte frames, frame *N* at file offset *N*×64)
- **SID Music editor** - `run musedit <tune>` opens a Sidplayer `.mus` from the REU
  filesystem as a three-voice grid (`<tune>` is a base name of up to 7 characters
  with no extension: a `.` is refused, since the editor adds `.mus` itself): a note reads as its pitch and its duration on
  one row (`C-4 16`), a playhead driven by the player's own jiffy clock follows the
  music a line at a time, and three coloured dots on an eight-octave piano show
  what each voice is sounding. Editing is by cursor — note keys, armed durations,
  rests, row insert across all three voices, a command panel covering every effect
  the format has, jumps by bar, undo/redo — and `SHIFT`+`S` writes the tune back.
  The score is a 64 KB scratch copy in the REU filesystem, so it can be far longer
  than the 64 KB the original Sidplayer had to share with its own editor. Its cold
  code rides in `musedit.ovl`, five overlay pieces sharing one 2,304-byte window. Eighteen
  tunes ship to try it on, including `ringmod`, `syncmod`, `layla` and `daytrip`,
  and five six-voice pairs — `axelf`, `jmsbnd`, `fuguegm`, `cpcts12` and `cpcts04`, each
  with its `.str` right channel — which `run sidplay <tune>` plays on **two SID chips**. `run sidplay
  <tune>` plays any of them without the editor — see
  the [tune editor guide](docs/musedit.md)
- **Two SID chips** - `sid.lib` plays the two halves of a six-voice tune at once:
  `<name>.mus` on `$D400` and `<name>.str` on a second chip at `$DE00`, one stream
  resident and the other waiting in its own REU shadow, swapped between jiffies so
  both stay in step. `run sidplay <tune>` picks a pair up automatically (five ship:
  `axelf`, `jmsbnd`, `fuguegm`, `cpcts12`, `cpcts04`), `1 0 0 5` **mirrors** one tune onto both chips from
  a single stream, and `1 0 0 6` plays a pair's right half on the second chip alone.
  On a one-chip machine a forced pair reports `? no sid2` and the auto path plays the
  left channel. `run hnydemo` shows it off: a holiday tree with asterisk snow and a
  greeting, playing the bundled `fuguegm` fugue one half per chip. `run bchdemo` is the
  music **drawn**: Contrapunctus IV from The Art of Fugue (`cpcts04`) as a four-lane roll of 40 pitch
  lines a voice, one column an eighth, swept from the player's published `SID_POS_TICK`,
  with the bar number from `sidMeasure`, and a caption line the tune writes itself with
  its `FLG` commands: each landmark of the fugue (the subject, the tonal answer, an
  episode, each middle entry in its key, the two stretti, the closing cadence) is
  announced in that voice's own colour. That is the showcase -- the tune driving the
  program: the player's clock sets the sweep, `sidMeasure` sets the bar, and the `FLG`
  operands are the lesson in fugue form the music gives as it plays. The tune plays once
  and the demo leaves a few seconds after the end.
- **GordonPaint** - `run grpaint <name>` is the paint program the mouse exists
  for: a canvas in hires (320x200) or multicolour (160x200), a palette and tool
  band over the bottom two cell rows (thirteen tiles plus the four multicolour
  slot chips), undo/redo five steps each way, and `<name>.pic` save/load in a
  fixed 10,032-byte format. `run grview <name>` is its viewer, and
  `hires.pic`, `mc.pic`, `alf.pic` and `alfgs.pic` ship as samples. It is
  mouse-only and single-instance: its live footprint
  is 68 of the pool's 115 pages, so a second `run grpaint` gets
  `? already running` rather than evicting the copy being drawn in.
- **GordonAnim** - `run granim llama` plays a **full-screen animation** out of the
  REU filesystem: 360 multicolour frames at 24 fps (15 seconds), stored as 60
  chunks of six frames plus a manifest. The transfer is split over six reads a
  frame so no window holds interrupts off for long, the film clock follows the
  machine's declared *speed* (so it is the same length in real time at 200% as on
  a real C64), and the display is checked before every update, so an F-key switch
  pauses the film rather than drawing into the new owner's screen. `+`/`-` change
  the rate, SPACE pauses, `q` exits. The film is a greyscale conversion of
  *Caminandes 1: "Llama Drama"* (Blender Foundation, CC-BY 3.0 — credit in
  `NOTICE`).
- **1351 mouse support** - `mouse.lib` reads the proportional mouse on **control
  port 2** (the SID's analog POT lines, selected through PRA `$DC00`), and turns
  the wrapping position it reports into signed deltas plus the two button lines.
  `mouse 1351` / `mouse off` declares which pointer the machine has — the default
  is off, so nothing needs it — and the `mtest` command shows the raw POT bytes,
  the position, the deltas and the button lines live, so a machine whose SID
  replacement cannot drive the analog lines can be told apart from a
  configuration mistake.
- **Games** - `run gortris` is a full Tetris: a 10x20 board, attract screens,
  level select, the reference's game-over animation, three hi scores kept in the
  REU filesystem and typed in under the blinking cursor, keyboard *and* joystick,
  and its own music (an arrangement of Korobeiniki played through `sid.lib`). It
  is ported from Wiebo de Wit's `tetris.c64` (MIT) — see `NOTICE` for that port
  and for the piano sheet the tune's notes were read from.
  `run grknoid` is **Gorkanoid**, an Arkanoid/Breakout game: a paddle and a ball
  against a wall of bricks, five lives, four attract screens, a game-over screen
  whose tune plays through before it leaves, the same REU-filesystem hi scores
  and the same keyboard-or-joystick choice, with the paddle's step accelerating from
  1 px to 3 px while a direction is held. Its music is three Compute's Gazette
  Sid Collection tunes (`katmand`/`immig`/`firstdt`, one per mode) streamed through
  `sid.lib` from one three-page window block held for the session — see `NOTICE` for the collection credit.
  `run grchess` is **GordonChess**, a port of the public-domain `cc65-Chess`
  (Stefan Wessels; Unlicense): an 8×8 board drawn with custom glyph cells, three
  REU overlays, keyboard and 1351 mouse pointer play, four AI levels, undo/redo in
  the REU workspace — no `gfx.lib` and no `stdio.lib`; see [docs/grchess.md](docs/grchess.md)
## Files

| File            | Size   | Purpose                                     |
|-----------------|--------|---------------------------------------------|
| `gordon-os.prg` | ~62 KB | Kernel image (load into VICE)               |
| `REU.bin`       | 16 MB  | RAM Expansion Unit image for VICE           |
| `REU-C64U.bin`  | 16 MB  | the same image for a C64 Ultimate           |

The kernel and **one** of the two images are required: it boots the shell and the bundled
tasks out of the REU filesystem. See *The files* above for what the two images differ in.

## Run it with VICE

Requires [VICE](https://vice-emu.sourceforge.io/) **3.9 or later** (`x64sc`)
with REU support.

```bash
x64sc -autostartprgmode 1 -speed 200 -reu -reusize 16384 -reuimage /absolute/path/to/REU.bin -reuimagerw gordon-os.prg
```

**For two SID chips**, add the two SID options **before** the PRG — VICE reads anything
after the autostart image as a program argument and aborts:

```bash
x64sc -autostartprgmode 1 -speed 200 -sidextra 1 -sid2address 0xde00 \
      -reu -reusize 16384 -reuimage /absolute/path/to/REU.bin -reuimagerw gordon-os.prg
```

`-sidextra` counts **extra** chips (`1` = two in total) and `$DE00` is the SID Symphony
address the player writes; in the GUI it is *SID settings* → **Second SID** and its base
address. Then `run sidplay axelf` and `run sidplay jmsbnd` play the bundled
six-voice pairs, one channel per chip. A one-chip machine is a supported state too: a
forced pair reports `? no sid2` and the auto path plays the left channel alone.

> **A black screen, with `AUTOSTART: Entered ROM at $e5d1` in the console, means
> `-autostartprgmode 1` is missing.** VICE's default autostart loads the PRG through the
> KERNAL, which cannot place a program that spans `$0801-$FFF9` — writes into the ROM and
> I/O banks are lost — so the kernel never runs. The flag injects the PRG straight into
> RAM. (Setting `AutostartPrgMode=1` in VICE's config file does the same.)

`-speed 200` runs VICE at 200% of real time, which is what **`REU.bin` is built for**.
The OS keeps the machine's speed in one runtime setting — **`speed <percent>`**, declared
by a line in the image's `boot.bat` — and derives the rest from it: the kernel's **cursor
blink** and **keyboard repeat** tick counts, and **sid.lib**'s pitch and tempo
compensation, so neither the music nor the keyboard needs per-task tuning. Change it live
with `speed` at the shell; `blink <n>` / `keyrpt <delay> <repeat>` still override the
timings afterwards, and must be run *after* `speed`.

**GordonPaint needs a mouse, and that is two flags, not one.** The paint program (`grpaint`)
drives its pointer sprite from a Commodore **1351** in control port 2, so start VICE with the
device *and* the host-pointer grab:

```bash
x64sc -autostartprgmode 1 -speed 200 -reu -reusize 16384 -reuimage /absolute/path/to/REU.bin -reuimagerw \
      -controlport2device 1351 -mouse gordon-os.prg
```

- `-controlport2device 1351` puts a 1351 in control port 2 — `1351` is one of the names VICE's
own control-port option accepts (`3` is its number). In the GUI it is *Control port settings* →
control port 2 → **Mouse (1351)**.
- `-mouse` is VICE's `Mouse` resource, the host-pointer grab. **Without it the POT bytes stay
frozen and the buttons read released**, so the control-port device alone is not enough. In the
  GUI it is VICE's mouse-grab setting. **Alt-M toggles the grab while VICE runs** (`Command-M` on
  macOS) — press it to get the host pointer back without quitting.

Then declare it at the shell — `mouse 1351` — and `run grpaint shot` will take the pointer. A
joystick can go back into port 2 when you are done.

> **A speed change is not only a blink/repeat change.** `-speed` runs the whole emulated
> machine faster, so everything measured against the host's clock moves with it: the blink
> and key repeat above, a game's perceived pace (its rules are emulated time, so it stays
> self-consistent, but the player feels the ratio), time-sensitive task output (the `clock`
> task), and **the SID's pitch** — a voice's output frequency is its register value scaled
> by the CPU clock, so at 200% every note is an octave higher. Declaring the speed is what
> absorbs the keyboard's and the music's share of that; the [quick-start
guide](quickstart.binaries.md) has the table of values.
>
> **Two images, one setting.** `REU.bin` declares 200% for VICE. **`REU-C64U.bin`** is the
> same image built with `speed 100`, for a C64 Ultimate — see below.
>
> **A C64 Ultimate needs none of this.** Its turbo is a *CPU* speed setting (up to 48x, 64x on
> an Elite-II): the CPU gets more of the fast system clock's time slots, the VIC keeps
> priority, and accesses that leave the board — the SID sockets among them — still run at
> 1 MHz. So the SID is clocked as it is at 1x and **the pitch does not change**, the video
> timing stays standard (blink and key repeat included), and the music these binaries carry
> needs no transpose. Turbo buys CPU throughput, not wall-clock speed.
>
> **The video standard is measured, not declared.** The clock a standard fixes — 985248 Hz on
> PAL, 1022727 Hz on NTSC — scales every note too, and the player's note table is the NTSC
> one, so `sid.lib` measures the standard from the VIC once per load and reads the matching
> table: a PAL machine is in tune, and only the top octave's B note is 45.5 cents flat. There
> is nothing to set for it on either image.

`-reuimagerw` writes the REU image back to disk when VICE exits, so files
you `save` in GordonOS persist. Or drag `gordon-os.prg` into the VICE window,
then load the image via **Settings > Cartridges > RAM Expansion Module >
16384K > Browse**, select `REU.bin`, and check **"Write image on detach/emulator
exit"** there so saved files persist.

### Running VICE on Linux

Debian/Ubuntu builds VICE `+dfsg`, which ships no C64 ROM images — `x64sc`
exits at once with `Couldn't load kernal ROM` unless it can find them. VICE
needs `kernal-901227-03.bin`, `basic-901226-01.bin` and `chargen-901225-01.bin`;
they come with the official VICE distribution. Put them in VICE's default
location (`~/.local/share/vice/C64/`), or give VICE a colon-separated search
path with `-directory`:

```bash
x64sc -directory ~/.local/share/vice:/usr/share/vice \
      -autostartprgmode 1 -speed 200 -reu -reusize 16384 -reuimage /absolute/path/to/REU.bin \
      -reuimagerw gordon-os.prg
```

`~` is expanded by the shell on a command line but not by VICE itself — in a
config file or a VS Code setting, use an absolute path, e.g.
`-directory /home/you/.local/share/vice:/usr/share/vice`. When VS Code runs as
a **snap** its `XDG_DATA_HOME` points inside the snap, so VICE looks there
instead of your home; set `"vs64.viceArgs"` in `.vscode/settings.json` to the
`-directory` path above.

VICE 3.9 or later is required.

## Run on a C64 Ultimate / Ultimate 64

The same files run on real hardware via the built-in 16 MB REU of the
Ultimate-II+ cartridge or an Ultimate 64 board. The REU image is a raw
16,777,216-byte memory dump, and the Ultimate accepts any filename or
extension, so `REU.bin` works as-is.

1. Copy `gordon-os.prg` and `REU.bin` to a FAT32 USB flash drive and insert it.
2. Boot into the Ultimate menu (middle button on the Ultimate-II+; the menu
   button on an Ultimate 64).
3. Press **F2**, open **C64 and Cartridge Settings**, and enable the
   **RAM Expansion Unit (REU)** with a size of **16 MB**.

Then load the REU image using either method:

- **Manual on-demand load:** in the file browser, highlight `REU.bin`, press
  **Return**, and choose **Load into REU**.
- **Persistent boot preload:** in settings, set **REU Preload Image** to
  `REU.bin` on the USB drive (e.g. `/Usb0/REU.bin`) and set **REU Preload** to
  **Enabled**.

Finally, return to the file browser, select `gordon-os.prg`, press **Return**
and choose **Run** (DMA load) to start GordonOS.

### The 1351 mouse (GordonPaint)

![the paint program with a picture loaded, band up and pointer visible](docs/img/grpaint.png)

![the mtest readout, with a 1351 attached](docs/img/mtest.png)
`grpaint` — the paint program — is mouse-only and refuses to start without a 1351: it prints
`? mouse off - run 'mouse 1351'` and waits for a key. There are two ways to give it one:

- **A real 1351** in control port 2. The mouse is a joystick-port device and the Ultimate
  handles the POT lines on the board itself, so a real one needs nothing enabled. If the only
  free port is port 1, an **Ultimate 64 Elite** board can swap the two ports from the menu:
  press **C= + J**.
- **A USB mouse**, which the machine presents to the C64 as a 1351. Its mouse options include
  *Cursor*, *Mouse*, *Mouse+Cursor* and *Mouse+Wheel* modes, with sensitivity, adaptive
  acceleration and wheel settings; firmware 3.15 reads each mouse's HID report descriptor
  rather than assuming boot protocol, which is what makes most USB mice work. It also reports
  the mouse it detected and the HID mode it chose.

Either way, declare it at the shell with **`mouse 1351`** — the image's `boot.bat` already does
it at boot, so a fresh start is ready. The REU setup above is the other half.

### Persistence

The Ultimate does not automatically write the REU contents back to USB. Any
changes GordonOS makes (for example files you `save`) live in REU memory only
until you export them. Before powering down:

1. Press the **Menu** button to interrupt the C64.
2. Press **F5** to open the Command/Action menu.
3. Navigate to **C64 Machine**.
4. Select **Save REU Memory**.
5. Enter a filename (e.g. `REU.bin` to overwrite the image) and press Enter to
   write the raw 16 MB block back to the USB drive.

That saved image is a normal file, so `reufs.py` or `reufs-gui.py` can open it
on a PC and take individual files out of it — the whole image need not be handed
around. See *Getting files out of the image* above.

## Quick start

See the [quick-start guide](quickstart.binaries.md) for what you can do once
the shell boots.

## License / Notice

The **original GordonOS code** is licensed under **GPL-2.0**; see `LICENSE.md`
(which also states the GPL-2.0 exception for combining it with the third-party
components) and `NOTICE` for the full component-by-component terms.

Third-party components included in these binaries: **EhBASIC v2.22p5**
(C) 2001–2016 Lee Davison, free for non-commercial use only (the `basic.tsk`
and `fp.lib` binaries embed the required "Derived from EhBASIC" string);
**Lee Davison's 6502 ROM filesystem**, adapted in the kernel's REU filesystem
(non-commercial use only); the **Enhanced SID Player** used by the `sidplay`
task (no explicit license); the *Caminandes* animation; and the ALF images —
the boot banner `logo320` and the sample pictures `alf.pic`/`alfgs.pic`,
included non-commercially and claimed as fair use.

Because these components carry non-commercial or unstated terms, the **shipped
binaries are for non-commercial use only**. Keep `LICENSE.md` and `NOTICE`
with any copy you redistribute.

The `sidplay` player routine is a port of COMPUTE!'s Enhanced SID
Player (Craig Chamberlain, 1986) as disassembled by Chris Zinn (2025).
Neither the original nor the disassembly carries an explicit license —
see `NOTICE` before redistributing.

## Contact

The source, the documentation and the issue tracker are at
**[github.com/GordonOS/gordon-os](https://github.com/GordonOS/gordon-os)** — the
system is still in active development, and contributions are welcome. Development
is also discussed in the **GordonOS Development** Facebook group — a private group,
request to join: <https://www.facebook.com/groups/1486946993399861>. To write
directly, contact **Besim Atalay** at
[besim.atalay@gmail.com](mailto:besim.atalay@gmail.com).
