# GordonProlog

> **GordonProlog v1.0** -- an interpreter for the Edinburgh dialect of Prolog,
> running as a task on GordonOS.

![GordonProlog running the lists sample: quicksort, merge sort, flatten](img/prolog.png)

*`run prolog lists`: the sample program loaded, then quicksort, merge sort and three
more queries answered.*

GordonProlog is the crowning achievement of GordonOS: a real Prolog system, the
language of the AI textbooks and of a generation of expert systems, running on
a 1 MHz 6502 with 64 KB of RAM. It reads clauses and queries at a `?- ` prompt
and answers each query the way the textbooks do, with unification,
backtracking and cut, a garbage collector, grammar rules,
`findall`/`bagof`/`setof`, 32-bit arithmetic, keyboard input, and programs
saved and loaded as text. It is a serious programming language, written from
scratch for the machine, and the OS now offers it beside BASIC.

It could only exist on this OS:

- **Overlays.** The interpreter is far bigger than the memory a task gets. Its
  resident core (the solver, unification, the heap and the built-in dispatch)
  stays in memory, and 15 KB of colder code (the reader, the writer, the
  database's record compiler and its compaction, the sorting and term
  built-ins, the garbage collector, the files, the start-up and the grammar
  translator) is ten overlay pieces taking turns in one 2 KB window, loaded by
  the OS's `overlay.lib` when they are needed. A query line changes the window
  at most twice, and nothing changes it once per inference, so the whole
  system runs in 112 of the 115 pages the OS shares among its tasks, at the
  speed of its resident core.
- **The REU.** Clauses are compiled into compact records in `prolog.db`, a
  64 KB file in the REU filesystem, and fetched only when a call could match
  them. A program holds thousands of clauses where the C64's own memory would
  hold a few hundred.
