# GordonOS C Reference

This is the complete reference for the C language subset and the GordonOS API available to
C tasks. The guide (building, structure, demos, limits, do/don't rules and complete programs)
is [c.md](c.md).

The C toolchain is experimental and in active development; it is subject to fixes,
improvements and optimisations in the near future and has not been tested exhaustively.
Every kernel entry, library call and syscall that GordonOS offers is reachable from C.

## Headers and entry point

```c
#include <stdio.h>        /* printf, puts, fgets, stdin, stdout, ... */
#include <string.h>       /* strcpy, strlen, memcpy, ... */
#include <stdlib.h>       /* atoi, strtol, rand, qsort, malloc, free */
#include <gordonos.h>     /* every k* binding, SYS_*, LIB_*, structs */
#include <gos.h>          /* gordonos.h plus gos_sys/gos_to_screen/gos_to_ascii */
```

`<gordonos.h>` includes `<gordonos_extra.h>` itself. `tools/cc-build.py` puts
`src/clib` and `src/clib/include` on the include path, so no other include path is needed.

**Where your source goes:** put application `.c` files in `src/c/` — for both `.com` and
`.tsk` tasks (`src/c/mycom.c`, `src/c/mytsk.c`). The `source` field in `tools/tasks.json`
is repository-relative; additional files for the same task go in `extraSources`. The
runtime is in `src/clib/`, assembly tasks are in `src/tasks/`, and `tasks-out/` is
generated; a `.c` file is never seeded into the REU image.

A C task enters through:

```c
int main (int argc, char **argv)
```

`argv[0]` is the task's own name (already converted to ASCII); `argv[1..]` are the
space-separated command-line arguments. A `.com` shares the shell's screen and reads its
arguments from `cmdArgsBuf`; a `.tsk` allocates its own surface and gets its arguments in
the instance buffer. Returning from `main` exits through `SYS_EXIT` and unlocks a shared
screen automatically.

## Build and tool commands

Run these from the repository root. `CC65_DIR` (Windows `$env:CC65_DIR='C:\tools\c64\cc65'`,
Linux/macOS `export CC65_DIR=/path/to/cc65`) or `vs64.cc65InstallDir` in
`.vscode/settings.json` must point at cc65 V2.19.

| Command | Does |
|---|---|
| `python tools/cc-build.py` | compile every `lang: "c"` entry in `tools/tasks.json` into `tasks-out/` |
| `python tools/cc-build.py --only NAME` | build one C task (`NAME` is the manifest `name`) |
| `python tools/cc-build.py --only NAME --keep` | keep the objects, maps and generated assembler in `temp/cc/NAME` |
| `python tools/cc-build.py --selftest` | exercise the three-link fixup-derivation gate |
| `python tools/gen-clib.py` | regenerate `src/clib/gos.s` and `src/clib/include/gordonos.h` from `gos.spec` |
| `python tools/gen-clib.py -Check` | fail if the generated bindings are stale or an entry is unbound |
| `tools/build-tasks.ps1` | build every assembly and C task, run the header/pool/binding gates, write `tasks-out/build.stamp` |
| `tools/build-reu.ps1` | seed both `reu/REU.bin` and `reu/REU-C64U.bin` from `tasks-out/` and the asset tree |
| `tools/build-kernel.ps1` | rebuild the kernel (`build/gordon-os.prg`) |
| `tools/build-tasks.ps1` then `tools/build-reu.ps1` | the task/REU half of a rebuild (`Build dynamic tasks + REU`; **F5 → Build & Launch with fresh REU** runs the same chain) |
| `python tests/py65/c_task_load.py` | py65 runtime checks: relocation, `.tsk`, `cgets` input hook, `printf` stack depth |
| `python tests/py65/c_charset.py` | charset table and keyboard/seed mapping |
| `python tests/py65/c_libmask.py` | derived `libMask` of every C demo, and every library has a demo |
| `python tests/py65/c_fp.py` | `cfp` against the real `fp.lib` through the `gos_fp_*` wrappers |
| `python tests/py65/gfx_string.py` | `kGfxString` preserves `dataPtr` |

On Linux/macOS invoke the PowerShell scripts with `pwsh -NoProfile -File tools/...ps1`
(Windows uses `powershell -NoProfile -ExecutionPolicy Bypass -File tools\...ps1` or
`pwsh`). `tools/build-tasks.ps1` calls `tools/cc-build.py` itself; a bare
`python tools/cc-build.py --only NAME` is a quick compile check and does not refresh the
build stamp `build-reu.ps1` requires.

## The language subset

The compiler is **cc65 V2.19** in its default `cc65` mode on the `none` target. That is
C89 plus selected C99 features and cc65 extensions, with no floating-point types. The
build uses `cl65 -t none -c` and links with `ld65`; source files are compiled on the host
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
| `float`, `double` | **not available** | no keyword, no arithmetic, no `%f`; use `gos_fp_*` and `gos_float` |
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
| `register` | accepted | `register` variables are auto variables unless register variables are enabled (they are not enabled in the task build) |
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
| `float` | **no** | rejected; the system float engine is `fp.lib` through `gos_fp_*` |
| `double` | **no** | rejected; same as `float` |
| `long long` | **no** | not a cc65 type |
| `inline` | yes | accepted (`static inline` functions are supported) |
| `_Static_assert` | yes | compile-time assertion |
| `bool`, `true`, `false` | via `<stdbool.h>` | `bool` is an `unsigned char` typedef; not a keyword |

cc65 extensions used by the runtime and available to programs:

- `__fastcall__` / `fastcall`: the rightmost argument is passed in `A` (8-bit) or `A/X`
  (16-bit) instead of on the stack. This is the default for non-variadic functions.
- `__cdecl__` / `cdecl`: all arguments on the stack. Variadic functions always use this.
- `asm` / `__asm__` inline assembly and `#pragma` directives (see the cc65 manual for the
  full list; the task build does not enable cc65's optional register-variable mode).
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
  tree. A `printf` reached from `main` was measured at SP = `$E1` (22 bytes down).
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
`gos_sid_play`, `gos_float`) are declared in `<gordonos_extra.h>` and use the exact field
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
`.tsk`; use it when you need different startup behaviour:

```c
#ifdef GOS_COM
    /* shared screen: the shell's surface */
#else
    /* own screen: allocated in start.c */
#endif
```

### Standard C library availability

cc65's `none.lib` supplies the portable C library; the GordonOS runtime replaces only the
hooks a task cannot inherit:

| Header / family | What works in a GordonOS task |
|---|---|
| `<string.h>` | `memcpy`, `memmove`, `memset`, `memcmp`, `strcpy`, `strncpy`, `strcat`, `strncat`, `strcmp`, `strncmp`, `strlen`, `strchr`, `strrchr`, `strstr` and related functions |
| `<ctype.h>` | `isdigit`, `isalpha`, `isalnum`, `isupper`, `islower`, `isspace`, `toupper`, `tolower` and the rest |
| `<stdlib.h>` | `atoi`, `atol`, `strtol`, `strtoul`, `rand`, `srand`, `qsort`, `bsearch`, `labs`, `abs`; `malloc`/`free` are the GordonOS page allocator (`kMalloc`/`kFree`) |
| `<stdio.h>` | `printf` (GordonOS hand-written 6502 `printf`), `puts`, `putchar`, `fputc`, `fputs`, `fwrite`, `fgets`, `getchar`, `fgetc`, `sprintf`, `snprintf`, `vsnprintf`, `vsprintf`; `stdin`/`stdout` use the runtime `_read`/`_write` hooks |
| `<stdarg.h>` | `va_list`, `va_start`, `va_arg`, `va_end` for variadic functions |
| `<stddef.h>`, `<stdint.h>`, `<limits.h>` | sizes, fixed-width integer typedefs and integer limits |
| `<stdbool.h>` | `bool`/`true`/`false` as `unsigned char`/`0`/`1` |
| `<assert.h>` | `assert` (prints through the runtime and aborts) |

Not provided or not connected:

- **No `float`/`double` and no `math.h` floating-point functions**; use `gos_fp_*`.
- **No C file streams on the REU filesystem.** `fopen` and friends are not connected to
  GordonOS's filesystem; use the `kReu*` bindings. `stdin`/`stdout` are the keyboard and
  screen hooks.
- cc65's C64-target headers (`c64.h`, `conio.h`, `cbm.h`, `joystick.h`, `mouse.h`, ...)
  belong to cc65's own C64 runtime and are not used by GordonOS tasks; use the
  `k*` bindings instead.

### `printf` and formatting

`src/clib/printf.s` is the hand-written 6502 formatter:

| Conversion | Meaning |
|---|---|
| `%d`, `%i` | signed 16-bit decimal (use with `int`) |
| `%u` | unsigned 16-bit decimal |
| `%o` | unsigned octal |
| `%x`, `%X` | unsigned hexadecimal, lower/upper case |
| `%c` | character |
| `%s` | NUL-terminated string (ASCII) |
| `%p` | pointer as hexadecimal |
| `%%` | literal `%` |

Supported flags: `-` (left justify), `+` (always sign a signed value), space (leading space
for positive signed value), `0` (zero pad) and `#` (alternate `0x`/`0` prefix where
applicable). Width and precision are decimal digits or `*` (taken from an `int` argument),
and saturate at 255. The `l` modifier selects 32-bit (`long`) arguments. `%f` and `%n` are
not implemented. For a `gos_float`, format with `gos_fp_to_str(buf, &value, prec)` and
print the resulting C string.

`printf` writes through `gos_to_screen`/`kPrintChar` and sends `\n` through `kNewline`;
`sprintf`/`snprintf` are cc65's own (they do not need the screen). Width/precision larger
than 255 are clamped.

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
- **Zero-page window**: a C task declares `zpBase`/`zpLen` in `tools/tasks.json`; the
  standard window is `$02/$40` (64 bytes), which holds cc65's runtime and `printf` state.
  A task using `fp.lib` declares `$02/$C4` (196 bytes) because the `gos_float` helpers
  use the `$90-$C5` window. The kernel preserves the declared window across task switches.
- **Two stacks**: the hardware stack is page 1 (247 bytes usable from `$F7`), shared with
  the kernel's IRQ/syscall frames; the C software stack is the task's instance buffer
  (`dataSize`, normally 128 bytes, declining from `dataPtr + dataSize`). The instance heap
  is shared: keep buffers small or `malloc` them (`kMalloc` is page-granular and may evict
  another task when the pool is full).

## GordonOS API reference

### Syscalls

`SYS_*` constants are defined in `<gordonos.h>`. `gos_sys(n)` dispatches through
`kSyscall`, with the syscall argument in `X` (use `kSyscall(n)` when you need the raw
dispatcher). `SYS_GETTID` returns the calling task's slot; `SYS_YIELD` yields; `SYS_SLEEP`
blocks for the requested time. The full list:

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

### Runtime helpers (`<gos.h>`)

| Declaration | Purpose |
|---|---|
| `unsigned char __fastcall__ gos_sys (unsigned char n);` | dispatch syscall `n`; returns the dispatcher's A byte |
| `unsigned char __fastcall__ gos_to_screen (unsigned char c);` | ASCII to C64 screen code; unsupported characters become `?` (`$3F`) |
| `unsigned char __fastcall__ gos_to_ascii (unsigned char sc);` | screen code to ASCII; returns `0` when the code has no ASCII equivalent |
| `unsigned char *gos_data (void);` | the task's instance buffer (`dataPtr`) |
| `void gos_args (void);` | rebuild `__argc`/`__argv` from the current command line |
| `extern unsigned char gos_err;` | detail code of the last failing FS/loader/library call (`0` after success) |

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
| `void __fastcall__ kLockScreen (void);` / `kUnlockScreen (void);` | save/restore the task's screen pointers across a shared-surface use |
| `unsigned char __fastcall__ kSetGfxMode (unsigned char mode);` | select bitmap mode; returns 0 or 1 if rejected |
| `const char *kGetTaskName (unsigned char slot);` | pointer to the task's name (screen codes converted by the shim) |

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

### Strings and byte formatting

| Declaration | Purpose |
|---|---|
| `unsigned char kStrlen (const char *s);` | string length; `string.lib` |
| `void __fastcall__ kStrcpy (char *src, char *dst);` | copy `src` to `dst` (C signature: source then destination) |
| `unsigned char __fastcall__ kStrcmp (unsigned char mode, const char *a, const char *b);` | compare; `mode` selects exact/wildcard; Z flag set on match |
| `const char *kSkipSpaces (const char *s);` | skip leading spaces; `string.lib` |
| `void __fastcall__ kByteToHex (unsigned char v, char *dest);` | two hex digits to `dest` |
| `unsigned char __fastcall__ kByteToDec (unsigned char v, char *dest);` | decimal digits; returns length |
| `unsigned char __fastcall__ kHexDigit (unsigned char c);` | ASCII hex digit to nibble; carry marks failure; `string.lib` |
| `unsigned char __fastcall__ kNibbleToHex (unsigned char n);` | nibble to ASCII hex digit; `string.lib` |

The C library's `strlen`, `strcpy`, `strcmp`, `memcpy`, `memset`, `memmove`, `memcmp`,
`strchr`, `strrchr`, `strstr`, `strcat`, `strncpy` are also available from `<string.h>`
and do not require a library declaration.

### Memory, math and time

| Declaration | Purpose |
|---|---|
| `void *kMalloc (unsigned char pages);` | allocate whole pool pages (1 page = 256 bytes); may evict a task; returns `NULL` on failure |
| `void kFree (void *p);` | free a `kMalloc` block |
| `void *malloc (size_t size);` / `void free (void *p);` | C allocator over `kMalloc`/`kFree` (rounds up to pages; 64-page cap) |
| `unsigned __fastcall__ kMul16 (unsigned a, unsigned b);` | 16-bit multiply |
| `unsigned __fastcall__ kDiv16 (unsigned dividend, unsigned divisor);` | 16-bit divide (quotient) |
| `unsigned char __fastcall__ kRandom (void);` | next byte from the kernel LFSR (advance it to vary a sequence) |
| `void __fastcall__ kGetTime (unsigned char *t);` | read the TOD clock into 4 bytes |
| `void __fastcall__ kSetTime (const unsigned char *t);` | set the TOD clock from 4 bytes |
| `void __fastcall__ kPrintTime (unsigned char col, unsigned char row);` | draw the clock at col/row; `time.lib` |

### Tasks, loader and libraries

| Declaration | Purpose |
|---|---|
| `int __fastcall__ kDynLoad (const char *command, unsigned char ramPages);` | load/launch a task from the FS; returns slot >= 0 or `-(error) - 1` |
| `void __fastcall__ kDynFree (unsigned char id);` | free a dynamically loaded task's code |
| `unsigned char __fastcall__ kSyscall (unsigned char n);` | raw syscall dispatch |
| `void __fastcall__ kLibHold (unsigned char keepMask);` | release libraries not in the mask; one-way, call last |
| `int __fastcall__ kFpCall (unsigned char opcode);` | low-level `fp.lib` entry; prefer `gos_fp_*` |
| `unsigned char kSidPlay (const gos_sid_play *cfg);` | start a tune; `sid.lib` |
| `void __fastcall__ kSidHush (void);` | silence the SID; `sid.lib` |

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
All file names are ordinary ASCII strings in C (1-11 characters including the extension).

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
task needs to show its own surface (a `.tsk` already does this in startup).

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

### Mouse, joystick, SID, IPC and overlays

| Declaration | Purpose |
|---|---|
| `int __fastcall__ kMouseCall (unsigned char opcode, gos_mouse *m);` | `MOUSE_READ`/`MOUSE_ENABLE`/`MOUSE_DISABLE`; READ returns buttons >= 0 and fills `*m`, `-1` refused; `mouse.lib` |
| `int __fastcall__ kJoyCall (unsigned char opcode, unsigned char port);` | `JOY_READ`; returns held bits or `-1`; `joy.lib` |
| `unsigned char kSidPlay (const gos_sid_play *cfg);` | start a Sidplayer tune with the configuration block; `sid.lib` |
| `void __fastcall__ kSidHush (void);` | silence the SID; `sid.lib` |
| `unsigned char __fastcall__ kIpcPost (unsigned char channel, unsigned char value, const void *src);` | post a byte/block to an IPC channel; `ipc.lib` |
| `int __fastcall__ kIpcPick (unsigned char channel, void *dest);` | pick a byte/block; returns length or `-1`; `ipc.lib` |
| `unsigned char kOvInit (void *block);` | validate/load an overlay set; `overlay.lib` |
| `unsigned char __fastcall__ kOvChange (unsigned char overlay, void *block);` | switch to one overlay; `overlay.lib` |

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

The overlay control block is a byte layout (`OVB_*`), not a C struct: reserve a block
in the task and fill the fields at the documented offsets (see the `covl` demo). The
overlay file format is described in the source-tree `writing-relocatable-tasks.md`
section 16; a C task can synthesise or load one through `kReuSave`.

### Floating point (`fp.lib`, eager)

`<gordonos_extra.h>` declares the five-byte `gos_float` and the `gos_fp_*` wrappers over
`kFpCall`. The C header `<gordonos.h>` does not define `float`/`double`; these functions
are the explicit interface.

| Declaration | Purpose |
|---|---|
| `unsigned char gos_fp_add (gos_float *r, const gos_float *a, const gos_float *b);` | `*r = a + b`; 0 or error |
| `unsigned char gos_fp_sub (gos_float *r, const gos_float *a, const gos_float *b);` | `*r = a - b` |
| `unsigned char gos_fp_mul (gos_float *r, const gos_float *a, const gos_float *b);` | `*r = a * b` |
| `unsigned char gos_fp_div (gos_float *r, const gos_float *a, const gos_float *b);` | `*r = a / b` (division by zero sets `FP_ERR_DIV0`) |
| `unsigned char gos_fp_pow (gos_float *r, const gos_float *a, const gos_float *b);` | `*r = a ** b` |
| `unsigned char gos_fp_neg (gos_float *r, const gos_float *a);` | `*r = -a` |
| `unsigned char gos_fp_abs (gos_float *r, const gos_float *a);` | `*r = abs(a)` |
| `unsigned char gos_fp_int (gos_float *r, const gos_float *a);` | `*r = floor(a)` (BASIC `INT()`) |
| `unsigned char gos_fp_sgn (gos_float *r, const gos_float *a);` | sign of `a` (`-1`, `0`, `1`) |
| `unsigned char gos_fp_sqr (gos_float *r, const gos_float *a);` | square root |
| `unsigned char gos_fp_exp (gos_float *r, const gos_float *a);` | exponential |
| `unsigned char gos_fp_log (gos_float *r, const gos_float *a);` | logarithm |
| `unsigned char gos_fp_sin (gos_float *r, const gos_float *a);` | sine |
| `unsigned char gos_fp_cos (gos_float *r, const gos_float *a);` | cosine |
| `unsigned char gos_fp_tan (gos_float *r, const gos_float *a);` | tangent |
| `unsigned char gos_fp_atn (gos_float *r, const gos_float *a);` | arctangent |
| `unsigned char gos_fp_rnd (gos_float *r, const gos_float *a);` | random value (as `fp.lib`'s `RND`) |
| `unsigned char gos_fp_mul10 (gos_float *r, const gos_float *a);` | `*r = a * 10` |
| `unsigned char gos_fp_div10 (gos_float *r, const gos_float *a);` | `*r = a / 10` |
| `unsigned char gos_fp_pi (gos_float *r);` | set `*r` to pi |
| `unsigned char gos_fp_from_int (gos_float *r, unsigned v);` | integer to float |
| `unsigned char gos_fp_from_byte (gos_float *r, unsigned char v);` | byte to float |
| `signed char gos_fp_cmp (const gos_float *a, const gos_float *b);` | compare; `>0`, `0`, `<0`, or `-2` on error (see `gos_err`) |
| `unsigned char gos_fp_to_int (int *out, const gos_float *a);` | truncate toward zero to signed int |
| `char *gos_fp_to_str (char *buf, const gos_float *a, unsigned char prec);` | decimal text with `prec` fractional digits (truncated) |

Result-writing functions return `0` on success and non-zero on error, with the detail code
in `gos_err`; the result pointer may alias an input. A task using any `gos_fp_*` function
needs `LIB_FP`, the `$02/$C4` zero-page window (`zpBase: "$02", zpLen: "$C4"`) and room in
the pool budget for the eager library (8 pages).

`FP_*` opcodes for the low-level `kFpCall` are: `FP_ADD` 0x00, `FP_SUB` 0x01, `FP_MUL`
0x02, `FP_DIV` 0x03, `FP_POW` 0x04, `FP_NEG` 0x05, `FP_ABS` 0x06, `FP_INT` 0x07, `FP_SGN`
0x08, `FP_SQR` 0x09, `FP_EXP` 0x0A, `FP_LOG` 0x0B, `FP_SIN` 0x0C, `FP_COS` 0x0D, `FP_TAN`
0x0E, `FP_ATN` 0x0F, `FP_RND` 0x10, `FP_CMP` 0x11, `FP_F2FX` 0x12, `FP_AYFC` 0x13,
`FP_MUL10` 0x14, `FP_DIV10` 0x15, `FP_FLOAD` 0x16, `FP_FSTORE` 0x17, `FP_PI` 0x18,
`FP_BYTEF` 0x19. Error codes: `FP_ERR_DIV0` 0, `FP_ERR_OVERFLOW` 1, `FP_ERR_RANGE` 2,
`FP_ERR_CONV` 3. `gos_fp_int` mirrors `fp.lib`'s `FP_INT` (floors, like BASIC `INT()`);
`gos_fp_to_int` returns a signed truncated-toward-zero value. Use `gos_fp_to_str` to print
a float without `%f`:

```c
gos_float x, y;
char buf[24];

gos_fp_from_int (&x, 3);
gos_fp_from_int (&y, 2);
gos_fp_div (&x, &x, &y);
printf ("3/2=%s\n", gos_fp_to_str (buf, &x, 2));
```

The `cfp` demo is the complete worked example. A task using `gos_fp_*` declares the
`$02/$C4` zero-page window (`zpBase: "$02", zpLen: "$C4"` in `tools/tasks.json`), because
the library's five-byte values live at `$90-$C5`.

### Types and constants summary

- **Header flags** (`<gordonos.h>`): `KF_RELOCATABLE` `$01`, `KF_NEEDS_SCREEN` `$02`,
  `KF_REENTRANT` `$04`, `KF_TAKES_ARGS` `$08`, `KF_MALLOC_RAM` `$10`, `KF_RE_RUNNABLE`
  `$20`, `KF_NOT_EVICTABLE` `$40`.
- **Library bits**: `LIB_TIME`, `LIB_FSWRITE`, `LIB_GFX`, `LIB_FP`, `LIB_STRING`,
  `LIB_SID`, `LIB_IPC`, `LIB_SPRITE`, `LIB_MOUSE`, `LIB_FSREAD`, `LIB_JOY`,
  `LIB_SCREEN`, `LIB_SPRMULT`, `LIB_OVERLAY` (ids 0-13; derived into `libMask`).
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
  "kind": "com", "lang": "c", "dataSize": 128, "zpBase": "$02", "zpLen": "$40" }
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
own surface in `start.c`, and `kWaitKey()` at the end keeps that screen visible until the
user has read it. Place its source at `src/c/mytsk.c` and add this manifest entry:

```json
{ "name": "mytsk", "source": "src/c/mytsk.c", "origin": "$5000", "fsName": "mytsk.tsk",
  "kind": "tsk", "lang": "c", "dataSize": 128, "zpBase": "$02", "zpLen": "$40" }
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

The runtime's `.tsk` startup calls `kAllocScreen(0, $0B, 0, 0, 0)` and `kSwitchView(slot)`,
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
`"kind": "com", "fsName": "name.com"` and `"kind": "tsk", "fsName": "name.tsk"`. The build
defines `GOS_COM` for the `.com` build only:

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

The `covl` demo synthesises a two-overlay `.ovl` file with `kReuSave`, initialises a
control block with `kOvInit`, switches overlays with `kOvChange`, calls the code in the
window through a function pointer, and checks that an out-of-range overlay is refused
with `OV_ERR_RANGE`. See `src/c/covl.c`.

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
- Use `gos_fp_*` and `gos_float` for floating-point work; use `printf`/`gos_fp_to_str`
  for decimal output.
- Let the linker derive `libMask`; declare the right `kind` (`.com`/`.tsk`), `dataSize`
  and `zpBase`/`zpLen` in `tools/tasks.json`.
- Remember the `.com`/`.tsk` difference: `.com` shares the shell screen and is run by its
  bare name; `.tsk` owns a surface and is started with `run <name>`. Do not call
  `kFreeScreen()` from a `.com`, and end a `.tsk` with `kWaitKey()` if the user needs to see
  its screen before it exits.
- Call `kSwitchView (gos_sys (SYS_GETTID))` and `kEnableCursor ()` if a shared-screen task
  reads the keyboard directly.

**Do not**

- Do not use `float` or `double`, `%f` or `long long`; they are not in cc65.
- Do not pass or return structs/unions larger than 4 bytes by value; pass pointers.
- Do not recurse deeply or keep large arrays on the stack.
- Do not rely on `volatile` for hardware ordering or obscure side effects; cc65 mostly
  ignores it.
- Do not call `fopen`/stdio file streams expecting the REU filesystem; use `kReu*`.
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
