# GordonOS C Reference

This is the complete GordonOS C reference for the C language subset, the standard C
library available to a task, and every GordonOS kernel call, syscall, library call and
runtime helper. The guide (building, structure, demos, limits, do/don't rules and complete
programs) is [c.md](c.md); measured speed/size comparisons and cc65 optimisation guidance
are in `c-vs-assembly.md`; every compiler option and fork optimiser
pass is covered in `cc65-optimizations.md`. The compiler's own
documentation is the [cc65 Users Guide](https://cc65.github.io/doc/cc65.html).

The body covers the language subset and syntax, the build, calling conventions, the
GordonOS API, complete programs and rules. The appendices are part of the reference:

- [Appendix A](#appendix-a--c-keyword-reference) — every C keyword and cc65 keyword
  extension, with its exact meaning, usage and task constraint.
- [Appendix B](#appendix-b--c-standard-library-reference) — every standard C library
  function/type available through the fork's `gos.lib` and the GordonOS runtime.
- [Appendix C](#appendix-c--gordonos-library-summary) — every GordonOS library, its
  id/bit, load mode, C entry points and fixed ZP requirements.

The C toolchain has a binding for every kernel entry and library call; every syscall dispatches through
`gos_sys`/`kSyscall` (with the helpers in `<gos.h>` wrapping the thread and line-editor
paths).

## Headers and entry point

```c
#include <stdio.h>        /* printf, puts, fgets, stdin, stdout, ... */
#include <string.h>       /* strcpy, strlen, memcpy, ... */
#include <stdlib.h>       /* atoi, strtol, rand, qsort, malloc, free */
#include <gordonos.h>     /* every k* binding, SYS_*, LIB_*, structs */
#include <gos.h>          /* gordonos.h plus gos_sys, charset, data, thread helpers */
```

`<gordonos.h>` includes `<gordonos_extra.h>` itself. `tools/cc-build.py` puts
`src/clib` and `src/clib/include` on the include path, so no other include path is needed.

**Where your source goes:** put application `.c` files in `src/c/` — for both `.com` and
`.tsk` tasks (`src/c/mycom.c`, `src/c/mytsk.c`). The `source` field in `tools/tasks.json`
is repository-relative. Additional compiled/assembled files for the same task go in
`extraSources`; **headers are not listed there** — put a `.h` beside the `.c` file
(`src/c/mytsk.h`) and include it with `#include "mytsk.h"` (quoted includes search the
including file's directory; add an include guard and put declarations only). `.s` files in
`extraSources` are assembled and linked into the task (use `.export _name` for C's `name`);
give every source in a task a distinct file stem and unique global labels. See
[c.md](c.md) and `writing-relocatable-tasks.md` §17 for the
manifest example. The runtime is in `src/clib/`, assembly tasks are in `src/tasks/`, and
`tasks-out/` is generated; a `.c`, `.h` or `.s` file is never seeded into the REU image.

A C task enters through:

```c
int main (int argc, char **argv)
```

`argv[0]` is the task's own name (already converted to ASCII); `argv[1..]` are the
space-separated command-line arguments. A task whose `main` takes arguments needs
`"args": true` in its `tools/tasks.json` entry (which links `args.s`); a `main (void)`
task omits it. `cc-build.py` refuses a source whose `main` takes parameters without the
flag. A `.com` shares the shell's screen and reads its arguments from `cmdArgsBuf`; a
`.tsk` allocates its own surface and gets its arguments in the instance buffer. Returning
from `main` exits through `SYS_EXIT` and unlocks a shared screen automatically.

## Build and tool commands

Run these from the repository root. `CC65_DIR` (Windows `$env:CC65_DIR='C:\tools\c64\cc65'`,
Linux/macOS `export CC65_DIR=/path/to/cc65`) or `vs64.cc65InstallDir` in
`.vscode/settings.json` must point at the GordonOS cc65 toolchain (release `v2.19-gos12`, binaries report `Git d8260a3a6`; prebuilt archives are supplied via `tools/bootstrap-toolchain.ps1` / cc65GordonOS GitHub Releases).

| Command | Does |
|---|---|
| `python tools/cc-build.py` | compile every `lang: "c"` entry in `tools/tasks.json` into `tasks-out/` |
| `python tools/cc-build.py --only NAME` | build one C task (`NAME` is the manifest `name`) |
| `python tools/cc-build.py --only NAME --keep` | keep the objects, maps and generated assembler in `temp/cc/NAME` |
| `python tools/cc-build.py --selftest` | exercise GOS container parsing and the ZP/library gates |
| `python tools/gen-clib.py` | regenerate `src/clib/gos.s` and `src/clib/include/gordonos.h` from `gos.spec` |
| `python tools/gen-clib.py -Check` | fail if the generated bindings are stale or an entry is unbound |
| `tools/build-tasks.ps1` | build every assembly and C task, run the header/pool/binding gates, write `tasks-out/build.stamp` |
| `tools/build-reu.ps1` | seed both `reu/REU.bin` and `reu/REU-C64U.bin` from `tasks-out/` and the asset tree |
| `tools/build-kernel.ps1` | rebuild the kernel (`build/gordon-os.prg`) |
| `tools/build-tasks.ps1` then `tools/build-reu.ps1` | the task/REU half of a rebuild (`Build dynamic tasks + REU`; **F5 → Build & Launch with fresh REU** runs the same chain) |
| `python tests/py65/c_task_load.py` | py65 runtime checks: relocation, `.tsk`, `cgets` input hook, `printf` stack depth |
| `python tests/py65/c_charset.py` | charset table and keyboard/seed mapping |
| `python tests/py65/c_libmask.py` | derived `libMask` of every C demo, and every library has a demo |
| `python tests/py65/c_sprdem.py` | `csprdm1`/`csprdm2` vs `sprdemo`: identical sprite calls over 120 frames |
| `python tests/py65/c_fp.py` | `cfp` native C float and `%f` against the real `fp.lib` |
| `python tests/py65/c_thread.py` | `cthread` spawns, joins and kills C thread children at two pool pages, with argument/return `gos_thread_spawn_arg`, `gos_thread_self`, semaphore wait/signal and guard indices |
| `python tests/py65/grchess.py` | GordonChess renders its custom-glyph board and pointer sprite, runs the menus and a two-human game by keyboard and mouse, uses its REU undo ring and gets a Very Easy AI reply |
| `python tests/py65/gfx_string.py` | `kGfxString` preserves `dataPtr` |

On Linux/macOS invoke the PowerShell scripts with `pwsh -NoProfile -File tools/...ps1`
(Windows uses `powershell -NoProfile -ExecutionPolicy Bypass -File tools\...ps1` or
`pwsh`). `tools/build-tasks.ps1` calls `tools/cc-build.py` itself; a bare
`python tools/cc-build.py --only NAME` is a quick compile check and does not refresh the
build stamp `build-reu.ps1` requires.

## The language subset

The compiler is the **GordonOS cc65 fork** (cc65 V2.19 base, release `v2.19-gos12`, binaries report `Git d8260a3a6`; [cc65 Users Guide](https://cc65.github.io/doc/cc65.html)) in its default `cc65` mode on the `gos` target. That is
C89 plus selected C99 features and cc65 extensions, with native 4-byte `float`/`double` (no `long long`). The
build uses `cl65 -t gos -c` and links with `ld65`; source files are compiled on the host
and only the finished task binary is seeded into the REU filesystem.

### Data types and sizes

| Type | Size | Range / notes |
|---|---:|---|
| `char`, `unsigned char` | 1 byte | plain `char` is **unsigned** by default (`--signed-chars` is not used); 0..255 |
| `signed char` | 1 byte | -128..127 |
| `short`, `int`, `unsigned`, `unsigned int` | 2 bytes | 16-bit; signed range -32768..32767, unsigned 0..65535 |
| `long`, `unsigned long` | 4 bytes | 32-bit; add `L` to long constants where needed |
| `enum` | 2 bytes | underlying int-sized type |
| pointers | 2 bytes | all pointers are 16-bit near pointers; there is no `__far__` pointer model |
| `struct`, `union` | sum of members | by-value arguments/returns only for 1, 2 or 4-byte objects |
| arrays | element size x count | contiguous; `sizeof(array)` is a 16-bit constant |
| `void` | - | no storage; `void *` is a generic data pointer |
| `float`, `double` | **supported** | 4-byte `fp.lib` values (~7 digits), arithmetic/comparisons/math.h; `%f` is task-local opt-in (`float-printf`) |
| `long long` | **not available** | 32-bit is the largest integer type |

`<stdint.h>` provides `int8_t`, `uint8_t`, `int16_t`, `uint16_t`, `int32_t`, `uint32_t`.
`size_t` and `ptrdiff_t` are 16-bit in `<stddef.h>`. `<stdbool.h>` defines `bool` as an
alias of `unsigned char` (`true`/`false`); it is a typedef, not a compiler keyword.

### Keywords

| Keyword | Supported | Meaning |
|---|---|---|
| `auto` | yes | automatic storage (the default for locals; local variables live on the software stack) |
| `break` | yes | leave the nearest loop or `switch` |
| `case` | yes | label inside `switch` |
| `char` | yes | 8-bit character/integer type |
| `const` | yes | read-only value; pointers to const data are read-only through that pointer |
| `continue` | yes | next iteration of the nearest loop |
| `default` | yes | fallback label in `switch` |
| `do` | yes | `do { ... } while (condition);` |
| `else` | yes | alternative branch of `if` |
| `enum` | yes | enumeration, int-sized |
| `extern` | yes | declaration without definition |
| `for` | yes | `for (init; condition; update) statement` |
| `goto` | yes | jump to a label in the same function |
| `if` | yes | conditional statement |
| `int` | yes | 16-bit signed integer (the default integer type) |
| `long` | yes | 32-bit signed integer; `long int` is the same |
| `register` | accepted | puts the variable in the zero-page register bank (16 bytes; the task build compiles with `-Or --register-space 16` plus the entry's `ccOpt` passes `whole-program` and `gos-stack-opt`). Use it on the few hot locals; the bank is saved/restored by any called C function that itself uses register variables |
| `return` | yes | return from a function; `main` returns an `int` |
| `short` | yes | 16-bit signed integer (same size as `int`) |
| `signed` | yes | modifier; `signed char` is -128..127 |
| `sizeof` | yes | size in bytes; the result is a 16-bit constant |
| `static` | yes | file-scope or block-scope static storage in the task image |
| `struct` | yes | aggregate type; passed/returned by value only at 1, 2 or 4 bytes |
| `switch` | yes | integer switch statement |
| `typedef` | yes | type alias |
| `union` | yes | overlapping-member aggregate; same by-value size rule as `struct` |
| `unsigned` | yes | unsigned modifier; `unsigned int` is 16-bit |
| `void` | yes | no value; `void *` is a generic pointer; `(void)expr` discards a value |
| `volatile` | accepted | has almost no code-generation effect in cc65; do not rely on it for hardware ordering |
| `while` | yes | `while (condition) statement` |
| `float` | **yes (4-byte)** | `fp.lib`-backed, ~7 decimal digits; see Floating point |
| `double` | **yes (alias)** | same 4-byte representation and precision as `float` |
| `long long` | **no** | not a cc65 type |
| `inline` | yes | accepted (`static inline` functions are supported) |
| `_Static_assert` | yes | compile-time assertion |
| `bool`, `true`, `false` | via `<stdbool.h>` | `bool` is an `unsigned char` typedef; not a keyword |

cc65 extensions used by the runtime and available to programs:

- `__fastcall__` / `fastcall`: the rightmost argument is passed in `A` (8-bit) or `A/X`
  (16-bit) instead of on the stack. This is the default for non-variadic functions.
- `__cdecl__` / `cdecl`: all arguments on the stack. Variadic functions always use this.
- `asm` / `__asm__` inline assembly and `#pragma` directives (see the
  [cc65 Users Guide](https://cc65.github.io/doc/cc65.html) for the full list; the task
  build already enables register variables and `-O -Oi -Os`, see
  `c-vs-assembly.md`).
- `--` is not an operator; C has `-` and `--` only as the decrement operator.

### Operators

All C integer and pointer operators are supported. Operator precedence, highest first:

| Precedence | Operators | Notes |
|---:|---|---|
| 1 | `()`, `[]`, `.`, `->`, postfix `++`, postfix `--` | call, subscript, member, post-increment/decrement |
| 2 | prefix `++`, prefix `--`, unary `+`, unary `-`, `!`, `~`, `*`, `&`, casts `(type)`, `sizeof` | dereference, address-of, bitwise NOT `~` |
| 3 | `*`, `/`, `%` | integer multiply/divide/remainder; division truncates toward zero |
| 4 | `+`, `-` | addition/subtraction and pointer arithmetic |
| 5 | `<<`, `>>` | shifts; count is taken modulo the promoted width (avoid counts outside 0-15) |
| 6 | `<`, `<=`, `>`, `>=` | relational; result is 0 or 1 |
| 7 | `==`, `!=` | equality; result is 0 or 1 |
| 8 | `&` | bitwise AND |
| 9 | `^` | bitwise XOR |
| 10 | `|` | bitwise OR |
| 11 | `&&` | logical AND (short-circuit) |
| 12 | `||` | logical OR (short-circuit) |
| 13 | `?:` | conditional (right-associative) |
| 14 | `=`, `+=`, `-=`, `*=`, `/=`, `%=`, `<<=`, `>>=`, `&=`, `^=`, `|=` | assignment (right-associative) |
| 15 | `,` | comma operator (left-associative) |

Notes that matter on a 6502:

- **Arithmetic is promoted to 16-bit `int`**, so `a + b` on bytes is a 16-bit operation
  unless you cast back. Use `unsigned char` for bytes and cast (`(unsigned char)`) where
  the result is known to fit, to keep code small.
- **`long` arithmetic is 32-bit** and pulls in cc65's 32-bit helpers (about 1.5 KB). Avoid
  it where 16-bit values suffice.
- **Pointer arithmetic is byte-addressed**; `p + 1` advances one byte for `unsigned char *`
  and by the element size for typed pointers.
- **Logical not is `!`**; `~` is bitwise complement. C source may contain `~`, but the C64
  screen font has no glyph for it, so do not put it in a printed string.
- **Use `x ^ 0xFF`, not `(unsigned char)~x`, when complementing a byte in a 16-bit
  expression** such as a fixed-point carry chain: cc65's `~` lowers to `complax`
  and leaves the promoted high byte set. `x ^ 0xFF` produces the byte-sized complement.
- There is no `**` power operator; use `kMul16` / `kDiv16` or repeated multiplication.
- `//` starts a comment in cc65's default mode; it is not integer division.

### Statements, functions and declarations

Supported control flow: `if`/`else`, `while`, `do ... while`, `for`, `switch`/`case`,
`break`, `continue`, `goto`/labels, `return`, and compound blocks with declarations at the
start of a block. Declarations may be mixed with statements in cc65's default mode, but
sticking to declarations at block start is the portable style.

Functions:

- Prototypes must be visible before a call (default mode warns/errors on an undeclared
  function).
- A non-variadic function uses `__fastcall__` by default; mark a function `__cdecl__` if
  it takes variadic arguments or must have a stack-based calling convention.
- You may take the address of a function and call through a function pointer. Mixing
  pointers to `fastcall` and `cdecl` functions is not allowed.
- `main` is not recursive in cc65's default mode; ordinary functions are not restricted
  by the compiler, but the **hardware stack is only 247 bytes** from SP = `$F7` (the kernel
  IRQ/syscall frames share it). Keep call chains shallow and never recurse over a large
  tree. A `printf` reached from `main` was measured at SP = `$DF` (24 bytes down).
- Returning a `struct` or `union` by value is allowed only for 1, 2 or 4-byte sizes; pass
  larger structures by pointer.

Example:

```c
struct point { unsigned x; unsigned char y; };      /* 3 bytes: pass by pointer */

static unsigned char clamp (unsigned char v, unsigned char lo, unsigned char hi)
{
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

static struct point *move (struct point *p, signed char dx, signed char dy)
{
    p->x += (unsigned)dx;
    p->y = clamp ((unsigned char)(p->y + dy), 0, 199);
    return p;
}
```

### Structures, unions, enums and typedefs

`struct` and `union` definitions use ordinary C syntax; typedefs are the usual way to name
them. Bit-fields are supported for `int`-sized integral types, but explicit byte/word
layouts are safer on a small machine and match the kernel's structures. The GordonOS
structures (`gos_file_record`, `gos_dir_entry`, `gos_file_info`, `gos_mouse`,
`gos_sid_play`) are declared in `<gordonos_extra.h>` and use the exact field
order the kernel expects; always use those types rather than re-declaring them.

Example:

```c
typedef struct {
    unsigned char channel;
    unsigned char flags;
} my_packet;

enum mode { MODE_IDLE = 0, MODE_DRAW = 1, MODE_PLAY = 2 };
static enum mode state = MODE_IDLE;
```

### Arrays, strings and characters

- String literals are ASCII in the program image. The runtime converts ASCII to screen
  codes at output (`printf`, `puts`, `kPrintString`, `kPrintChar` callers) and converts
  keyboard/FS screen codes back to ASCII at input.
- Use `const char *` for read-only strings; do not modify string literals.
- `sizeof(array)` is available; `sizeof(char)` is 1.
- The C64 font has no glyph for `~`, backtick or DEL; they map to `?` on screen. Use `!=`
  instead of `~` for logical negation; a backtick only matters in printed text.
- The C source file itself stays on the host; it is not seeded into the REU filesystem.

### Preprocessor

`#include`, `#define` (object-like and function-like macros), `#undef`, `#ifdef`, `#ifndef`,
`#if`, `#elif`, `#else`, `#endif`, `#pragma`, `#error` and `#line` are supported. The
build automatically defines `GOS_COM` for a `.com` task and leaves it undefined for a
`.tsk`; it also defines `GOS_ARGS` when the manifest has `"args": true`, and
`GOS_ZP_BASE`/`GOS_ZP_LEN` from the task's ZP window. Use `GOS_COM` when you need
different startup behaviour:

```c
#ifdef GOS_COM
    /* shared screen: the shell's surface */
#else
    /* own screen: allocated in start.s */
#endif
```

### Standard C library availability

the fork's `gos.lib` supplies the portable C library; the GordonOS runtime replaces the hooks
a task cannot inherit plus the hand-written formatting and hot-path functions listed here.
Every supported declaration, its exact argument order, return value and GordonOS note is
in [Appendix B](#appendix-b--c-standard-library-reference); this table is the quick
availability summary.

| Header / family | What works in a GordonOS task |
|---|---|
| `<string.h>` | `memcpy`, `memmove`, `memset`, `memcmp`, `strcpy`, `strncpy`, `strcat`, `strncat`, `strcmp`, `strncmp`, `strlen`, `strchr`, `strrchr`, `strstr` and related functions |
| `<ctype.h>` | `isdigit`, `isalpha`, `isalnum`, `isupper`, `islower`, `isspace`, `toupper`, `tolower` and the rest |
| `<stdlib.h>` | `atoi` and `atol` (GordonOS hand-written 32-bit parser), `strtol`, `strtoul`, `rand`, `srand`, `qsort`, `bsearch`, `labs`, `abs`; `malloc`/`free` are the task-local GordonOS suballocator over `kMalloc`/`kFree` slabs (pages allocated only when no slab free block fits) |
| `<stdio.h>` | `printf` and `puts` (the shared `stdio.lib` entries), `sprintf`, `snprintf`, `vsnprintf`, `vsprintf` (GordonOS hand-written 6502 formatters), `putchar`, `fputc`, `fputs`, `fwrite`, `fgets`, `getchar`, `fgetc`; `stdin`/`stdout` use the runtime `_read`/`_write` hooks; `fopen(name, "r"|"r+")` and the read/write stream families are wired to the REU filesystem through `fsread.lib`/`fswrite.lib`; `<gosstdio.h>` adds `fopen_sized`/`fopen_sized_rw`/`fopen_sized_append`/`fopen_sized_append_rw` and the path-aware `fopen_path`, `open_path` and `fopen_sized*_path` extensions (see [C file streams in c.md](c.md#c-file-streams-over-the-reu-filesystem)) |
| `<gosstdio.h>` | GordonOS fixed-size file extensions: `fopen_sized`/`fopen_sized_rw`, `fopen_sized_append`/`fopen_sized_append_rw` (explicit logical length), and path-aware `fopen_path`, `open_path`, `fopen_sized_path`, `fopen_sized_rw_path`, `fopen_sized_append_path`, `fopen_sized_append_rw_path` (see [C file streams in c.md](c.md#c-file-streams-over-the-reu-filesystem)) |
| `<stdarg.h>` | `va_list`, `va_start`, `va_arg`, `va_end` for variadic functions |
| `<stddef.h>`, `<stdint.h>`, `<limits.h>` | sizes, fixed-width integer typedefs and integer limits |
| `<stdbool.h>` | `bool`/`true`/`false` as `unsigned char`/`0`/`1` |
| `<assert.h>` | `assert` (prints through the runtime and aborts) |

Not provided or not connected:

- **No `long` conversions or bitwise/modulo/shift operators on float**, and no `%e`/`%g`; `<math.h>` covers the math functions.
- **No POSIX create/append/truncate file streams on the REU filesystem.** `fopen(name, "r")`
  and `fopen(name, "r+")`, plus direct `open(..., O_RDONLY|O_WRONLY|O_RDWR)`, are
  connected through `fsread.lib`/`fswrite.lib` for flat 1-11 character names. `"w"`,
  `"w+"`, `"a"` and `"a+"` are rejected (`EINVAL`); the REU FS has fixed-size files with
  no resize. `<gosstdio.h>` provides `fopen_sized`/`fopen_sized_rw` for a new
  fixed-size file, `fopen_sized_append`/`fopen_sized_append_rw` for fixed-capacity
  append with an explicit logical length, and the `*_path` variants for paths through
  `dir.lib`. Standard `remove`/`rename`/`mkdir`/`rmdir`/`chdir`/`getcwd` are connected
  through `dir.lib`/`fswrite.lib`; `stdin`/`stdout` are the keyboard and screen hooks.
- cc65's C64-target headers (`c64.h`, `conio.h`, `cbm.h`, `joystick.h`, `mouse.h`, ...)
  belong to cc65's own C64 runtime and are not used by GordonOS tasks; use the
  `k*` bindings instead.

### `printf` and formatting

`src/clib/printf.s` is the hand-written 6502 formatter, built into the lazy shared
`stdio.lib` (lib 14) as entry `kCrtPrintf` at `$0A76` and reached through the generated
`_printf` alias:

| Conversion | Meaning |
|---|---|
| `%d`, `%i` | signed 16-bit decimal (use with `int`) |
| `%u` | unsigned 16-bit decimal |
| `%o` | unsigned octal |
| `%x`, `%X` | unsigned hexadecimal, lower/upper case |
| `%c` | character |
| `%s` | NUL-terminated string (ASCII) |
| `%p` | pointer as hexadecimal |
| `%n` | write the 16-bit character count so far through an `int*` argument |
| `%%` | literal `%` |

Supported flags: `-` (left justify), `+` (always sign a signed value), space (leading space
for positive signed value), `0` (zero pad) and `#` (alternate `0x`/`0` prefix where
applicable). Width and precision are decimal digits or `*` (taken from an `int` argument),
and saturate at 255. The `l` modifier selects 32-bit (`long`) arguments. `%f` is
implemented only for tasks with `"float-printf"` in `ccOpt` (task-local formatter;
precision defaults to 6, truncated, capped at 20; flags `- + space 0`, width; no `%e`/`%g`).

`printf` writes through `gos_to_screen`/`kPrintChar` and sends `\n` through `kNewline`;
its formatter state is the task's fixed `CRT_ZP` block, saved and restored with the task's
zero-page window. `puts` is the same library's `kCrtPuts` entry at `$0A79` and appends a
newline directly through the same screen path. The buffer formatters `sprintf`, `snprintf`,
`vsprintf` and `vsnprintf` are task-local archive members, use the same hand-written parser
and write into a caller buffer without touching the screen. `snprintf` returns the full untruncated
length, NUL-terminates when the size is non-zero, and returns `-1` with `errno = ERANGE` for
`size > 0x7FFF` or `EINVAL` for a NULL buffer with non-zero size; a NULL buffer with size 0
is allowed. Widths and precisions larger than 255 are clamped.

## Calling conventions at the GordonOS boundary

The generated declarations in `<gordonos.h>` hide the kernel's registers. Use them
normally:

- Pass C integers, pointers and structs by the documented prototype; do not hand-load
  registers or poke `kPtr` yourself unless the API expects an address (for example
  `gos_file_info`).
- **Strings are ordinary ASCII C strings** in C code. Bindings that go to a kernel call
  convert to screen codes as needed (file names, `kSpriteSheet`, `kGfxString`,
  `kPrintString`), and bindings that return names convert back to ASCII.
- **Errors**: functions that return a status return `0` on success and non-zero on
  failure; when a call fails, inspect `gos_err` (declared in `<gordonos_extra.h>`). The
  FS/loader shims store the kernel's detail code there and set it to 0 on success.
- **`kArg`/`kPtr` are hidden** by the shims. Do not rely on their contents surviving a
  call; the `*Call` shims build the block for you from the C arguments.
- **Libraries are selected by the linker.** Calling any binding from a library puts that
  library's bit in the task header's derived `libMask`; the loader loads the library on
  demand (lazy) or at spawn (eager). Do not edit `libMask` by hand.
- **Task modes**: a C task is single-instance by default. `"rerunnable": true` sets
  `KF_RE_RUNNABLE`: a second `run` loads a fresh code copy, so globals, statics, BSS, the
  instance stack and the ZP window are private to each instance (use it only when copies fit
  the pool and the task owns no shared hardware resource; `csprdm1` and `csprdm2` are two).
  `"notEvictable": true` sets `KF_NOT_EVICTABLE`, pinning the task in the pool. `KF_REENTRANT`
  (shared code between instances) is **not supported for C**: C globals, statics and the
  runtime's `argv`/stdio/error buffers live in the code image and would be shared;
  `cc-build.py` refuses `"reentrant": true`, and `check-task-headers.py` refuses a C binary
  carrying `KF_REENTRANT` (write a reentrant task in assembly). `.tsk` gets `KF_TAKES_ARGS`
  automatically; `.com` does not. `"args": true` links the `argv` splitter for a `main`
  that takes `argc`/`argv`; a `main (void)` task omits it. `KF_NEEDS_SCREEN` and
  `KF_MALLOC_RAM` are not exposed by the C build.
- **Zero-page window**: a C task declares `zpBase`/`zpLen` in `tools/tasks.json`. The
  fixed C runtime block (`CRT_ZP`: 36 B `zeropage.s` + 31 B `fmtvars.s`) is allocated
  once from the manifest's `crtZpReserved` and library `zpReserved` claims — `$0B-$4D`
  with today's libraries — and has the same address in every task and shared runtime
  library. The window must cover that block and every linked library's `zpReserved`
  range; task-private `ZEROPAGE` is placed in the lowest free run that avoids all fixed
  claims. The usual window is `$02/$50` (80 bytes); `cfp` uses `$02/$C4` because
  `fp.lib` reserves `$90-$C5`. The build checks the task-private footprint against its
  free run and the window. The kernel preserves the declared window across task switches.
- **Two stacks**: the hardware stack is page 1 (247 bytes usable from `$F7`), shared with
  the kernel's IRQ/syscall frames; the C software stack is the task's instance buffer
  (`dataSize`, normally 128 bytes, declining from `dataPtr + dataSize`). The instance heap
  is shared: keep buffers small or `malloc` them (`kMalloc` is page-granular and may evict
  another task when the pool is full).

## GordonOS API reference

### Syscalls

`SYS_*` constants are defined in `<gordonos.h>`. `gos_sys(n)` and `kSyscall(n)` put the
syscall number in `A` and dispatch through the kernel; neither supplies an `X` argument or
a `kArg` block. `SYS_GETTID` returns the calling task's slot in `A`; `SYS_YIELD` yields.
`SYS_SLEEP` reads its tick count from `kArg+1` (`$4001`; write it immediately before the
call) and `SYS_SEMWAIT`/`SYS_SEMSIGNAL` take the semaphore index in `X`. The thread helpers
wrap `SYS_THREADSPAWN`, `SYS_KILL` and `SYS_YIELD` internally; for another syscall with an
X argument, use a tiny assembly wrapper or inline `asm` that loads `X` before the call
(`gos_sys` itself takes only the number). The full list:

| Constant | Value | Purpose |
|---|---:|---|
| `SYS_EXIT` | 0 | terminate the calling task |
| `SYS_SPAWN` | 1 | spawn a task (see `kDynLoad` for loading from the FS) |
| `SYS_KILL` | 2 | kill a task by slot |
| `SYS_YIELD` | 3 | give up the rest of the time slice |
| `SYS_PAUSE` | 4 | pause a task |
| `SYS_RESUME` | 5 | resume a paused task |
| `SYS_SETPRIO` | 6 | set a task's priority (0-5) |
| `SYS_GETTID` | 7 | return the calling slot |
| `SYS_SEMWAIT` | 10 | wait on a semaphore |
| `SYS_SEMSIGNAL` | 11 | signal a semaphore |
| `SYS_THREADSPAWN` | 12 | spawn a thread child sharing the parent's code |
| `SYS_SLEEP` | 13 | sleep for a number of ticks (blocks, yields) |

For thread children prefer `gos_thread_spawn` / `gos_thread_spawn_arg` /
`gos_thread_join` / `gos_thread_kill` below: they manage the per-child C stack, entry
trampoline, argument/result and slot reap that raw `SYS_THREADSPAWN` does not. For
semaphores use `gos_sem_init` / `gos_sem_wait` / `gos_sem_signal`, which supply the `X`
index and guard indices 1-3 (0 is the screen lock). An arbitrary X-argument syscall still
needs a small assembly wrapper because the C dispatcher takes only the number:

```asm
; void __fastcall__ sem_wait_raw (unsigned char index)
; A = index on entry; kSyscall expects the syscall number in A and the index in X.
_sem_wait_raw:
    tax
    lda #10                 ; SYS_SEMWAIT
    jmp _kSyscall           ; returns to the C caller after the syscall
```

For `SYS_SLEEP` (tick count in `kArg+1`, i.e. `$4001`), write the byte immediately before
the call and do not put another kernel call between the store and the syscall:

```c
((volatile unsigned char *)0x4001)[0] = ticks;   /* kArg+1 = 1..255 (0 means 1) */
gos_sys (SYS_SLEEP);
```

### Runtime helpers (`<gos.h>`)

| Declaration | Purpose |
|---|---|
| `unsigned char __fastcall__ gos_sys (unsigned char n);` | dispatch syscall `n` through the shared `stdio.lib` entry `kCrtSys`; returns the dispatcher's A byte |
| `unsigned char __fastcall__ gos_to_screen (unsigned char c);` | ASCII to C64 screen code through the shared `stdio.lib` entry `kCrtToScreen`; unsupported characters become `?` (`$3F`) |
| `unsigned char __fastcall__ gos_to_ascii (unsigned char sc);` | screen code to ASCII through the shared `stdio.lib` entry `kCrtToAscii`; returns `0` when the code has no ASCII equivalent |
| `unsigned char __fastcall__ gos_wait_any_key (void);` | wait for any key regardless of `kbFocus` (command tasks read the keyboard ring directly, yielding when empty); returns the screen code |
| `unsigned char __fastcall__ gos_poll_break (void);` | non-blocking RUN/STOP check over the keyboard ring; returns `1` and drains the ring on `$83`, else `0` |
| `unsigned char *gos_data (void);` | the task's instance buffer (`dataPtr`); not available in a thread child |
| `void gos_args (void);` | rebuild `gos_argc`/`gos_argv` from the current command line (linked with `"args": true`) |
| `extern unsigned char gos_err;` | detail code of the last failing FS/loader/library call (`0` after success) |
| `int __fastcall__ gos_thread_spawn (void (*fn)(void));` | spawn a `void fn(void)` C thread child; returns handle `0..3` or `-1`; `GOS_THREAD_MAX` is 4 |
| `int __fastcall__ gos_thread_spawn_arg (int (*fn)(void *), void *arg);` | spawn an `int fn(void *p)` child with one pointer argument; join returns its 16-bit result |
| `int __fastcall__ gos_thread_join (unsigned char handle);` | wait for the child to return, then kill/reap its slot and free the handle; returns the `spawn_arg` result or `0` for `spawn`/invalid handles |
| `void __fastcall__ gos_thread_kill (unsigned char handle);` | kill the child early and free the handle |
| `int __fastcall__ gos_thread_self (void);` | return the calling child's handle (`0..3`), or `-1` in the parent |
| `void __fastcall__ gos_sem_init (unsigned char index, unsigned char count);` | initialise semaphore `index` (1-3) to `count` (0-255) and clear its owner; index 0/out-of-range ignored |
| `void __fastcall__ gos_sem_wait (unsigned char index);` | wait/yield until one slot is acquired on semaphore `index` (1-3) |
| `void __fastcall__ gos_sem_signal (unsigned char index);` | release one slot on semaphore `index` (1-3); count caps at 255 |

**ASCII and screen codes.** `gos_to_screen (c)` maps an ASCII byte to the C64 screen code
the kernel prints; `gos_to_ascii (sc)` is the reverse and returns 0 when the screen code has
no ASCII equivalent. The mapping is the C64 keyboard's own:

| ASCII | Screen code | ASCII | Screen code | ASCII | Screen code |
|---|---|---|---|---|---|
| `a`-`z` | `$01`-`$1A` | `A`-`Z` | `$41`-`$5A` | space - `?` | ASCII as-is (`$20`-`$3F`) |
| `_` | `$60` | `\` | `$A0` | `|` | `$5D` |
| `[` | `$1B` | `]` | `$1D` | `^` | `$1E` |
| `{` | `$74` | `}` | `$6A` | `@` | `$DE` |

`~`, backtick and DEL have no screen code and map to `?` (`$3F`), as does any byte outside
printable ASCII. The reverse direction matches the first entry, so supported characters
round-trip. The kernel bindings already perform this conversion for string arguments and
results (`kPrintString`, `kGfxString`, `kReu*` names, `kSpriteSheet`, `kGetTaskName`,
`kReadString`); use these two functions only when working with raw screen codes yourself.

### Thread children

A C thread child is a kernel `SYS_THREADSPAWN` task: it has its own task slot, hardware
stack, saved context and zero-page window, but it executes the parent's compiled code pages
and therefore shares every C global, static and BSS variable with the parent. There is no
per-thread data segment, no TLS, and `gos_data()` is not a private instance buffer for a
child. The runtime gives each of the four thread-table entries a 128-byte C software stack
and sets cc65's `sp` to it before calling `fn`; returning normally from `fn` finishes the
child through `SYS_EXIT`.

```c
static void worker (void)
{
    /* ... */
    /* return normally: the stub marks the child finished and exits it */
}

static int worker_arg (void *p)
{
    return *(unsigned char *)p + 121;    /* 16-bit result returned by join */
}

int h = gos_thread_spawn (worker);
if (h >= 0) {
    int r = gos_thread_join ((unsigned char)h);   /* waits, reaps; r is 0 for void */
}
gos_sem_init (1, 0);
h = gos_thread_spawn_arg (worker_arg, &limit);
if (h >= 0) {
    gos_sem_wait (1);                    /* blocked until a child signals */
    r = gos_thread_join ((unsigned char)h);
}
```

Semaphore calls index kernel semaphores 1-3 (0 is the screen lock and is ignored by the
wrappers); `gos_sem_init` writes the published `semCount` byte and clears `semOwner` before
any child can run. `gos_sem_wait` has no timeout or try-wait. `gos_thread_self()` returns
the child's handle (0..3) or -1 in the parent; use it to index per-handle arrays without
TLS. A child's 128-byte stack is small, so keep its locals and call depth modest.

Rules:

- Join or kill every child before `main` returns. A normal parent exit does not cascade to
  thread children; a forced kill or pool eviction does.
- Do not call `exit`/`_exit` in a thread function and do not call `kFreeScreen`/
  `kUnlockScreen` on the parent's surface.
- Do not enter an overlay from a thread child; overlay windows belong to the main thread.
- Synchronise with `gos_sys (SYS_YIELD)`, IPC, `gos_thread_join`, or the `gos_sem_*`
  wrappers over kernel semaphores 1-3. Shared variables have no implicit lock; one owner
  per variable or an explicit protocol avoids races.
- The C library is **not thread-safe**. `printf`/`sprintf`, stdio streams, `malloc`/`free`,
  `errno` and other shared runtime state must not be used concurrently from thread
  children; call them in the parent or guard them with a semaphore. Prefer pure globals,
  locals and kernel bindings inside a child.
- The child runs on the parent's code pages: it must be joined or killed before the parent
  is unloaded, and the parent may not be evicted while it has live thread children (the
  kernel kills the subtree instead).

### Screen and text

| Declaration | Purpose |
|---|---|
| `void __fastcall__ kClearScreen (void);` | clear the current surface |
| `void __fastcall__ kPrintChar (unsigned char c);` | print one screen code (callers normally use the ASCII helpers) |
| `void kPrintString (const char *s);` | print an ASCII string at the cursor |
| `void __fastcall__ kNewline (void);` | emit a newline (moves the cursor; scrolls at the region bottom) |
| `void __fastcall__ kSetCursor (unsigned char col, unsigned char row);` | put the cursor at col/row (preserves registers; the only screen call that does) |
| `unsigned int kGetCursor (void);` | return `col | (row << 8)` |
| `void __fastcall__ kEnableCursor (void);` / `kDisableCursor (void);` | turn the blinking block cursor on/off |
| `unsigned char __fastcall__ kGetCursorOn (void);` | read the cursor-enabled state |
| `const void *kCursorAddr (void);` | address of the cursor cell on the displayed surface |
| `void __fastcall__ kBlinkReset (void);` | remove the live blink block (use before changing surfaces) |
| `void __fastcall__ kCsrBoth (unsigned char on);` | enable/disable cursor for this task and sync the tail |
| `void __fastcall__ kSetCharShadow (unsigned char on);` | enable/disable the character shadow for this task |
| `void __fastcall__ kSetTextColor (unsigned char colour);` | text colour (0-15) for the current surface |
| `void __fastcall__ kSetCursorColor (unsigned char colour);` | cursor colour (0-15); `screen.lib` |
| `void __fastcall__ kScrollScreen (void);` | scroll the current scroll region up one row |
| `void __fastcall__ kScrollRegionDown (void);` | scroll the region down one row |
| `unsigned int __fastcall__ kGetScrollRegion (void);` | `top | (bottom << 8)`; `screen.lib` |
| `unsigned char __fastcall__ kSetScrollRegion (unsigned char top, unsigned char bottom);` | set the region; returns 0, or 1 if rejected |
| `void __fastcall__ kFillColorRam (unsigned char colour);` | fill colour RAM with a nibble |
| `unsigned char __fastcall__ kCharAt (unsigned char col, unsigned char row);` | screen code at col/row, or `$20` with carry set |
| `void __fastcall__ kReadRow (void *dest, unsigned char row);` | read a whole row's screen codes into `dest` |
| `void __fastcall__ kPrintCharAt (unsigned char c, unsigned char col, unsigned char row);` | write one cell at col/row |
| `void kPrintGlyph (const unsigned char *glyph);` | print an 8-byte glyph at the cursor |
| `void __fastcall__ kPrintGlyphAt (unsigned char col, unsigned char row, const unsigned char *glyph);` | blit an 8-byte glyph at col/row |
| `void __fastcall__ kBlitChar (unsigned char c, unsigned char col, unsigned char row);` | draw one character glyph at col/row without moving the cursor |
| `void __fastcall__ kBlitCharRev (unsigned char c, unsigned char col, unsigned char row);` | reverse-video glyph blit |
| `void __fastcall__ kAllocBitmap (unsigned char mode, unsigned char border, unsigned char bg0, unsigned char bg1, unsigned char bg2);` | allocate a bitmap surface (5-byte signature) |
| `void __fastcall__ kFreeBitmap (void);` | free the current bitmap surface |
| `unsigned char __fastcall__ kAllocScreen (unsigned char mode, unsigned char border, unsigned char bg0, unsigned char bg1, unsigned char bg2);` | allocate a 10 KB screen slot; returns the slot or error |
| `void __fastcall__ kFreeScreen (void);` | free the current task's screen |
| `void kSwitchView (unsigned char slot);` | make `slot`'s screen the displayed one |
| `void kViewScreen (unsigned char slot);` | view another screen; `screen.lib` |
| `unsigned char kShareScreen (unsigned char slot);` | share another task's screen; returns 0 on success; `screen.lib` |
| `unsigned char kTakeScreenOwnership (unsigned char slot);` | take ownership of a shared screen; 0 ok, 1 no owned screen |
| `unsigned char kSurfDisplayed (unsigned char slot);` | 1 if `slot`'s surface is displayed, 0 background |
| `void __fastcall__ kLockScreen (void);` / `kUnlockScreen (void);` | save/restore the task's screen pointers across a shared-surface use; semaphore 0 |
| `unsigned char __fastcall__ kSetGfxMode (unsigned char mode);` | select bitmap mode; returns 0 or 1 if rejected |
| `const char *kGetTaskName (unsigned char slot);` | pointer to the task's name (screen codes converted by the shim) |

`kSwitchView` changes **what is displayed**, not where the current task writes or where its
keyboard focus is. The `screen.lib` entries are lazy; mark those calls in the table with
`screen.lib`:

- `kShareScreen (slot)` attaches the calling task to another task's surface (both write
  the same screen; a private screen the caller owned is freed). Returns 0 on success or 1
  when the target owns no surface. The target must be the **owner**, not a sharer:
  `taskParent[slot]` is the shell for a `.com`, but a task spawned by a task may need to
  walk up the parent chain. A `.com`'s startup uses this with the shell's slot and then
  calls `kLockScreen`.
- `kTakeScreenOwnership (slot)` transfers full ownership of a screen from the source slot
  to the calling task; 0 on success, 1 when the source has no owned screen.
- `kViewScreen (slot)` shows another task's screen **without** moving keyboard focus
  (useful for peeking; `kSwitchView` is the view/focus switch used by `view` and a `.tsk`'s
  startup).
- `kGetScrollRegion ()` returns `top | (bottom << 8)` (both 0..24); `kSetScrollRegion`
  (resident) accepts `0 <= top <= bottom < 25` and returns 1 for an invalid pair.
- `kSetCursorColor (colour)` sets the cursor blink colour (0-15) for the current surface;
  it is a `screen.lib` call, unlike `kSetTextColor` which is resident.

`kAllocScreen (mode, border, bg0, bg1, bg2)` allocates a 10 KB REU surface slot for the
current task and returns the slot number, or a non-zero error/slot failure (the `.tsk`
startup uses mode 0 = hires bitmap). `kAllocBitmap` is the surface-allocator entry with the
same five-byte signature; `kFreeBitmap`/`kFreeScreen` release the current task's surface.
`kSetGfxMode (mode)` selects the surface's bitmap mode (0 = hires, 1 = multicolour) and
returns 0 on success, 1 if no bitmap surface or invalid mode. `kSurfDisplayed (slot)` tells
whether `slot`'s surface is the one currently shown. `kLockScreen`/`kUnlockScreen` wrap
semaphore 0 and save/restore the task's `kPtr`/`kArg` block across the critical section;
they are the supported way to print on a shared screen.

### Frame hooks and raster splits

The kernel's per-task frame state is **four published byte tables**, not a call:
`taskFineD011` (`$0AA0`, bits 0-2 = Y fine scroll, bit 3 = 25 rows),
`taskFineD016` (`$0AB4`, bits 0-2 = X fine scroll, bit 3 = 40 columns),
`taskHookLo` (`$FFA5`) and `taskHookHi` (`$FFB9`; 0 = no hook), all indexed by the
calling task's slot. A raster split asks for the next split line through `splitLineLo`
(`$FFCF`) and `splitLineHi` (`$FFD0`). The NMI applies the **displayed** task's fine
scroll and calls its hook once per displayed frame, then again at each split line the
hook asks for.

**From C, the hook body must be assembly, not a C function.** The hook is entered by a
`jmp` from the NMI with `X` = event (`0` = the frame call, `1, 2, ...` = splits), decimal
mode off, and ends with `rts`. While it runs, the live zero page and the C software stack
belong to whichever task the NMI interrupted (not necessarily the hook's task), and the
hardware stack may be parked for a context switch. Therefore a hook may not touch zero
page, `kArg`, `dataPtr`, the REU registers or CIA registers, may not call the kernel, a
library or a syscall, and may use at most **4 bytes of hardware stack** (about 300 cycles
of work). A cc65-compiled C function uses its own zero-page temporaries and software
stack, so it cannot satisfy that contract. Put the hook in a hand-written `.s` file and
list it in the C task's `extraSources` (the C build assembles `.s` sources and derives
their fixups too), then have C install its address. Declare the hook in a normal task
header — for example `src/c/my_hook.h` with an include guard and
`extern void my_hook (void);` — include it from the C file, and add
`"extraSources": ["src/c/my_hook.s"]` to the manifest entry (`src/c/my_hook.h` is
**not** listed; headers are included, not compiled):

```c
/* src/c/my_hook.h */
#ifndef MY_HOOK_H
#define MY_HOOK_H
extern void my_hook (void);
#endif
```

The C file includes `"my_hook.h"` and installs `my_hook`; the assembly source exports
`_my_hook`:

```c
#define TASK_FINE_D011  ((volatile unsigned char *)0x0AA0)
#define TASK_FINE_D016  ((volatile unsigned char *)0x0AB4)
#define TASK_HOOK_LO    ((volatile unsigned char *)0xFFA5)
#define TASK_HOOK_HI    ((volatile unsigned char *)0xFFB9)
#define SPLIT_LINE_LO   ((volatile unsigned char *)0xFFCF)
#define SPLIT_LINE_HI   ((volatile unsigned char *)0xFFD0)

extern void my_hook (void);         /* _my_hook in the .s extra source */

static void install_hook (void (*fn)(void))
{
    unsigned char slot = gos_sys (SYS_GETTID);

    TASK_HOOK_HI[slot] = 0;         /* clear first: no half-written address */
    TASK_HOOK_LO[slot] = (unsigned char)(unsigned)fn;
    TASK_HOOK_HI[slot] = (unsigned char)((unsigned)fn >> 8);
}

/* call install_hook (my_hook); from a task that owns the display */
```

A minimal NMI-safe hook in `extraSources` (here the whole hook is assembly; a C task can
still read and write ordinary task globals, but the hook itself must use absolute
addresses and no zero page):

```asm
.export _my_hook
.segment "BSS"
my_frames: .res 1
.segment "CODE"
_my_hook:
    cpx #0                      ; event 0 = frame call
    bne split
    lda #120                    ; ask for the first split line
    sta $FFCF                   ; splitLineLo
    lda #0
    sta $FFD0                   ; splitLineHi = 0: split requested
    inc my_frames               ; own absolute data only
    rts
split:
    lda #$01                    ; e.g. change the border at the split
    sta $D020
    ; ask for the next line (must be below, at least 8 lines away), or
    ; leave splitLineHi non-zero to end this frame's chain
    rts
```

Rules for the hook:

- Ask for lines in **descending** order, each at least 8 lines after the previous one
  (NTSC line 14 minimum; PAL 0-255). A hook that asks for a line already passed loops
  inside the same NMI; a hook that asks for nothing (`splitLineHi` left non-zero) gets no
  more calls that frame. The frame call is at PAL line 300 / NTSC line 13.
- A split starts at the beginning of its line give or take a line; for a clean edge, ask
  for a line two lines early and wait in the hook until `$D012` reaches the target line
  before writing. A split may write VIC registers the frame call must not (for example
  sprite registers); the frame call runs after the sprite commit, so sprite writes there
  are overwritten next frame. Keep `$D011` bit 7 = 0 and preserve the surface mode bits;
  `$D018`, `$D019`/`$D01A` and `$DD00` are off limits.
- The kernel puts a slot's hook back to none when the task is spawned into it, swapped or
  killed, so there is normally nothing to clear at exit; clear `taskHookHi` yourself if
  you stop using a hook while the task stays alive.
- The `sprmult.lib` path is the C-reachable library use of the same machinery:
  `kSpriteVUpdate (hook)` installs the multiplexer's own frame hook and optionally
  chains your (still assembly) hook; your chained hook must not write `splitLineLo`/
  `splitLineHi`, because the multiplexer asks for the next split after your hook returns.
  `csprm` is the C demo for `sprmult.lib`; `kSpriteVOff ()` takes the hook out.
- Fine scroll can be set directly with `TASK_FINE_D011[slot]` / `TASK_FINE_D016[slot]`;
  the displayed task's values are applied every frame and reset at spawn.

See `kernel.md` *Frame state* for the complete NMI and raster-split contract.

### Keyboard and input

| Declaration | Purpose |
|---|---|
| `unsigned char __fastcall__ kScanKeyboard (void);` | pop the next queued key, or `$FF` when empty; a release is also `$FF` |
| `unsigned char __fastcall__ kReadKey (void);` | pop a key, `0` when none; folds `$FF` |
| `unsigned char __fastcall__ kWaitKey (void);` | block until a key is pressed; returns the screen code |
| `int __fastcall__ kReadString (char *buf, unsigned char maxLen);` | line editor into `buf`, ASCII, null-terminated; returns length or a negative request code; `string.lib` |

A task that reads keys directly (`kWaitKey`, `kReadString`) should own the display; a `.com`
that shares the shell's surface calls `kSwitchView (gos_sys (SYS_GETTID))` and
`kEnableCursor ()` first (as `cgets` does).

- `kScanKeyboard` pops one queued byte or returns `$FF`; a key **release** is also `$FF`,
  and `kReadKey` folds `$FF` to `0`. A loop stopping at the first `kReadKey == 0` therefore
  leaves later presses behind; if you drain the queue yourself, read the full 16 slots
  unconditionally rather than stopping on zero. Prefer `kWaitKey`/`kReadString` in C.
- `kWaitKey` blocks until a press and returns its screen code (not ASCII; use
  `gos_to_ascii` if you need the ASCII character).
- `kReadString (buf, maxLen)` reads a line with the kernel line editor into `buf`
  (`maxLen + 1` bytes; `maxLen` is the maximum length, bit 7 optionally selects the
  CRSR/STOP navigation keys). It returns the length `0..maxLen` with `buf` NUL-terminated
  and converted to ASCII; with bit 7 of `maxLen` set, a navigation key returns the negative
  value `-(request) - 1` (request 1 = older line, 2 = newer line, 3 = complete, 4 = break).
  A task without keyboard focus returns 0 at once; if it loses focus mid-line it returns 0
  and calling again with the same buffer resumes the line.

### Strings and byte formatting

`string.lib` is lazy. The line editor (`kReadString`) and the string/hex helpers below
are its entries; `kStrcpy`, `kStrcmp`, `kByteToHex` and `kByteToDec` are resident.

| Declaration | Purpose |
|---|---|
| `unsigned char kStrlen (const char *s);` | string length; `string.lib` (lazy) |
| `void __fastcall__ kStrcpy (char *src, char *dst);` | copy `src` to `dst` (C signature: source then destination); resident |
| `unsigned char __fastcall__ kStrcmp (unsigned char mode, const char *a, const char *b);` | compare/match; returns 1 on match/equal, 0 otherwise. `mode` 0 = exact, 1 = wildcard (`*` any run, `?` one char; `a` = name, `b` = pattern); resident |
| `const char *kSkipSpaces (const char *s);` | pointer to the first non-space character (or the NUL); `string.lib` (lazy) |
| `void __fastcall__ kByteToHex (unsigned char v, char *dest);` | write two ASCII hex digits to `dest`; resident |
| `unsigned char __fastcall__ kByteToDec (unsigned char v, char *dest);` | write the decimal digits (not NUL-terminated); returns the digit count 1-3; resident |
| `unsigned char __fastcall__ kHexDigit (unsigned char c);` | ASCII hex digit to nibble 0-15; `string.lib` (lazy). The kernel reports bad input with carry and `A = 0`, but the C binding returns `A` only, so a bad digit is indistinguishable from `'0'` — validate or parse yourself when that matters |
| `unsigned char __fastcall__ kNibbleToHex (unsigned char n);` | low nibble 0-15 to ASCII hex digit; `string.lib` (lazy) |

The C library's `strlen`, `strcpy`, `strcmp`, `memcpy`, `memset`, `memmove`, `memcmp`,
`strchr`, `strrchr`, `strstr`, `strcat`, `strncpy` are also available from `<string.h>`
and do not require a library declaration. `kReadString` returns the length (0..maxLen) or
a negative request code encoded as `-(request) - 1` when bit 7 of `maxLen` asks for the
line-editor navigation keys; see [Keyboard and input](#keyboard-and-input) and
`lib-string.md`.

### Memory, math and time

| Declaration | Purpose |
|---|---|
| `void *kMalloc (unsigned char pages);` | allocate `pages` whole pool pages (1-64; 1 page = 256 bytes); may evict another task; returns `NULL` on failure |
| `void kFree (void *p);` | free a `kMalloc` block (must be the pointer `kMalloc` returned); `NULL` is harmless |
| `void *malloc (size_t size);` / `void free (void *p);` | GordonOS task-local slab suballocator over `kMalloc`/`kFree`: 1-253 bytes come from 256-byte `kMalloc` slabs (free-list reuse; another page only when no free block fits); 254-65535 bytes round up to pages (max 64 pages); `malloc(0)` and failure return `NULL`; `free (NULL)` is safe |
| `unsigned __fastcall__ kMul16 (unsigned a, unsigned b);` | 16-bit unsigned multiply; returns the low 16 bits of the product |
| `unsigned __fastcall__ kDiv16 (unsigned dividend, unsigned divisor);` | 16-bit unsigned divide; returns the quotient; divide by zero is undefined |
| `unsigned char __fastcall__ kRandom (void);` | next byte from the kernel's Galois LFSR; the state is not task-visible, so advance the sequence rather than writing a seed |
| `void __fastcall__ kGetTime (unsigned char *t);` | read the CIA #1 TOD clock into four BCD bytes: `t[0]` 1/10 s, `t[1]` seconds, `t[2]` minutes, `t[3]` hours (bit 7 = PM) |
| `void __fastcall__ kSetTime (const unsigned char *t);` | write four BCD bytes to the TOD clock; the hours BCD byte's bit 7 is the AM/PM flag |
| `void __fastcall__ kPrintTime (unsigned char col, unsigned char row);` | draw the clock (`HH:MM:SS AM/PM`) at cell col/row on the displayed surface; `time.lib` (lazy) |

`kGetTime`/`kSetTime` are resident kernel entries; `kPrintTime` is the lazy `time.lib`
entry. They use BCD, not binary: for example `$12` means 12, and `kGetTime` into a
`unsigned char t[4]` is the canonical way to read the clock. `kPrintTime` does not move the
cursor and does not touch a shadow; it blits directly on the displayed surface.

### Tasks, loader and libraries

| Declaration | Purpose |
|---|---|
| `int __fastcall__ kDynLoad (const char *command, unsigned char ramPages);` | load/launch a task from the FS; returns slot >= 0 or `-(error) - 1` |
| `void __fastcall__ kDynFree (unsigned char id);` | free a dynamically loaded task's code |
| `unsigned char __fastcall__ kSyscall (unsigned char n);` | raw syscall dispatch; `A` = syscall number, no `X`/`kArg` setup |
| `void __fastcall__ kLibHold (unsigned char keepMask);` | release libraries not in the mask; one-way, call last |
| `unsigned __fastcall__ kFpCall (unsigned char opcode);` | low-level `fp.lib` entry; C tasks use native `float` and `<math.h>` |
| `unsigned char kSidPlay (const gos_sid_play *cfg);` | start a tune; `sid.lib` (lazy) |
| `void __fastcall__ kSidHush (void);` | silence the SID; `sid.lib` (lazy) |

`kDynLoad (command, ramPages)` is the loader entry: `command` is an ASCII command line
(such as `"ctime.com"` or a task name plus arguments); the shim builds the loader's
`name\0args\0` buffer and the kernel loads and spawns a new task, returning its slot
(`>= 0`) or a negative value `-(error) - 1` on failure. Pass `ramPages` as `0` for the
ordinary on-demand pool allocation. `kDynFree (id)` releases a dynamically loaded task's
code pages (usually after the task has exited). `kLibHold (keepMask)` is the one-way
library release call: `keepMask` is the OR of the `LIB_*` bits to **keep**; libraries of
this task not named there are released, and a lazy one can reload later through its
stub but an eager one cannot be restored once its trap is installed — call it last and
only with libraries the task is finished with. `kFpCall (opcode)` is the raw `fp.lib`
dispatcher (`A` = opcode, returns `A` = result/error and stores failure in `gos_err`); use
native C `float` and `<math.h>` in normal C. `kSyscall (n)` is the raw dispatcher described under
[Syscalls](#syscalls).

### REU DMA and filesystem

| Declaration | Purpose |
|---|---|
| `void __fastcall__ kReuToC64 (void *dest, unsigned reuAddr, unsigned char reuBank, unsigned len);` | REU to C64 memory |
| `void __fastcall__ kReuFromC64 (const void *src, unsigned reuAddr, unsigned char reuBank, unsigned len);` | C64 memory to REU |
| `void __fastcall__ kReuFillC64 (void *dest, unsigned char value, unsigned len);` | fill C64 memory |
| `void __fastcall__ kReuFillReu (unsigned reuAddr, unsigned char reuBank, unsigned char value, unsigned len);` | fill REU memory |
| `void __fastcall__ kReuFormat (void);` | format the REU filesystem; `fswrite.lib` |
| `unsigned char __fastcall__ kReuDirEntry (unsigned index, char *name, gos_dir_entry *ent);` | read one directory entry; name is converted to ASCII; `fsread.lib` |
| `unsigned char __fastcall__ kReuSave (const char *name, const void *start, const void *end);` | save `[start, end)` to a file; `fswrite.lib` |
| `unsigned char __fastcall__ kReuLoad (void *dest, const char *name, unsigned *size);` | load a named file into memory |
| `unsigned char kReuDelete (const char *name);` | delete a file; `fswrite.lib` |
| `unsigned char __fastcall__ kReuRename (const char *oldName, const char *newName);` | rename a file; `fswrite.lib` |
| `unsigned char __fastcall__ kReuCreate (const char *name, unsigned size);` | create a sized file; `fswrite.lib` |
| `unsigned char __fastcall__ kReuOpen (const char *name, gos_file_record *rec);` | open a file and fill its record; `fsread.lib` |
| `unsigned char __fastcall__ kReuReadAt (const gos_file_record *rec, unsigned pos, unsigned len, void *dest, unsigned *actual);` | read within an open file; `fsread.lib` |
| `unsigned char __fastcall__ kReuWriteAt (const gos_file_record *rec, unsigned pos, unsigned len, const void *src);` | write within an open file; `fswrite.lib` |
| `void __fastcall__ kReuDirPageDma (unsigned char page, unsigned char write);` | DMA a directory page into/out of `GOS_REU_DIRBUF` |
| `unsigned char __fastcall__ kReuCmpName (unsigned char offset, const char *name);` | compare a name in the current directory buffer; 0 matches |
| `unsigned char __fastcall__ kReuFindFile (const char *name, gos_file_info *info);` | find a file and fill `gos_file_info` |
| `void __fastcall__ kReuDmaRange (void *dest, unsigned long offset, unsigned len);` | DMA a 24-bit FS data range into memory |

The FS record/entry types and constants:

```c
typedef struct { unsigned size; unsigned char base[3]; } gos_file_record;
typedef struct { unsigned size; unsigned char flags; unsigned char base[3]; } gos_dir_entry;
typedef struct {
    unsigned long offset;      /* 24-bit FS offset */
    unsigned size;
    unsigned char page;        /* directory page 0..63 */
    unsigned char index;       /* entry 0..7 */
    unsigned char eoffset;     /* entry offset in reuDirBuf */
} gos_file_info;

#define REU_FS_F_READONLY  0x40
#define REU_FS_F_HIDDEN    0x20
#define GOS_REU_DIRBUF    ((unsigned char *)0x13D4)
#define GOS_REU_DIRPAGE   ((unsigned char *)0x404F)
#define GOS_REU_FSPTR     ((unsigned char *)0x426A)
#define GOS_REU_FSREMAIN  ((unsigned char *)0x426D)
#define GOS_REU_FSNAME    ((unsigned char *)0x4274)
```

`kReuDirEntry` fills `gos_dir_entry`; `kReuFindFile` fills `gos_file_info` and is the
way to obtain the file's page/index/eoffset for `kReuDirPageDma` and `kReuCmpName`.
All file names are ordinary ASCII strings in C (1-11 characters including the extension;
no zero-length files). `kReuDirEntry`/`kReuOpen`/`kReuReadAt` are lazy **`fsread.lib`**
calls; `kReuFormat`/`kReuSave`/`kReuDelete`/`kReuRename`/`kReuCreate`/`kReuWriteAt` are
lazy **`fswrite.lib`** calls; `kReuLoad`/`kReuFindFile`/`kReuDmaRange`/`kReuCmpName`/
`kReuDirPageDma` are resident. Every FS binding that reports failure returns 0 on success
and non-zero (usually 1) on failure, and stores the kernel detail code in `gos_err`; check
both the return value and `gos_err` if you need the reason.

- `kReuSave (name, start, end)` saves the half-open byte range ``start, end)` as a new file
  (it must not be empty); `kReuLoad (dest, name, &size)` loads a whole file into `dest` and
  writes the actual byte count to `*size`. `kReuCreate (name, size)` creates an empty file
  of `size` bytes; `kReuOpen (name, &rec)` fills the 5-byte `gos_file_record` for it.
- `kReuReadAt (rec, pos, len, dest, &actual)` reads up to `len` bytes starting at byte
  position `pos` into `dest`, writing the number actually read to `*actual`; `kReuWriteAt
  (rec, pos, len, src)` writes `len` bytes from `src` at `pos`. Both take the position
  explicitly; there is no file pointer to seek. A read-only directory entry (flag
  `REU_FS_F_READONLY` `$40`) refuses delete/rename; a hidden entry (`REU_FS_F_HIDDEN` `$20`)
  is omitted from a normal listing but opens and runs normally.
- `kReuRename (oldName, newName)` and `kReuDelete (name)` act on the named file;
  `kReuFormat ()` formats the REU filesystem (it does not re-seed files on a later boot).
  `kReuDirEntry (index, name, &ent)` walks directory entries by index and converts the
  stored screen-code name to ASCII in `name`; `kReuFindFile (name, &info)` finds one file
  and fills `info` (`offset`, `size`, directory `page`, `index`, `eoffset`).
- `kReuDirPageDma (page, write)` transfers one directory page between the REU and
  `GOS_REU_DIRBUF` (`write` non-zero = write back); `kReuCmpName (offset, name)` compares
  the entry at `offset` in that buffer with an ASCII name (0 = match); `kReuDmaRange
  (dest, offset, len)` copies `len` bytes from a 24-bit FS data offset directly to `dest`.
  These low-level calls are for the directory-page paths; `kReuFindFile`, `kReuLoad` and
  the read/write calls cover most tasks.

The filesystem is two libraries so a read-only task does not hold the write half:
`fsread.lib` (id 9) is 2 pages and `fswrite.lib` (id 1) is 8 pages; both are lazy. A `.com`
that only reads files carries only `LIB_FSREAD`; one that saves or deletes carries
`LIB_FSWRITE` too. `kReuLoad` and `kReuFindFile` are resident, so a task that only streams
or locates a file needs neither half.

### Directories and paths (`dir.lib`, lazy)

`dir.lib` (id 15, 13 pool pages, lazy) provides path-aware directory operations
to C tasks. Paths are ASCII C strings of **1-31 characters** converted to
screen codes by the shim; relative paths start at the calling task's cwd, a
leading `/` starts at root, and `.`/`..` mean the current/parent directory.
Every function returns `0` on success and `1` on failure with the detail code
in `gos_err` (the `GOS_DIR_ERR_*` constants in `gordonos_extra.h`); a path
over 31 characters is refused with `GOS_DIR_ERR_BAD_PATH` rather than
truncated. Basenames are globally unique in v1.

| Declaration | Arguments and behaviour |
|---|---|
| `unsigned char __fastcall__ kDirResolve(const char *path, unsigned *slot);` | Resolve an existing directory `path`; writes its slot (`0` = root) to `*slot`. |
| `unsigned char __fastcall__ kDirMkdir(const char *path, unsigned *slot);` | Create one directory at `path` (parent must exist); writes the new slot to `*slot`. Refuses existing names (`GOS_DIR_ERR_EXISTS`), missing parents, and full directories. |
| `unsigned char __fastcall__ kDirRmdir(const char *path);` | Remove the empty directory at `path`. Refuses root, a task's cwd (`IN_USE`), and non-empty directories (`NOT_EMPTY`); leaves a tombstone. |
| `unsigned char __fastcall__ kDirGetCwd(unsigned *slot);` | Read the calling task's current directory slot into `*slot`. |
| `unsigned char __fastcall__ kDirSetCwd(const char *path);` | Set the calling task's current directory from an existing directory `path`. |
| `unsigned char __fastcall__ kDirSplit(const char *path, unsigned *parent, char *leaf);` | Split a file `path` into its parent directory slot (`*parent`) and final component (`leaf`, a caller buffer of at least **12** bytes, returned as ASCII). Parent components must be directories without wildcards; the leaf may contain `*`/`?`. |
| `unsigned char __fastcall__ kDirOpenPath(const char *path, gos_file_record *rec);` | Open a file for reading. An explicit path resolves under its parent; a bare name checks the cwd, then root `path.cfg` directories in order, then the flat unique-name lookup. Fills the 5-byte `gos_file_record`; refuses directories (`IS_DIR`). |
| `unsigned char __fastcall__ kDirCreatePath(const char *path, unsigned size, gos_file_record *rec);` | Create a file entry of `size` bytes at a cwd-relative or rooted `path` (no `path.cfg` search; parent must exist; no duplicate basenames anywhere in the image). Fills `*rec`; data is left for `kReuWriteAt`. |
| `unsigned char __fastcall__ kDirRenamePath(const char *oldPath, const char *newPath);` | Rename or move an entry between existing parents; both paths are cwd-relative or rooted (no PATH search, no wildcards). Refuses read-only entries, duplicate basenames, and moving a directory into itself or a descendant (`GOS_DIR_ERR_CYCLE`). |

`kDirOpenPath` returns the same file record shape as `kReuOpen`; use
`kReuReadAt` on it. `kDirSplit` and `kDirCreatePath` are the building blocks for
path-aware file creation; `kDirRenamePath` moves a file or directory without
changing its slot. These calls pull `LIB_DIR` into the task's libMask and load
`dir.lib` lazily on first use.

### Graphics (`gfx.lib`, eager)

| Declaration | Purpose |
|---|---|
| `void __fastcall__ kPlot (unsigned x, unsigned char y, unsigned char colour);` | set one pixel |
| `void __fastcall__ kLine (unsigned x1, unsigned char y1, unsigned x2, unsigned char y2, unsigned char colour);` | draw a line |
| `void __fastcall__ kBox (unsigned x, unsigned char y, unsigned width, unsigned char height, unsigned char colour);` | outlined box |
| `void __fastcall__ kFillBox (unsigned x, unsigned char y, unsigned width, unsigned char height, unsigned char colour);` | filled box |
| `void __fastcall__ kCircle (unsigned cx, unsigned char cy, unsigned char radius, unsigned char colour);` | circle |
| `void __fastcall__ kEllipse (unsigned cx, unsigned char cy, unsigned char rx, unsigned char ry, unsigned char colour);` | ellipse |
| `void __fastcall__ kFloodFill (unsigned x, unsigned char y, unsigned char colour);` | flood fill from a pixel |
| `int __fastcall__ kGetPixel (unsigned x, unsigned char y);` | pixel value, or `-1` off-screen / no surface |
| `void __fastcall__ kClearBitmap (unsigned char fill);` | clear the bitmap to a fill value |
| `void __fastcall__ kSetGfxColor (unsigned char selector, unsigned char value);` | set a graphics colour selector |
| `void __fastcall__ kGfxChar (unsigned x, unsigned char y, unsigned char ch, unsigned char colour);` | draw an ASCII character on the bitmap |
| `void __fastcall__ kGfxString (unsigned x, unsigned char y, const char *s, unsigned char colour);` | draw an ASCII string on the bitmap |
| `void __fastcall__ kFillMatrix (unsigned char value);` | fill the video matrix with a nibble |

A bitmap surface belongs to the task; call `kSwitchView (gos_sys (SYS_GETTID))` when the
task needs to show its own surface (a `.tsk` already does this in startup). `gfx.lib` is
eager: it loads at spawn when the link's `libMask` contains `LIB_GFX`, and its calls are
only valid on a bitmap surface the calling task owns.

- Coordinates are `x = 0..319`, `y = 0..199`; commands clip or reject pixels outside that
  range (`kGetPixel` returns `-1`). Width/height arguments are unsigned, so keep shapes
  inside the 320x200 area.
- In hires mode (mode 0) a pixel is 1 bit and the video-matrix high nibble colours 1-bits
  while the low nibble colours 0-bits; colours passed to drawing calls are 1-15 (the text
  colour for the cell). In multicolour mode (mode 1) a pixel is a 2-bit value 0-3: 0 is
  `$D021`, 1 and 2 are the cell's matrix nibbles, 3 is colour RAM; colours passed to
  `kGfxChar`/`kGfxString` are 0-3, and the glyph is 8x16 because each MC pixel is half as
  wide.
- `kSetGfxColor (selector, value)` selector 0 sets the border (`$D020`), 1 background
  (`$D021`), 2 multicolour 1 (`$D022`), 3 multicolour 2 (`$D023`), and selector 4 sets the
  pixel write op (`0` = set/clear on the colour, non-zero = XOR the pixel). Selectors 2/3
  are no-ops in hires mode; the colour changes take effect on the next displayed frame.
- `kClearBitmap (fill)` clears the whole bitmap to `fill` (`0` in hires, 0-3 in MC).
  `kFillMatrix (value)` fills all 1,000 video-matrix cells with the packed byte; use it
  before drawing to give the screen a consistent paper/ink pair. `kFloodFill` fills the
  connected region of matching colour starting at `(x, y)`; it uses a 768-byte span-seed
  stack in the library, so it is not a per-pixel recursive C call.
- `kGfxChar (x, y, ch, colour)` takes an **ASCII** character (the shim converts it to a
  screen code); `kGfxString` takes an ASCII string and advances horizontally by the glyph
  pitch. Character glyphs are blitted over the pixels; they do not change the video matrix
  except for the colour nibble in hires mode.

See `lib-gfx.md` for the exact pixel/matrix contract and the cycle costs.

### Sprites (`sprite.lib` and `sprmult.lib`, both eager)

| Declaration | Purpose |
|---|---|
| `unsigned char __fastcall__ kSpriteSheet (unsigned char sprite, const char *name);` | attach a sprite sheet by FS name |
| `unsigned char __fastcall__ kSpriteFrame (unsigned char sprite, unsigned char frame);` | select a frame |
| `unsigned char __fastcall__ kSpritePos (unsigned char sprite, unsigned x, unsigned char y);` | position a hardware sprite |
| `unsigned char kSpriteCollide (unsigned int *masks);` | read the hardware collision latches: `*masks = bg << 8 | sprites` |
| `unsigned char __fastcall__ kSpriteReg (unsigned char offset, unsigned char value);` | write the sprite shadow register at offset `SPR_SHD_*` |
| `unsigned char __fastcall__ kSpriteVPos (unsigned char vsprite, unsigned x, unsigned char y);` | virtual sprite position (`sprmult.lib`) |
| `unsigned char __fastcall__ kSpriteVLook (unsigned char vsprite, unsigned char colour, unsigned char image);` | virtual sprite colour/frame (`sprmult.lib`) |
| `unsigned char __fastcall__ kSpriteVHide (unsigned char vsprite);` | hide a virtual sprite (`sprmult.lib`) |
| `unsigned char kSpriteVUpdate (void *hook);` | commit virtual sprites for the frame (`sprmult.lib`) |
| `void __fastcall__ kSpriteVOff (void);` | turn the multiplexer off (`sprmult.lib`) |

Sprite shadow offsets: `SPR_SHD_X0` 0, `SPR_SHD_XHI` 16, `SPR_SHD_COLOUR` 24,
`SPR_SHD_ENABLE` 32, `SPR_SHD_YEXP` 33, `SPR_SHD_PRIORITY` 34, `SPR_SHD_MC` 35,
`SPR_SHD_XEXP` 36, `SPR_SHD_MC0` 37, `SPR_SHD_MC1` 38, `SPR_SHD_SIZE` 39. Collision is
VIC-II per-pixel and latched until read.

Both libraries are **eager** (`LIB_SPRITE` and `LIB_SPRMULT` are in the spawn mask) and
only the task that owns the displayed surface may change its sprite state. Every
`kSprite*`/`kSpriteV*` call returns 0 when applied and 1 when refused (bad sprite number,
missing sheet, out-of-range argument, or the caller is not the display owner); the
`kSpriteCollide` C binding returns 0 on success and 1 when refused, and writes
`*masks = bg << 8 | sprite_sprite`. A task's sprite state is saved/restored with its
surface, so two sprite tasks coexist; a hand-over also drops the collision latches.

- **`sprite.lib`:** hardware slots are `0..7`. `kSpriteSheet (sprite, name)` resolves an
  FS file (ASCII name; each 64-byte chunk is one frame) once at startup — it is expensive
  and runs with interrupts off, so never call it per frame. `kSpriteFrame (sprite, frame)`
  loads frame `0..255` from that sheet into the hardware slot (no frame count is stored in
  the file; only a file shorter than 64 bytes is rejected); load a frame once and animate
  by position when possible. `kSpritePos (sprite, x, y)` writes the shadow only (the next
  frame publishes it); coordinates are VIC display coordinates: x is 0..511 (the C shim
  splits it into the low byte and the X-MSB bit), with the 40-column window's left edge at
  x=24 and right edge at x=344, so a 24-pixel sprite fully inside the window belongs in
  x=24..320; y is 0..255 with 50 at the window's first line. `kSpriteReg (offset, value)`
  writes one shadow byte (use constants
  `SPR_SHD_ENABLE` for `$D015`, `SPR_SHD_YEXP` for `$D017`, `SPR_SHD_PRIORITY` for
  `$D01B`, `SPR_SHD_MC` for `$D01C`, `SPR_SHD_XEXP` for `$D01D`, `SPR_SHD_MC0`/`MC1` for
  the two MC colours; the control bytes are bitmasks over all eight sprites).
  `kSpriteCollide (&masks)` reads and clears both hardware latches; because the latches
  are frame-latched and OR-accumulated, polling every frame loses nothing, and the
  per-pixel test means a shaped sprite collides where it is drawn, not on a bounding box.
- **`sprmult.lib`:** virtual sprites are `0..15`; `kSpriteVPos (v, x, y)`,
  `kSpriteVLook (v, colour, image)` and `kSpriteVHide (v)` build the virtual state.
  Call `kSpriteVUpdate (hook)` once per frame with the task's own frame hook address (or
  `NULL` for none) to build the schedule and register the multiplexer hook; pass the same
  hook value every frame. `kSpriteVOff ()` clears the task's hook and turns the
  multiplexer off; it is never refused, so it is safe in a cleanup path. The library is
  eager so its hook address remains valid; never release it while it is multiplexing.

`cspr`, `csprm`, `csprdm1` and `csprdm2` are the complete C demos (`tests/py65/c_libmask.py`
checks their derived library bits, and `tests/py65/c_sprdem.py` compares `csprdm1` and
`csprdm2` against `sprdemo` frame by frame); see `lib-sprite.md` and `lib-sprmult.md` for
the raster-split contract.

### Mouse, joystick, SID, IPC and overlays

| Declaration | Purpose |
|---|---|
| `int __fastcall__ kMouseCall (unsigned char opcode, gos_mouse *m);` | `MOUSE_READ`/`MOUSE_ENABLE`/`MOUSE_DISABLE`; READ returns button bits >= 0 and fills `*m`, `-1` refused; `mouse.lib` (eager) |
| `int __fastcall__ kJoyCall (unsigned char opcode, unsigned char port);` | `JOY_READ` on port 1 or 2; returns held `JOY_*` bits, 0 without keyboard focus, or `-1` for a bad opcode/port; `joy.lib` (lazy) |
| `unsigned char kSidPlay (const gos_sid_play *cfg);` | start a Sidplayer tune with the configuration block; returns 0 played/accepted, 1 refused (another player); `sid.lib` (lazy) |
| `void __fastcall__ kSidHush (void);` | silence the SID and stop a running player; `sid.lib` (lazy) |
| `unsigned char __fastcall__ kIpcPost (unsigned char channel, unsigned char value, const void *src);` | post a byte (channel 0-3), a frame (channel `IPC_BLOCK + 0..3`), or cooperative ownership control (`IPC_CTL_CLAIM/RELEASE/OWNER + code`; see [lib-ipc.md`); returns 0 accepted, 1 bad channel/refused; `ipc.lib` (lazy) |
| `int __fastcall__ kIpcPick (unsigned char channel, void *dest);` | pick a byte (channel 0-3, optionally `IPC_WAIT`) or frame (channel `IPC_BLOCK + 0..3`); returns the byte/length or `-1` empty/refused; `ipc.lib` (lazy) |
| `unsigned char __fastcall__ ipc_claim (unsigned char code, unsigned char role);` / `ipc_release (code, role)` / `ipc_owner (code, owners);` | task-local C wrappers over the cooperative IPC ownership sub-ops: claim/release a producer or consumer role on channel code `0..7` (0-3 byte, 4-7 block), or fill `owners[0..1]` with the owner pair (`$FF` unclaimed); return 0 success, 1 refused; see `lib-ipc.md` |
| `unsigned char kOvInit (void *block);` | validate/load an overlay set into the control block; returns 0 ok, 1 failure; `overlay.lib` (lazy) |
| `unsigned char __fastcall__ kOvChange (unsigned char overlay, void *block);` | switch to one overlay; returns 0 ok, 1 failure with `gos_err` = `OV_ERR_*`; `overlay.lib` (lazy) |

**Mouse.** `mouse.lib` is eager and reads a Commodore 1351 on control port 2; it does
not consult the kernel's `mouseKind` setting (the shell's `mouse 1351` sets the machine
expectation). `MOUSE_ENABLE` starts per-task tracking (the next read primes the position
and reports `dx = dy = 0`); `MOUSE_READ` fills `gos_mouse` (`raw_x`, `raw_y` unsigned;
`dx`, `dy` signed, with `dy` positive toward the top of the picture) and returns the
button byte (`PA5..PA0`, 1 = released) or `-1` when disabled/refused; `MOUSE_DISABLE`
stops tracking for this task, after which `MOUSE_READ` returns `-1`. Enable/disable are
per task, so one task stopping does not disable another task's mouse reader.

**Joystick.** `joy.lib` is lazy. `kJoyCall (JOY_READ, port)` takes port 1 or 2 and returns
the active-high `JOY_UP`/`JOY_DOWN`/`JOY_LEFT`/`JOY_RIGHT`/`JOY_FIRE` bits (mask with
`JOY_ALL`), 0 when the calling task does not hold keyboard focus, or `-1` for a bad opcode
or port. The library saves and restores the shared CIA lines it borrows, so it can read
both ports without disturbing the keyboard scan; the kernel `kJoyCall` entry lives at its
own `$1C63` address rather than the `$E000` band. `cjoy` is the C demo.

**SID.** `sid.lib` is lazy and reserves ZP `$02-$0A` (`sid.zpReserved`), so a C task using
it must declare `zpBase: "$02", zpLen: "$50"`; the fixed C runtime uses `$0B-$4D`.
Fill a `gos_sid_play` on every call:
`ptr` (mode 0: the `.mus` image in RAM; mode 1: a 9-byte streaming config; mode 2: a
20-byte pair config), `delay` (scheduler ticks per jiffy, 0 becomes 1), `repeats` (0 forever,
1 once, n times), `transpose_oct` (+1 is one octave **down**), `transpose_semi` (semitones,
within one octave either way), `skip` (jiffies to play silently first), `chip` (second
chip's base for modes 2-4), and `mode` 0 = RAM image, 1 = streaming from the REU FS, 2 = a
`.mus` + `.str` pair on two chips, 3 = mirror one stream to both chips, 4 = one stream on
the second chip alone. `kSidPlay` blocks by sleeping/yielding while the tune plays, returns
0 when it finishes and the SID is hushed, or 1 when another task owns the player. It never
allocates; the caller owns the tune buffer or streaming windows and must keep them alive
for the whole call. `kSidHush` silences the chip and asks a running player to stop. `csid`
is the compact C demo (mode 0 with `ringmod.mus`); `sidplay.tsk` is the full wrapper; see
`lib-sid.md`.

**IPC.** `ipc.lib` is lazy and has two independent channel sets. **Byte channels** are
`0..3`: `kIpcPost (ch, byte, NULL)` pushes one byte into its 128-byte ring and blocks
(yielding) while that ring is full; `kIpcPick (ch, NULL)` removes the oldest byte
(`0..255`) or returns `-1` when empty; `kIpcPick (ch | IPC_WAIT, NULL)` waits for a byte.
The contract is one producer and one consumer per channel; there is no framing on the byte
stream. **Block channels** are `IPC_BLOCK + 0..3` (`$80..$83`): `kIpcPost (IPC_BLOCK + ch,
length, src)` sends a 1-255-byte frame from `src` into a 64-frame ring in REU bank 250
(blocking while the ring is full), and `kIpcPick (IPC_BLOCK + ch, dest)` copies the next
frame to `dest` and returns its length, or `-1` when empty (block pick never waits). There
is no lock: use different channels for different pairs and never put two producers on one
channel. Cooperative ownership claims use `kIpcPost (IPC_CTL_CLAIM + code, role, 0)`, `kIpcPost (IPC_CTL_RELEASE + code, role, 0)` and `kIpcPost (IPC_CTL_OWNER + code, 0, out_pair)`; codes 0..3 are byte channels and 4..7 block channels, roles 0 producer, 1 consumer, 2 force-release both; once claimed, the recorded producer/consumer is enforced on post/pick. The mailbox convention maps mailbox 0/1 to block channel pairs (0,1)/(2,3) with an opcode/sequence header and cooperative release; see `lib-ipc.md`. The constants `IPC_CHANNELS` (4), `IPC_WAIT` (`$40`), `IPC_BLOCK` (`$80`), `IPC_CTL_CLAIM` (`$E0`), `IPC_CTL_RELEASE` (`$E8`), `IPC_CTL_OWNER` (`$F0`), `IPC_ROLE_PRODUCER` (0), `IPC_ROLE_CONSUMER` (1), `IPC_ROLE_ALL` (2), `IPC_CH_BYTE`/`IPC_CH_BLOCK`, and the `IPC_CLAIM_CH`/`IPC_RELEASE_CH`/`IPC_OWNER_CH` helper macros are in
`<gordonos_extra.h>`; `<gos.h>` declares the task-local `ipc_claim`/`ipc_release`/`ipc_owner` wrappers; `cipc` is the C demo and exercises claim/owner/release around its byte channel.

**Overlays.** The low-level `overlay.lib` calls are lazy and work on a byte control block
whose offsets are `OVB_RES` 0 (resident overlay), `OVB_DEPTH` 1 (active depth),
`OVB_OK` 2, `OVB_DELTA` 3, `OVB_WANT` 4, `OVB_WIN` 5 (2-byte window address), `OVB_NAMES`
7 (2-byte name pointer), `OVB_HEAD` 9 (8-byte file head), `OVB_FILE` 17 (5 bytes per file),
and `OVB_FILE_SIZE` 5. `kOvInit (block)` prepares the block and finds the task's files
(returns 0 ok, 1 failure); `kOvChange (overlay, block)` makes the overlay resident,
returning 0 or 1 with `gos_err` set to `OV_ERR_NOFILE` 1, `OV_ERR_BUSY` 2,
`OV_ERR_RANGE` 3 or `OV_ERR_READ` 4. For a task with an `overlays` manifest object, use the
generated `gos_ov_init`, `gos_ov_change`, `gos_ov_enter`, `gos_ov_leave` and
`gos_ov_window` helpers instead: `gos_ov_change`/`gos_ov_enter` return 0 or the `OV_ERR_*`
code directly, and `gos_ov_enter` increments the depth guard so a nested change is refused
with `OV_ERR_BUSY`; call `gos_ov_leave` when the entry returns. An overlay holds no
writable DATA/BSS, may call resident task functions/globals and use read-only const data,
and only the main thread may enter the window. `covl` is the C demo.

```c
typedef struct {
    unsigned char raw_x, raw_y;
    signed char dx, dy;
} gos_mouse;

typedef struct {
    const void *ptr;            /* .mus image, or stream/pair config block */
    unsigned char delay;        /* ticks per jiffy (0 becomes 1) */
    unsigned char repeats;      /* 0 forever, 1 once, n times */
    signed char transpose_oct;  /* +1 = one octave down */
    signed char transpose_semi; /* semitones */
    unsigned skip;              /* jiffies to play silently first */
    unsigned chip;              /* mirror/single-chip address */
    unsigned char mode;         /* 0 RAM, 1 stream, 2 pair, 3 mirror, 4 single */
} gos_sid_play;

#define JOY_READ   0
#define JOY_UP     0x01
#define JOY_DOWN   0x02
#define JOY_LEFT   0x04
#define JOY_RIGHT  0x08
#define JOY_FIRE   0x10
#define JOY_ALL    0x1F
#define MOUSE_READ    0
#define MOUSE_ENABLE  1
#define MOUSE_DISABLE 2
#define IPC_CHANNELS  4
#define IPC_WAIT      0x40
#define IPC_BLOCK     0x80
#define IPC_CH_COUNT       8
#define IPC_CH_BYTE(c)     ((unsigned char)(c))
#define IPC_CH_BLOCK(c)    ((unsigned char)(4 + (c)))
#define IPC_CTL_CLAIM      0xE0   /* + code; value = role; C=0 ok, C=1 refused */
#define IPC_CTL_RELEASE    0xE8   /* + code; value = role; C=0 ok, C=1 refused */
#define IPC_CTL_OWNER      0xF0   /* + code; src = 2-byte out; C=0 */
#define IPC_ROLE_PRODUCER  0
#define IPC_ROLE_CONSUMER  1
#define IPC_ROLE_ALL       2

#define OV_ERR_NOFILE 1
#define OV_ERR_BUSY   2
#define OV_ERR_RANGE  3
#define OV_ERR_READ   4
#define OVB_RES 0
#define OVB_DEPTH 1
#define OVB_OK 2
#define OVB_DELTA 3
#define OVB_WANT 4
#define OVB_WIN 5
#define OVB_NAMES 7
#define OVB_HEAD 9
#define OVB_FILE 17
#define OVB_FILE_SIZE 5
```

The overlay control block is a byte layout (`OVB_*`), not a C struct. A C task with an
`overlays` object in `tools/tasks.json` does not fill it itself: `tools/cc-build.py`
generates the window (`gos_ov_window`), the control block, the screen-coded file names
and these helpers in the task's own code image:

```c
extern unsigned char gos_ov_window[];
unsigned char gos_ov_init (void);
unsigned char __fastcall__ gos_ov_change (unsigned char overlay);
unsigned char __fastcall__ gos_ov_enter (unsigned char overlay);
void gos_ov_leave (void);
```

`gos_ov_init` loads `overlay.lib`, finds the task's overlay files and fills the block;
it returns 0 on success and 1 when a file is missing or belongs to another build.
`gos_ov_change` makes an overlay resident (or returns 0 immediately when it already is)
and returns 0 or an `OV_ERR_*` code. `gos_ov_enter` does the same and also marks the
overlay as active in `OVB_DEPTH`, so a nested change is refused with `OV_ERR_BUSY`;
call `gos_ov_leave` after the overlay entry returns:

```c
unsigned char (*fn) (void) = (unsigned char (*)(void))gos_ov_window;
unsigned char r = gos_ov_enter (0);
if (!r) {
    r = fn ();
    gos_ov_leave ();
}
```

Each overlay source is ordinary C with one entry function at the start of its code.
The manifest names the source and entry; the C sources are compiled by `cc-build.py`
and written to `<stem>.ovl` / `<stem>.ov1` beside the task:

```json
"overlays": { "size": 128, "files": [
    [ { "source": "src/c/covl_ov0.c", "entry": "covl_ov0" } ],
    [ { "source": "src/c/covl_ov1.c", "entry": "covl_ov1" } ]
] }
```

An overlay may call resident task functions, read or write resident task globals and
use cc65 runtime helpers; those symbols are resolved against the resident task when the
overlay is linked. It may not define writable `DATA` or `BSS` (the build refuses it:
an overlay is reloaded from its file, so it holds no state), and any library binding it
calls must already be linked into the resident task so its library is in the task's
`libMask`. The overlay file format is described in
`writing-relocatable-tasks.md` section 16.

### Floating point (`fp.lib`, eager)

C `float` and `double` are native types backed by `fp.lib` (4-byte external EhBASIC
values, about 7 decimal digits; `double` aliases `float`). Supported operators are
`+ - * /`, comparisons, unary `-`/`+`/`!`, mixed int/float arithmetic, casts to/from
`int`/`unsigned int` (16-bit values, truncating toward zero), compound assignment, `++`/`--`, `?:`,
`&&`/`||`, arrays, structs, pointers, functions and static initializers.
`long` conversions and bitwise/modulo/shift operators on float are rejected with a
compile error. There is no NaN/Inf and `fp.lib` error codes are not exposed to C.

`<math.h>` declares `fabs`, `floor`, `ceil`, `trunc`, `round`, `fmod`, `sqrt`, `exp`,
`log`, `log10`, `pow`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `sinh`,
`cosh`, `tanh`, plus `M_PI`, `M_E`, `M_LN2`, `M_LN10`, `M_SQRT2` and related constants.

A task using float operators or math functions gets `LIB_FP` in its derived `libMask`
from the compiler runtime helpers (`fphelpers.s`, `mathhelpers.s`, `math.c`) and must
declare a window covering `$90-$C5` (`zpBase: "$02", zpLen: "$C4"`), with room for the
eager library (8 pool pages). `cfp` is the worked example.

`printf`/`sprintf`/`snprintf` have `%f` only for tasks that add `"float-printf"` to
`ccOpt` in `tools/tasks.json`: the build then links a task-local formatter using
`fp_ftoa.c`. `%f` supports `- + space 0`, width and precision (default 6, truncated,
capped at 20), clamps magnitudes to 32767 and is not reentrant; `%e`/`%g` are not
implemented. Shared `stdio.lib` stays integer-only as the default. The old
old pointer-based floating-point wrapper API has been removed; low-level `FP_*` opcodes for
`kFpCall` remain documented in `lib-fp.md`.

### Types and constants summary

- **Header flags** (`<gordonos.h>`): `KF_RELOCATABLE` `$01`, `KF_NEEDS_SCREEN` `$02`,
  `KF_REENTRANT` `$04`, `KF_TAKES_ARGS` `$08`, `KF_MALLOC_RAM` `$10`, `KF_RE_RUNNABLE`
  `$20`, `KF_NOT_EVICTABLE` `$40`.
- **Library bits**: `LIB_TIME`, `LIB_FSWRITE`, `LIB_GFX`, `LIB_FP`, `LIB_STRING`,
  `LIB_SID`, `LIB_IPC`, `LIB_SPRITE`, `LIB_MOUSE`, `LIB_FSREAD`, `LIB_JOY`,
  `LIB_SCREEN`, `LIB_SPRMULT`, `LIB_OVERLAY`, `LIB_STDIO` (ids <!-- BEGIN GENERATED:lib.ids_range -->0-15<!-- END GENERATED:lib.ids_range -->; derived into `libMask`, including the C names bound in `libc.spec`).
- **Runtime data**: `GOS_FRAME_COUNT` (`*(volatile unsigned char *)0xCFFF`) is the
  display frame counter; animate on a change of it, never on the scheduler tick. The
  `GOS_REU_*` pointers expose the kernel's filesystem buffer and scratch variables for
  the low-level `kReuDirPageDma`/`kReuCmpName` path.
- **`gos_err`**: set to the kernel's detail code by the FS/loader shims on failure and
  cleared on success; 0xFF where a call has no detail code. Always check the return
  value too.

## Complete examples

### A `.com` program

A `.com` is a shell command: it shares the shell's screen, is started by its bare name (not
with `run`), and returns to the shell when `main` returns. Place its source at
`src/c/mycom.c` and add this manifest entry:

```json
{ "name": "mycom", "source": "src/c/mycom.c", "origin": "$5000", "fsName": "mycom.com",
  "kind": "com", "lang": "c", "dataSize": 128, "zpBase": "$02", "zpLen": "$50",
  "args": true }
```

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <gordonos.h>

int main (int argc, char **argv)
{
    int i;
    char *buf;

    printf ("mycom: argc=%d\n", argc);
    for (i = 0; i < argc; ++i) {
        printf ("argv[%d]=%s\n", i, argv[i]);
    }
    buf = malloc (300);
    if (buf != 0) {
        strcpy (buf, "allocated");
        printf ("%s\n", buf);
        free (buf);
    }
    return 0;
}
```

Build and seed it, then run it at the shell as `mycom a b`:

```bash
python tools/cc-build.py --only mycom          # quick compile check
powershell -NoProfile -ExecutionPolicy Bypass -File tools/build-tasks.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File tools/build-reu.ps1
```

The runtime's `.com` startup shares `taskParent[slot]`'s surface (`kShareScreen` then
`kLockScreen`), reads the shell's `cmdArgsBuf` into `argv`, and defines `GOS_COM`. Do not
call `kFreeScreen()` from a `.com`: it does not own that screen.

### A `.tsk` program

A `.tsk` is a full task with its own screen: it is started with `run <name>`, allocates its
own surface in `start.s`, and `kWaitKey()` at the end keeps that screen visible until the
user has read it. Place its source at `src/c/mytsk.c` and add this manifest entry:

```json
{ "name": "mytsk", "source": "src/c/mytsk.c", "origin": "$5000", "fsName": "mytsk.tsk",
  "kind": "tsk", "lang": "c", "dataSize": 128, "zpBase": "$02", "zpLen": "$50",
  "args": true }
```

```c
#include <stdio.h>
#include <gordonos.h>

int main (int argc, char **argv)
{
    int i;

    printf ("mytsk: a C .tsk on its own screen\n");
    for (i = 0; i < argc; ++i) {
        printf ("argv[%d]=%s\n", i, argv[i]);
    }
    printf ("press a key to exit\n");
    kWaitKey ();
    return 0;
}
```

Build it (the `--only` name matches the manifest `name`, not the file name), seed the REU
image, and start it at the shell with `run mytsk one two`:

```bash
python tools/cc-build.py --only mytsk          # quick compile check
powershell -NoProfile -ExecutionPolicy Bypass -File tools/build-tasks.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File tools/build-reu.ps1
```

The runtime's `.tsk` startup calls `kAllocScreen(0, $0B, 0, 0, 0)`, `kDisableCursor()` and
`kSwitchView(slot)`,
and `KF_TAKES_ARGS` makes the loader copy the command line into the instance buffer before
`main` runs. `GOS_COM` is not defined for a `.tsk`; the same source can therefore branch
with `#ifdef GOS_COM` if it needs different behaviour for the two kinds.

### Drawing on a bitmap surface

This is a `.tsk` (its startup has already allocated and switched to its own screen):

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
    kLine (140, 40, 280, 170, 3);
    kCircle (240, 100, 40, 6);
    kWaitKey ();
    kSwitchView (slot);
    return 0;
}
```

### A `.tsk` program with `GOS_COM` conditional code

The same C file can be built as either kind; only the manifest entry changes between
`"kind": "com", "fsName": "name.com"` and `"kind": "tsk", "fsName": "name.tsk"`. Add
`"args": true` to that entry because this `main` takes `argc`/`argv`. The build defines
`GOS_COM` for the `.com` build only:

```c
#include <stdio.h>
#include <gos.h>

int main (int argc, char **argv)
{
    int i;

#ifdef GOS_COM
    printf ("a .com on the shell's screen\n");
#else
    printf ("a .tsk on its own screen\n");
#endif
    for (i = 0; i < argc; ++i) {
        printf ("argv[%d]=%s\n", i, argv[i]);
    }
#ifndef GOS_COM
    printf ("press a key to exit\n");
    kWaitKey ();
#endif
    return 0;
}
```

Start the `.com` as `name a b`; start the `.tsk` as `run name a b`.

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
    kLine (140, 40, 280, 170, 3);
    kCircle (240, 100, 40, 6);
    kWaitKey ();
    kSwitchView (slot);
    return 0;
}
```

### Filesystem round trip

```c
#include <stdio.h>
#include <gos.h>

static unsigned char buf[32];

int main (void)
{
    unsigned size = 0;

    kReuDelete ("cdemo");
    buf[0] = 0xA0;
    buf[31] = 0xA1;
    if (kReuSave ("cdemo", buf, (const void *)(buf + 32))) {
        printf ("save failed err=%u\n", (unsigned)gos_err);
        return 1;
    }
    if (kReuLoad (buf, "cdemo", &size) == 0) {
        printf ("loaded %u bytes: %02x %02x\n", size, buf[0], buf[31]);
    }
    kReuDelete ("cdemo");
    return 0;
}
```

Use the `cfs` demo for the full walk: `kReuCreate`, `kReuOpen`, `kReuReadAt`,
`kReuWriteAt`, `kReuFindFile`, `kReuDmaRange`, `kReuDirEntry` and the directory-page
path.

### Overlay switching

The `covl` demo is a complete C overlay task: `src/c/covl_ov0.c` and
`src/c/covl_ov1.c` are compiled into `covl.ovl` and `covl.ov1` by `tools/cc-build.py`.
The demo initialises the generated glue with `gos_ov_init`, enters each overlay with
`gos_ov_enter` / `gos_ov_leave`, calls the entry function at `gos_ov_window` through a
function pointer, checks the nested-change `OV_ERR_BUSY` refusal and checks that an
out-of-range overlay is refused with `OV_ERR_RANGE`. See `src/c/covl.c`; the two
overlay sources call back into resident functions and globals, so their compiled
bodies carry real high-byte fixups.

## Do and do not

**Do**

- Write ordinary cc65 C; include `<stdio.h>`/`<string.h>`/`<stdlib.h>` as needed and
  `<gordonos.h>` (or `<gos.h>`) for the kernel API.
- Keep functions and call chains shallow; the hardware stack is 247 bytes from `$F7`.
- Keep locals small; use `dataSize: 128` unless you need more, and allocate big buffers
  with `malloc`/`kMalloc` (remember that `kMalloc` may evict another task).
- Check return values and inspect `gos_err` on failure.
- Treat all strings in C as ASCII; let the bindings convert to screen codes at the
  kernel edge.
- Animate on `GOS_FRAME_COUNT` changes, not on scheduler ticks; yield in loops with
  `gos_sys (SYS_YIELD)` or block with `kWaitKey`.
- Join or kill every C thread child before `main` returns; thread children share code pages
  and globals with the parent. Use `gos_sem_*` (indices 1-3) to synchronise, and keep shared
  stdio/`malloc` state out of children or lock it.
- Use native `float`/`double` and `<math.h>` for floating-point work; use `%f` with
  `"float-printf"` in `ccOpt` for decimal output.
- Let the linker derive `libMask`; declare the right `kind` (`.com`/`.tsk`), `dataSize`,
  `zpBase`/`zpLen` and `"args": true` (only when `main` takes arguments) in `tools/tasks.json`.
- Remember the `.com`/`.tsk` difference: `.com` shares the shell screen and is run by its
  bare name; `.tsk` owns a surface and is started with `run <name>`. Do not call
  `kFreeScreen()` from a `.com`, and end a `.tsk` with `kWaitKey()` if the user needs to see
  its screen before it exits.
- Call `kSwitchView (gos_sys (SYS_GETTID))` and `kEnableCursor ()` if a shared-screen task
  reads the keyboard directly.

**Do not**

- Do not use `long long`; it is not in cc65. `%f` requires `"float-printf"` in `ccOpt` and has no `%e`/`%g`.
- Do not pass or return structs/unions larger than 4 bytes by value; pass pointers.
- Do not recurse deeply or keep large arrays on the stack.
- Do not rely on `volatile` for hardware ordering or obscure side effects; cc65 mostly
  ignores it.
- Do not call flat `fopen` with `"w"`/`"w+"`/`"a"`/`"a+"` or path names; use
  `fopen_sized`/`fopen_sized_rw` for a new fixed-size file, `fopen(..., "r+")` for
  in-place updates within its size, `fopen_sized_append`/`_rw` for fixed-capacity append
  with an explicit logical length, and the `fopen_path`/`open_path`/`fopen_sized*_path`
  extensions for paths.
- Do not use `realloc` or cc65's `__heap*` helpers with the GordonOS allocator; use `malloc`/`free`/`kMalloc`/`kFree` (and copy/free for growth).
- Do not use cc65 C64-target headers (`c64.h`, `conio.h`, `cbm.h`, ...); use GordonOS
  bindings.
- Do not edit the generated `gos.s` or `gordonos.h`; edit `gos.spec` and regenerate.
- Do not edit `libMask` by hand, and do not expect a library to be free: a lazy library
  loads on first use and stays with the task until released (`kLibHold`, one-way).
- Do not put `~`, backtick or DEL in printed strings; they display as `?`. Use `!=` for
  logical not.
- Do not put `.c` files on the C64 or expect a compiler on the machine.
- Do not expect a C task to share its globals with another instance: a C task is
  single-instance, and eviction restarts it cold.
- Do not put `kArg`/`kPtr` state across calls; the bindings manage them, and `kArg` is
  shared scratch.
- Do not expect thread-local C data, call `gos_data()` in a thread child, enter an overlay
  from a thread child, leave a child running when `main` returns, or call shared
  stdio/`malloc` concurrently from children without locking.

## Appendix A — C keyword reference

This appendix is the complete list of the C keywords and cc65 keyword-like extensions
available to a GordonOS C task: what each one means, how to write it, and the cc65 or
GordonOS constraint that applies. The compiler is the GordonOS cc65 fork (cc65 V2.19 base, release `v2.19-gos12`, binaries report `Git d8260a3a6`) in its default `cc65` mode;
ordinary C89/C99 code compiles in that mode, with the differences noted below. See the
summary table under [The language subset](#keywords) for a one-line index.

### A.1 Storage-class and function specifiers

| Keyword | What it does | How to use it | GordonOS / cc65 notes |
|---|---|---|---|
| `auto` | Declares a variable with automatic storage duration. It is the default storage class for a local variable, so `auto` is never required. | `auto int n;` inside a block is the same as `int n;`. | Locals live on the C **software stack** (the instance buffer, or the child's own 128-byte stack in a thread). They are recreated on every call and are not visible to other tasks. |
| `extern` | Declares an object or function defined elsewhere; it allocates no storage and emits no definition. | `extern unsigned char gos_err;` or `extern int helper (int);` | Used for symbols from another `.c` file of the same task, or for runtime symbols such as `gos_err`. The definition must exist in one linked file or in the runtime/gos.lib. |
| `register` | Requests that a local be kept in a CPU register. | `register unsigned char i;` | **Enabled in the task build**: every C source is compiled with `-Or --register-space 16`, so up to 16 bytes of the function's hottest top-level locals live in the zero-page register bank (`src/clib/zeropage.s`). Declarations in interior blocks silently stay `auto`; a function using registers pays a save/restore prologue and epilogue. See `c-vs-assembly.md`. |
| `static` | At file scope: gives the symbol internal linkage (not visible to other translation units). At block scope: gives the local static storage duration — it keeps its value between calls and is zeroed once at task startup. | `static unsigned char count;` at file scope; `static unsigned char calls;` inside a function. Also `static inline` for a local header helper. | Static storage is in the task image's BSS/DATA and is **shared by all thread children** of the task. It is not reentrant and is not per-instance; the task itself is single-instance. |
| `typedef` | Creates an alias for an existing type; it declares no object and adds no runtime code. | `typedef unsigned char byte;` then `byte b;`; `typedef struct { unsigned x; unsigned char y; } point;` | Use `typedef` for the structures declared in `<gordonos_extra.h>` rather than re-declaring their layouts. |
| `inline` | Function specifier asking the compiler to inline a function definition. | `static inline unsigned min (unsigned a, unsigned b) { return a < b ? a : b; }` | Accepted by cc65; the compiler may still emit an out-of-line copy, and an inline function must be defined before use in every translation unit that calls it. Keep inline helpers small. |
| `_Thread_local` | C11 thread-local storage specifier. | — | **Not supported.** A thread child shares the parent's code and globals; there is no TLS. Keep per-thread state in local variables (on the child's own software stack) or in an array indexed by a value the thread owns. |
| `_Noreturn` | C11 function specifier declaring that a function never returns. | — | Not provided as a keyword. cc65's own headers use `__attribute__((noreturn))`; a GordonOS function that terminates a task is `exit`/`abort`/raw `SYS_EXIT`, and should not be called from a thread child unless it is the child's own exit path. |

### A.2 Type specifiers and qualifiers

| Keyword | What it does | How to use it | GordonOS / cc65 notes |
|---|---|---|---|
| `char` | 8-bit integer/character type. Plain `char` is **unsigned** by default in cc65 (0..255). | `char c;`, `unsigned char b;`, `signed char s;` | Use `unsigned char` for byte data. Character literals such as `'A'` are ASCII values in the C source; the runtime converts ASCII strings to C64 screen codes only at the I/O and kernel boundaries. |
| `short` | 16-bit signed integer; `short int` is the same as `int` on cc65. | `short n;` | Range -32768..32767 (with 16-bit two's complement). Exactly the same size as `int`; there is no 8-bit `short`. |
| `int` | The default integer type: signed 16-bit on cc65. | `int n = 0;` | All arithmetic on `char`/`unsigned char` operands promotes to `int` before the operation. Print with `%d`/`%i`; use `%ld` for `long`. |
| `long` | Signed 32-bit integer; `long int` is the same. | `long total = 100000L;` | 32-bit arithmetic pulls in cc65's 32-bit helper routines (about 1.5 KB of code). Use `unsigned long` only where the range really needs it. There is no 64-bit type: `long long` is not available. |
| `unsigned` | Modifies an integer type to unsigned. `unsigned int` is 16-bit; `unsigned long` is 32-bit; `unsigned char` is 0..255. | `unsigned count;`, `unsigned char byte;`, `unsigned long addr;` | Unsigned division/modulo is cheaper than signed on 6502; prefer unsigned loop counters and byte arithmetic where negative values are not needed. |
| `signed` | Modifies a type to signed. `signed char` is -128..127; `signed int` is the same as `int`. | `signed char delta;` | Plain `char` is unsigned on cc65, so `signed char` is the way to declare a byte that holds -128..127. |
| `float` | 4-byte floating-point type. | — | Supported via `fp.lib` (about 7 decimal digits); arithmetic, comparisons, `<math.h>`, `%f` opt-in via `float-printf`. |
| `double` | Floating-point type. | — | Alias of `float` (same 4-byte representation and precision). |
| `void` | The absence of a type/value. `void f(void)` declares no parameters and no result; `void *` is the generic data pointer. | `void clear (void);`, `void *p;`, `void *memcpy (...)` | A `void *` converts to and from any object pointer without a cast. cc65 also allows an **initialized `void` object** as an assembler-compatible byte block: `void cmd = { (char)3, (unsigned)0x2000 };`; take its address as `void *` and `sizeof` to get the block length (see A.6). |
| `_Bool` | C99 boolean type. | — | In cc65's `<stdbool.h>` `bool` is a macro for `_Bool`, and `_Bool` is a **typedef of `unsigned char`**, not a compiler keyword. Include `<stdbool.h>` and use `bool`, `true` (1), `false` (0). |
| `const` | Says an object or the object reached through a pointer is read-only through that lvalue. The compiler can place initialized `const` data in RODATA; casts can defeat the check. | `const char *message = "hi";`, `void f (const unsigned char *buf);` | String literals are read-only; do not write through a pointer to them. A `const` variable is still ordinary memory if it has static storage; do not rely on it being placed in a particular segment unless the build/map shows it. |
| `volatile` | Tells the compiler an object may change outside the visible program flow, so every access is an access. | `volatile unsigned char x;` | cc65's documentation warns that `volatile` has **almost no effect** on a 6502 build: values are not kept in CPU registers across statements, so the optimizer has little to suppress. Do not use it as a substitute for the kernel's synchronization or for hardware ordering; use the kernel call/IPC protocol and `asm volatile` only where genuinely needed. `GOS_FRAME_COUNT` is declared as a volatile pointer for readability. |
| `restrict` | C99 pointer qualifier promising that an object is accessed only through that pointer within the block. | `void copy (char *restrict d, const char *restrict s, unsigned n);` | cc65 accepts `restrict`, but the 6502 backend has no alias-analysis optimisation to exploit it. It is safe to write for portability; do not rely on it for correctness or speed. |
| `enum` | Defines an enumeration type and its named integer constants. | `enum mode { MODE_IDLE, MODE_DRAW = 2 };` then `enum mode m = MODE_DRAW;` | Enumeration constants have type `int` (16-bit) and take a whole 16-bit slot unless cast; values start at 0 and increment by 1. Store them in `unsigned char` if the range allows. |
| `struct` | Declares a compound type whose members occupy separate storage. | `struct point { unsigned x; unsigned char y; };` then `struct point p; p.x = 10;` | Access members with `.` for an object and `->` for a pointer. Passing/returning a struct **by value** is only allowed for 1, 2 or 4-byte sizes; pass larger structures by pointer. Bit-fields are supported for int-sized or smaller integral types, but explicit arrays/bytes are safer for kernel-compatible layouts. Flexible array members (C99) are accepted as the last member. |
| `union` | Declares a compound type whose members share the same storage; its size is the largest member. | `union word { unsigned w; unsigned char b[2]; };` | Same 1/2/4-byte by-value limit as `struct`. Use a union when you deliberately need two views of the same bytes; remember cc65 is little-endian. |
| `sizeof` | Yields the size in bytes of a type or expression as a compile-time constant of type `size_t` (16-bit unsigned). The operand is not evaluated. | `sizeof (struct point)`, `sizeof buf`, `sizeof (unsigned long)` is 4. | `sizeof(char)` is 1, `sizeof(unsigned)`/`sizeof(int)`/`sizeof(short)` is 2, `sizeof(long)` is 4, pointers are 2. `sizeof` an array is its whole size, not a pointer size; pass the array and its length separately to functions. |

### A.3 Statements and control flow

| Keyword | What it does | How to use it | GordonOS / cc65 notes |
|---|---|---|---|
| `if` | Runs one statement when a scalar condition is non-zero, optionally another when it is zero. | `if (x > 0) { ... } else { ... }` | The condition can be any integer or pointer expression; zero is false. A dangling `else` binds to the nearest unmatched `if`; use braces. |
| `else` | Introduces the alternative branch of an `if`. | `if (ok) { ... } else { ... }` | Each `if` has at most one `else`; chain with `else if` for multiple tests. |
| `switch` | Dispatches on an integer expression to matching `case` labels. | `switch (mode) { case 0: ... break; case 1: ... break; default: ...; }` | The expression must be integral; each `case` value must be an integer constant expression unique within the switch. Execution **falls through** to the next case unless `break` (or a jump/return) leaves it; this is useful for grouping cases. `default` is optional and may appear anywhere. |
| `case` | A label inside a `switch` for one integer constant value. | `case 3: ...` | `case` is only valid inside a `switch`; it does not stop fall-through by itself. |
| `default` | The label in a `switch` taken when no `case` matches. | `default: ...` | Optional. It can be placed before other cases; use `break` if it must not fall into them. |
| `break` | Leaves the innermost enclosing loop (`while`, `do`, `for`) or `switch` immediately. | `break;` | Only one level: `break` inside a `switch` inside a loop leaves the `switch`, not the loop; use `goto` or a flag for deeper exits. |
| `continue` | Skips the rest of the current loop iteration and starts the next test. | `continue;` | In `while`/`do`, continues to the condition; in `for`, continues to the update expression before the next condition test. Only the innermost loop. |
| `while` | Repeats a statement while a condition is non-zero; the condition is tested before each pass. | `while (i < 10) { ...; ++i; }` | `while (1)` is the usual infinite loop; leave with `break`/`return`, and yield inside busy loops with `gos_sys (SYS_YIELD)` so other tasks run. |
| `do` | Repeats a statement while a condition is non-zero; the body runs at least once and the condition is tested after it. | `do { ... } while (cond);` | The trailing semicolon is required. `continue` jumps to the condition test. |
| `for` | Runs an initialization expression, then repeats a statement while a condition holds, executing an update expression after each pass. | `for (i = 0; i < n; ++i) { ... }`; `for (;;) { ... break; }` | Any of the three parts may be empty. Keep declarations at block start for portable C89 style; a loop variable can be declared before the loop. |
| `goto` | Jumps unconditionally to a label in the same function. | `goto done;` ... `done: ...` | Labels are function-scoped and must be unique within the function; jumping into a block past declarations can leave variables uninitialized. It is useful for a single cleanup path; do not use it to jump into another function or across a task switch. |
| `return` | Leaves the current function, returning a value when the function has one. | `return 0;` in `main`; `return;` in a `void` function. | Returning from `main` runs the runtime's finish path (`gos_finish`) then `SYS_EXIT`. In a C thread function, return normally: the thread trampoline marks the child finished and exits it. Do not use `return` from `main` as a thread exit path. |
| `if`/`else`, `for`, `while` and `do` bodies | A single statement or a brace-delimited compound statement. | `{ ... }` | Variables declared inside a block have block scope; the C software stack grows with the block's locals. |

### A.4 Declaration/type operators and unsupported C11 keywords

| Keyword | What it does | How to use it | GordonOS / cc65 notes |
|---|---|---|---|
| `_Static_assert` | Compile-time assertion: stops translation when the constant expression is zero. | `_Static_assert (sizeof (int) == 2, "int must be 16-bit");` | cc65 implements both the C11 message form and the C2X form without a message; always include a message for clarity. It is a host-side compile error, not a runtime check, and is used by the runtime/tests to guard sizes and layouts. |
| `_Alignas` | C11 declaration alignment specifier. | — | **Not supported.** Alignment is controlled by the target/linker layout; use explicit padding or a struct layout when a hardware structure demands bytes at fixed offsets. |
| `_Alignof` | C11 alignment query operator. | — | **Not supported.** The 6502 has byte-addressed objects; there is no portable alignment query needed by the task runtime. |
| `_Atomic` | C11 atomic type qualifier. | — | **Not supported.** GordonOS synchronization uses the kernel's task/syscall boundaries, `gos_sys (SYS_YIELD)`, IPC channels, or the thread join/kill protocol. There is no C11 atomic library on the task. |
| `_Generic` | C11 type-generic selection macro. | — | **Not supported** by cc65. Use ordinary functions or explicit casts when different types need different helpers. |
| `_Complex`, `_Imaginary` | C99 complex/imaginary types. | — | **Not supported**. Use native `float`/`double` and `<math.h>` for real-valued math. |

### A.5 cc65 keyword-like extensions

| Form | What it does | How to use it | Notes |
|---|---|---|---|
| `asm` / `__asm__` | Inserts a line of 6502 assembly into the generated code. It is an expression inside a function only. | `asm ("lda #$00");`; `asm volatile ("sei");`; `asm ("lda %v", counter);` | Only regular 6502 opcodes are accepted; pseudo-ops (`.byte`, `.import`, ...) are not. The string is host-encoded and is not charset-translated. `volatile` asks the optimizer not to move/remove it (and disables optimization for the containing function in cc65). It is not a replacement for writing a proper assembly routine when the code needs its own registers or labels. |
| asm format substitutions | Inserts C values/names into an inline-asm string. | `%b` 8-bit number, `%w` 16-bit, `%l` 32-bit, `%v` global/function assembler name, `%o` local stack offset, `%g` C label name, `%s` argument as string, `%%` literal `%`. | Use `%v` instead of hand-writing `_name`; the compiler's symbol naming may change. Example: `asm ("jsr %v", kWaitKey);`. |
| `__fastcall__` / `fastcall` | Marks a function as using cc65's default fastcall convention: the rightmost parameter is passed in `A` (8-bit) or `A/X` (16-bit) rather than on the software stack; earlier parameters are on the stack. | `void __fastcall__ f (unsigned char n);` | This is the default for non-variadic functions. Function pointers must agree; a pointer to a fastcall function is not compatible with a pointer to a cdecl function. The generated GordonOS bindings all use the convention shown in their prototypes. |
| `__cdecl__` / `cdecl` | Marks a function as using the stack-based cdecl convention: all parameters are passed on the stack. | `int __cdecl__ printf (const char *fmt, ...);` | Variadic functions always use cdecl, because the callee must be able to walk the stack arguments with `va_arg`. A function pointer whose target is cdecl must be declared with `__cdecl__`. |
| `__attribute__ ((noreturn))` | Compiler annotation used by cc65's own headers on functions that never return. | `void __fastcall__ abort (void) __attribute__ ((noreturn));` | Accepted for compatibility with the cc65 headers (`abort`, `exit`, `longjmp`). It is a hint; the function must still actually not return. The task runtime's `_exit` is the `exit` implementation and ends with `SYS_EXIT`. |
| `__func__` | C99 predefined string identifier inside a function, holding the current function's name. | `printf ("%s: value=%d\n", __func__, n);` | It is a string literal, not a variable; use it in diagnostics. Outside a function it is undefined. |
| `__A__`, `__AX__`, `__EAX__` | cc65 pseudo variables naming the primary 8/16/32-bit register value. | `#define hi(x) (__AX__ = (x), asm ("txa"), asm ("ldx #$00"), __AX__)` | Types are `unsigned char`, `unsigned int` and `unsigned long`; they are lvalues and rvalues. Use only in short inline-assembly sequences; ordinary C should use normal variables. |
| `&&label` / `goto *expr` | GNU-style computed goto with limited cc65 support. | `static const void *const table[] = { &&a, &&b }; goto *table[i];` | The table must be `static const` and contain only label addresses; the index must be a simple variable or constant. Use it only when a jump table is genuinely the right shape; an ordinary `switch` is clearer and portable. |
| binary constants `0b...` | Binary integer literals (C++14/GCC extension). | `unsigned char mask = 0b10101010;` | Accepted in the default cc65 mode; disabled by `--standard`. |
| `\e` escape | ASCII escape character (0x1B) in a character/string literal. | `char esc = '\e';` | Accepted as a GCC extension; 0x1B has no C64 glyph and maps to `?` on screen. |
| initialized `void` variables | Raw assembler-compatible data block: `void name = { ... };`. | `void table = { (char)1, (unsigned)0x2000 };` then `(const void *)&table` and `sizeof table`. | cc65 extension; useful for interfacing with assembly/data tables. It cannot be used as a value; take its address. |
| `__attribute__` / pragmas | cc65 supports `#pragma` directives (optimization, charmap, section names, register variables, warnings, wrapped calls). | `#pragma optimize(push, on);` ... `#pragma optimize(pop);` | Every task source is compiled with `-O -Oi -Os -Or --register-space 16` plus its `ccOpt` passes (`whole-program`, `gos-stack-opt` by default): `register` variables are enabled and the register bank is 16 bytes, so a `#pragma register-vars` is not needed. See the [cc65 Users Guide](https://cc65.github.io/doc/cc65.html) for the full pragma list. |

### A.6 Keyword usage quick examples

```c
/* storage and scope */
static unsigned char calls;             /* task-global, shared by thread children */

unsigned char next_value (void)
{
    static unsigned char n;             /* keeps its value between calls */
    auto unsigned char local = n;       /* ordinary software-stack local */
    ++n;
    ++calls;
    return local;
}

/* switch, fall-through and break */
unsigned char classify (unsigned char c)
{
    switch (c) {
    case ' ':
    case '\t':
        return 0;                       /* grouped cases */
    default:
        return c >= '0' && c <= '9' ? 1 : 2;
    }
}

/* do/while and continue */
unsigned char checksum (const char *s)
{
    unsigned char sum = 0;

    if (*s != '\0') {
        do {
            if (*s != ' ')
                sum += (unsigned char)*s;
            ++s;
        } while (*s != '\0');
    }
    return sum;
}
```

## Appendix B — C standard library reference

The task links `src/clib/clib.lib` followed by the fork's `gos.lib` (and both again so the
two libraries can resolve each other). Everything below is available in the default
`cc65`/`none` build unless marked otherwise. The GordonOS runtime replaces the functions
marked **GordonOS**; all other functions are cc65's portable implementations. Remember
the calling-convention rule: these functions are compiled for cc65 and take their
arguments by the **fastcall** convention; a function-pointer type that names one of them
must include `__fastcall__`.

### B.1 `<string.h>`

All functions operate on ordinary ASCII bytes; none converts to C64 screen codes. The
`n`/`count` parameters are `size_t` (16-bit unsigned).

| Declaration | What it does and how to call it |
|---|---|
| `size_t strlen (const char *s);` | Length of the NUL-terminated string `s`, not counting the NUL. |
| `size_t strnlen (const char *s, size_t max);` | Length of `s`, stopping after at most `max` bytes even without a NUL. |
| `char *strcpy (char *dest, const char *src);` | Copy `src` including the NUL to `dest`; returns `dest`. `dest` must have room. |
| `char *stpcpy (char *dest, const char *src);` | Copy `src` including the NUL; returns a pointer to the terminating NUL in `dest`. |
| `char *strncpy (char *dest, const char *src, size_t n);` | Copy at most `n` bytes; pads with NULs if `src` is shorter. Does **not** NUL-terminate if `src` is at least `n` bytes. |
| `char *strcat (char *dest, const char *src);` | Append `src` to the NUL-terminated `dest`; returns `dest`. |
| `char *strncat (char *dest, const char *src, size_t n);` | Append at most `n` bytes of `src`, then NUL-terminate; returns `dest`. |
| `char *strchr (const char *s, int c);` | Pointer to the first occurrence of `(char)c` in `s`, including the NUL if `c == 0`; `NULL` if absent. |
| `char *strrchr (const char *s, int c);` | Pointer to the last occurrence of `(char)c`; `NULL` if absent. |
| `char *strstr (const char *haystack, const char *needle);` | Pointer to the first occurrence of `needle`, or `NULL`; an empty needle returns `haystack`. |
| `char *strcasestr (const char *haystack, const char *needle);` | Case-insensitive `strstr` (cc65 extension). |
| `char *strpbrk (const char *s, const char *set);` | Pointer to the first character in `s` that is in `set`, or `NULL`. |
| `size_t strspn (const char *s, const char *accept);` | Length of the initial segment of `s` made only of characters in `accept`. |
| `size_t strcspn (const char *s, const char *reject);` | Length of the initial segment of `s` containing no character from `reject`. |
| `int strcmp (const char *a, const char *b);` | Lexical comparison of unsigned characters: negative, zero (equal) or positive. |
| `int strncmp (const char *a, const char *b, size_t n);` | Same as `strcmp`, at most `n` characters. |
| `int strcoll (const char *a, const char *b);` | Collation comparison; identical to `strcmp` in the C locale. |
| `int stricmp (const char *a, const char *b);` / `int strcasecmp (const char *a, const char *b);` | Case-insensitive whole-string comparison (cc65 aliases). |
| `int strnicmp (const char *a, const char *b, size_t n);` / `int strncasecmp (const char *a, const char *b, size_t n);` | Case-insensitive comparison of at most `n` characters. |
| `char *strtok (char *s, const char *delim);` | Split `s` in place on any character in `delim`; pass `s` on the first call and `NULL` on subsequent calls. Uses internal state, so it is not reentrant. |
| `char *strqtok (char *s, const char *delim);` | cc65's quoted-string-aware tokenizer: like `strtok`, keeping quoted text together (see the cc65 manual for its quote rules). |
| `size_t strxfrm (char *dest, const char *src, size_t n);` | Transform `src` for `strcoll`; in the C locale it copies `src` up to `n` bytes and returns the required length. |
| `char *strerror (int errcode);` | Pointer to a static message for `errcode` (from `<errno.h>`). |
| `const char *__stroserror (unsigned char errcode);` | cc65 helper mapping an OS error code to a message; usually `strerror` is enough. |
| `char *strdup (const char *s);` / `char *strndup (const char *s, size_t max);` | Allocate a copy with `malloc` (task-local slab suballocator over `kMalloc`). Free it with `free`. |
| `char *strlwr (char *s);` / `char *strlower (char *s);` | Convert `s` to lower case in place and return it (cc65 aliases). |
| `char *strupr (char *s);` / `char *strupper (char *s);` | Convert `s` to upper case in place and return it (cc65 aliases). |
| `void *memchr (const void *mem, int c, size_t n);` | Pointer to the first byte equal to `(unsigned char)c` in `n` bytes, or `NULL`. |
| `int memcmp (const void *a, const void *b, size_t n);` | Compare `n` bytes as unsigned characters: negative, zero or positive. |
| `void *memcpy (void *dest, const void *src, size_t n);` | Copy `n` bytes; the regions must not overlap. Returns `dest`. |
| `void *memmove (void *dest, const void *src, size_t n);` | Copy `n` bytes; safe when `dest` and `src` overlap. Returns `dest`. |
| `void *memset (void *s, int c, size_t n);` | Fill `n` bytes with `(unsigned char)c`; returns `s`. cc65 sometimes replaces a zero fill with its internal `__bzero`. |
| `void bzero (void *ptr, size_t n);` | Zero `n` bytes (BSD spelling of `memset (ptr, 0, n)`). |

### B.2 `<ctype.h>`

The classification functions take an `int` character value and return zero (false) or
non-zero (true). They test the C locale/ASCII range, not C64 screen codes. Use
`gos_to_screen` only when writing to the screen; keep text ASCII inside the program.

| Declaration | What it does |
|---|---|
| `int isalnum (int c);` | True for `A-Z`, `a-z`, `0-9`. |
| `int isalpha (int c);` | True for `A-Z`, `a-z`. |
| `int isascii (int c);` | True for 0..127 (cc65 extension). |
| `int isblank (int c);` | True for space and tab (C99; present in cc65's ctype). |
| `int iscntrl (int c);` | True for control characters. |
| `int isdigit (int c);` | True for `0-9`. |
| `int isgraph (int c);` | True for printable non-space characters. |
| `int islower (int c);` | True for `a-z`. |
| `int isprint (int c);` | True for printable characters including space. |
| `int ispunct (int c);` | True for printable non-alphanumeric, non-space characters. |
| `int isspace (int c);` | True for space, `\t`, `\n`, `\v`, `\f`, `\r`. |
| `int isupper (int c);` | True for `A-Z`. |
| `int isxdigit (int c);` | True for `0-9`, `A-F`, `a-f`. |
| `int tolower (int c);` | Converts `A-Z` to lower case; other values unchanged. |
| `int toupper (int c);` | Converts `a-z` to upper case; other values unchanged. |
| `unsigned char toascii (unsigned char c);` | Masks to the 7-bit ASCII range (`c & 0x7F`; cc65 extension). |

### B.3 `<stdlib.h>`

`malloc`/`free` are **GordonOS** task-local runtime members (`src/clib/heap.s`, split into
`rt_heap_malloc.o`/`rt_heap_free.o` and linked only when called, with 4 B of task BSS in
`heapvars.s`): each 256-byte page obtained from `kMalloc` is a slab with a 254-byte block
area. A request of 1-253 bytes searches the per-task free list for a fitting block (minimum
block 3 bytes including its 1-byte header), splits any remainder of at least 3 bytes back
to the free list, and calls `kMalloc` for one new page only when no free block fits;
freed slab blocks return to that list without calling `kFree`. Requests of 254-65535 bytes
use the page-granular `kMalloc` path (round up to pages; refuse zero or more than 64 pages,
returning `NULL`) and are released with `kFree`; `kMalloc` may evict another task when the
pool is full. `free(p)` ignores `NULL`; the kernel also frees a task's `kMalloc` pages on
exit. `realloc` is not usable (cc65's implementation fails to link against the task config
— allocate a new block, copy, then free the old one).

| Declaration | What it does and how to call it |
|---|---|
| `void *malloc (size_t size);` | Allocate `size` bytes: up to 253 from the task's `kMalloc` slab suballocator, larger requests by whole pool pages (max 64 pages); returns a pointer or `NULL`. **GordonOS.** |
| `void free (void *p);` | Release a block returned by `malloc`: slab blocks go back to the task free list, page-granular blocks go to `kFree`; `NULL` is harmless. **GordonOS.** |
| `void *calloc (size_t count, size_t size);` | cc65 helper: allocate `count * size` bytes through `malloc` and zero them. Check for `NULL`; the size product wraps like any 16-bit `size_t` expression. |
| `void *realloc (void *block, size_t size);` | **Not usable in the task build.** cc65's `realloc` pulls in its target heap and fails to link (`__STACKSIZE__` unresolved) against the GordonOS task config; allocate a new block, copy what you need and `free` the old one. |
| `void *posix_memalign (void **memptr, size_t alignment, size_t size);` | cc65 extension. `malloc` already returns 256-byte page-aligned blocks; for ordinary allocations just use `malloc`. |
| `int abs (int val);` / `long labs (long val);` | Absolute value of a signed `int`/`long`. |
| `intmax_t imaxabs (intmax_t val);` | Absolute value of `intmax_t` (`long` on cc65), from `<inttypes.h>`. |
| `div_t div (int numer, int denom);` | Quotient and remainder of signed `numer / denom`; result has `.quot` and `.rem` members. Divide by zero is undefined; check `denom` first. |
| `int atoi (const char *s);` / `long atol (const char *s);` | Parse leading decimal text (optional whitespace/sign); **GordonOS** 32-bit wrapping parser; `atoi` returns the low 16 bits. |
| `long strtol (const char *s, char **endptr, int base);` | Parse a signed integer in `base` (0 auto-detects; 2..36); `endptr` receives the first unparsed character if non-NULL. |
| `unsigned long strtoul (const char *s, char **endptr, int base);` | Parse an unsigned integer with the same base rules. |
| `intmax_t strtoimax (const char *s, char **endptr, int base);` / `uintmax_t strtoumax (...)`; | `inttypes.h` aliases of `strtol`/`strtoul` on cc65. |
| `int rand (void);` / `void srand (unsigned seed);` / `void __randomize (void);` | cc65 pseudo-random generator; `RAND_MAX` is 0x7FFF. Seed with `srand`; the kernel's `kRandom` is a separate LFSR. |
| `void qsort (void *base, size_t count, size_t size, int __fastcall__ (*compare)(const void *, const void *));` | Sort an array in place using the comparator convention shown (fastcall). |
| `void *bsearch (const void *key, const void *base, size_t count, size_t size, int __fastcall__ (*compare)(const void *, const void *));` | Binary search a sorted array; returns a matching element pointer or `NULL`. |
| `void exit (int ret) __attribute__((noreturn));` | Terminate the task through the runtime `_exit` path (`gos_finish` then `SYS_EXIT`); the status value is ignored by GordonOS. Returning from `main` also reaches this path. Do not call from a thread child. |
| `void abort (void) __attribute__((noreturn));` | Raise `SIGABRT`, print a short message, and terminate the task. Do not call from a thread child. |
| `int atexit (void (*func)(void));` | cc65 registers an exit handler; the task startup's direct `_exit` path does not promise to run the list, so do not rely on `atexit` for GordonOS cleanup. |
| `char *itoa (int value, char *buf, int radix);` | Convert a signed 16-bit value to text in `buf` (radix 2..36); returns `buf`. |
| `char *utoa (unsigned value, char *buf, int radix);` | Convert an unsigned 16-bit value to text. |
| `char *ltoa (long value, char *buf, int radix);` | Convert a signed 32-bit value to text. |
| `char *ultoa (unsigned long value, char *buf, int radix);` | Convert an unsigned 32-bit value to text. |
| `void __swap (void *p, void *q, size_t size);` | Exchange two `size`-byte blocks. |
| `char *getenv (const char *name);` / `int putenv (char *s);` / `int system (const char *s);` | cc65 `none` hooks; there is no environment or command shell behind them in a task. Use `argv` and the kernel APIs instead. |
| `void __heapadd (void *mem, size_t size);` / `size_t __heapblocksize (const void *block);` / `size_t __heapmemavail (void);` / `size_t __heapmaxavail (void);` | cc65's own heap helpers; they belong to the cc65 heap that the GordonOS task-local slab suballocator replaces, so do not mix them with `malloc`/`kMalloc`. Use `kMalloc`/`malloc` and `free` instead. (`ldiv_t` is declared in the header but there is no `ldiv` declaration in this cc65 header.) |

`EXIT_SUCCESS` is 0, `EXIT_FAILURE` 1, and cc65 adds `EXIT_ASSERT` 2 and `EXIT_ABORT` 3.

### B.4 `<stdio.h>`

The **small output family is GordonOS's hand-written 6502 formatter**:
`printf` and `puts` are the shared `stdio.lib` entries; `sprintf`, `snprintf`, `vsprintf`
and `vsnprintf` are task-local archive members. The size of the format
support is in [printf and formatting](#printf-and-formatting). The other stream functions
come from the fork's `gos.lib`; `stdin`, `stdout` and `stderr` are the runtime hooks, not C64
KERNAL file streams.

| Declaration | What it does and how to call it |
|---|---|
| `int printf (const char *fmt, ...);` | Format and write ASCII text to the current screen (`gos_to_screen` + `kPrintChar`; `\n` via `kNewline`) through the shared `stdio.lib` entry `kCrtPrintf`. Returns characters written. **GordonOS.** |
| `int puts (const char *s);` | Write `s` and a newline through the screen path, the shared `stdio.lib` entry `kCrtPuts`. **GordonOS.** |
| `int sprintf (char *buf, const char *fmt, ...);` | Format into `buf` (NUL-terminated). **GordonOS.** |
| `int snprintf (char *buf, size_t size, const char *fmt, ...);` | Format at most `size - 1` characters, return the full untruncated length; NULL/size validation and `errno` as documented above. **GordonOS.** |
| `int vsprintf (char *buf, const char *fmt, va_list ap);` / `int vsnprintf (char *buf, size_t size, const char *fmt, va_list ap);` | The `va_list` forms of the two buffer formatters. **GordonOS.** |
| `int putchar (int c);` | Write one ASCII character through `_write` to the screen; returns the character or `EOF` on error. |
| `int fputc (int c, FILE *f);` / `int putc (int c, FILE *f);` | Write one character to stream `f` (usually `stdout`); `putc` is a macro for `fputc`. Returns the character or `EOF`. |
| `int fputs (const char *s, FILE *f);` | Write `s` to a stream; returns a non-negative value on success or `EOF` on failure. |
| `size_t fwrite (const void *buf, size_t size, size_t count, FILE *f);` | Write `count` items of `size` bytes to `f`; returns the number of complete items written. For `stdout` it reaches the screen through `_write`. For a REU file it writes within the fixed size only; a write past capacity returns 0 with the stream error flag and `errno = ENOSPC` (all-or-nothing). |
| `int getchar (void);` / `int fgetc (FILE *f);` / `int getc (FILE *f);` | Read one ASCII character from `stdin`/`f`; returns `EOF` at end of input. On a task's `stdin` the runtime `_read` reads the keyboard through its line editor. |
| `char *fgets (char *buf, size_t size, FILE *f);` | Read at most `size - 1` characters into `buf`, stopping after a newline; appends NUL; returns `buf` or `NULL` at end of input. `fgets` is the tested keyboard input path (`cgets`). |
| `int ungetc (int c, FILE *f);` | Push one character back onto a stream so the next read returns it. |
| `char *gets (char *s);` | Read a line without a size bound. **Avoid**; use `fgets` with a buffer size. |
| `int fprintf (FILE *f, const char *fmt, ...);` / `int vfprintf (FILE *f, const char *fmt, va_list ap);` / `int vprintf (const char *fmt, va_list ap);` | cc65's stream formatter functions in `gos.lib`; they are not the small GordonOS formatter. Prefer `printf`/`sprintf` in a task. |
| `int scanf (const char *fmt, ...);` / `int fscanf (...)`; / `int sscanf (const char *s, const char *fmt, ...);` / `vscanf` / `vfscanf` / `vsscanf` | cc65's scanner family in `gos.lib`; `sscanf` scans memory, the others scan streams/`stdin` (`_read`). They are not needed for the line-editor model; `fgets` plus `strtol`/`sscanf` on the buffer is easier to control. |
| `FILE *fopen (const char *name, const char *mode);` / `FILE *freopen (...)`; / `FILE *fdopen (int fd, const char *mode);` / `int fileno (FILE *f);` / `int fclose (FILE *f);` | `fopen(name, "r")` and `fopen(name, "r+")` and `fclose` are connected to the REU filesystem for flat 1-11 character names; `"w"`/`"w+"`/`"a"`/`"a+"` return `NULL` with `errno = EINVAL`. At most five files (fds 3..7) are open per task. For a new fixed-size file use `<gosstdio.h>`: `fopen_sized(name, size)` (write-only), `fopen_sized_rw(name, size)` (read+write), or `fopen_sized_append(name, size, used)` / `fopen_sized_append_rw(name, size, used)` (fixed-capacity append with explicit logical length; `EEXIST`/`EINVAL`/`ENOSPC`); `freopen`/`fdopen`/`fileno` are not adapted. |
| `size_t fread (void *buf, size_t size, size_t count, FILE *f);` / `int fseek (...)`; / `long ftell (FILE *f);` / `void rewind (FILE *f);` / `int fgetpos (...)`; / `int fsetpos (...);` | Read/write file-stream operations over `fsread.lib`/`fswrite.lib`; `fseek` tracks a 16-bit position (0..65535), reads are EOF-clamped and writes are bounded by the fixed size (`ENOSPC` all-or-nothing). Writes through a read-only fd fail with `EBADF`. |
| `void clearerr (FILE *f);` / `int feof (FILE *f);` / `int ferror (FILE *f);` / `int fflush (FILE *f);` | Stream status functions; only meaningful for a `FILE` from the cc65 stream layer. |
| `int remove (const char *name);` / `int rename (const char *old, const char *new);` | Connected to the REU FS: `remove` deletes a file through `fswrite.lib` (`kReuDelete` by leaf) or an empty directory through `dir.lib` (`kDirRmdir`); `rename` uses `fswrite.lib` for flat names and `dir.lib` `kDirRenamePath` for path forms. |
| `int mkdir(const char *name, ...);` / `int rmdir(const char *name);` / `int chdir(const char *name);` / `char *getcwd(char *buf, size_t size);` | Path-aware through `dir.lib` (`kDirMkdir`, `kDirRmdir`, `kDirSetCwd`, `kDirGetCwd`); `getcwd` walks parent links with `kReuDirEntry`. Paths are 1-31 characters with 1-11 character components; root is `/`; short `getcwd` buffers fail with `ERANGE`. |
| `void perror (const char *s);` / `void __poserror (const char *msg);` | Write `s` (or the cc65 position error `msg`) and the current error message to `stderr`; useful for diagnostics on the screen. |
| `stdin`, `stdout`, `stderr` | `FILE *` streams for the runtime `_read`/`_write` hooks. `stdout` and `stderr` go to the screen; `stdin` to the keyboard line editor. |
| `EOF` (-1), `BUFSIZ` (256), `SEEK_CUR` (0), `SEEK_END` (1), `SEEK_SET` (2), `FOPEN_MAX` (8), `TMP_MAX` (256), `FILENAME_MAX` | Standard macros. Use the `SEEK_*` names rather than assuming the numeric order; the REU filesystem names are 1-11 characters. |

The `_write` hook (`src/clib/write.s`) turns ASCII into screen codes and prints through
`kPrintChar`, sending `\n` through `kNewline`; the `_read` hook (`src/clib/read.s`) is the
line editor (echo, DEL, RETURN) that produces ASCII for `fgets`/`getchar`. The custom
formatters return the same values as the standard functions; see
[printf and formatting](#printf-and-formatting) for conversions and buffer validation.

### B.5 `<stdarg.h>`

| Item | What it does | How to use it |
|---|---|---|
| `va_list` | A pointer type (`unsigned char *`) marking the next variadic argument. | Declare `va_list ap;` in a variadic function. |
| `va_start (ap, last)` | Points `ap` at the argument after the fixed parameter `last`. | `va_start (ap, fmt);` before the first `va_arg`. |
| `va_arg (ap, type)` | Fetches the next argument as `type`; cc65 moves `ap` backward by the rounded-up size of `type` (`(sizeof(type) + 1) & ~1`) and dereferences the result — the macro hides the direction. | `int n = va_arg (ap, int);`, `char *s = va_arg (ap, char *);` |
| `va_end (ap)` | Ends traversal; cc65 expands it to nothing. | `va_end (ap);` after the loop. |
| `va_copy (dest, src)` | Copies a `va_list` (C99). | `va_copy (b, a);` only when the compiler's C99 mode exposes it. |

A variadic function must be declared with the cdecl calling convention (the compiler
forces this), and the fixed parameter must be the last named parameter passed to
`va_start`. The common pattern is:

```c
int sum (int count, ...)
{
    va_list ap;
    int total = 0;

    va_start (ap, count);
    while (count-- > 0)
        total += va_arg (ap, int);
    va_end (ap);
    return total;
}
```

### B.6 Types, limits and small headers

| Header | Items and exact behavior |
|---|---|
| `<stddef.h>` | `size_t` = `unsigned` (16-bit), `ptrdiff_t` = `int` (16-bit), `wchar_t` = `char`, `NULL` = `((void *)0)`, `offsetof(type, member)` = `(size_t)&((type *)0)->member`. |
| `<stdint.h>` | `int8_t`/`uint8_t` = `signed char`/`unsigned char`; `int16_t`/`uint16_t` = `int`/`unsigned`; `int32_t`/`uint32_t` = `long`/`unsigned long`; `int_least*`/`int_fast*` aliases; `intptr_t`/`uintptr_t` = 16-bit; `intmax_t`/`uintmax_t` = 32-bit; `INT8_MIN` -128, `INT8_MAX` 127, `UINT8_MAX` 255, `INT16_MIN` (-32767 - 1), `INT16_MAX` 32767, `UINT16_MAX` 65535, `INT32_MIN` (-2147483647L - 1L), `INT32_MAX` 2147483647L, `UINT32_MAX` 4294967295UL, `SIZE_MAX` 65535; `INT8_C`, `INT16_C`, `INT32_C`, `INTMAX_C`, `UINT*_C` constant macros. No 64-bit types. |
| `<limits.h>` | `CHAR_BIT` 8, `SCHAR_MIN` -128, `SCHAR_MAX` 127, `UCHAR_MAX` 255, `CHAR_MIN` 0, `CHAR_MAX` 255 (plain `char` is unsigned), `SHRT_MIN` -32768, `SHRT_MAX` 32767, `USHRT_MAX` 65535, `INT_MIN` -32768, `INT_MAX` 32767, `UINT_MAX` 65535, `LONG_MIN` -2147483648L, `LONG_MAX` 2147483647L, `ULONG_MAX` 4294967295UL. `PATH_MAX` is the cc65 `none`-target default 17, not a GordonOS limit. |
| `<stdbool.h>` | `bool` is a macro for `_Bool`, and `_Bool` is `typedef unsigned char`; `true` = 1, `false` = 0; `__bool_true_false_are_defined` = 1. Use `bool` in conditions; it is an 8-bit value, not a distinct hardware type. |
| `<assert.h>` | `assert(expr)` expands to a call to `__afailed(__FILE__, __LINE__)` when `expr` is zero; it prints/aborts through cc65's assert handler. Define `NDEBUG` before including the header to compile assertions out. `static_assert` is only defined when the compiler's standard mode is above C99; in the default task mode use `_Static_assert`. |
| `<errno.h>` | `errno` is a macro for the 16-bit `extern int __errno`; `__oserror` is the 8-bit OS code. Codes: `ENOENT` 1, `ENOMEM` 2, `EACCES` 3, `ENODEV` 4, `EMFILE` 5, `EBUSY` 6, `EINVAL` 7, `ENOSPC` 8, `EEXIST` 9, `EAGAIN` 10, `EIO` 11, `EINTR` 12, `ENOSYS` 13, `ESPIPE` 14, `ERANGE` 15, `EBADF` 16, `ENOEXEC` 17, `EUNKNOWN` 18. `__osmaperrno`, `__seterrno`, `__directerrno` and `__mappederrno` are cc65's helpers; the GordonOS bindings report failures in `gos_err` instead. |
| `<inttypes.h>` | Includes `<stdint.h>`; `imaxabs`, `strtoimax`, `strtoumax`; `PRI*` printf macros (`PRId16` `"d"`, `PRId32` `"ld"`, `PRIu32` `"lu"`, `PRIxPTR` `"x"`, ...) and `SCN*` scanf macros. `intmax_t` is 32-bit `long`. |
| `<iso646.h>` | Alternative operator spellings: `and` `&&`, `and_eq` `&=`, `bitand` `&`, `bitor` `|`, `compl` `~`, `not` `!`, `not_eq` `!=`, `or` `||`, `or_eq` `|=`, `xor` `^`, `xor_eq` `^=`. |
| `<setjmp.h>` | `jmp_buf` is `char[5]`; `setjmp(buf)` (macro for `__setjmp`) saves the call site and returns 0; `longjmp(buf, value)` restores it and returns non-zero `value` from `setjmp`. Available from `gos.lib`, but use it only within the same task and only while the saved stack frame is still alive — never across a task switch, a thread boundary, or a kernel blocking call that may resume in another context. |
| `<signal.h>` | `signal(sig, handler)` installs a `void __fastcall__ handler(int)` for `SIGABRT` 0, `SIGFPE` 1, `SIGILL` 2, `SIGINT` 3, `SIGSEGV` 4 or `SIGTERM` 5; returns the previous handler or `SIG_ERR`; `raise(sig)` calls the handler in software. `SIG_DFL` and `SIG_IGN` are the predefined `__sig_dfl` and `__sig_ign` handlers (also declared in the header). There are no asynchronous C64 hardware signals here; `abort` uses `SIGABRT`. |
| `<locale.h>` | `setlocale(category, locale)` and `localeconv()`; the C locale is the only one in a task (`LC_ALL`/`LC_COLLATE`/`LC_CTYPE`/`LC_MONETARY`/`LC_NUMERIC`/`LC_TIME` constants and `struct lconv`). |
| `<time.h>` | The header declares `time_t`/`clock_t` (32-bit), `struct tm`, `asctime`, `clock`, `ctime`, `gmtime`, `localtime`, `mktime`, `strftime`, `time`, `tzset`, and the POSIX `clock_getres`/`clock_gettime`/`clock_settime`/`timespec` extensions. cc65's `none`-target time/clock hooks are **not wired** to the C64 TOD clock or the GordonOS scheduler, so `time()`/`clock()`/`clock_gettime()` do not give the machine time. Use `kGetTime`, `kSetTime` and `kPrintTime` for the real clock; `asctime`/`ctime`/`gmtime`/`localtime`/`mktime`/`strftime`/`tzset` can format a `time_t`/`struct tm` value you supply if it links, but the system time does not come from them. |

### B.7 Headers from cc65 that are not GordonOS interfaces

cc65's target headers (`<c64.h>`, `<conio.h>`, `<cbm.h>`, `<joystick.h>`, `<mouse.h>`,
`<tgi.h>`, `<geos.h>`, ... ) belong to cc65's own C64 runtime and are not part of a
GordonOS task. `<unistd.h>`/`<fcntl.h>` are connected for the file hooks
(`open`/`open_path`/`read`/`write`/`lseek`/`close`) and the directory/mutation functions
(`mkdir`/`rmdir`/`chdir`/`getcwd`); `<dirent.h>` and POSIX `fopen("w"/"a")` creation
modes are not connected (fixed-size creation/append is the `<gosstdio.h>` extension).
Use the corresponding GordonOS bindings for lower-level control: `kReu*`/`kDir*`, and
`kScanKeyboard`/`kReadKey`/`kWaitKey`/`kReadString` for input, `kJoyCall` for the
joystick, `kMouseCall` for the mouse, and `kSwitchView`/`kAllocScreen`/`kPrintChar`
for the display.

## Appendix C — GordonOS library summary

Each library has a `LIB_*` id and mask bit in `<gordonos.h>`. The loader derives the
task's `libMask` from the bindings the program calls; **lazy** libraries load on the first
call to one of their entries, **eager** libraries load at spawn. A library entry is a
normal C function declared in `<gordonos.h>`; call it with the arguments in the table
and do not manipulate its `libMask` or `kArg` block by hand.

| Library | Id / mask bit | Load | C entries | Fixed ZP | Main reference |
|---|---:|---|---|---|---|
| `time.lib` | 0 / `$0001` | lazy | `kPrintTime` | — | [time.lib](#memory-math-and-time) |
| `fswrite.lib` | 1 / `$0002` | lazy | `kReuFormat`, `kReuSave`, `kReuDelete`, `kReuRename`, `kReuCreate`, `kReuWriteAt` | — | [REU filesystem](#reu-dma-and-filesystem) |
| `gfx.lib` | 2 / `$0004` | eager | `kPlot`, `kLine`, `kBox`, `kFillBox`, `kCircle`, `kEllipse`, `kFloodFill`, `kGetPixel`, `kClearBitmap`, `kSetGfxColor`, `kGfxChar`, `kGfxString`, `kFillMatrix` | — | [Graphics](#graphics-gfxlib-eager) |
| `fp.lib` | 3 / `$0008` | eager | `kFpCall` (native C float uses compiler helpers) | `$90-$C5` | [Floating point](#floating-point-fplib-eager) |
| `string.lib` | 4 / `$0010` | lazy | `kReadString`, `kStrlen`, `kSkipSpaces`, `kHexDigit`, `kNibbleToHex` | — | [Strings](#strings-and-byte-formatting) |
| `sid.lib` | 5 / `$0020` | lazy | `kSidPlay`, `kSidHush` | `$02-$0A` | [SID](#mouse-joystick-sid-ipc-and-overlays) |
| `ipc.lib` | 6 / `$0040` | lazy | `kIpcPost`, `kIpcPick` | — | [IPC](#mouse-joystick-sid-ipc-and-overlays) |
| `sprite.lib` | 7 / `$0080` | eager | `kSpriteSheet`, `kSpriteFrame`, `kSpritePos`, `kSpriteReg`; resident `kSpriteCollide` | — | [Sprites](#sprites-spritelib-and-sprmultlib-both-eager) |
| `mouse.lib` | 8 / `$0100` | eager | `kMouseCall` | — | [Mouse](#mouse-joystick-sid-ipc-and-overlays) |
| `fsread.lib` | 9 / `$0200` | lazy | `kReuDirEntry`, `kReuOpen`, `kReuReadAt` | — | [REU filesystem](#reu-dma-and-filesystem) |
| `joy.lib` | 10 / `$0400` | lazy | `kJoyCall` | — | [Joystick](#mouse-joystick-sid-ipc-and-overlays) |
| `screen.lib` | 11 / `$0800` | lazy | `kSetCursorColor`, `kGetScrollRegion`, `kViewScreen`, `kShareScreen`, `kTakeScreenOwnership` | — | [Screen and text](#screen-and-text) |
| `sprmult.lib` | 12 / `$1000` | eager | `kSpriteVPos`, `kSpriteVLook`, `kSpriteVHide`, `kSpriteVUpdate`, `kSpriteVOff` | — | [Sprites](#sprites-spritelib-and-sprmultlib-both-eager) |
| `overlay.lib` | 13 / `$2000` | lazy | `kOvInit`, `kOvChange` (and the generated `gos_ov_*` glue) | — | [Overlays](#mouse-joystick-sid-ipc-and-overlays) |
| `stdio.lib` | <!-- BEGIN GENERATED:stdio.id_mask -->14 / `$4000`<!-- END GENERATED:stdio.id_mask --> | lazy | `kCrtPrintf` (`printf`), `kCrtPuts` (`puts`), `kCrtToScreen` (`gos_to_screen`), `kCrtToAscii` (`gos_to_ascii`), `kCrtSys` (`gos_sys`), `kCrtScrCommon` (screen-name helper); `kCrtMalloc`/`kCrtFree` remain page-granular shared entries (C `malloc`/`free` are task-local `heap.s`) | the fixed `CRT_ZP` block | `lib-stdio.md` |
| `dir.lib` | 15 / `$8000` | lazy | `kDirResolve`, `kDirMkdir`, `kDirRmdir`, `kDirGetCwd`, `kDirSetCwd`, `kDirSplit`, `kDirOpenPath`, `kDirCreatePath`, `kDirRenamePath` | — | [Directories and paths](#directories-and-paths-dirlib-lazy) |

**Libraries and the C build:** all of a library's entries are reachable through the names
above; `kStrcpy`, `kStrcmp`, `kByteToHex`, `kByteToDec`, `kGetTime`, `kSetTime`,
`kReuLoad`, `kReuFindFile`, `kReuDmaRange` and the other resident entries need no library
bit. `gfx.lib`, `sprite.lib`, `sprmult.lib`, `fp.lib` and `mouse.lib` are eager; the others
are lazy and load on the first call to one of their entries. A task using `sid.lib` must
declare `zpBase: "$02", zpLen: "$50"` (the fixed C runtime sits at `$0B-$4D`); a task
using `fp.lib` must declare `$02/$C4`; every other library needs no
`zpReserved` window beyond the usual `$02/$50`. The per-library details, including error
codes, constants, examples and the assembly call rows, are in the sections linked above
and in the individual `lib-*.md` guides.