- **Its own font.** A font installed while it runs, and five shifted keys, give
  the C64 the characters Prolog needs and the machine never had: `_`, `\`, `{`,
  `}` and `@`.
- **The loader.** It is an ordinary task: the loader makes room for it by
  swapping out the tasks that do not fit beside it, and brings them back when
  Prolog leaves.

This guide covers starting and leaving, the language, every built-in
predicate, grammar rules, files, the keyboard and font, and the memory each
part of a program can use.

## Contents

1. [Starting and leaving](#starting-and-leaving)
2. [A first session](#a-first-session)
3. [Queries and answers](#queries-and-answers)
4. [The language](#the-language)
5. [How standard it is](#how-standard-it-is)
6. [Built-in predicates](#built-in-predicates)
7. [Arithmetic](#arithmetic)
8. [Grammar rules](#grammar-rules)
9. [Programs in files](#programs-in-files)
10. [The keyboard and the font](#the-keyboard-and-the-font)
11. [Memory and limits](#memory-and-limits)
12. [Error messages](#error-messages)
13. [What is not supported](#what-is-not-supported)

## Starting and leaving

```
run prolog            start with an empty database
run prolog family     start, and load family.pl
```

The screen shows `GordonProlog v1.0` and the `?- ` prompt. `halt.` leaves. If
the database has changed since the last `save` or `load`, the first `halt.`
prints `? unsaved changes: halt again to leave`, and a second `halt.` leaves.
`halt` inside a query (`write(bye), nl, halt.`) leaves the same way.

Prolog needs two files in the REU filesystem besides its own program:

- `prolog.ovl`, the interpreter's overlays (the build seeds it);
- `prolog.db`, the clause database: 65,280 bytes, created the first time
  Prolog runs and emptied at every start. If the filesystem has no room for
  it, Prolog prints `? no room for prolog.db` and leaves.

The database is not kept between sessions: `save` a program to keep it, and
`load` it the next time.

## A first session

```
?- assert(parent(tom, bob)).
true.
?- assert(parent(bob, ann)).
true.
?- assert((grandparent(X, Z) :- parent(X, Y), parent(Y, Z))).
true.
?- grandparent(tom, Who).
Who = ann.
?- parent(X, Y).
X = tom, Y = bob ;
X = bob, Y = ann.
?- save(family2).
true.
?- halt.
```

The sample programs are a quicker start: `load(family).`, then the queries the
file's first lines suggest.

## Queries and answers

Everything typed at the prompt is a query, a fact included: `parent(tom, bob).`
asks whether it is true. A clause enters the database with `assert/1` (a rule
needs its own parentheses: `assert((H :- B))`), or from a file with `consult/1`
or `load/1`.

An answer is one line:

- the bindings of the query's variables, `Name = Value` joined by `, `, in
  `writeq` form, ended by `.`;
- `true.` when the query succeeds with no variable to show;
- `false.` when it has no solution.

An unbound variable in an answer is written `_A`, `_B`, ...

**More solutions.** While choice points are left, Prolog waits after an
answer. `;`, `n` or SPACE prints ` ;` and the next solution; any other key ends
the query with `.`. When the last solution has been shown, the next request
answers `false.`

**Long queries.** A query or clause that does not end on its line goes on to
the next: the prompt changes to `|: ` until the full stop. RUN/STOP at either
prompt throws away what was typed and gives a new prompt.

**Errors** print on their own line as `? message` (see
[Error messages](#error-messages)), and the prompt comes back. The database is
as it was before the query.

## The language

### Terms

| Term | Written | Examples |
|---|---|---|
| atom | a lowercase letter, then letters, digits or `_`; any text in single quotes; a run of symbol characters; `[]`, `{}`, `!`, `;` | `tom`, `'Hello world'`, `=..`, `[]` |
| variable | an uppercase letter or `_`, then letters, digits or `_` | `X`, `Who`, `_Tail`, `_` |
| integer | decimal digits, with `-` for a negative | `42`, `-7`, `100000` |
| compound | an atom, then arguments in parentheses | `parent(tom, bob)`, `f(X, g(Y))` |
| list | elements in brackets, `\|` before the tail | `[a, b, c]`, `[H \| T]`, `[]` |
| braces | a term in braces: the compound `'{}'(T)` | `{X > 0}` |

A quote inside a quoted atom is written twice: `'it''s'`. Each `_` is a
variable of its own. The symbol characters are `+ - * / \ < > = : . ^ @`.
How to type `_`, `\`, `|`, `[ ]`, `{ }`, `@` and `^` on the C64 is in
[the keyboard and the font](#the-keyboard-and-the-font).

### Clauses and comments

A clause is a fact (`likes(mary, wine).`) or a rule
(`happy(X) :- likes(X, wine).`) and ends with a full stop followed by a space,
a `%` or the end of the line. `%` starts a comment that runs to the end of the
line. A grammar rule is written `Head --> Body.` (see
[Grammar rules](#grammar-rules)).

### Operators

The operator table is fixed (there is no `op/3`):

| Operators | Type | Priority |
|---|---|---:|
| `:-` `-->` | xfx | 1200 |
| `;` | xfy | 1100 |
| `->` | xfy | 1050 |
| `,` | xfy | 1000 |
| `\+` | fy | 900 |
| `=` `\=` `==` `\==` `@<` `@>` `@=<` `@>=` `is` `<` `>` `=<` `>=` `=:=` `=\=` `=..` | xfx | 700 |
| `+` `-` | yfx | 500 |
| `*` `/` `//` `mod` | yfx | 400 |
| `-` (prefix) | fy | 200 |
| `^` | xfy | 200 |

An operator can always be written as an ordinary functor: `'+'(1, 2)` is
`1 + 2`. An operator's name used as an atom is written in quotes.

### The standard order of terms

`compare/3`, `==`, the `@` comparisons and the sorts order terms this way:
variables < numbers < atoms < compound terms. Numbers compare by value, atoms
by their names in ASCII order, and compound terms by arity, then name, then
each argument from the left.

## How standard it is

GordonProlog follows the Edinburgh (DEC-10) Prolog of the textbooks, *Programming
in Prolog* (Clocksin and Mellish) among them, and the ISO standard's syntax for
what it has. A program that keeps to the syntax and predicates in this guide,
and to integers, runs here and on SWI-Prolog with the same answers, except
where the table below says otherwise.

### What of Edinburgh Prolog is here

