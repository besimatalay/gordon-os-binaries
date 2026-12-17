# `dungeon` — a text adventure in GordonProlog

> A game played in words, shipped with the interpreter as `dungeon.pl`: `run prolog dungeon`,
> then `start.`. Find the four keys, the armour and the sword of ice and fire and beat the
> final boss — in a world whose state is the Prolog clause database and whose parser is a
> grammar.

| | |
|---|---|
| **File** | `dungeon.pl` — 18,412 bytes in the REU filesystem, seeded read-only |
| **Start** | `run prolog dungeon`, then `start.`; or `load(dungeon).` at a `?-` prompt |
| **Input** | words and RETURN; `del` rubs out the character before the cursor |
| **Output** | the interpreter's own screen and font |
| **Libraries** | none of its own — it is a Prolog program, so it adds no pool pages to the interpreter's 112 |
| **Source** | `src/prolog/dungeon.pl` (17,952 bytes — the other 460 are the CR and NUL that end each line in the filesystem) |
| **Provenance** | a port of BENNAYM's [adventure-game-prolog](https://github.com/bennaaym/adventure-game-prolog) (MIT) — credit and licence in [../NOTICE](../NOTICE) |

**What the port changed.** The places, people, objects, texts and commands are the
original's, but for the lines that say what a pick or a drop did (`you picked up :egyptian
sword`), which this port adds — the original picks and drops without a word. The port splits
the long texts and clauses to fit GordonProlog's limits (a string holds 63 characters, a
clause 127), numbers the text lines, defines the list predicates and `repeat/0` that
SWI-Prolog has built in, and reads a typed line with `get_char/1` and grammar rules in place
of SWI-Prolog's `readln/1`.

![dungeon.pl being played: out of the dungeon into the village, into the house, the sword picked up](img/prolog-dungeon.png)

---

## How to use it

### Starting it

```
run prolog dungeon      ← the interpreter, with dungeon.pl loaded
?- start.
```

Or from a Prolog already running: `?- load(dungeon).` (`true.`), then `?- start.`
The game's state is the clause database, and `load` replaces the clauses of every predicate
the file defines — so a reload is a new game.

### The guardian's question

`start.` prints the dungeon's welcome and asks whether you accept the journey:

```
Hello warrior, welcome to the dungeon,
you came here looking after power, glory, and fortune.
You're standing in front of the dungeon guardian
he will ask you a question,
you have to solve the next enigma in order to start
your journey.
if you respond wrongly you'll be killed by the guardian
do you want to accept ? (yes/no)
```

Answer `yes` — that word alone — and the guardian puts the riddle, *who is the human
greatest enemy ?*. `himself`, `human` or `itself` passes. A `no`, or an answer to the riddle
that is none of those, ends the game there: the guardian has his parting words and the
interpreter is back at the `?-` prompt. These texts are the original's, its typos included.

### The commands

A line is read by the game's own grammar, so the words are a fixed set:

| You type | It does |
|---|---|
| `look`, `look around`, `observe` | describe where you are: the paths out of it, what you see here, and the places inside it |
| `north` `east` `south` `west` — or `go <dir>`, `move <dir>` | take a path. A path that is not there answers `closed path !`; a gated one says `you aren't ready for this yet` and lists what it needs |
| `enter <place>`, `go into <place>` | go into a place inside the location: `house`, `guild`, `treasure room`, `reaper room`, `water hole`, `hut`, `cave` |
| `exit`, `go out` | back out of the place you entered |
| `pick <object>` | take one thing that is here |
| `pick all` | take everything that is here |
| `drop <object>` | put a thing down |
| `talk to <person>`, `ask <person>` | the person speaks: `wise man`, `mage` |
| `give <person> <object>` | hand over what that person asks for |
| `inventory`, `check inventory` | list what you carry |
| `quit` | leave the game |

A `the` or `a` may go before the object (`pick the key of earth`). A sentence the grammar
does not know answers `warrior, are you trying to say something ?` and stays in the game.

The two exchanges, and the only ones:

- the **wise man**, in the `forest`, wants the `egyptian treasure` and gives the **lantern of
  truth** in return
- the **mage**, in the `mage place`, wants the `phoenix egg` **and** the `flower of life`, and
  gives the **mage permission** and the **magic stick**. The two are one sentence:
  `give mage phoenix egg and flower of life`

### The world

Twelve locations, seven places inside them, fifteen things, two people, and seven gates.

| Location | Paths | Needs to enter | Holds |
|---|---|---|---|
| `dungeon` | north `forest of giants`, south `final boss room`, east `forest` | — | where you start |
| `forest` | west `dungeon`, south `temple`, east `village` | — | the wise man |
| `village` | north `maze`, south `mage place`, east `mountain of despair`, west `forest` | — | the places `house` (egyptian sword) and `guild` (warriors) |
| `temple` | north `forest` | egyptian sword | the place `treasure room` (egyptian treasure) |
| `forest of giants` | east `maze`, south `dungeon` | warriors | phoenix egg, key of earth |
| `maze` | south `village`, west `forest of giants`, east `lake` | lantern of truth | flower of life |
| `mage place` | north `village`, east `castle of drangleic`, south `underworld` | — | the mage |
| `mountain of despair` | west `village` | — | the place `hut` (sword of souls, sun symbol) |
| `castle of drangleic` | west `mage place` | mage permission | armor, moon symbol; the place `cave` (key of wind) |
| `underworld` | north `mage place` | mage permission, sword of souls | key of fire; the place `reaper room` (flames of regret) |
| `lake` | west `maze` | sun symbol, moon symbol, magic stick, flames of regret | the place `water hole` (key of water, sword of ice and fire) |
| `final boss room` | — | key of fire, key of water, key of earth, key of wind, armor, sword of ice and fire | the end of the game |

