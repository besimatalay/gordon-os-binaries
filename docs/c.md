# Writing C for GordonOS

A C task is an ordinary GordonOS task: the same 256-byte header, the same code body at file
offset 256, the same high-byte fixup table, the same loader, ABI and syscalls. What is new is
where the code is compiled: **cc65 on the PC** (`cl65`/`ca65`/`ld65`), exactly as KickAssembler
is a host tool. There is no compiler on the C64, and no `.c` file is seeded into the REU
filesystem — the compiled task is.

This guide covers the supported C subset, building, the runtime, the demos and the rules.
The complete language, keyword, operator, struct and API reference — with full appendices
for every C keyword, the standard C library and every GordonOS library — is
[c-reference.md](c-reference.md). For measured C-versus-assembly speed and size, the
sprite-demo case study and cc65 optimisation guidance, see `c-vs-assembly.md`;
for every compiler option and fork optimiser pass, including when to use or avoid it,
see `cc65-optimizations.md`.

## What C is supported

The compiler is the **GordonOS cc65 fork** ([GordonOS/cc65GordonOS](https://github.com/GordonOS/cc65GordonOS), pinned at release `v2.19-gos12`, binaries report `V2.19 - Git d8260a3a6`, based on **cc65 V2.19**; [cc65 Users Guide](https://cc65.github.io/doc/cc65.html)) in its default `cc65` mode with the `gos` target (`cl65 -t gos`): C89 plus selected
C99 features and cc65 extensions. Ordinary cc65 C compiles into the same relocatable task
binary as an assembly task.

- **Integers**: `char`/`unsigned char` (8-bit; plain `char` is unsigned by default),
  `short`/`int`/`unsigned` (16-bit), `long`/`unsigned long` (32-bit); all pointers are
  16-bit. `<stdint.h>`, `<stddef.h>`, `<limits.h>` and `<stdbool.h>` are available.
- **Floating point**: native `float` and `double` are supported (both 4-byte EhBASIC
  values from `fp.lib`, about 7 decimal digits; see [Floating point](#floating-point-native-float-and-double)).
  Use `<math.h>` for the usual math functions and opt a task into `%f` with
  `"float-printf"` in its `ccOpt` list.
- **Structs, unions, enums, arrays, bit-fields**: supported; passing/returning a struct or
  union **by value** works only for 1, 2 or 4-byte sizes — pass larger ones by pointer.
- **Control flow and functions**: `if`/`else`, `while`, `do`/`while`, `for`, `switch`,
  `break`, `continue`, `goto`, function pointers, `static`, `const`, `typedef`,
  `#define`, variadic functions and inline `asm` are available. `inline` and
  `_Static_assert` are accepted; `_Bool` is a typedef via `<stdbool.h>`, not a keyword.
- **Standard library**: the fork's `gos.lib` (built from cc65's `none` runtime sources) supplies `<string.h>`, `<ctype.h>`, `<stdlib.h>`,
  `<stdarg.h>`, `<stdio.h>` and the rest of the portable C library. GordonOS supplies the
  hand-written 6502 `printf` and buffer formatters (`sprintf`, `snprintf`, `vsprintf`,
  `vsnprintf`), `puts`, `atoi`/`atol`, the `_write`/`_read` hooks, and `malloc`/`free` over
  `kMalloc`/`kFree`. C file streams over the REU filesystem are wired through
  `fsread.lib`/`fswrite.lib` for flat names: read-only streams, in-place `"r+"`
  updates within an existing fixed size, and the explicit `fopen_sized` create
  extension (see [C file streams](#c-file-streams-over-the-reu-filesystem)).
- **Not available**: `long long`, `%e`/`%g`, floating-point `long` conversions, POSIX
  `fopen` create/append/truncate modes (`"w"`, `"w+"`, `"a"`, `"a+"`; the REU FS has
  fixed-size files and no resize), and the C64-target headers (removed from the fork;
  `conio.h`, `cbm.h`, ...); use the GordonOS bindings instead.

See [c-reference.md](c-reference.md) for the complete language and API reference.

## Where the C source goes

Put your C source under **`src/c/`** in the repository — the same folder for `.com` and
`.tsk` tasks. For example, a new shell command is `src/c/mycom.c`, and a new full-screen
task is `src/c/mytsk.c`. The folder is a convention; the manifest's `source` is a
repository-relative path, so it always points at the file you created.

**Extra sources.** If a task is split across several translation units or needs a
hand-written assembly routine (for example an NMI-safe frame hook), add them to the same
manifest entry with `extraSources`. Each entry is a repository-relative `.c` or `.s` path;
every `.c` is compiled with cc65 and every `.s` is assembled with ca65, and all of them are
linked into the one task binary:

```json
{ "name": "mytsk", "source": "src/c/mytsk.c",
  "extraSources": ["src/c/mytsk_ui.c", "src/c/my_hook.s"],
  "origin": "$5000", "fsName": "mytsk.tsk", "kind": "tsk", "lang": "c",
  "dataSize": 128, "zpBase": "$02", "zpLen": "$50" }
```

Use a unique file stem for every source in the task: `cc-build.py` names objects after the
stem, and a `.c` and a `.s` with the same stem collide (cl65 also writes a `.s` intermediate
beside the C source). Keep global labels unique across the linked `.c`/`.s` files; C sees an
assembly label with a leading underscore (`_my_hook` is C's `my_hook`). Assembly sources
take part in the same GOS relocation pass as the task, so their absolute high bytes are
recorded in the task's fixup table automatically.

**Headers (`.h`).** A header is included by the C preprocessor, not compiled on its own, so
it is **not** listed in `extraSources` and does not get a manifest entry. Put the header in
the same directory as the `.c` file (`src/c/mytsk.h`) and include it with quotes:

```c
#include <stdio.h>
#include <gos.h>
#include "mytsk.h"
```

Quoted includes search the including file's directory first, so a header beside `mytsk.c`
is found without any extra include flag. Use an include guard (`#ifndef MYTSK_H` /
`#define MYTSK_H` / `#endif`) and put only declarations, macros and `extern` prototypes in
it; define the functions and variables in one `.c` file. For example, with
`src/c/mytsk_ui.c` in `extraSources`:

```c
/* src/c/mytsk.h -- included by mytsk.c and mytsk_ui.c; NOT in extraSources */
#ifndef MYTSK_H
#define MYTSK_H
extern unsigned char score;          /* defined in mytsk_ui.c */
void draw_ui (void);                 /* defined in mytsk_ui.c */
#endif

/* src/c/mytsk_ui.c -- listed in extraSources */
#include "mytsk.h"
unsigned char score;
void draw_ui (void)
{
    /* ... */
}

/* src/c/mytsk.c -- the manifest's source */
#include "mytsk.h"
int main (void)
{
    draw_ui ();
    return score;
}
```

Shared runtime headers already live in `src/clib/include/` (on the compiler's include
path); do not put application headers there. There is no per-task `includeDirs` setting —
keep a task's headers beside its sources, or include a shared header by its relative path.
Headers under `src/` are part of the build-stamp hash, so editing one marks the tasks stale
for the next build.

- **`src/c/`** — your program's `.c` and task-local `.h` files (and `src/clib/` is the
  shared runtime and bindings; do not put application code there, and do not edit the
  generated files in it).
- **`src/tasks/`** — assembly tasks; a C task's own `.s` extra source stays under `src/c/`
  with its task, not in `src/tasks/`.
- **`tasks-out/`** — generated `.bin` files; never edit or place sources there.
- **The REU image** receives the compiled `.com`/`.tsk` binary only, never the `.c`, `.h` or
  `.s` source.

So adding a C task is:

1. Create `src/c/mycom.c` (or `src/c/mytsk.c`) with an ordinary `int main (int argc, char **argv)`.
   If `main` takes `argc`/`argv`, add `"args": true` to the manifest entry (below); a
   `main (void)` task omits it, so `args.s` is not linked. `cc-build.py` refuses a C
   source whose `main` takes parameters without `"args": true`.
2. Add its entry to `tools/tasks.json` with `"lang": "c"`, `"source": "src/c/mycom.c"`, and
   either `"kind": "com", "fsName": "mycom.com"` or `"kind": "tsk", "fsName": "mytsk.tsk"`.
   If the task has more `.c` files or a hand-written `.s` routine, list only those
   compiled/assembled files in `"extraSources": ["src/c/mycom_ui.c", "src/c/my_hook.s"]`;
   headers are created beside the sources and `#include`d, never listed in the manifest.
3. Build it with `tools/cc-build.py --only mycom` for a quick check, then
   `tools/build-tasks.ps1` and `tools/build-reu.ps1` (or F5 **Build & Launch with fresh
   REU**) to compile it and seed it into the image.

The manifest examples and complete programs below use exactly this layout: `hello` and
`cgets` are `src/c/hello.c` and `src/c/cgets.c` built as `.com`s; `ctsk` and `cgfx` are
`src/c/ctsk.c` and `src/c/cgfx.c` built as `.tsk`s.

## Commands

The toolchain lives in `tools/cc-build.py` and the runtime in `src/clib/`. A manifest entry
with `"lang": "c"` is built by `tools/cc-build.py` (inside `tools/build-tasks.ps1`) instead
of the KickAssembler pipeline, and goes through the same header check, pool budget check and
REU seeding as every other task.

The GordonOS cc65 fork (https://github.com/GordonOS/cc65GordonOS, pinned at release
`v2.19-gos12`, binaries report `V2.19 - Git d8260a3a6`) is supplied as prebuilt Linux x64, Windows x64 and macOS x64 archives in its GitHub
Releases (the macOS arm64 archive is built by the release workflow when available; otherwise use `-FromSource`); run `pwsh -NoProfile
-File tools/bootstrap-toolchain.ps1` to download and extract the pinned archive for the
host platform into `.tools/cc65` (no fork clone or host compiler needed), or extract a
release archive manually. On a host with no published archive, `-FromSource` builds the
pinned source archive with `make`/`gcc`. The toolchain is found from `CC65_DIR`
(or `CC65_BIN`) or `vs64.cc65InstallDir` in `.vscode/settings.json`. Set it once:

- **VS Code**: put `"vs64.cc65InstallDir": "C:/tools/c64/cc65"` (Windows) or the path to
  your fork build tree on your machine (for example `~/tools/cc65GordonOS`) in
  `.vscode/settings.json`. `tools/toolpaths.ps1` and `tools/cc-build.py` read the same key.
- **Shell, Windows**: `$env:CC65_DIR='C:\tools\c64\cc65\bin'`
- **Shell, Linux/macOS**: `export CC65_DIR=/path/to/cc65GordonOS/bin` (the directory
  holding `cl65` or `bin/cl65`)

The folder must carry `lib/gos.lib` and `cfg/gos.cfg` where `tools/cc-build.py` and
`ld65 -t gos` look for them (`<dir>/lib/gos.lib` or `<dir>/../lib/gos.lib`, and
`cfg/gos.cfg` beside `bin/`). The upstream cc65 V2.19 tag and Debian/Ubuntu's `cc65`
package have neither the `gos` target nor `gos.lib`: use the prebuilt release archive
via `tools/bootstrap-toolchain.ps1` or extract one manually; only toolchain development
needs the fork clone (`make bin lib`, or `bootstrap-toolchain.ps1 -FromSource`).

```
python tools/cc-build.py                 # every C task in tools/tasks.json
python tools/cc-build.py --only hello    # one task
python tools/cc-build.py --only hello --keep   # leave temp/cc/hello (link maps, objects)
python tools/cc-build.py --selftest      # the fixup-derivation gate
python tools/gen-clib.py                 # regenerate src/clib/gos.s + include/gordonos.h
python tools/gen-clib.py -Check          # the completeness gate
```

`tools/build-tasks.ps1` runs `tools/cc-build.py` for the C tasks; `tools/build-reu.ps1` then
seeds `tasks-out/*.bin` as it does for assembly tasks. **F5 → "Build & Launch with fresh
REU"** runs the same chain (kernel → *Build dynamic tasks* including the C tasks → *Build
REU*), so a C change is compiled and seeded into the REU image by that flow. The plain
*Build & Launch with REU* flow uses the existing image and does not rebuild tasks. On Linux
and macOS the same PowerShell scripts run under `pwsh`; CI (`build.yml`) builds the pinned
GordonOS cc65 fork archive into `.tools/cc65`.

Every C source — task sources, the runtime in `src/clib/` and C overlay sources — is
compiled with the shared optimisation flags in `CC_OPT` in `tools/cc-build.py` plus the
per-entry `ccOpt` list from `tools/tasks.json` (all current C entries use
`["whole-program", "gos-stack-opt", "gos-peephole"]`). The shared flags are
`-O -Oi -Os -Or --register-space 16`: `-O -Oi` runs the optimizer and inlines the helpers
it can, `-Os` inlines the standard functions, `-Or` honours the `register` storage class,
and `--register-space 16` gives the zero-page register bank 16 bytes (the task's declared
ZP window must cover cc65's fixed ZP plus that bank; the build checks the footprint).
The fork's allowlisted per-task options are `whole-program` (drop unreferenced
static data from the translation unit), `gos-stack-opt` (shorten redundant fastcall
parameter stack reloads), and `gos-peephole` (known-helper result tracking, peepholes,
constant-multiply strength reduction, whole-program standard-helper inlining, local
initialisation helpers and unused-frame cleanup; see `cc65-optimizations.md`);
`cc-build.py --whole-program`/`--gos-stack-opt`/`--gos-peephole` force-add one for
experiments, and unknown `ccOpt` names fail the build. The default build,
`tools/build-tasks.ps1` and the F5 *fresh REU* flow all go through
`tools/cc-build.py`, so they all use the same per-task flags. The full option and pass
reference is in `cc65-optimizations.md`.

Each build also writes `tasks-out/<name>.lbl` — the link's label list, used by the py65
tests to call a runtime routine by name.

## From source to task binary

1. Read the `tools/tasks.json` entry: `name`, `source` (a `.c` file or a C library's
   source), `extraSources`, `origin`, `fsName`, `kind` (`com`, `tsk`, or `lib` for a
   C-built library), `dataSize`, `zpBase`/`zpLen`, `args` (only when `main` takes
   arguments), and optional `libraries`, `rerunnable` and `notEvictable`.
2. `cl65 -t gos -c` each source (`.com` gets `-DGOS_COM=1`; `"args": true` gets
   `-DGOS_ARGS=1`); assemble every runtime module and each shim as its own object. The
   generated `libc.s` supplies the absolute C-name aliases for the shared runtime entries.
3. Link with `ld65 -t gos` and the fork's static `cfg/gos.cfg` (the config places the
   fixed `CRT_ZP` block at the layout address from `crtZpReserved` and keeps task-private
   `ZEROPAGE` in a free run of the task window; `FILES { %O: format = gos; }` selects the
   GOS output format). The header metadata is passed as `-D` symbols (`__GOS_HDR_*`) and
   ld65 evaluates every expression at the base layout and at `+$100`/`+$200` page shifts,
   writing the 256-byte header (magic, flags, origin, code size, data size,
   `zpBase`/`zpLen`, `libMask`, name, fixup count/offset, `TASK_ABI`), the body trimmed to
   the highest segment end, the high-byte fixup table and the `$FFFF` sentinel directly.
4. A first provisional link settles the linked libraries and the ZP footprint; derive the
   header's `libMask` from the map's *Imports list* (a binding the program references names
   its library through the spec, including the C-name aliases in `libc.spec`, and the bits
   are ORed in; a manifest `libraries` list, where present, is checked against it). If the
   final ZP free run or `libMask` differs from the provisional values, link once more with
   the final layout and mask.
5. Copy the direct ld65 output to `tasks-out/<name>.bin` and its label list to
   `tasks-out/<name>.lbl`.
6. A `kind: "lib"`, `lang: "c"` entry builds a shared library instead: its `source` and
   `extraSources` plus `zeropage.s`, `fmtvars.s` and `gos.s` are linked with a generated
   `.word` entry table (`entries`, in kernel call-row order) prepended to the body at
   `origin + 256`; the same GOS output format writes its header and fixups, `DATA`/`BSS`
   are refused, and the normal library header (`libMask` 0, `dataSize` 0, name) is
   written. A C library with `zpReserved` receives its allocated range from the same
   fixed-ZP layout.
7. C overlays use `cfg/gos-ovl.cfg` and the same GOS output writer: each overlay is
   linked at its window address (`__GOS_OVL_START__`/`__GOS_OVL_SIZE__`), with resident
   task symbols in the body range exported relative to the memory area's
   `__OVL_START__` so the GOS writer shifts them while fixed kernel/ZP/library symbols
   stay absolute. `tools/cc-build.py` extracts the body and fixup table from the GOS
   container, refuses writable DATA/BSS, checks the entry at the window start, and packs
   the overlay files and build stamp.

### Task modes and header flags in C

Every C task is `KF_RELOCATABLE`. A `.tsk` also gets `KF_TAKES_ARGS` automatically (the
loader copies the command line into the instance buffer); a `.com` does not, because it
reads the shell's `cmdArgsBuf`. The manifest's task-mode fields map to the remaining header
flags:

| Mode | `tools/tasks.json` | Header flag | How it works | Notes |
|---|---|---|---|---|
| single-instance | *(default)* | none | A second `run` of the same name is refused with `? already running` | the safe default for a task that owns a resource or has one job |
| re-runnable | `"rerunnable": true` | `KF_RE_RUNNABLE` | each `run` loads a **fresh** copy of the code image, so globals, statics, BSS, the instance stack and the ZP window are private to that instance | use only when the pool can hold two copies and the task owns no shared hardware resource (`csprdm1` and `csprdm2` are re-runnable) |
| pinned | `"notEvictable": true` | `KF_NOT_EVICTABLE` | pool eviction never swaps this task out; it permanently costs its pages | use only when a cold restart would lose state the user cares about |
| reentrant | **not supported for C** | `KF_REENTRANT` | — | C globals, statics and the runtime's `argv`/stdio/error buffers live in the code **image**, which a reentrant task shares between instances; the shared BSS image and buffers would corrupt every instance. `cc-build.py` refuses `"reentrant": true`, and `check-task-headers.py` refuses a C binary carrying `KF_REENTRANT`. Write a reentrant (shared-code) task in assembly, where all mutable state lives in the instance buffer or declared ZP. |

`KF_NEEDS_SCREEN` and `KF_MALLOC_RAM` are defined in the header ABI but are not exposed by
the C build: the C `.tsk` startup allocates its own screen, and a C task takes pool memory
when it wants it with `kMalloc`/`malloc`.

### `.com` or `.tsk`: how the task starts

**`kind` in `tools/tasks.json` is the whole choice.** The source is the same ordinary C
(`int main (int argc, char **argv)`); the runtime's startup in `src/clib/start.s` adapts it
to one of the two task kinds. A task whose `main` takes arguments also needs
`"args": true` in its manifest entry; `main (void)` tasks omit it and do not link the
`argv` splitter.

| | `.com` | `.tsk` |
|---|---|---|
| `tools/tasks.json` | `"kind": "com"`, `"fsName": "name.com"` | `"kind": "tsk"`, `"fsName": "name.tsk"` |
| Start it from the shell | bare name: `hello a b` (never `run hello`) | `run ctsk one two` |
| Screen | shares the calling shell's screen (`kShareScreen(taskParent[slot])`, then `kLockScreen`); it does not own a surface | allocates its own 10 KB screen (`kAllocScreen(0, $0B, 0, 0, 0)`), disables the cursor and switches the display to it (`kSwitchView(slot)`) |
| Command line | the shell's `cmdArgsBuf` is split into `argv` | the loader copies the command line into the instance buffer (`KF_TAKES_ARGS`) and the runtime splits it |
| `GOS_COM` | defined at compile time (`-DGOS_COM=1`) | not defined |
| Returning from `main` | `gos_finish` unlocks the shared screen and exits; the shell prompt returns | the task exits and its surface is released; wait with `kWaitKey()` first if the user needs to see the result |
| Typical use | shell commands and small tools (`hello`, `cgets`, `cfs`, `cfp`) | full-screen programs, graphics and sprites (`ctsk`, `cgfx`, `cspr`, `csprm`, `csprdm1`, `csprdm2`) |

Both kinds are relocatable task binaries loaded into the pool; both appear in the REU
filesystem under `fsName`; both are built by `tools/cc-build.py` and seeded by
`tools/build-reu.ps1`. A `.com` must not call `kFreeScreen()` (it shares a surface it does
not own); a `.tsk` owns its surface and can call `kSwitchView (gos_sys (SYS_GETTID))` if it
needs to bring its screen back after another task took the display.

**The two manifest entries** (from `tools/tasks.json`):

```json
{ "name": "hello", "source": "src/c/hello.c", "origin": "$5000", "fsName": "hello.com",
  "kind": "com", "lang": "c", "dataSize": 128, "zpBase": "$02", "zpLen": "$50",
  "args": true },

{ "name": "ctsk", "source": "src/c/ctsk.c", "origin": "$5000", "fsName": "ctsk.tsk",
  "kind": "tsk", "lang": "c", "dataSize": 128, "zpBase": "$02", "zpLen": "$50",
  "args": true }
```

Build one, both or the whole tree, then seed the REU image:

```bash
# Windows: $env:CC65_DIR='C:\tools\c64\cc65\bin'   (or set vs64.cc65InstallDir once)
# Linux/macOS: export CC65_DIR=/path/to/cc65GordonOS/bin   (or set vs64.cc65InstallDir once)
python tools/cc-build.py --only hello        # compile the .com only
python tools/cc-build.py --only ctsk         # compile the .tsk only
python tools/cc-build.py                     # every C task
# seed both REU images (close VICE first; build-tasks.ps1 also records the
# build stamp build-reu.ps1 requires and compiles every C task):
powershell -NoProfile -ExecutionPolicy Bypass -File tools/build-tasks.ps1   # Windows
pwsh -NoProfile -File tools/build-tasks.ps1                                  # Linux/macOS
powershell -NoProfile -ExecutionPolicy Bypass -File tools/build-reu.ps1     # Windows
pwsh -NoProfile -File tools/build-reu.ps1                                    # Linux/macOS
```

In VS Code, **F5 → Build & Launch with fresh REU** runs the same chain (kernel → *Build
dynamic tasks* including `cc-build.py` → *Build REU*) and boots the new image. At the shell:

```
hello a b          <- .com: bare name, only a space before its arguments
run ctsk one two   <- .tsk: run, then the task name and its arguments
```

`argv[0]` is always the task's own name (`kGetTaskName`, converted to ASCII); `argv[1..]`
are the space-split arguments. Both manifest entries carry `"args": true` for a `main`
that takes `argc`/`argv`. The same source can serve both kinds when it needs to adapt;
the build defines `GOS_COM` for the `.com` build only:

```c
#include <stdio.h>
#include <gos.h>

int main (int argc, char **argv)
{
    int i;

#ifdef GOS_COM
    printf ("a .com: this is the shell's screen (run it by bare name)\n");
#else
    printf ("a .tsk: this is my own screen (start it with 'run')\n");
#endif
    printf ("argc=%d\n", argc);
    for (i = 0; i < argc; ++i) {
        printf ("argv[%d]=%s\n", i, argv[i]);
    }
#ifndef GOS_COM
    printf ("press a key to exit\n");
    kWaitKey ();                           /* keep a .tsk's screen visible */
#endif
    return 0;
}
```

## Complete examples

### A `.com` program (`src/c/hello.c`)

The end-to-end `.com` proof: `printf`, a recursive helper, `argv` and a `malloc`/`free`
round trip. Built from the `hello` manifest entry above; run it as `hello a b`.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <gordonos.h>

static const char *const names[3] = { "one", "two", "three" };

static unsigned char fib (unsigned char n)
{
    return n < 2 ? n : (unsigned char)(fib (n - 1) + fib (n - 2));
}

int main (int argc, char **argv)
{
    unsigned char i;
    int k;
    char *buf;

    printf ("hello from C (%d bytes of %s)\n", 1 + 1, names[2]);
    for (i = 0; i < 10; ++i) {
        printf ("fib(%d) = %d\n", i, fib (i));
    }

    printf ("argc=%d", argc);
    for (k = 0; k < argc; ++k) {
        printf (" [%s]", argv[k]);
    }
    kNewline ();

    buf = malloc (300);                 /* two pool pages */
    if (buf != 0) {
        strcpy (buf, "malloc'd 300 bytes");
        printf ("%s\n", buf);
        free (buf);
    } else {
        printf ("malloc failed\n");
    }
    return 0;
}
```

### A `.tsk` program (`src/c/ctsk.c`)

Same C shape, `"kind": "tsk"` in its manifest entry; `start.s` gives it its own screen and
the loader delivers `one two` in the instance buffer. Started with `run ctsk one two`; it
waits for a key so the screen can be read before it exits.

```c
#include <stdio.h>
#include <gordonos.h>

int main (int argc, char **argv)
{
    int i;

    printf ("ctsk: a C .tsk on its own screen\n");
    printf ("argc=%d\n", argc);
    for (i = 0; i < argc; ++i) {
        printf ("argv[%d]=%s\n", i, argv[i]);
    }
    printf ("ctsk: done - press a key\n");
    kWaitKey ();
    return 0;
}
```

### A `.tsk` graphics program (`src/c/cgfx.c`)

A `.tsk` is the usual shape for a drawing task because it owns its screen. `start.s` has
already allocated and switched to it; the program draws, then waits.

```c
#include <stdio.h>
#include <gos.h>

int main (void)
{
    unsigned char slot = gos_sys (SYS_GETTID);

    kClearBitmap (0);
    kSetGfxMode (0);
    kSetGfxColor (0, 0);
    kSetGfxColor (1, 0);
    kFillMatrix (0x1E);
    kGfxString (16, 8, "C GFX DEMO", 7);
    kBox (20, 40, 100, 50, 2);
    kFillBox (30, 60, 30, 20, 5);
    kLine (140, 40, 280, 170, 3);
    kCircle (240, 100, 40, 6);
    kEllipse (100, 150, 50, 25, 7);
    kPlot (300, 20, 1);
    kFloodFill (35, 65, 4);
    kSwitchView (slot);
    kWaitKey ();
    return 0;
}
```

More complete examples — filesystem round trips, overlay switching and the floating-point
wrapper — are in [c-reference.md](c-reference.md); every demo under `src/c/` is a complete
program as well. `src/c/covl.c` with `src/c/covl_ov0.c` and `src/c/covl_ov1.c` is the
overlay example: the two overlay sources are ordinary C functions compiled by
`tools/cc-build.py` into `covl.ovl` and `covl.ov1`, loaded through the generated
`gos_ov_*` helpers in `<gordonos.h>`.

## Overlays in C

A C task gets overlays by adding an `overlays` object to its `tools/tasks.json` entry:

```json
"overlays": { "size": 128, "files": [
    [ { "source": "src/c/covl_ov0.c", "entry": "covl_ov0" } ],
    [ { "source": "src/c/covl_ov1.c", "entry": "covl_ov1" } ]
] }
```

`files` is one list of overlays per overlay file (or `sources` for a single file);
`size` is the shared window, 1–4,096 bytes. `tools/cc-build.py` compiles each source,
links it at the task's window address against the resident task's symbols, derives its
relocatable fixups and writes `<stem>.ovl`, `<stem>.ov1`, ... beside the task; it also
generates the window array (`gos_ov_window`) and the control block in the task. Each
source's `entry` function must be its first function and non-static; the overlay may
call resident task functions and globals, and may use read-only `const` data, but the
build refuses writable `DATA`/`BSS` because an overlay is reloaded from its file and
holds no state. Any library binding called from an overlay must already be linked into
the resident task so the task's `libMask` includes it.

```c
unsigned char (*fn) (void) = (unsigned char (*)(void))gos_ov_window;
unsigned char r = gos_ov_enter (0);
if (r == 0) {
    printf ("covl: overlay 0 = %u (want 42)\n", (unsigned)fn ());
    gos_ov_leave ();
}
```

`gos_ov_init` returns 0 on success and 1 when an overlay file is missing or belongs to
another build. `gos_ov_enter` loads the overlay (or returns 0 at once if it is already
resident and not busy), increments the depth guard and returns 0 or an `OV_ERR_*` code;
`gos_ov_leave` releases the depth guard. `gos_ov_change` is the same load without the
depth bracket. See [c-reference.md](c-reference.md) for the API and
`lib-overlay.md` / `writing-relocatable-tasks.md`
section 16 for the file format and rules.

## Threads in C

GordonOS runs a thread child as a separate task with its own slot, hardware stack, ZP window
and saved context, but it executes the parent's code pages. `src/clib/thread.s` adds a small
C runtime over `SYS_THREADSPAWN`; `src/clib/sem.s` adds `gos_sem_*` wrappers over the
kernel's `SYS_SEMWAIT`/`SYS_SEMSIGNAL` syscalls for synchronising parent and children:

```c
#include <stdio.h>
#include <gos.h>

static volatile unsigned char ticks;

static void worker (void)
{
    for (;;) {
        ++ticks;
        gos_sys (SYS_YIELD);
    }
}

int main (void)
{
    int h = gos_thread_spawn (worker);

    if (h >= 0) {
        gos_sys (SYS_YIELD);
        gos_thread_kill ((unsigned char)h);
        printf ("ticks after kill: %u\n", (unsigned)ticks);
    }
    printf ("done\n");
    return 0;
}
```

- `int gos_thread_spawn (void (*fn)(void))` registers a `void fn(void)` child and returns its
  handle `0..3`, or `-1` when all four thread-table entries are in use or the kernel refuses
  the slot. `GOS_THREAD_MAX` is 4.
- `int gos_thread_spawn_arg (int (*fn)(void *), void *arg)` registers an `int fn(void *p)`
  child. The pointer argument arrives in `A/X` (cc65's single-argument convention), and the
  child's 16-bit return value is captured when it returns.
- `int gos_thread_join (unsigned char handle)` yields until the child's function returns,
  kills and reaps the child slot, and releases the handle. It returns the child's 16-bit
  result for `gos_thread_spawn_arg`, or `0` for a `gos_thread_spawn` child or an
  invalid/already-reaped handle. `gos_thread_kill (handle)` kills the child early and
  releases the handle.
- `int gos_thread_self (void)` returns the calling child's handle (`0..3`), or `-1` in the
  parent. Each child records its own task slot at entry, so `gos_thread_self()` is valid
  even if the child runs before the parent stores the spawned slot.
- Each child gets its own 128-byte C software stack in the task's BSS (one per thread-table
  entry). The runtime sets cc65's `sp` to that stack before calling `fn`; a function that
  returns normally reaches a shared trampoline that marks it finished and exits the child
  through `SYS_EXIT`.
- The child registers the parent's compiled zero-page window (`GOS_ZP_BASE` / `GOS_ZP_LEN`)
  so the scheduler saves and restores its ZP copy.
- **All C globals, statics and BSS are shared** with the parent — there is no per-thread
  image, data segment or TLS. Child and parent see the same variables, and the child's
  `dataPtr` is not a private instance buffer, so do not call `gos_data()` in a child.
- **The C library is not thread-safe.** `printf`/`sprintf`, stdio streams, `malloc`/`free`
  (the instance heap and cc65 heap state), `errno` and the rest of the shared runtime keep
  state shared by every child and the parent. Call library functions only in the parent, or
  guard them with a `gos_sem_*` semaphore; a child should limit itself to its own globals,
  kernel bindings and the `gos_thread_*`/`gos_sem_*` helpers.
- The child does not run `crt0` or `main`; it starts at the trampoline with the
  parent's compiled code and globals. Do not call `exit`/`_exit` or return from `main` in a
  child, do not call `kFreeScreen`/`kUnlockScreen` on the parent's surface, and **do not
  enter an overlay from a thread child** — overlay windows belong to the main thread only.
- **Join or kill every child before the parent returns from `main`.** A normal parent exit
  does not cascade to thread children: the kernel holds an orphaned child whose parent is
  dead, but its task slot is not reclaimed and its code pages are gone. Killing the parent
  with `SYS_KILL` (or pool eviction) does cascade to its thread subtree.
- Synchronise by yielding (`gos_sys (SYS_YIELD)`), using IPC, waiting in
  `gos_thread_join`, or using a semaphore. Shared variables are ordinary memory with no
  implicit lock; keep each variable owned by one thread or protect a multi-byte update with
  a semaphore or another explicit protocol.

### Semaphores in C

`src/clib/sem.s` wraps syscalls 10/11 for task and thread synchronisation. The kernel has
four counting semaphores: index **0 is the screen lock** and indices **1-3 are for tasks**.
The C wrappers ignore any index outside `1..3`, including 0, so a bad index cannot touch the
screen lock or read past the published table.

```c
gos_sem_init (1, 0);          /* semaphore 1 starts unavailable (a signal token) */
gos_sem_wait (1);             /* blocks, yielding inside the kernel, until signalled */
gos_sem_signal (1);           /* releases one slot; count caps at 255 */
```

- `void gos_sem_init (unsigned char index, unsigned char count)` initialises semaphore
  `index` (1-3) to `count` (0-255) by an atomic store to the published `semCount` byte and
  clears its owner record. Call it before any child that uses the semaphore can run.
- `void gos_sem_wait (unsigned char index)` acquires one slot, blocking and yielding inside
  the kernel when the count is 0. There is **no timeout, cancellation or try-wait**.
- `void gos_sem_signal (unsigned char index)` releases one slot. A count of 1 behaves as a
  mutex (the kernel records the owner on the 1->0 transition); counts above 1 are counting
  semaphores.
- A child can call `gos_sem_signal` or `gos_sem_wait`; the parent can wait for a child's
  signal, or both can use a semaphore as a mutex around shared variables.

`cthread` (`src/c/cthread.c`) is the worked demo: two C workers each yield while summing
`1..10` and `1..5` (the parent joins both, returns 0 and prints `55` and `15`), a spinning
worker is spawned and killed, `gos_thread_spawn_arg` passes a pointer and returns a result
with `gos_thread_self`, and a child signals semaphore 1 while the parent waits. It also
exercises counting semaphore 2 and the out-of-range guards. The `gos_thread_*` and
`gos_sem_*` declarations live in `<gos.h>`.

## A larger C task: GordonChess (`grchess`)

`grchess` (`src/c/grchess/`) is the port of the public-domain `cc65-Chess`
program (Stefan Wessels; upstream `StewBC/cc65-Chess`, Unlicense — see
`src/c/grchess/LICENSE` and `NOTICE`). It shows what the C runtime and kernel
facilities can do together without `gfx.lib` or `stdio.lib`:

- The 40x25 screen is drawn with the custom-glyph writer `kPrintGlyphAt`: each
  chess square is a 4x3 block of 8x8 glyph cells built from deduplicated piece
  data; labels, menus, messages and the move log use `kPrintCharAt` and
  `kSetTextColor`. It carries no `gfx.lib` bit.
- The board drawing/log/message code, the menu/welcome code and the board
  logic are three **REU overlays** (`grchess.ovl`) loaded through
  `overlay.lib`; the resident platform keeps only keyboard polling, the mouse
  pointer and wrapper stubs, so the task fits the pool with 107 code pages plus
  `sprite.lib` (1), `mouse.lib` (1) and `overlay.lib` (5).
- The 1351 mouse drives an on-screen pointer made from two sprites
  (`pointer.spr`: fill and outline) through `sprite.lib`, with the upstream
  `PLAT_CURSOR_JUMP` cursor hook; keyboard and mouse both play. No joystick is
  used.
- The 128-entry undo ring lives in the task's 4 KB per-slot REU workspace and
  is read/written with `kReuToC64`/`kReuFromC64`; the board drawing code and
  the move engine stay resident/overlaid as above. Search runs on a 1 KB
  alternate C stack in the idle tail of the overlay window, with the
  overwritten overlay bytes saved to/restored from REU workspace offset 2048
  by `_grRunSearchOnAltStack`; the normal 255-byte instance stack is too small
  for deeper searches (measured 224/255 bytes at Very Easy).

`grchess` also carries local `_gos_sys` and `grSpriteSheet` helpers
(`src/c/grchess/gosshim.s`) so it does not link the shared `stdio.lib` runtime
that the other C tasks carry; it uses `kPrintGlyphAt`/`kPrintCharAt` shims
through small resident helpers. Its build entry is in `tools/tasks.json` with
the three overlay sources in `"overlays"`. `tests/py65/grchess.py` is the focused
test; the player guide is [grchess.md](grchess.md).

## The runtime: `src/clib/`

| File | Holds | Size |
|---|---|---|
| `crt0.s` | `STARTUP`: `sp = dataPtr + dataSize`, `initmainargs` (a 1-byte `rts`), `jsr _gos_start` (display, arguments and `main`), exit through `SYS_EXIT` | 25 B |
| `zeropage.s` | the fixed C zero page layout in the `CRT_ZP` segment: `c_sp`, `sreg`, `regsave`, `ptr1..4`, `tmp1..4` and the 16-byte `regbank` | 36 B ZP (fixed block, shared with runtime libraries) |
| `args.s` | `gos_args` (the argv splitter) and `gos_argc`/`gos_argv` (aliased as `__argc`/`__argv`); linked when the manifest says `"args": true` or a source uses those symbols | 213 B code + 116 B BSS |
| `gosdata.s` | `gos_data`: return the scheduler-managed instance pointer (`dataPtr`); its own archive member so tasks that never call it do not link it | 5 B code |
| `start.s` | `gos_start` (the `.com`/`.tsk` split, arguments and `main`) and `gos_finish` | 40 B code + 1 B BSS (`.com` without arguments), 72-73 B with arguments; 41 B for `.tsk` |
| `write.s` | `_write`: ASCII → screen code → `kPrintChar`, newline through `kNewline`; fds 3..7 tail-jump directly to `_gos_file_write` | linked when cc65 stream output (`putchar`/`fwrite`/`write`) is used; pulls the file write handler and `LIB_FSWRITE` |
| `read.s` | `_read`: keyboard → buffered line editor → ASCII for cc65's stdio input; fds 3..7 tail-jump through `_gos_file_read_vec` | 236 B code + 68 B BSS plus the fd-dispatch branch; linked on `fgets`/`getchar` |
| `file_dispatch.c` | zero-initialised `_gos_file_read_vec` function-pointer vector; linked only when `_read` or a file hook is linked | 2 B BSS |
| `file_state.c` | task-local fd table (five `gos_file_record`/position/flags slots for fds 3..7) | 40 B BSS, linked only with a file hook |
| `file_util.c` | shared ASCII name validation and fd allocation helpers | task-local member, linked with `open`/`fopen_sized` |
| `file_open.c` | `open`: ASCII name checks, existing-file `O_RDONLY`/`O_WRONLY`/`O_RDWR` via `kReuOpen`, fd allocation, installs the read vector for readable modes; create/truncate/append flags return `EINVAL` | task-local member, linked when `fopen`/`open` is used (brings `LIB_FSREAD`) |
| `file_close.c` | `close`: release an fd slot, `EBADF` for a bad fd | task-local member, linked when `fclose`/`close` is used |
| `file_lseek.c` | `lseek`: 16-bit position tracking with `SEEK_SET`/`SEEK_CUR`/`SEEK_END` | task-local member, linked when `fseek`/`ftell`/`lseek` is used |
| `file_read.c` | `gos_file_read`: `kReuReadAt` for fds >= 3, EOF-clamped actual count, position update | task-local member, linked when the read vector is installed |
| `file_write.c` | `gos_file_write`: `kReuWriteAt` for fds >= 3, all-or-nothing capacity check (`ENOSPC`), read-only `EBADF`, position update | task-local member, tail-jumped from `_write` (brings `LIB_FSWRITE`) |
| `file_sized_util.c` | shared sized-create core: name/size/used checks, `kReuCreate` + resident `kReuFindFile` record + `fdopen`, existing-file capacity check | task-local member, linked with any `fopen_sized*` wrapper |
| `file_sized.c` | `fopen_sized(name, size)`: write-only sized create (`"w"` deviation) | task-local member, linked when `fopen_sized` is called (brings `LIB_FSWRITE` only) |
| `file_sized_rw.c` | `fopen_sized_rw(name, size)`: sized create with read+write (`"w+"` deviation), installs read vector | task-local member, linked when called (brings `LIB_FSREAD`+`LIB_FSWRITE`) |
| `file_sized_append.c` | `fopen_sized_append(name, size, used)`: fixed-capacity append write-only with explicit logical end; creates or opens matching size | task-local member, linked when called (brings `LIB_FSWRITE` only) |
| `file_sized_append_rw.c` | `fopen_sized_append_rw(name, size, used)`: fixed-capacity append read+write, reads/SEEK_END at logical end | task-local member, linked when called (brings `LIB_FSREAD`+`LIB_FSWRITE`) |
| `file_path_util.c` | ASCII path validation (1-31 chars), slash test, dir.lib/fswrite errno mapping | task-local member, linked by path/mutation functions |
| `file_open_path.c` | `open_path(path, flags)`: existing file through `kDirOpenPath` | task-local member, linked when called (DIR + FSREAD, plus FSWRITE via `_write`) |
| `file_fopen_path.c` | `fopen_path(path, "r"|"r+")`: existing file stream through `kDirOpenPath` | task-local member, linked when called (DIR + FSREAD) |
| `file_sized_path_util.c` | path-aware sized create/open core (`kDirOpenPath`/`kDirCreatePath`) | task-local member, linked with `fopen_sized*_path` |
| `file_sized_path.c`, `file_sized_rw_path.c`, `file_sized_append_path.c`, `file_sized_append_rw_path.c` | path-aware sized wrappers | one archive member each; `_rw` variants bring FSREAD |
| `file_remove.c` | `remove(name)`: file delete through `kReuDelete` (leaf) or empty-directory `kDirRmdir` | task-local member, linked when `remove` is called (FSWRITE + DIR) |
| `file_rename.c` | `rename(old,new)`: flat names `kReuRename`, path forms `kDirRenamePath` | task-local member, linked when `rename` is called (FSWRITE + DIR) |
| `file_mkdir.c`, `file_rmdir.c`, `file_chdir.c` | `mkdir`/`rmdir`/`chdir` through `kDirMkdir`/`kDirRmdir`/`kDirSetCwd` | one member each, DIR only |
| `file_getcwd.c` | `getcwd(buf, size)`: `kDirGetCwd` + parent walk with `kReuDirEntry`, 31-char path | task-local member, linked when called (DIR + FSREAD) |
| `include/gosstdio.h` | public header for the `fopen_sized*` extensions | — |
| `waitkey.s` | `gos_wait_any_key` (blocking ring read for command tasks without kbFocus) and `gos_poll_break` (non-blocking RUN/STOP check) | linked when a task uses the helpers |
| `charset.s` | `gos_to_screen` / `gos_to_ascii` and the 96-byte table; built into `stdio.lib` as the shared `kCrtToScreen`/`kCrtToAscii` entries | in `stdio.lib` (lib 14) |
| `conv.s` | `_gos_scr1`/`_gos_scr2` (fixed 16-byte screen-code name buffers), `_gos_asc_inplace`, `_gos_dynbuf`, `_gos_err`, one archive member each; the shared conversion loop is `conv_common.s` in `stdio.lib` | linked by the shims that need each helper |
| `fsres.s` | the shared 0/1 result tail of the filesystem shims | 21 B when a shim uses it |
| `heap.s` | task-local `malloc`/`free`: 1-253-byte requests are suballocated from 256-byte `kMalloc` slabs (free-list reuse, split remainders; another page only when no free block fits); larger requests use page-granular `kMalloc`/`kFree` | split into `rt_heap_malloc.o`/`rt_heap_free.o`, linked only when called |
| `heapvars.s` | task-local BSS slab/free-list head pointers for `heap.s` | 4 B BSS, linked with `heap.s` only |
| `stdio_heap.s` | the shared `stdio.lib` `kCrtMalloc`/`kCrtFree` entries: page-granular `kMalloc`/`kFree` wrappers (not the C `malloc`/`free` binding) | in `stdio.lib` (lib 14) |
| `printf.s` | the hand-written 6502 `printf`, the shared `kCrtPrintf` entry | in `stdio.lib` (lib 14) |
| `sprintf.s` | the hand-written buffer formatters (`sprintf`, `snprintf`, `vsprintf`, `vsnprintf`) | 1,581 B code + 5 B ZP; linked when called |
| `fmtvars.s` | zero page shared by `printf.s` and `sprintf.s`, in the fixed `CRT_ZP` block after `zeropage.s` | 31 B ZP |
| `puts.s` | `puts`: ASCII through `gos_to_screen` + `kPrintChar`, `\n` through `kNewline`; the shared `kCrtPuts` entry | in `stdio.lib` (lib 14) |
| `gossys.s` | `gos_sys` wrapper around the kernel syscall dispatcher; the shared `kCrtSys` entry | in `stdio.lib` (lib 14) |
| `conv_common.s` | shared screen-code name conversion loop behind `_gos_scr1`/`_gos_scr2`; the shared `kCrtScrCommon` entry | in `stdio.lib` (lib 14) |
| `stdio.lib` | lib 14, lazy: `printf.s`, `puts.s`, `stdio_heap.s`, `charset.s`, `gossys.s`, `conv_common.s` and the fixed `CRT_ZP` runtime — built by `cc-build.py` from the `stdio` manifest entry | <!-- BEGIN GENERATED:stdio.summary_shared -->1,530 B shared (6 pool pages)<!-- END GENERATED:stdio.summary_shared --> |
| `atoi.s` | `atoi` and `atol`: one 32-bit wrapping decimal parser | 203 B code; linked when called |
| `fphelpers.s` | compiler runtime helpers over `kFpCall`: arithmetic, comparisons, int conversions, unary negation | task-local archive member linked when float operators/conversions are used (brings `LIB_FP`) |
| `mathhelpers.s` / `math.c` | `<math.h>` functions (`sqrt`, `exp`, `log`, `sin`, `cos`, `tan`, `atan`, `fabs`, `floor`, `pow`, and C-level `ceil`, `trunc`, `round`, `fmod`, `log10`, `asin`, `acos`, `atan2`, `sinh`, `cosh`, `tanh`) | task-local members, linked only when a math function is called |
| `fp_ftoa.c` | task-local `%f` decimal helper (4-byte float to text) | linked only with `"float-printf"` tasks |
| `errno.c` | portable bridge to cc65's `_directerrno` for the buffer formatter error paths | 13 B code; linked with `sprintf.s` |
| `gos.s` | **generated** from `gos.spec`: the absolute aliases | 0 B for the aliases |
| `libc.s` | **generated** from `libc.spec`: absolute C-name aliases for the shared runtime entries (`_printf`, `_puts`, `_gos_to_screen`, `_gos_to_ascii`, `_gos_sys`, `_gos_scr_common`) | 0 B for the aliases |
| `libc.spec` | the C-name binding table (`_printf` -> `kCrtPrintf` and the other shared runtime entries) | — |
| `shims.s` | every shim (split into one object per row, so the archive pulls only what is called) | 4-101 B each |
| `thread.s` | `gos_thread_spawn` / `gos_thread_spawn_arg` / `gos_thread_join` / `gos_thread_kill` / `gos_thread_self`, shared entry/finish trampolines and four 128-byte C thread stacks | — (not linked in `hello`; linked when a thread helper is called) |
| `sem.s` | `gos_sem_init` / `gos_sem_wait` / `gos_sem_signal` wrappers over syscalls 10/11 with 1-3 index guards | — (linked when a semaphore helper is called) |
| `gos.spec` | the binding table — one row per kernel entry | — |
| `include/gordonos.h` | **generated**: every binding's prototype, `SYS_*`, `LIB_*`, header flags | — |
| `include/gos.h` | hand-written runtime declarations: `gos_sys`, `gos_to_screen`/`gos_to_ascii`, `gos_data`, `gos_args`, `gos_argc`/`gos_argv`, `gos_thread_*`, `gos_sem_*` | - |
| `include/gordonos_extra.h` | hand-written structs, constants and prototypes the generated header needs, including the `gos_ov_*` overlay helpers | — |

The fork's `gos.lib` (built from cc65's `none` runtime sources) is the libc: `string.h`, `ctype.h`, `stdlib.h` (`strtol`, `rand`, `qsort`,
...), `putchar`, `fgets`, `getchar` and the rest work unchanged. The runtime replaces the
`_write`/`_read` hooks, `malloc`/`free` (cc65's heap needs a linker `HEAP` area a task has no
room for), `crt0`/`initmainargs`, `printf`, `puts`, the buffer formatter
family (`sprintf`, `snprintf`, `vsprintf`, `vsnprintf`), `atoi`/`atol`, and the
native float/math runtime helpers. `printf` and `puts` are the shared entries of
`stdio.lib` (`src/clib/printf.s`, `puts.s`, `charset.s`, `gossys.s` and
`conv_common.s`), bound through the generated `libc.s` aliases; the buffer formatters,
`atoi`/`atol`, `fphelpers.s`, `mathhelpers.s`/`math.c` and `fp_ftoa.c` are task-local
archive members. `malloc`/`free` are task-local archive members (`heap.s` split into
`malloc` and `free` objects, with `heapvars.s` BSS) linked only when called; they
implement the suballocator over `kMalloc`/`kFree`. The replacements implement cc65's
call and return semantics, including `snprintf`'s truncation and `errno` checks, `%n`,
and 32-bit `atoi`/`atol` wrapping.

The task-local runtime and shims are in one archive (`clib.lib`), so a program pays only
for what it reaches; `libc.s` provides the absolute symbols that route the shared
`stdio.lib` names (`printf`, `puts`, `gos_to_screen`, `gos_to_ascii`,
`gos_sys` and `_gos_scr_common`) and put `LIB_STDIO` into the derived `libMask`. `shims.s`, `conv.s` and `fp.s` are split
into one member per `.export` chunk at build time (for `fp.s` the five shared helpers are
one chunk and each wrapper is its own); the remaining modules are archived whole. The task body includes the BSS zeros and the loader DMAs the
whole body, so `crt0` has no `zerobss` pass.

The C text utilities (`more`, `manual`, `hex`, `grep`, `wc`, `sum`) live under `src/c/` and are built as `.com` commands through the same C toolchain.

Across the <!-- BEGIN GENERATED:c.task_count -->29<!-- END GENERATED:c.task_count --> C tasks, the task binaries total
<!-- BEGIN GENERATED:c.total_bytes -->103,783<!-- END GENERATED:c.total_bytes --> B
(<!-- BEGIN GENERATED:c.code_bytes -->83,651<!-- END GENERATED:c.code_bytes --> B of code and
<!-- BEGIN GENERATED:c.fixups -->6,325<!-- END GENERATED:c.fixups --> fixups).

## The two stacks

| Stack | Where | Size | Bound |
|---|---|---|---|
| hardware | page 1, one 256-byte REU image per task | **247 bytes** from SP = `$F7` | a `jsr` costs 2 bytes, and the kernel's IRQ/syscall frames share the page (~25-30 B) |
| software | the instance buffer (`dataSize`, max 255), growing down from `dataPtr + dataSize` | **128 bytes** with the manifest's `dataSize: 128` | locals, arguments and spills; `kMalloc` for anything larger |

All C tasks use `dataSize: 128`. The 704-byte instance heap is shared by the shell and
every spawned task's buffer, so a 255-byte buffer per C task exhausts it as soon as one C
task runs another (`cvol` spawning `ctime` failed with error 12, instance heap full). The
measured software-stack peaks under py65 are `hello` 28 B, `cstring` 75 B and `ctsk` 13 B,
so 128 bytes leaves a useful margin without costing the heap whole slots.

The hardware stack is the hard limit, so the language-subset rule is: **do not recurse
deeply**. The deepest a `printf` call reaches from the `$F7` task top was measured under py65
(`tests/py65/c_task_load.py`) at SP = `$DF`, 24 bytes down, including the `printf` frame and
its helper calls. A C call chain of ordinary depth is safe; a recursive descent over a big
tree is not. A bigger instance buffer means editing the manifest's `dataSize`, and a big
buffer belongs in `kMalloc` (which is page-granular and may evict another task when the pool
is full — state that in the task).

## The zero page window

Every C task carries a **fixed C runtime ZP block** (`CRT_ZP` segment): the 36-byte cc65
layout in `zeropage.s` (`c_sp`, `sreg`, `regsave`, `ptr1..4`, `tmp1..4`, and the 16-byte
`regbank`) followed by the 31-byte formatter state in `fmtvars.s` (67 bytes). It is
allocated once from the manifest's fixed-ZP claims — `crtZpReserved` plus every library's
`zpReserved` — and has the same address in every C task and in any shared runtime library.
With `sid.lib`'s `$02-$0A` and `fp.lib`'s `$90-$C5` the allocator places it at `$0B-$4D`;
if another library reserves part of that run, the allocator moves it to the next free run.
A `zpReserved` entry may omit `base` to have the build allocate a free run (and pass that
base to a C-built library); explicit claims are checked for overlap and must stay inside
`$02-$EF`.

The task's `zpBase`/`zpLen` window (DMA'd per switch) must cover the fixed runtime block
and every linked library's `zpReserved` range. Task-private `ZEROPAGE` — compiler locals,
`fpstr.s`'s 2 bytes, or `sprintf.s`'s 5 bytes when task-local — is a separate segment placed
in the lowest free run of the window that avoids all fixed claims; if it does not fit,
enlarge `zpLen`. The usual window is `$02/$50` (80 bytes; 67 fixed + 13 free before the
bounds), while `cfp` declares `$02/$C4` to cover `fp.lib`'s `$90-$C5`.
The kernel preserves the declared window across task switches. The cycle measurements pin
the 64-byte and 196-byte window arms: a switch with a 64-byte window costs 1,403 cycles
(vs 1,115 with none) and the 196-byte window 1,667 (`tools/cycle-ceilings.json`).

Adding a fixed-ZP range to a new library is one `zpReserved` field on its manifest entry;
no build-script change is needed. `cc-build.py --selftest` covers the allocator's move on
a synthetic conflicting claim, overlap refusal and length-only allocation.

## Bindings: every kernel entry, every library

A C program can call everything an assembly task can: the `$E000` jump table, the pinned
stubs that are not table entries (`kSprite*`, `kSpriteV*`, `kOv*`, `kSid*`, `kIpc*`,
`kLibHold`, `kJoyCall`, `kMouseCall`), the <!-- BEGIN GENERATED:lib.call_entries -->73<!-- END GENERATED:lib.call_entries --> library call rows and the 12 syscalls.

**`src/clib/gos.spec` has a row for every one of the <!-- BEGIN GENERATED:gos.entries -->131<!-- END GENERATED:gos.entries --> kernel entries and 12 syscalls:
<!-- BEGIN GENERATED:gos.alias -->25<!-- END GENERATED:gos.alias --> `alias`, <!-- BEGIN GENERATED:gos.shim -->98<!-- END GENERATED:gos.shim --> `shim`, <!-- BEGIN GENERATED:gos.unbound -->8<!-- END GENERATED:gos.unbound --> `unbound` (`kCrtPrintf`, `kCrtPuts`, `kCrtMalloc`, `kCrtFree`,
`kCrtToScreen`, `kCrtToAscii`, `kCrtSys`, `kCrtScrCommon`; `kCrtPrintf`, `kCrtPuts`,
`kCrtToScreen`, `kCrtToAscii`, `kCrtSys` and `kCrtScrCommon` map to `printf`, `puts`,
`gos_to_screen`, `gos_to_ascii`, `gos_sys` and `_gos_scr_common` in `src/clib/libc.spec`,
while `kCrtMalloc`/`kCrtFree` remain unbound legacy page-granular entries — C
`malloc`/`free` are task-local members in `heap.s`).** An `alias` is an absolute symbol (`.export _kPrintChar :=
$E003`), so cc65 emits `jsr $E003` with no wrapper; it is used only when the kernel entry
reads its 8-bit argument from A (cc65's `__fastcall__` convention). Everything else is a shim
in `shims.s` that pops its arguments from the software stack and loads the registers the
kernel documents (X, Y, `kArg`, `kPtr`, `srcPtr`), then tail-jumps to the kernel entry. A shim
that takes stack arguments is declared `__fastcall__` (the callee pops); an 8-bit return
value is promoted with `ldx #0` so the high byte of the C `int` is defined.

Conventions at the boundary:

- **Pointers**: an output pointer rides in A/X (the last `__fastcall__` argument); a
  two-pointer call puts the second on the software stack and a shim reads it with
  `ldy #$01 / jsr ldaxysp / jsr incsp2`.
- **Strings**: inside the C program strings are ASCII. A kernel string argument is a
  screen-code buffer, so the shim converts with `gos_to_screen` and converts results back
  with `gos_to_ascii` (file names go through `conv.s`'s fixed 16-byte buffers).
- **`kArg` blocks**: for calls that take a block (`kReuToC64`, `kSetTime`, `kAllocScreen`, the
  `*Call` selectors), the generated prototype takes the C values and the shim lays them into
  `kArg` in the kernel's order. `gordonos_extra.h` declares the hand-written structs and
  `gos_file_info`, `gos_dir_entry`, `gos_mouse`, `gos_sid_play`, the
  `JOY_*`/`MOUSE_*`/`OV_*`/`SPR_*`/`FP_*` constants, `gos_err` and the
  kernel data addresses (`GOS_REU_*`, `GOS_FRAME_COUNT`); `include/gos.h` declares the
  runtime's own `gos_sys`, `gos_to_screen`/`gos_to_ascii`, `gos_data`, `gos_args` and
  `gos_argc`/`gos_argv`.
- **Errors**: a kernel call that reports failure through the carry sets the runtime's
  `gos_err` byte (the FS calls return `0`/`1` as documented, and the shim stores the error
  code); a pointer-returning call returns `NULL`, a slot-returning one `-1`, etc. as its
  prototype says.
- **Syscalls**: `gos_sys (n)` (and the `kSyscall` binding) dispatch through the kernel;
  `SYS_*` constants come from the generated header. `gos_sys` returns the dispatcher's A in
  the low byte; `SYS_GETTID` gives the calling slot.
- **`*Call` selectors** (`kFpCall`, `kMouseCall`, `kJoyCall`): the shim takes the selector and
  the C argument/block, loads the documented registers, and returns the result or `-1`.

**`libMask` is derived from the link.** The ld65 map's *Imports list* names every binding the
program referenced; `cc-build.py` maps each to its library through the spec — including the
C names in `libc.spec` (`_printf` -> `kCrtPrintf`, `_gos_to_screen` -> `kCrtToScreen`, `_gos_sys` -> `kCrtSys` and the other `stdio.lib` entries) — and
ORs the bits into the header, so a program that calls one library entry carries exactly
that library's bit. A lazy library loads on the first call to its entry (`libLazy`), and an
eager one at spawn. `tools/check-pool-budget.ps1` reads the mask from the header and adds
the task's `$LiveLazy` row, which is how a C task's lazy libraries are counted.

## `printf` and the buffer formatters

`src/clib/printf.s` is a hand-written 6502 formatter, built into the shared `stdio.lib`
entry `kCrtPrintf` (`$0A76`; lib 14, lazy) and reached through the generated `_printf`
alias. It supports `%d %i %u %o %x %X %c %s %p %n %%`, the flags `- + space 0 #`, width
and precision (decimal digits or `*`, saturating at 255) and the `l` modifier for 32-bit
values. `\n` goes through `kNewline`; every other character goes through the shared
`gos_to_screen` entry + `kPrintChar`. `%n` writes the 16-bit count through
the pointer argument. It returns the number of characters printed.

`puts` is the second output entry of the same library (`kCrtPuts`, `$0A79`): it writes its
string and final newline directly through the screen path, with no `strlen` pass or `_write`
call; `putchar`/`fwrite` still go through `_write`. The formatter and `puts` use the fixed
`CRT_ZP` layout and the task's active zero-page window, so the same library serves every C
task and each task's in-progress state is preserved across task switches.

`src/clib/sprintf.s` provides `sprintf`, `snprintf`, `vsprintf` and `vsnprintf` with the same
conversions, flags, width/precision and `%n`, as task-local archive members linked only when
used. It writes directly into the destination buffer: `snprintf` writes at most `size - 1`
characters and NUL-terminates when `size > 0`, returns the untruncated length, accepts
`buf == NULL` only when `size == 0`, and returns `-1` with `errno = ERANGE` for
`size > 0x7FFF` or `EINVAL` for a NULL buffer with non-zero size (the same validation as
cc65). `sprintf(NULL, ...)` returns `-1` with `EINVAL`. `printf.s` and `sprintf.s` share
their 31-byte zero-page state through `fmtvars.s` at the same fixed `CRT_ZP` addresses;
each keeps its own formatter loop so `printf` pays no buffer dispatch cost.

`src/clib/heap.s` is a task-local runtime member (split into `rt_heap_malloc.o` and
`rt_heap_free.o`, linked only when called; `heapvars.s` adds 4 B BSS for the per-task
slab/free-list heads). It still uses `kMalloc`/`kFree`, but suballocates 256-byte slab
pages: a request of 1-253 bytes is a block inside an existing slab (1-byte size header,
minimum 3-byte block; 254 bytes of block area per page). `malloc` scans the free list for
the first fitting block, splits any remainder of at least 3 bytes back to the free list,
and calls `kMalloc` for one new page only when no free block fits. Larger requests
(254-65535 bytes) keep the page-granular `kMalloc` path (1-64 pages). `free` of a slab
pointer pushes the block onto the free list without calling `kFree`; a page-granular
pointer goes to `kFree`. `free(NULL)` is a no-op. `malloc(0)` returns `NULL`; a failed
`kMalloc` returns `NULL`. The shared `stdio.lib` entries `kCrtMalloc` (`$0A7C`) and
`kCrtFree` (`$0A7F`) remain page-granular `kMalloc`/`kFree` wrappers (now unbound from C
names; C `malloc`/`free` no longer enter `stdio.lib`). Each slab page is one kernel
`kMalloc` block, so the kernel's 8-block system table and 64-page per-task cap still
apply; free blocks are first-fit without coalescing (split remainders of at least 3 bytes
return to the free list), and `free` must receive a pointer `malloc` returned (not an
interior pointer). `atoi` and `atol` remain one hand-written 32-bit decimal parser in
`atoi.s`.

## C file streams over the REU filesystem

C tasks have cc65's file streams connected to the REU filesystem for flat bare
names through `fsread.lib`/`fswrite.lib`:

- Read-only streams: `fopen(name, "r")`, `fread`, `fgets`, `fgetc`, `fseek`, `ftell`,
  `rewind`, `fclose`; direct `open(name, O_RDONLY)`, `read`, `lseek`, `close`.
- Existing-file updates: `fopen(name, "r+")` and direct `open(name, O_RDWR)` /
  `open(name, O_WRONLY)` write in place within the file's existing fixed size; `write`,
  `fwrite` and `fputc` go through `fswrite.lib`.
- New fixed-size files (`<gosstdio.h>`): `fopen_sized(name, size)` creates a
  zero-filled write-only file of `size` bytes (1..65535, via `kReuCreate`);
  `fopen_sized_rw(name, size)` is the same with read+write access (a sized `"w+"`).
- Fixed-capacity append (`<gosstdio.h>`): `fopen_sized_append(name, size, used)`
  creates a zero-filled write-only file if absent, or opens an existing file whose
  physical size equals `size`; `used` (0..size) is the **explicit logical end**, so
  append writes start there, advance the end and are bounded by `size`.
  `fopen_sized_append_rw(name, size, used)` adds read access: reads stop at the logical
  end and `fseek(..., SEEK_END)` uses it. The FS stores only the fixed capacity, so a
  later reopen must pass the logical length again; no truncate/resize.
- Path-aware streams (`<gosstdio.h>`): `fopen_path(path, mode)` (`"r"`/`"r+"`),
  `open_path(path, flags)` (existing file, `O_RDONLY`/`O_WRONLY`/`O_RDWR`) and
  `fopen_sized_path`/`fopen_sized_rw_path`/`fopen_sized_append_path`/
  `fopen_sized_append_rw_path` resolve paths through `dir.lib` (`kDirOpenPath`,
  `kDirCreatePath`, cwd/rooted paths, components 1-11 chars, total path up to 31 chars).
  The flat `open`/`fopen`/`fopen_sized*` functions reject `/` so flat tasks keep their
  lean masks; path APIs derive `LIB_DIR` plus the relevant FS libraries.
- Standard mutation and directory functions: `remove(name)` (file or empty directory),
  `rename(old, new)` (flat names through `fswrite.lib`; path forms through `dir.lib`),
  `mkdir(name)`, `rmdir(name)`, `chdir(name)` and `getcwd(buf, size)` (31-character
  dir.lib paths; root is `/`; `getcwd` walks parent slots with `kReuDirEntry`). Errors
  map dir.lib/fswrite detail codes to `errno` (`ENOENT`, `EEXIST`, `EBUSY`, `ENOSPC`,
  `EACCES`, `EINVAL`, `EIO`, `ERANGE` for a short getcwd buffer).

The task-local hooks live in `src/clib/file_open.c`, `file_close.c`, `file_lseek.c`,
`file_read.c`, `file_write.c`, `file_sized.c` and `file_util.c`; the console `_read`
hook dispatches file descriptors at 3..7 through a small vector installed by `_open`,
and `_write` tail-jumps file descriptors to the write handler. A task that only uses
`printf`/`puts` or console reads does not load the file code. The standard `FILE` table
has `FOPEN_MAX = 8` entries: stdin/stdout/stderr plus at most five open files (fds 3..7);
the fd table is task-local and needs no kernel state.

**Limits and deviations.**

- Names are flat bare names of 1-11 characters (ASCII converted to screen codes at the
  shim boundary). Paths (`/`), empty names and names over 11 characters fail with
  `errno = EINVAL`; a missing file fails with `ENOENT`; no free fd gives `EMFILE`.
- `"w"`, `"w+"`, `"a"` and `"a+"` are rejected by `fopen` with `NULL` and
  `errno = EINVAL`. The REU filesystem's files are fixed-size: there is no truncate,
  append or resize. Use `fopen_sized(name, size)` to create a new file (it refuses an
  existing name with `EEXIST`; zero size or an invalid name is `EINVAL`; no space is
  `ENOSPC`), or `fopen(name, "r+")` to update bytes of an existing file within its size.
  `fopen_sized` is write-only; close it and reopen with `"r"`/`"r+"` to read it.
- Writes are all-or-nothing: a write beyond the fixed size (at EOF or past capacity)
  returns `-1` with `ENOSPC` (`fwrite` returns 0 and sets `_FERROR`; `clearerr` clears
  it); the file and position are unchanged. Writing through a read-only file fd returns
  `-1` with `EBADF`. Append writes ignore the current read position and always write at
  the logical end (`a+` leaves the position at the new end); there is no truncate or
  resize. For a plain sized `w+`, the physical file is `size` bytes from creation, so
  reads of the unwritten tail return zero bytes and `SEEK_END` is `size`; for an append
  file `SEEK_END` and reads use the logical end.
- `lseek` tracks a 16-bit position (0..65535) in the fd table; reads are EOF-clamped by
  `kReuReadAt`; writes are bounded by the record size; there is no buffering.
- Library masks: a read-only stream task derives `LIB_FSREAD` (2 pool pages, lazy); a
  write-only `fopen_sized`/`fopen_sized_append` task derives `LIB_FSWRITE` (8 pages,
  lazy; the record comes from resident `kReuFindFile`, so it needs no `FSREAD`);
  `fopen_sized_rw`/`fopen_sized_append_rw` and `"r+"`/read+write tasks derive both.
  Path streams and directory/mutation functions derive `LIB_DIR` (plus `LIB_FSREAD`
  for reads/getcwd and `LIB_FSWRITE` for writes/delete). All are lazy and load on the
  first call to one of their entries.

**Mode deviations from POSIX `fopen`.**

| Mode | Behaviour |
|---|---|
| `"r"` | Read-only existing flat file; `"r+"` adds in-place writes within its fixed size |
| `"w"` | Rejected with `EINVAL`; use `fopen_sized(name, size)` (new zero-filled fixed size, write-only) |
| `"w+"` | Rejected with `EINVAL`; use `fopen_sized_rw(name, size)` (read/write; physical size is `size`, unwritten tail reads zero) |
| `"a"` | Rejected with `EINVAL`; use `fopen_sized_append(name, size, used)` (fixed-capacity append at explicit logical end) |
| `"a+"` | Rejected with `EINVAL`; use `fopen_sized_append_rw(name, size, used)` (append writes at logical end; reads stop at it) |

There is no `fopen` create/truncate/append mode and no resize: writes past the fixed
capacity fail all-or-nothing with `ENOSPC`.

## Floating point: native `float` and `double`

The fork implements native C `float` and `double` on top of `fp.lib`. Both types are
4 bytes and alias the same EhBASIC external format (`[exp, signed m1, m2, m3]`, about 24
bits of mantissa or 7 decimal digits); `double` gives no extra precision. Supported:
literals (positive and negative), locals/globals/static initializers, arrays, structs
and pointers, `+ - * /`, comparisons, unary `-`/`+`/`!`, mixed int/float arithmetic,
casts to/from `int`/`unsigned int` (16-bit values, truncating toward zero; `unsigned int` covers 0..65535), compound assignment
(`+= -= *= /=`), `++`/`--`, `?:`, `&&`/`||`, function arguments and return values, and
`sizeof(float) == sizeof(double) == 4`.

Restrictions and semantics:
- No `long`/`unsigned long` conversions (compile-time diagnostic), and bitwise operators,
  shifts and `%` on float operands are rejected.
- `fp.lib` has no NaN/Inf; overflow/divide-by-zero/domain errors are not reported to C
  (results after an error are undefined). Do not divide by zero.
- `(int)` conversion uses `fp.lib`'s 16-bit fixed conversion, so values are limited to
  the 16-bit range; `FP_F2FX` range errors are ignored.

A task using float operators or math functions automatically gets `LIB_FP` in its derived
`libMask` (the helper archive members import `_gos_kFpCall`) and must declare a ZP window
covering `$90-$C5` (`cfp` uses `zpBase: "$02", zpLen: "$C4"`); the eager library costs 8
pool pages. `<math.h>` provides `fabs`, `floor`, `ceil`, `trunc`, `round`, `fmod`,
`sqrt`, `exp`, `log`, `log10`, `pow`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`,
`atan2`, `sinh`, `cosh`, `tanh`, plus `M_PI` and related constants. The compiler runtime
helpers live in `fphelpers.s` (arithmetic/comparisons/conversions), `mathhelpers.s` and
`math.c`; `fp_ftoa.c` is the `%f` helper. The old pointer-based floating-point wrapper API has been removed.

### `%f` formatting (task-local, opt-in)

Shared `stdio.lib`'s `printf` stays integer-only by default. Add `"float-printf"` to a
task's `ccOpt` list in `tools/tasks.json` to compile a task-local `printf`/`sprintf` with
`%f` support (using `fp_ftoa.c`):

```json
{ "name": "cfp", "ccOpt": ["whole-program", "gos-stack-opt", "gos-peephole", "float-printf"] }
```

`%f` consumes a 4-byte float vararg, supports flags `- + space 0`, width and precision
(default 6, truncated rather than rounded, capped at 20), and `%e`/`%g` are not implemented.
Formatting clamps values to 32767 and uses a static buffer (the formatter state is
non-reentrant, like the shared formatter). A task without `"float-printf"` does not
interpret `%f` and does not pay `LIB_FP` for formatting alone. `cfp` and
`tests/py65/c_float.py` exercise arithmetic, math, casts and `%f`.

## The charset: ASCII inside, screen codes at the edge

Inside the program everything is ASCII — string literals, format strings, `strcmp`,
`toupper`. At the I/O edge the runtime converts through the shared `gos_to_screen` /
`gos_to_ascii` entries in `stdio.lib` and their 96-byte table:

| Character | Code | Character | Code | Character | Code |
|---|---|---|---|---|---|
| `a`-`z` | `$01`-`$1A` | `A`-`Z` | `$41`-`$5A` | space - `?` | ASCII as-is (`$20`-`$3F`) |
| `_` | `$60` | `\` | `$A0` | `|` | `$5D` |
| `[` | `$1B` | `]` | `$1D` | `^` | `$1E` |
| `{` | `$74` | `}` | `$6A` | `@` | `$DE` |

This is the mapping the C64 keyboard produces (`keyTable`/`keyTableShift` in
`src/kernel/keyboard.inc`) and that `tools/build-reu.ps1` uses for `.pl` files and the seed
script for file names (including `[`, `]`, `^`).

**`~`, the backtick and DEL have no screen code.** They map to the substitute **`?`** (`$3F`),
as does any byte outside printable ASCII. In the reverse direction the first table match wins,
so `$3F` maps back to `?` and every supported character round-trips. C does not need `~`
(`!=`, `&&`, `||`, `!` are what ordinary code uses), and a backtick only ever appears in a
literal.

A `.c` source is not seeded into the REU filesystem and cannot be edited on the machine:
`gordon.fnt` has no glyph for several C punctuation characters and there is no C font. The
source of truth is `src/c/`.

## The C demos

Every library has a demo that visibly runs on the machine, plus the toolchain's own proofs
(`tools/tasks.json` entries with `"lang": "c"`). Each demo's source is a complete,
commented program under `src/c/`; the reference also shows full examples for each API group.

| Task | Kind | Code pages | Libraries | What it proves |
|---|---|---:|---|---|
| `hello` | `.com` | 6 | screen, stdio | the end-to-end proof: `printf`, `fib`, `argv`, `malloc`/`free` (task-local suballocator) |
| `cgets` | `.com` | 4 | screen, stdio | cc65's stdio input (`fgets` → `_read`) and the line editor |
| `ctsk` | `.tsk` | 3 | stdio | the `.tsk` path: own surface, own view, loader argv |
| `cstring` | `.com` | 6 | screen, string, stdio | `string.lib` calls, `kReadString` ASCII conversion, hand-written `puts`, and every `printf` format/flag/width/precision |
| `ctime` | `.com` | 2 | screen, time, stdio | `time.lib`: `kGetTime` printed as a clock |
| `cscreen` | `.com` | 2 | screen, stdio | `screen.lib` (`kViewScreen`, `kSetCursorColor`) and the scroll-region calls |
| `cfs` | `.com` | 13 | screen, fsread, fswrite, stdio | the REU filesystem: REU DMA, save/load/rename/create/open, read/write, dir page |
| `cvol` | `.com` | 3 | screen, stdio | `kDynLoad`, `kSyscall`, `kLibHold` |
| `cgfx` | `.tsk` | 5 | gfx, stdio | `gfx.lib`: plot/line/box/circle/fill/string on a bitmap surface |
| `cfp` | `.com` | 14 | screen, fp, stdio | native `float` arithmetic over `fp.lib` and task-local `%f` formatting (`float-printf`) |
| `csid` | `.com` | 5 | screen, sid, stdio | `sid.lib`: find and load a tune from the REU FS, then `kSidPlay` |
| `cipc` | `.com` | 6 | screen, ipc, stdio | `ipc.lib`: post/pick across a channel plus cooperative claim/owner/release (`ipc_claim`/`ipc_owner`/`ipc_release`) |
| `cmouse` | `.com` | 3 | screen, mouse, stdio | `mouse.lib` via `kMouseCall` |
| `cjoy` | `.com` | 2 | screen, joy, stdio | `joy.lib` via `kJoyCall` |
| `cspr` | `.tsk` | 5 | sprite, stdio | `sprite.lib`: sheet, frame, position, register and collision |
| `csprm` | `.tsk` | 7 | sprite, sprmult, stdio | `sprmult.lib`: virtual-sprite position, look, hide, update and off |
| `csprdm1` | `.tsk` | 12 | sprite, stdio | the straight C clone of `sprdemo`: eight coloured balls, fixed-point motion, wall bounces, ellipse ball-ball collisions, `q` exit and re-runnable |
| `csprdm2` | `.tsk` | 9 | sprite, stdio | the optimised C clone of `sprdemo`: the same sprite calls, with the update in `main`, register variables and the compact collision prefilter |
| `covl` | `.com` | 6 | screen, overlay, stdio | `overlay.lib`: two C overlays in `covl.ovl` and `covl.ov1`, the generated `gos_ov_*` glue, busy and range refusals |
| `cthread` | `.com` | 8 | screen, stdio | thread children: `gos_thread_spawn`/`spawn_arg`/`self`, join result, semaphores and shared globals |
| `grchess` | `.tsk` | 108 | sprite, mouse, overlay | **GordonChess**: the cc65 Chess port in three REU overlays (board/log/messages, menu/welcome, board logic), custom 8x8 glyph cells via `kPrintGlyphAt`, 1351 pointer sprite, REU undo ring; no `gfx.lib` and no `stdio.lib` |

Pool budget rows (with lazy libraries added) are all in `tools/check-pool-budget.ps1`; the
tightest C tasks are `cgfx` at 36 pages and `cfs` at 30 of 115. The measured case study of
`csprdm1` and `csprdm2` against the assembly `sprdemo`, and how to optimise cc65 C for
speed and size, is in `c-vs-assembly.md`.

## Tests and gates

| Gate | What it proves |
|---|---|
| `python tools/gen-clib.py -Check` (in `gates.yml` and `build-kernel.ps1`) | the binding table covers <!-- BEGIN GENERATED:gos.entries -->131<!-- END GENERATED:gos.entries --> kernel entries, 12 syscalls and every library row; the generated header, `gos.s` and `libc.s` match the specs |
| `python tools/cc-build.py --selftest` (`gates.yml`) | the fixup derivation accepts a valid body and refuses a byte that is not position-independent |
| `tools/check-task-headers.py` (build) | the C-built header is well-formed (magic, size identity, trailer offsets, fixups in range and increasing, `$FFFF`, `TASK_ABI` at 255, origin aligned) |
| `tools/check-pool-budget.ps1` (build) | the mask from the header plus the task's live lazy libraries fits the pool |
| `tests/py65/c_task_load.py` | `hello` runs relocated at pages `$60` and `$70` with the same output, `argc`/`argv`, a 2-page `malloc`/`free` through the task-local allocator; `ctsk` runs the `.tsk` path; `cgets` drives `_read` with echo, DEL and an empty line; `cstring` prints its `puts` line, string calls and every `printf` format; the deepest `printf` SP is recorded |
| `tests/py65/c_charset.py` | the converters in the relocated `stdio.bin` image match the keyboard and the seed script, the substitute for `~`/backtick/DEL, round trips, and the keyboard tables |
| `tests/py65/c_libmask.py` | every C demo's derived `libMask` is its expected set (every C task carries `STDIO` for the shared runtime/charset converters except self-contained `grchess`, which carries `SPRITE`+`MOUSE`+`OVERLAY`), and every library has a demo |
| `tests/py65/c_sprdem.py` | `csprdm1`, `csprdm2` and `sprdemo` make identical sprite calls over 120 frames: same RNG launch, colours, wall bounces and ball-ball collisions |
| `tests/py65/c_fp.py` | `cfp` runs native `float` and `%f` against the real `fp.lib` and prints the signed arithmetic and decimal values |
| `tests/py65/c_malloc.py` | compiles and runs `c_malloc_probe.c`: 10/20/50/150-byte allocations share one `kMalloc` page, freed blocks are reused at the same address, 1-byte blocks stay free-list safe, 254/600-byte requests fall back to `kMalloc`/`kFree`, and only page-granular frees reach `kFree` |
| `tests/py65/ipc_coop.py` | loads `ipc.lib` in py65 and checks cooperative channel ownership (`IPC_CTL_CLAIM`/`RELEASE`/`OWNER`), role enforcement on byte/block post and pick, mailbox 0 request/reply header convention, conflicting/wrong-role refusals, idempotent/force release and cooperative reclaim |
| `tests/py65/c_runtime.py` | a self-checking probe covers `puts` and `printf` through the real shared `stdio.lib`, all four buffer formatters (`%n`, truncation, NULL/size validation and `errno`), and `atoi`/`atol` |
| `tests/py65/c_float.py` | native float literals, arithmetic, comparisons, conversions, aggregates, functions, `<math.h>` and task-local `%f` (`printf`/`sprintf`/`snprintf`) against the real `fp.lib` |
| `tests/py65/c_overlay.py` | `covl` runs its compiled C overlays at two pool pages through `overlay.lib`, checks the stamps, fixups, busy/range refusals and the wrong-stamp init failure |
| `tests/py65/c_fsres.py` | the filesystem shims whose result tail changed (plus `kReuLoad`/`kReuFindFile`) return 0/1 with `gos_err`, convert names to screen codes and copy read/dir/find outputs back, on both success and failure |
| `tests/py65/c_stdio.py` | the read-only C stdio hooks over `fsread.lib`: `fopen("r")`/`fread`/`fgets`/`fgetc`/`fseek`/`ftell`/`rewind`/`fclose`, `"r+"` open/read, direct `open`/`read`/`lseek`/`close`, EOF/error cases, screen-coded names and the derived `LIB_FSREAD` mask |
| `tests/py65/c_stdio_write.py` | fixed-size C stdio writes over `fswrite.lib` and `fopen_sized*`: `fopen("r+")`, direct `O_WRONLY`/`O_RDWR`, capacity/read-only errors, `fopen_sized`, sized `w+` (`fopen_sized_rw`), fixed-capacity append with explicit logical length (`fopen_sized_append`/`_rw`), duplicate/zero/invalid-name/mismatch cases, persisted bytes and the derived `LIB_FSREAD`+`LIB_FSWRITE` mask |
| `tests/py65/c_stdio_path.py` | path-aware streams (`fopen_path`, `open_path`, `fopen_sized*_path`), flat/path `remove`/`rename`, `mkdir`/`rmdir`/`chdir`/`getcwd`, read-only/directory/capacity errors over a virtual directory tree, and the derived `LIB_DIR`+`LIB_FSREAD`+`LIB_FSWRITE` mask |
| `tests/py65/textutils.py` | executes the C text utilities over a virtual REU filesystem and checks their output and paging |
| `tests/py65/c_demos.py` | executes the remaining C demos (`ctime`, `cscreen`, `cfs`, `cvol`, `cgfx`, `csid`, `cipc`, `cmouse`, `cjoy`, `cspr`, `csprm`) against Python kernel traps, checking their output and kernel-call arguments |
| `tests/py65/c_zp.py` | the fixed `CRT_ZP` block matches the manifest's allocated layout in `csid`, `cfp` and `hello`; every task's window covers the fixed claims; `sid.lib`'s and `fp.lib`'s ranges stay clear of C symbols; a no-printf sid task uses the same fixed block |
| `tests/py65/c_thread.py` | `cthread` spawns, joins and kills its C thread children at two pool pages, checks argument/return and `gos_thread_self`, semaphore wait/signal and guards, with a separate slot and stack per child |
| `tests/py65/grchess.py` | `grchess` (GordonChess) renders the custom-glyph board through its overlays, plays E2-E4/E7-E5 by keyboard and by 1351 mouse pointer sprite, uses the REU undo ring and gets a Very Easy AI reply |
| `tests/py65/gfx_string.py` | `kGfxString` leaves `dataPtr` unchanged, so the task's instance-buffer record keeps its base |
| `tools/measure-cycles.py --max tools/cycle-ceilings.json` | the 64-byte and 196-byte zero-page window switch costs are within their ceilings |

`tools/py65c.py` is the harness the tests share: it loads a C task binary at a chosen pool
page, applies the fixup table, serves the kernel jump table from Python (screen, syscalls,
string calls, `kMalloc`, screen allocation), loads `tasks-out/stdio.bin` at the top of the
pool when the task's `libMask` declares `LIB_STDIO` and routes the `kCrt*` call rows to its
relocated entry table, and reports the deepest SP reached.

## Do and do not

**Do**

- Write ordinary cc65 C; include `<gordonos.h>` (or `<gos.h>`) for the kernel API.
- Use native `float`/`double`, `<math.h>` and `%f` (with `"float-printf"` in `ccOpt`) for floating point.
- Keep calls shallow and locals small; put big buffers in `malloc`/`kMalloc` (128-byte
  instance buffers are shared through the 704-byte instance heap).
- Check return values and `gos_err` on failure.
- Keep strings ASCII in C; bindings convert to screen codes at the kernel edge.
- Animate on `GOS_FRAME_COUNT` changes (or `kWaitKey`/`SYS_YIELD`), not on scheduler ticks.
- Let the linker derive `libMask`; set only `kind`, `dataSize`, `zpBase`/`zpLen` and
  `"args": true` (only when `main` takes arguments) in `tools/tasks.json`.
- Join or kill every C thread child before `main` returns, and do not enter overlays or
  call `gos_data()` from a thread child.
- Keep shared C library/stdio/`malloc` state out of thread children or protect it with a
  gos_sem_* semaphore; semaphore indices are 1-3 (0 is the screen lock).

**Do not**

- Use `long long`; it is not in cc65. `%f` needs `"float-printf"` in `ccOpt` and has no `%e`/`%g`.
- Pass or return structs/unions larger than 4 bytes by value; pass pointers.
- Recurse deeply: the hardware stack is 247 bytes from SP = `$F7`.
- Expect POSIX `fopen` create/append/truncate modes (`"w"`, `"w+"`, `"a"`, `"a+"`) or path names to work; use `fopen_sized(name, size)` to create a fixed-size file or `fopen(name, "r+")` to update within its size. Paths/mutations use `kReu*`/`kDir*`.
- Use cc65 C64-target headers (`c64.h`, `conio.h`, `cbm.h`, ...); use GordonOS bindings.
- Edit generated `gos.s`/`gordonos.h` or `libMask` by hand; edit `gos.spec` and regenerate.
- Put `~`, backtick or DEL in printed strings (they display as `?`); use `!=` for not.
- Keep `kArg`/`kPtr` state across calls; the bindings manage them.
- Expect thread-local C data: C thread children share the task's code pages and globals.
- Let a thread child outlive `main` or enter an overlay window.

The complete do/don't list, with the reasons, is in [c-reference.md](c-reference.md).

## Limits and non-goals

- **Floating point limits.** Native `float`/`double` are 4-byte `fp.lib` values with about
  7 decimal digits; `long` conversions and bitwise/modulo/shift operators on float are
  rejected, overflow/divide-by-zero/domain errors are not surfaced, and `(int)` uses the
  16-bit `FP_F2FX` conversion. `%f` is opt-in per task (`"float-printf"` in `ccOpt`),
  truncated (not rounded), capped at 20 fractional digits and clamps magnitudes to 32767;
  `%e`/`%g` are not implemented. A float task carries `LIB_FP` (8 eager pages) and needs
  the `$90-$C5` ZP window.
- **The hardware stack is 247 bytes** from SP = `$F7`; the kernel's IRQ and syscall frames share
  it. No deep recursion.
- **A C task is single-instance.** Its globals and statics live in the image, so pool eviction
  restores it cold (the documented eviction behaviour).
- **C threads are single-image.** Up to four thread children share the parent's code and
  globals and each has a 128-byte C stack; there is no TLS, private `dataPtr` or overlay
  access, and the parent must join or kill every child before returning from `main`. The C
  library (stdio, `malloc`/`free`, `errno`) is not thread-safe; synchronise shared state
  with the `gos_sem_*` wrappers over kernel semaphores 1-3 (index 0 is the screen lock).
- **Formatter widths and precisions are 8-bit** and saturate at 255 in both `printf` and the
  buffer formatters (`sprintf`, `snprintf`, `vsprintf`, `vsnprintf`).
- **A `.c` file stays on the host.** There is no C font and no source editing on the C64.
- **`kMalloc` may evict another task** when the pool is full; a C task inherits exactly that
  kernel behaviour.

For the complete language and API reference, see [c-reference.md](c-reference.md).