| Area | Supported |
|---|---|
| syntax | all of the term and clause syntax except strings, block comments and `0'c` (below) |
| operators | the standard table, `@<` `@>` `@=<` `@>=` included; no `op/3` |
| control | `,` `;` `->` `\+` `!` `call/1` `once/1` `not/1` `true` `fail` `halt` |
| terms | the type tests, `functor/3`, `arg/3`, `=../2`, `copy_term/2`, `term_variables/2`, `==`, `compare/3` |
| arithmetic | `is/2` and the six comparisons over 32-bit integers |
| database | `assert/1`, `asserta/1`, `assertz/1`, `retract/1`, `retractall/1`, `abolish/1`, `clause/2` |
| all solutions | `findall/3`, `bagof/3`, `setof/3`, `^` |
| lists | `append/3`, `member/2`, `length/2`, `reverse/2`, `nth0/3`, `nth1/3`, `last/2`, `select/3`, `sort/2`, `msort/2`, `keysort/2`, `sum_list/2`, `max_list/2`, `between/3` |
| grammar rules | `-->` with `{}`, `!`, `\+`, `;`, `->`, `phrase/2`, `phrase/3` |
| input and output | `read/1`, `get_char/1`, `put_char/1`, `write/1`, `writeq/1`, `print/1`, `nl/0`, `tab/1` |
| files | `consult/1`, `load/1`, `save/1`, `listing/0,1` |

Edinburgh built-ins that are **not** here: `name/2`, `atom_chars/2`,
`atom_codes/2`, `atom_length/2`, `char_code/2`, `number_codes/2`, `op/3`, the
DEC-10 character and file I/O (`get0/1`, `put/1`, `see/1`, `tell/1`), and
`assert` with clause references.

### Supported syntax

- facts, rules (`:-`) and grammar rules (`-->`), each ended by a full stop;
- atoms: bare (`tom`), quoted (`'Hello world'`, a quote doubled inside),
  symbolic (`=..`, `\==`) and the solo atoms `[]`, `{}`, `!`, `;` and `,`;
- variables, `_` included, each `_` a new variable;
- decimal integers, a `-` directly before the digits making a negative number;
- compound terms in functional form (`f(a, b)`) and with the operators of the
  table above, prefix and infix, with parentheses to group;
- lists (`[a, b]`, `[H|T]`, `[]`) and curly terms (`{a, b}` is `'{}'((a, b))`);
- `%` comments to the end of the line;
- the operator priorities and types of standard Prolog for every operator it
  has.

### Differences from standard Prolog