![The map of dungeon.pl](img/dungeon-map.svg)

### A walkthrough

One route that finishes the game. `look` after any step tells you where you are; the
inventory grows and nothing is ever dropped on this path.

```
run prolog dungeon
start.                               then  yes   and the riddle's answer   himself
east                                 forest
east                                 village
enter guild     pick all   exit      warriors
enter house     pick egyptian sword  exit
west            forest
west            dungeon
north           forest of giants     needs warriors
pick all        south                phoenix egg, key of earth
east            forest
south           temple               needs egyptian sword
enter treasure room   pick egyptian treasure   exit
north           forest
give wise man egyptian treasure      the lantern of truth
east            village
north           maze                 needs lantern of truth
pick flower of life   south
south           mage place
give mage phoenix egg and flower of life    mage permission, magic stick
east            castle of drangleic  needs mage permission
pick armor      pick moon symbol
enter cave      pick key of wind   exit
west            mage place
north           village
east            mountain of despair
enter hut       pick all   exit      sword of souls, sun symbol
west            village
south           mage place
south           underworld           needs mage permission, sword of souls
pick key of fire
enter reaper room   pick flames of regret   exit
north           mage place
north           village
north           maze
east            lake                 needs sun symbol, moon symbol, magic stick, flames of regret
enter water hole   pick all   exit   key of water, sword of ice and fire
west            maze
west            forest of giants
south           dungeon
south           final boss room      beats the boss; the game ends
```

`quit` leaves the game at any point; `halt.` leaves Prolog.

---

## How it works

### The world is clauses

The map is data: `connected/2` (the paths, each listed from both sides), `hasPlace/2` (the
places inside a location), `hasChar/2` (who waits where), `hasObject/2` (what lies where),
`require/2` (what a location asks before it lets you in, with the catch-all `require(_,[])`
that lets all the rest pass), `charRequire/2`, `charGive/2` and `charSpeech/2` (the two
people), `description/1` (what `look` prints) and `txt/2` (the numbered text lines).

Everything that *changes* is asserted: `currentLocation/1`, `hasObject/2`, `inventory/1`,
`finished/1`, `beaten/1`, `charSpeech/2`. A move is a `retract` and an `asserta` of
`currentLocation/1`; a pick moves an object out of `hasObject/2` and into `inventory/1`; a
gate is `subset(Required, inventory)` — what you still need is listed when it fails. So the
game's whole state is the clause database, which GordonProlog keeps in its 64 KB REU file
`prolog.db` rather than in RAM.

### The parser is the grammar

`procSentence/1` reads a line and runs `sentence//2` over it. The parse builds a list —
`[Verb, Arg]`, or `[Pred]` — and `C =.. P` turns that list into the goal Prolog then calls:
`move(north)`, `pick("key of earth")`, `give(("mage", ["flower of life", "phoenix egg"]))`.
`execute_command/1` is one clause per term, so dispatch is unification.

The vocabulary is the grammar too: `verb//2` names the verbs (`go`, `move`, `talk to`, `ask`,
`give`, `enter`, `go into`, `pick`, `drop`), `pred//1` the single-word commands, `noun//2` the
people, places and objects — the mage's two objects are alternatives of their own — and
`object//1` the fifteen things that can be picked or dropped. `words//1` splits the line on
space, `.` `,` `?` `!`, `letters//1` collects a word's characters, and `mk/2` turns them into
a string — in GordonProlog a `"..."` string is a list of screen codes, built here with
`=..[[]|Codes]` from `code/2`'s `a`–`z` table.

### A line of input, written out

`readln/1` is not a built-in here. `rdl/2` collects the keys `get_char/1` gives — newest
first, so `del` can drop the last one and `put_char(del)` rubs it off the screen — and returns
them as a character list; `words//1` then splits it.

### The text

`txt/2` holds every text as numbered lines, because a string holds at most 63 characters: the
guardian's welcome is eight `txt(15, ...)` lines. `say/1` prints each line of one number (the
`fail` in its first clause drives the backtracking into the next, and its last, catch-all
clause succeeds) and `writeNarrative/1` tells a boss's story once by asserting `beaten(B)`.

### The built-ins the port supplies

`delete/3`, `subset/2`, `subtract/3` — the three the game's picks, drops, gives and gates
use — and `repeat/0`, which `gameLoop` leans on.

---

## Limits

- **Input is lower case.** `code/2`'s table is `a`–`z`, so an upper-case letter in a word
  fails the parse and the line is refused like any other it cannot read.
- **The grammar is closed.** There is no general English parser behind it: the words in the
  table above are the words the file knows, and everything else is `warrior, are you trying
  to say something ?`.
- **The guardian's `yes` must be the whole line**, while the riddle takes its answer from
  the first word.
- **The mage's two objects are one sentence** — `give mage phoenix egg and flower of life`,
  or the two in the other order.
- **Nothing to save.** The state is asserted clauses in the database; `load(dungeon).` starts
  a new game, and `quit` only leaves the one you are in.
- **Prolog's own limits apply**: a string 63 characters, a clause 127, and every asserted
  clause — the game's whole state — takes its room in the 64 KB clause database, which is
  compacted when it fills.
- **One screen, one font.** The game is the interpreter's own session, in `prolog.fnt`.

---

## See also

- [prolog.md](prolog.md) — the interpreter the game is written for and runs in
- `quick-start.md` — `run prolog dungeon` among the shell's commands
- [reufs.md](reufs.md) — `dungeon.pl` in the image, and how to copy it to the host
- [../NOTICE](../NOTICE) — the MIT licence of the original
- upstream: [bennaaym/adventure-game-prolog](https://github.com/bennaaym/adventure-game-prolog)
