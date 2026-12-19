# `sidplay` — the music player

`sidplay` plays a COMPUTE!'s Enhanced Sidplayer tune from the REU filesystem. It has no
screen and no keyboard: you start it, the music plays, and it exits when the tune is over.
Give it a `.str` file beside the tune and it plays **both channels at once**, on two SID
chips — the two files are a *pair*.

```
run sidplay axelf             ; a pair: axelf.mus on $D400, axelf.str on $DE00
run sidplay commodo           ; one tune on one chip
run sidplay tetris 2          ; ...at half the tempo written in the file
run sidplay axelf 1 0 0 3     ; the pair, and refuse if there is no .str
```

It is a thin wrapper around the player that lives in `sid.lib`: the tune is found in the
filesystem here, and the Sidplayer body itself — every command of the format — is the
library's, which is why `sidplay` is five pages of code and the music it plays can be far
bigger than the machine's memory.

## What you can type

```
run sidplay <name> [delay] [repeats] [transpose] [mode]
```

| argument | default | what it does |
|---|---|---|
| `<name>` | — | base name of the tune, **up to 7 characters**; `.mus` is appended. Not dotted, not suffixed |
| `[delay]` | `1` | scheduler ticks slept per jiffy **at 100% machine speed**. `1` is the file's own tempo, `2` is half of it, `0` is forced to `1` |
| `[repeats]` | `1` | `0` = repeat forever, `1` = play once, `2`–`255` = that many plays |
| `[transpose]` | `0` | semitones, `-12`..`+12`, **on top of** the machine's own pitch compensation — for the music's reasons (a tune written for another register, a deliberate octave), never to answer the emulator |
| `[mode]` | `0` | which way to read the files; see the table below |

`delay` and `transpose` compose: `delay` changes how long a jiffy of the *song* lasts, and
`transpose` changes the pitch after the file's own transposition. A tune written at 150
M.M. played with `delay 2` sounds at 75, on any machine — under VICE at `-speed 200` that
written tempo is what you hear as 150 of wall clock, which is exactly where the games want
it.

## The modes, and which files they read

| mode | files | chips | what it is |
|---|---|---|---|
| `0` | `.mus` (+ `.str` if there is one) | one or two | **auto** (the default): a `<name>.str` beside the tune makes it a pair, otherwise the size decides which mono path |
| `1` | `.mus` | `$D400` | one tune, **streamed** from the REU |
| `2` | `.mus` | `$D400` | one tune, **buffered** — the whole file is copied into the pool first |
| `3` | `.mus` + `.str` | `$D400` + `$DE00` | a pair, and **fail** (`? no .str`) if the right channel is not there |
| `4` | `.mus` | `$D400` | one tune even when a `.str` exists |
| `5` | `.mus` | both, same writes | **mirror**: one stream, every register write going to *both* chips a few instructions apart, so the second chip cannot drift from the first at all. For a tune that is not really stereo but should come out of two chips identically |
| `6` | `.mus` | `$DE00` only | one tune on the second chip alone — the `.mus` you name, written to `$DE00` with `$D400` left untouched. It plays the tune's left channel through the second chip, **not** the `.str`: the pair's right channel is read only by mode `3`/`0` |

The pair is refused when the machine has no second chip. Mode `3` then says so
(`? no sid2`); the auto path drops to the left channel on its own rather than playing
nothing.

## Where the two channels go

A pair plays `<name>.mus` through the **first SID at `$D400`** and `<name>.str` through the
**second at `$DE00`** — the SID Symphony address every GordonOS player uses. Both are paged
out of the REU, so a pair costs six pool pages whatever the files' length. A stereo tune
therefore needs a machine with two chips (`-sidextra 1 -sid2address 0xde00`, which the F5
launch already does) and a `.str` that has music in it.

The second chip's base is published while the pair plays, so `sidrst` and `kill` can still
reach that chip after the player is gone.

## How it plays without holding the tune

Two ways, chosen by the file's size:

- **smaller than 1 KB** the tune is copied into the pool whole — one page per 256 bytes, so
  at most four — and the player reads it as RAM;
- **1 KB or more is streamed**: the file stays in the REU and the player pages it in through
  **three** 256-byte windows, so the RAM cost stops following the tune's length at all. A
  pair is always streamed, and always through six windows, three per channel.

Either way the pool cost is small: 5 pages of `sidplay`, 17 for `sid.lib` while it
is loaded, and 3 (or 6) for the windows — plus, in the buffered case, the tune's own
one to four pages.

## While it plays

Only one task may own the SID. `sid.lib` takes it for the duration, so starting a second
player is refused — the shell says `? sid.lib in use` and does not start the task at all.
The player publishes its own state for anything that wants to follow along: the played
jiffies (a count per stream, so a pair's two halves can be read from the same tick base),
and whatever the tune itself declares with its `FLG` and `MS#` commands.

## Stopping it, and what it says when it cannot play

| command | what it does |
|---|---|
| `ps` | shows the running player and its id |
| `kill <id>` | stops it; the pool and the display come back to the shell |
| `sidrst` | zeroes the registers of every chip in use — the way out of a note left sounding |

`sidplay` never prints anything when it works. A failure has nowhere to go in a task with no
screen, so it takes a screen, says what went wrong, waits for a key, and hands the display
back:

| message | meaning |
|---|---|
| `? tune <name>` | there is no `<name>.mus` in the filesystem |
| `? load <name>` | the tune was found but could not be read into the pool |
| `? no memory` | no room for the buffered copy — the pool is too full |
| `? no player` | `kSidPlay` refused: another task owns the SID, or `sid.lib` could not be loaded |
| `? no .str` | mode `3` asked for a pair and `<name>.str` is not there |
| `? no sid2` | mode `3` asked for a pair and the machine has no second chip |

A failure falls back where it can: the auto path plays the left channel alone rather than
nothing.

## The tunes that ship

The image holds eighteen Sidplayer tunes, all in the filesystem: `axelf`, `jmsbnd`,
`fuguegm`, `cpcts12` and `cpcts04` are the five that have a `.str` right channel and so
play as pairs, and the rest are single-chip.
`run sidplay <name>` needs only the base name — the suffix is added for you. Any tune in the
filesystem works the same way, including one you have just written with
[musedit.md](musedit.md), whose score is a file in the same place (see
[reufs.md](reufs.md) for the filesystem commands).

## See also

- [musedit.md](musedit.md) — the editor for the `.mus` format, with a playhead that follows
  the same clocks this player publishes
- [reufs.md](reufs.md) — the REU filesystem: `dir`, `copy`, `del`, `format`, `compact`
- [gortris.md](gortris.md), [grknoid.md](grknoid.md) — two games that play their own music
  through the same library