| Standard Prolog | Here |
|---|---|
| block comments `/* ... */` | not read: use `%` |
| double-quoted strings `"abc"` | not read: use a list of atoms or a quoted atom |
| character codes `0'a`, numbers in other bases (`0x1F`) | not read |
| escapes in quoted atoms (`'\n'`) | not read: a quoted atom holds its characters as typed; use `nl` for a new line |
| directives in a file (`:- initialization(main).`) | not read: a file holds clauses only; run the goal at the prompt after `load` |
| `op/3`, user-defined operators | the operator table is fixed |
| floating-point numbers; `/` gives a float | integers only: `/` is integer division, like `//` |
| unbounded integers | 32-bit integers that wrap around |
| streams (`open/4`, `read_term/3`), `format/2`, `get_char/2` | the keyboard and the screen only: `read/1`, `get_char/1`, `put_char/1`, `write/1`, `writeq/1`, `nl/0`, `tab/1` |
| `get_char/1` reads a line-buffered, echoed input stream | `get_char/1` reads one key as it is pressed, without echo; RETURN is `end_of_line` |
| `catch/3`, `throw/1` | an error ends the query and prints its message |
| redefining a predicate | a library predicate is replaced by the first clause a program gives it; a clause for any other built-in's name and arity is stored but never runs: the built-in does |
| `consult/1` adds clauses | `consult/1` and `load/1` replace the clauses of each predicate the file defines (SWI-Prolog's reconsult) |
| a clause of any length | 127 characters, over as many lines as needed |
| `@`, `_`, `\`, `{`, `}` and `\|` on their own keys | typed with SHIFT (see [the keyboard and the font](#the-keyboard-and-the-font)) |

`not/1` is accepted as another name for `\+`, and `print/1` is `writeq/1`.
Unbound variables in answers are written `_A`, `_B`, ... where SWI-Prolog writes
`_123`.

## Built-in predicates

`Name/N` is a predicate's name and its number of arguments. Those marked
*library* are written in Prolog and loaded at start: a program that defines a
predicate of the same name and arity replaces the library's.

### Control

| Predicate | What it does |
|---|---|
| `true` | succeeds |
| `fail` | fails |
| `!` | cut: commits to the clause and to the choices made in it so far |
| `G1, G2` | conjunction |
| `G1 ; G2` | disjunction |
| `Cond -> Then ; Else` | if-then-else: commits to `Cond`'s first solution |
| `Cond -> Then` | if-then: fails when `Cond` fails |
| `\+ G`, `not(G)` | succeeds when `G` has no solution; binds nothing |
| `call(G)` | runs `G`; a cut inside `G` is local to it |
| `once(G)` | `G`'s first solution only |
| `halt` | leaves Prolog (asks first if the database is unsaved) |

### Unification and comparison

| Predicate | What it does |
|---|---|
| `X = Y` | unifies `X` and `Y` |
| `X \= Y` | succeeds when `X` and `Y` do not unify; binds nothing |
| `X == Y`, `X \== Y` | identical, not identical (no binding) |
| `X @< Y`, `X @> Y`, `X @=< Y`, `X @>= Y` | the standard order of terms |
| `compare(Order, X, Y)` | `Order` is `<`, `=` or `>` by the standard order |

### Type tests

| Predicate | Succeeds when its argument is |
|---|---|
| `var(X)`, `nonvar(X)` | an unbound variable; anything else |
| `atom(X)` | an atom (`[]` included) |
| `integer(X)`, `number(X)` | an integer |
| `atomic(X)` | an atom or an integer |
| `compound(X)` | a compound term (a non-empty list included) |
| `callable(X)` | an atom or a compound term |
| `is_list(X)` | a proper list, ending in `[]` |

### Building and taking apart terms

| Predicate | What it does |
|---|---|
| `functor(T, Name, Arity)` | `T`'s name and arity, or `T` built from them with fresh arguments |
| `arg(N, T, A)` | `A` is `T`'s `N`th argument |
| `T =.. List` | `f(a, b) =.. [f, a, b]`, both ways |
| `copy_term(T, C)` | `C` is `T` with fresh variables (shared ones stay shared) |
| `term_variables(T, Vs)` | `Vs` lists `T`'s variables, left to right, each once |

### Lists

| Predicate | What it does |
|---|---|
| `length(L, N)` | `N` is `L`'s length; with `N` given, makes a list of `N` fresh variables (*library*) |
| `append(A, B, C)` | `C` is `A` followed by `B`; any of them can be unknown (*library*) |
| `member(X, L)` | `X` is an element of `L`, each in turn (*library*) |
| `reverse(L, R)` | `R` is `L` reversed (*library*) |
| `nth0(I, L, E)`, `nth1(I, L, E)` | `E` is `L`'s element at `I`, counting from 0 or 1; `I` must be given (*library*) |
| `last(L, X)` | `X` is `L`'s last element (*library*) |
| `select(X, L, R)` | `R` is `L` without one occurrence of `X`, each in turn (*library*) |
| `sum_list(L, S)`, `max_list(L, M)` | the sum and the largest of a list of integers (*library*) |
| `sort(L, S)` | `S` is `L` in the standard order, duplicates removed |
| `msort(L, S)` | `S` is `L` in the standard order, duplicates kept |
| `keysort(L, S)` | sorts `Key-Value` pairs by key, keeping equal keys in order |
| `between(Lo, Hi, X)` | `X` from `Lo` to `Hi` in turn, or a test when `X` is given (*library*) |

### All the solutions

| Predicate | What it does |
|---|---|
| `findall(T, G, L)` | `L` lists `T` for every solution of `G` (`[]` when none) |
| `bagof(T, G, L)` | like `findall`, once for each binding of `G`'s free variables; fails when there is no solution; `V^G` collects over `V` too (*library*) |
| `setof(T, G, S)` | `bagof`, then sorted without duplicates (*library*) |

### The database

| Predicate | What it does |
|---|---|
| `assert(C)`, `assertz(C)` | adds clause `C` after the predicate's clauses |
| `asserta(C)` | adds clause `C` before them |
| `retract(C)` | removes the first clause that unifies with `C` (a fact for `retract(Head)`); on backtracking, the next |
| `retractall(Head)` | removes every clause whose head unifies with `Head`; always succeeds (*library*) |
| `abolish(Name/Arity)` | removes the predicate and all its clauses |
| `clause(Head, Body)` | a stored clause: `Body` is `true` for a fact; each in turn |

A clause is copied when it is asserted: binding a variable afterwards does not
change the stored clause.

### Input and output

| Predicate | What it does |
|---|---|
| `read(X)` | reads a term typed at a `\|: ` prompt, ended by a full stop (over several lines if needed); RUN/STOP gives `end_of_file` |
| `get_char(C)` | waits for one key, without echoing it: a letter, digit or symbol is a one-character atom (`a`, `'1'`); RETURN gives `end_of_line`, RUN/STOP `end_of_file`; the cursor keys, DEL, HOME and INST are passed over |
| `put_char(C)` | prints the one-character atom `C` |
| `write(T)` | prints `T`, atoms without quotes |
| `writeq(T)`, `print(T)` | prints `T` so that it reads back (quotes where needed) |
| `nl` | a new line |
| `tab(N)` | `N` spaces |

The variables of a term `read/1` reads are new: a name it shares with the query
is a different variable. A term that does not read ends the query with
`? syntax error, line 1`.

```
?- write('Your name? '), read(N), write(hello(N)), nl.
Your name?
|: bob.
hello(bob)
N = bob.
?- write('Press a key'), nl, get_char(C).
Press a key
C = x.
```

A small interactive program:

```
menu :- write('1 = add, 2 = quit: '), get_char(C), nl, choose(C).
choose('1') :- write('two numbers? '), read(A), read(B), S is A + B,
    write(S), nl, menu.
choose('2').
```

### Files

| Predicate | What it does |
|---|---|
| `consult(Name)`, `load(Name)` | reads `Name.pl` (see [Programs in files](#programs-in-files)) |
| `save(Name)` | writes your clauses to `Name.pl` |
| `listing` | prints every clause of yours |
| `listing(Name)`, `listing(Name/Arity)` | prints one predicate's clauses |

### Grammar rules and the system

| Predicate | What it does |
|---|---|
| `phrase(G, L)` | grammar rule `G` parses all of list `L` (*library*) |
| `phrase(G, L, Rest)` | `G` parses the start of `L`, leaving `Rest` (*library*) |
| `succ(X, Y)` | `Y` is `X + 1`, for integers 0 and up, either way |
| `garbage_collect` | runs the garbage collector now |
| `gc_stats(N, Live, Freed)` | the collections so far, and the cells the last one kept and freed |

## Arithmetic

`X is Expr` evaluates `Expr` and unifies the result with `X`. Every number is
a **32-bit signed integer** (-2,147,483,648 to 2,147,483,647); a result
outside that range **wraps around**.

| In an expression | Gives |
|---|---|
| `A + B`, `A - B`, `A * B`, `-A` | sum, difference, product, negation |
| `A / B`, `A // B` | integer division, rounded toward zero |
| `A mod B` | remainder, with the sign of `B` |
| `abs(A)`, `sign(A)` | absolute value; -1, 0 or 1 |

| Comparison | Succeeds when |
|---|---|
| `A =:= B`, `A =\= B` | the values are equal, not equal |
| `A < B`, `A > B`, `A =< B`, `A >= B` | the values compare so |

Both sides of a comparison are evaluated. An unbound variable or an atom in an
expression is `? bad argument`; a division by zero is `? division by zero`.

```
?- X is 2 + 3 * 4.
X = 14.
?- X is -7 // 2, Y is -7 mod 2.
X = -3, Y = 1.
?- X is 100000 * 100000.
X = 1410065408.
```

## Grammar rules

A clause written `Head --> Body` is a grammar rule (a DCG). It is stored as an
ordinary clause with two more arguments: the list to parse and the list left
over. `listing` shows the clause each rule became.

| In a body | Means |
|---|---|
| `[a, b]` | the terminals `a` then `b` |
| `[]` | nothing |
| `name`, `name(Args)` | another grammar rule |
| `{ Goal }` | runs the Prolog goal; consumes nothing |
| `!` | cut |
| `\+ Body` | succeeds when `Body` does not parse here; consumes nothing |
| `A, B` / `A ; B` / `A -> B` | sequence, alternative, if-then |
| a variable | the grammar rule it is bound to, through `phrase/3` |

```
sentence --> noun, verb.
noun --> [cat].
noun --> [dog].
verb --> [runs].
digits([D|T]) --> digit(D), digits(T).
digits([D]) --> digit(D).
digit(D) --> [D], { integer(D), D >= 0, D =< 9 }.
```

```
?- phrase(sentence, [cat, runs]).
true.
?- findall(S, phrase(sentence, S), L).
L = [[cat,runs],[dog,runs]].
?- phrase(digits(Ds), [4,5,x], R).
Ds = [4,5], R = [x].
?- listing(noun).
noun(_A,_B):-_A=[cat|_B].
noun(_A,_B):-_A=[dog|_B].
true.
```

## Programs in files

A program is a text file with the extension `.pl`, one or more clauses, `%`
comments and blank lines. A clause can go over several lines (up to 127
characters in all, leading spaces not counted); two clauses can share a line.

| Predicate | What it does |
|---|---|
| `consult(Name)`, `load(Name)` | read `Name.pl`; its clauses **replace** the clauses of each predicate the file defines, so loading a file twice does not double them; other predicates stay |
| `save(Name)` | write every clause you defined (not the library's) to `Name.pl`, replacing the file |
| `run prolog Name` | start Prolog and load `Name.pl` |

A name has at most 8 characters; `.pl` is added. A clause that does not read
stops the load with `? syntax error, line N`, keeping the clauses before it.

A file can be written with `edit` and read with `type`; run `setfont prolog`
first (see [the keyboard and the font](#the-keyboard-and-the-font)). Files are
stored in screen codes, each line ended by CR and NUL, as `edit` writes them.

### The sample programs

| File | What it shows | Try |
|---|---|---|
| `family.pl` | a family tree and its relations | `grandparent(tom, X).` `ancestor(X, jim).` `sibling(ann, S).` |
| `hanoi.pl` | the towers of Hanoi, each move written out | `hanoi(3).` |
| `lists.pl` | list predicates written out, quicksort, merge sort, flatten | `qsort([3,1,2], S).` `merge_sort([5,3,8,1,9,2], S).` `flat([a,[b,[c]]], F).` |
| `maths.pl` | factorial, Fibonacci, greatest common divisor, primes | `fact(12, F).` `fib(20, F).` `gcd(1071, 462, G).` `primes(30, P).` |
| `queens.pl` | N queens on an N x N board | `queens(4, Qs).` |

The samples are read-only: `save` a changed copy under another name.

## The keyboard and the font

### Typing Prolog's characters

A C64 keyboard has no key for several characters Prolog needs. GordonProlog
puts each one on a **shifted key**: hold SHIFT and press the key in the second
column. All of them are on the right-hand side of the keyboard, around the
RETURN key.

| To type | Hold SHIFT and press | Where the key is | Screen code |
|---|---|---|---|
| `_` (anonymous variable, `_Name`) | `-` | top row, right of `+` | `$60` |
| `\|` (list tail, `[H\|T]`) | `+` | top row, right of `0` | `$5D` |
| `@` (in `@<`, `@>`, `@=<`, `@>=`) | `@` | second row, right of `P` | `$DE` |
| `{` | `*` | second row, right of `@` | `$74` |
| `}` | up-arrow | second row, right of `*` | `$6A` |
| `[` | `:` | the RETURN row, right of `L` | `$1B` |
| `]` | `;` | the RETURN row, right of `:` | `$1D` |
| `\` (in `\+`, `\=`, `\==`, `=\=`) | `=` | the RETURN row, right of `;` | `$A0` |

`^` needs no SHIFT: it is the up-arrow key itself (screen code `$1E`), shown as
the C64's up arrow. The `@` key without SHIFT types the C64's `@` code, `$00`,
which also ends a string, so Prolog takes `@` from SHIFT + `@` only.

The keys work in every task, because the kernel's key table maps them. In
other tasks they type these screen codes too: SHIFT + `*` no longer types `*`,
and SHIFT + up-arrow no longer types the up arrow.

### The font

`_`, `\`, `{`, `}` and `@` have no glyph in the OS font, `gordon.fnt`.
GordonProlog draws them with its own font, `prolog.fnt`: `gordon.fnt` with
these five glyphs added, at codes where `gordon.fnt` only repeats a glyph it
has elsewhere. `|`, `[`, `]` and `^` are in both fonts.

| Code | `prolog.fnt` | `gordon.fnt` |
|---|---|---|
| `$60` | `_` | a blank |
| `$A0` | `\` | a solid block |
| `$74` | `{` | a C64 graphic character (the one at `$65`) |
| `$6A` | `}` | a C64 graphic character (the one at `$67`) |
| `$DE` | `@` | a C64 graphic character (the one at `$66`) |

- **While Prolog runs**, it installs `prolog.fnt` machine-wide, and puts it
  back at each prompt if another task changed the font. Other tasks look the
  same, unless they print one of the five codes.
- **When Prolog leaves** with `halt.`, the font that was set before it started
  comes back.
- **To read or edit a `.pl` file** with `type` or `edit`, run `setfont prolog`
  first, and `setfont gordon` afterwards. The keys above type the same
  characters in `edit`, which stores them as typed, so a program written in it
  loads as written.
- **If Prolog is killed** instead of halted, `prolog.fnt` stays set.
  `setfont gordon` puts the OS font back. So does the next Prolog session when
  it leaves, or a reboot.

Files are stored in screen codes, so a `.pl` file prepared on another computer
needs these codes for the characters in the table; the sample programs are
converted when the REU image is built.

## Memory and limits

### Where a program lives

| Part | Where | Room |
|---|---|---|
| your clauses | `prolog.db`, a file in the REU | 65,280 bytes: 1,500 facts and 400 rules together fit, with room to spare |
| the terms a query builds | the heap, in C64 memory | 3,328 cells (2 bytes each) |
| predicate names | the predicate table | 120 predicates, 95 of them yours (the library holds the rest) |
| atom names | the atom table | 255 atoms, 147 of them yours, and 1,280 bytes of names, 1,157 of them yours |

**Clauses** are stored once, compactly, in `prolog.db`. A call reads a clause
into the heap only when its first argument could match, so a database of
thousands of facts costs a query nothing until it is used. When the file is
full, Prolog compacts it, reclaiming the space of retracted clauses, and tries
again; if it is still full, `assert` reports `? database full`.

**The heap** holds what one query builds: its terms, the lists it makes, the
clauses it is running. Everything on it is freed when the query ends, and the
garbage collector frees what a running query no longer uses. A query runs out
of heap (`? out of memory`) only when it keeps more alive at once than the heap
holds, for example a list of more than about 640 elements.

**Atoms** are never freed during a session: every distinct name typed or read
(atoms and functor names alike) takes an entry and its bytes. A program with
many distinct names (a database of people, words or places) meets this limit
first; using numbers or compound terms instead of new atoms saves entries.

### Every limit

| What | Room | When it is passed |
|---|---|---|
| clause database | 65,280 bytes; compacted when full | `? database full` |
| heap, for one query | 3,328 cells: a list of about 640 elements | `? out of memory` |
| user predicates | 95 (120 records, the library's 25 included) | `? predicate table full` |
| atoms | 147 of your own (255 in all) | `? atom table full` |
| atom names | 1,157 bytes of your own (1,280 in all) | `? atom table full` |
| recursion that is not a tail call | 128 levels (environment frames) | `? stack full` |
| open choice points | 32 | `? stack full` |
| bindings a query makes (each is undone on backtracking) | 256 entries | `? trail full` |
| variables in one asserted clause or copied term | 32 | `? too many variables` |
| named variables in one query or clause | 24 | `? too many variables` |
| variables in `term_variables/2` | 64 | `? too many variables` |
| nesting of an arithmetic expression | 32 levels | `? term too deep` |
| elements in `sort`, `msort`, `keysort`, `=..` | 255 | `? bad argument` |
| one query or clause | 127 characters | `? syntax error` |
| a program's name | 8 characters | `? bad file name` |
| integers | 32 bits, signed | wraps around |

A recursion that is a tail call (the recursive call last in its clause, with
no choice point left) runs in constant space, so loops written that way are
not limited by the stack. `between/3` with `fail` makes a loop that keeps
nothing between steps:

```
?- between(1, 5, X), write(X), nl, fail.
```

After an error the prompt comes back and the session goes on.

### How the machine is shared

Prolog takes 112 of the 115 pages (256 bytes each) of GordonOS's shared memory
pool while it runs: 47 for its code (8 of them a window its overlays take
turns in), 18 for the three libraries it uses (screen input, overlays, file
writing) and 47 for its own memory in three blocks (the heap and its
collector's bitmap, the atom table, the trail and the choice stack; the
predicate table; the environment stack). The clause
database is in the REU, outside the pool. Tasks that do not fit in the 3 pages
left are swapped out while Prolog runs, as for any large task, and restored when
it leaves.

### How fast

Measured, not guessed: `tests/py65/prolog_bench.py` runs the benchmark corpus
(`tests/prolog/bench/`) through the built task under py65 and counts the
cycles of each query. At 1 MHz -- 985,248 cycles a second on a PAL C64 -- the
cycles give the seconds. The cycle count is the interpreter's own
instructions; the kernel calls the harness serves in Python are not charged,
so the times are a lower bound.

| Benchmark | Query | Cycles | Time at 1 MHz | LIPS |
|---|---|---:|---:|---:|
| `nrev` | `nrev_bench(30)` | 10,156,601 | 10.3 s | 48 |
| `nrev` | `nrev_bench(100)` | 117,824,782 | 119.6 s | 43 |
| `queens` | `queens_count(4, K)` | 4,960,764 | 5.0 s | -- |
| `queens` | `queens_count(6, K)` | 177,583,165 | 180.2 s | -- |
| `fib` | `fib(12, F)` | 12,116,710 | 12.3 s | 38 |
| `fib` | `trib(20, F)` | 473,932 | 0.5 s | -- |
| `fam100` | `desc_count(a00, N)` | 2,302,156 | 2.3 s | -- |
| `fam100` | `ancestor(a00, a25)` | 1,782,024 | 1.8 s | -- |

**LIPS** is logical inferences a second, from the benchmark's own call count:
`nrev_bench(n)` is `n(n+1)/2 + n + 1` calls and `fib(n)` is `2*fib(n+1)-1`. The
query's setup (`findall` over `between/3`, the `length` check) is inside the
measured time, so the figure is a lower bound as well. Read it as **about 40 to
50 logical inferences a second**: a few hundred thousand 6502 cycles per
inference, which is what an interpreter written to fit a 16 KB block of RAM
costs.

Two of the limits bound the benchmarks the same way they bound a program: the
environment stack makes `nrev_bench(300)` `? stack full` (300 nested frames
against 128), and the 256-entry trail makes `fib(13)` `? trail full` (the trail
records the bindings a query makes -- 220 entries for `fib(12)`), which is why
the fourth benchmark uses the tail-recursive `trib/2` for `fib(20)`.

## Error messages

| Message | Meaning |
|---|---|
| `? syntax error, line N` | the clause or query does not read (in a file, the line it starts on) |
| `? unknown predicate Name/N` | a goal calls a predicate that was never defined |
| `? not callable` | a goal is a number or an unbound variable |
| `? bad argument` | a built-in got an argument of the wrong kind, or a list longer than 255 |
| `? division by zero` | `/`, `//` or `mod` by zero |
| `? out of memory` | the query keeps more alive than the heap holds |
| `? stack full` | recursion or choice points past the stacks |
| `? trail full` | too many bindings to undo |
| `? term too deep` | an expression or a term nested past the work lists |
| `? too many variables` | a clause or a copied term with too many variables |
| `? atom table full` | no room for another atom or its name |
| `? predicate table full` | no room for another predicate |
| `? database full` | `prolog.db` is full of live clauses |
| `? no such file` | `load`, `consult` or `run prolog` found no `Name.pl` |
| `? bad file name` | a name longer than 8 characters |
| `? file is read-only` | `save` to a read-only file (a sample) |
| `? disk full` | the REU filesystem has no room for the file |
| `? unsaved changes: halt again to leave` | the first `halt` since the database changed |
| `? overlay failed` | `prolog.ovl` is missing or damaged |
| `? no room for prolog.db` | at start: the REU filesystem cannot hold the database |

A predicate whose clauses were all retracted fails, without an error.

## What is not supported

- floating-point numbers; integers are 32-bit and wrap around;
- `op/3`: the operator table is fixed;
- the ISO stream predicates (`open/4`, `read_term/3`, `get_char/2`): input is the
  keyboard and output the screen;
- `throw/1` and `catch/3`: an error ends the query;
- modules, tabling, constraints, `term_expansion`.
