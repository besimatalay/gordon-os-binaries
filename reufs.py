#!/usr/bin/env python3
"""reufs.py -- read and write GordonOS's REU filesystem inside a REU image.

Why this exists: a file a task SAVES lives only in the REU image, and until now
nothing on the host could add one to an EXISTING image -- tools/build-reu.ps1
formats a fresh one, and tools/check-reu-fs.ps1 can pull a single file out. This
is the other half, and the library behind tools/reufs-gui.py.

The layout, taken from src/libs/filesys.asm and tools/build-reu.ps1 (both read
for this, not recalled -- Rule 9):

    bank 5, $9000   512 x 32-byte directory entries; slot 0 is the header
    bank 5, $D000   file data, addressed by a 24-bit offset RELATIVE to it:
                    image byte = offset + $5D000, so a bank wrap happens at
                    offsets ending $3000, not $0000

    entry  +0      flags; bit 7 = deleted, bit 6 = read-only
           +1..+16 name, space padded, SCREEN CODES, at most 11 used
           +17..  data offset, 24-bit
           +20..  size, 16-bit (so 65,535 bytes is the most one file can hold)
           +22..  untouched by the OS; zeroed here so the bytes are deterministic

    slot 0 +1      $A5 signature -- no signature means "not a filesystem"
           +17..  nextFreeOffset, 24-bit: data is appended here
           +20..  capacity, 24-bit

A name is stored in screen codes, not ASCII: `a`-`z` are $01-$1A and every other
character is its own byte (`0`-`9`, `.`, `_` and `A`-`Z` are unchanged). That is
exactly what `.encoding "screencode_mixed"` emits, so a name reads the same on
both sides -- and it is why `musedit.tsk` is stored as
`0d 15 13 05 04 09 14 2e 14 13 0b`.

What this mirrors from the OS (fsxSave and fsxDelete), so a host-side change
leaves an image the machine would have produced itself:

  * a name is 1-11 characters; an empty one is refused, and a longer one is CUT
    to fit with its extension kept -- `alongname.xxx` stores as `alongna.xxx`
    (see fit_name), so a host file transfers without renaming it by hand
  * a character the C64 keyboard cannot type is DROPPED, because the font has
    no glyph for it either: `Axel_F.mus` stores as `AxelF.mus` (see clean_name);
    so is `/` and `@`, which the kernel reads as a separator and as end-of-name
  * a live duplicate is refused -- delete the old one first, as `save` does
  * a zero-length file cannot exist: the OS reads size == 0 as an EMPTY SLOT,
    and its own save refuses size 0
  * the first slot whose two size bytes are both 0 is used. A TOMBSTONE is NOT
    reused: delete sets bit 7 and blanks the name but keeps the extent, so the
    space comes back only through `compact` on the machine
  * a READ-ONLY entry (flags bit 6) is refused by delete and by rename, as the
    machine's `del` and `rename` refuse it; replacing one needs `force`
  * data is appended at nextFreeOffset, which then advances by the size
  * the space check is nextFreeOffset + size <= capacity, exact fit allowed

Writes are atomic: the image is read, changed in memory, written to a sibling
temp file and renamed over the original, so a crash cannot leave a half-written
directory behind.

Cross-platform note, and the reason for the process scan below: Windows REFUSES
a write to an image the emulator has memory-mapped, but Linux and macOS let it
through -- the emulator then keeps the old inode and the two diverge silently,
which is worse than an error. So this refuses to CHANGE an image while a VICE
process is running, on every platform, unless forced. Reading is always allowed:
the image is mapped read-write, which is how a file is recovered from a run that
wrote it and left the machine wedged.

Usage:
    python tools/reufs.py ls
    python tools/reufs.py get musedit.tsk out.tsk
    python tools/reufs.py put build/gordon-os.prg --name test.prg
    python tools/reufs.py rm test.prg
    python tools/reufs.py export backup/
    python tools/reufs.py import backup/
    python tools/reufs.py selftest

`-i/--image` selects another image (the default is this repo's reu/REU.bin);
`--force` allows a change while VICE runs, for the case where the user knows
the emulator is idle.
"""

import argparse
import os
import subprocess
import sys
import tempfile

# --- the layout (bytes and offsets, all verified against the OS source) ------
REU_BANK = 5
REU_BANK_SIZE = 65536
DIR_BASE = REU_BANK * REU_BANK_SIZE + 0x9000     # 5 * 65536 + $9000 = 393216
DATA_BASE = REU_BANK * REU_BANK_SIZE + 0xD000    # 5 * 65536 + $D000 = 380928
ENTRY_SIZE = 32
SLOT_COUNT = 512                                 # slot 0 is the header
NAME_MAX = 11
NAME_FIELD = 16
SIGNATURE = 0xA5

# The characters a name can hold: everything a C64 keyboard can type, which is
# also everything the OS font draws. Taken from keyTable/keyTableShift in
# src/kernel/keyboard.inc and checked against charsets/gordon.fnt -- every code
# below has its own glyph, and no key produces any other printable code. A name
# is typed on the machine as often as it is typed here (`load` takes it, `dir`
# shows it), so a character with no key has no glyph either: `_` would be stored
# as screen code $5F, which the font draws as a checkerboard.
#  `@` is left out on purpose: the keyboard sends screen code $00 for it, and a
#  directory entry reads $00 as "no name" (space padded, and decode_name skips
#  it), so it cannot round-trip.
NAME_CHARS = (" !\"#$%&'()*+,-./0123456789:;<=>?"
              "ABCDEFGHIJKLMNOPQRSTUVWXYZ[]^"
              "abcdefghijklmnopqrstuvwxyz")
# ...minus two that are typeable but cannot be STORED, because reuCmpName
# (src/kernel/kernel.asm) gives them a meaning inside a name: `/` starts a path
# component and `$00` ends the name, so an entry holding either matches neither
# "a" nor "a/b" and could never be found again.
NAME_SEPARATORS = "/"

E_FLAGS = 0
E_NAME = 1
E_OFFSET = 17
E_SIZE = 20
H_OFFSET = 17
H_CAPACITY = 20
F_DELETED = 0x80                 # flags bit 7: tombstone
F_READONLY = 0x40                # flags bit 6: no delete/rename (the build's files; attrib +r)
F_HIDDEN = 0x20                  # flags bit 5: dir and BASIC's DIR leave it out (attrib +h)

MAX_FILE = 0xFFFF

# VICE's executable names, matched exactly after stripping a directory and .exe
VICE_PROGRAMS = {
    "x64", "x64sc", "x64dtv", "x64scpu", "x128", "xvic", "xplus4",
    "xcbm2", "xcbm5x0", "vsid", "vice",
}


class FsError(Exception):
    """A refused operation. `code` matches the kernel's kReuSave errors where
    one exists: 0 duplicate, 1 no space, 2 directory full, 3 name too long,
    4 empty name, 8 read-only."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


# --- names ------------------------------------------------------------------
#  The three NAME_CHARS whose screen code is not their ASCII byte (the SHIFT
#  keys produce the C64 glyph codes, as keyTableShift in src/kernel/keyboard.inc
#  says): `[` $1B, `]` $1D, `^` $1E.
GLYPH_SCREEN = {"[": 0x1B, "]": 0x1D, "^": 0x1E}
GLYPH_ASCII = {v: k for k, v in GLYPH_SCREEN.items()}


def encode_name(name):
    """The bytes the directory stores for `name` (screen codes, unterminated)."""
    out = bytearray()
    for ch in name:
        o = ord(ch)
        if not 0x20 <= o <= 0x7E:
            raise FsError("a name cannot hold %r -- the filesystem stores "
                          "screen codes, so use printable ASCII" % ch, 3)
        if ch in GLYPH_SCREEN:
            out.append(GLYPH_SCREEN[ch])
        else:
            out.append(o - 96 if 0x61 <= o <= 0x7A else o)
    return bytes(out)


def decode_name(raw):
    """Inverse of encode_name over a 16-byte field (space padding skipped)."""
    out = []
    for b in raw:
        if b in (0, 0x20):
            continue
        if b in GLYPH_ASCII:
            out.append(GLYPH_ASCII[b])
        else:
            out.append(chr(96 + b) if 1 <= b <= 26 else chr(b))
    return "".join(out)


def check_name(name):
    if not name:
        raise FsError("an empty name cannot be stored", 4)
    if len(name) > NAME_MAX:
        raise FsError("'%s' is %d characters; the filesystem holds %d, "
                      "extension included" % (name, len(name), NAME_MAX), 3)
    encode_name(name)          # raises for a character it cannot store


def clean_name(name):
    """`name` with every character removed that a name cannot hold: one the C64
    keyboard cannot type, or one the kernel reads as a separator.

    `Axel_F.mus` becomes `AxelF.mus`: the underscore has no key on the machine,
    so it has no glyph in the font either, and the directory would show
    whatever screen code it was stored as. Removing it is the only transfer that
    reads the same on both sides."""
    return "".join(ch for ch in name
                   if ch in NAME_CHARS and ch not in NAME_SEPARATORS)


def fit_name(name):
    """`name` cut to NAME_MAX with its extension kept.

    A slot holds 11 characters INCLUDING the dot and the extension, and a host
    file's own name is often longer, so the BASE gives way first: the extension
    is what tells the OS how to treat the file, while the stem can be short.
    `alongname.xxx` therefore stores as `alongna.xxx` and `alongnamefile` (no
    dot to protect) as `alongnamefi`.

    A name that has nothing to protect is cut at NAME_MAX: no dot, a leading
    dot, a dot with no extension after it, or an extension so long that keeping
    it would leave no base at all."""
    if len(name) <= NAME_MAX:
        return name
    dot = name.rfind(".")
    if dot > 0:
        ext = name[dot + 1:]
        if 0 < len(ext) <= NAME_MAX - 2:
            return name[:NAME_MAX - len(ext) - 1] + "." + ext
    return name[:NAME_MAX]


def store_name(name):
    """The name a transfer actually stores: unreachable characters removed,
    then cut to the slot. `put` applies it itself, so nothing can bypass it."""
    return fit_name(clean_name(name))


def name_report(name):
    """Lines describing what a transfer did to `name`, for a caller to print or
    log -- empty when the name is stored as it is. A transfer never alters a
    name silently."""
    kept = clean_name(name)
    stored = fit_name(kept)
    lines = []
    gone = [ch for ch in dict.fromkeys(name)
            if ch not in NAME_CHARS or ch in NAME_SEPARATORS]
    if gone:
        lines.append("removed %s: no C64 keyboard key types %s"
                     % (", ".join("'%s'" % ch for ch in gone),
                        "it" if len(gone) == 1 else "them"))
    if stored != kept:
        lines.append("cut to %d characters, extension kept: '%s' -> '%s'"
                     % (NAME_MAX, kept, stored))
    return lines


# --- the emulator guard -----------------------------------------------------
def running_vice():
    """[(pid, name)] for any VICE emulator process visible to this host.

    A process scan rather than a file lock, because the emulator does not take
    one: the image is memory-mapped, which is also why the write is refused
    rather than trusted to fail on its own (see the module docstring)."""
    found = []
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"],
                                 capture_output=True, text=True, timeout=20)
            for line in out.stdout.splitlines():
                parts = [p.strip('"') for p in line.split('","')]
                if len(parts) < 2:
                    continue
                name = parts[0].lower()
                if name.endswith(".exe"):
                    name = name[:-4]
                if name in VICE_PROGRAMS:
                    found.append((parts[1], parts[0]))
        else:
            out = subprocess.run(["ps", "-A", "-o", "pid=,comm="],
                                 capture_output=True, text=True, timeout=20)
            for line in out.stdout.splitlines():
                fields = line.split(None, 1)
                if len(fields) != 2:
                    continue
                name = os.path.basename(fields[1].strip()).lower()
                if name in VICE_PROGRAMS:
                    found.append((fields[0], fields[1].strip()))
    except (OSError, subprocess.SubprocessError):
        return []
    return found


def default_image():
    """The image to work on when none was given.

    Two layouts have to work: this repo, where the script is in tools/ and the
    image is in reu/, and the published package, where the scripts and the
    images sit side by side and there is no reu/ directory."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, os.pardir, "reu", "REU.bin"),   # this repo
        os.path.join(here, "REU.bin"),                     # published, flat
        os.path.join(here, os.pardir, "REU.bin"),          # published, in tools/
        os.path.join(os.getcwd(), "reu", "REU.bin"),
        os.path.join(os.getcwd(), "REU.bin"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return os.path.normpath(path)
    return os.path.normpath(candidates[0])                 # the path to complain about


# --- the image --------------------------------------------------------------
class Entry:
    __slots__ = ("slot", "name", "offset", "size", "deleted", "readonly", "hidden")

    def __init__(self, slot, name, offset, size, deleted, readonly=False, hidden=False):
        self.slot = slot
        self.name = name
        self.offset = offset
        self.size = size
        self.deleted = deleted
        self.readonly = readonly
        self.hidden = hidden

    def __repr__(self):
        return "Entry(%d, %r, %d, %d%s%s%s)" % (
            self.slot, self.name, self.offset, self.size,
            ", deleted" if self.deleted else "",
            ", read-only" if self.readonly else "",
            ", hidden" if self.hidden else "")


class ReuImage:
    """One REU image. Changes are held in memory until save()."""

    def __init__(self, path=None, create_for_test=False):
        self.path = os.fspath(path or default_image())
        try:
            with open(self.path, "rb") as fh:
                self.data = bytearray(fh.read())
        except OSError as exc:
            raise FsError("cannot read %s: %s" % (self.path, exc))
        if not create_for_test:
            self._check_signature()
        self.dirty = False

    # -- header ------------------------------------------------------------
    def _check_signature(self):
        if len(self.data) <= DIR_BASE + 2:
            raise FsError("%s is too small to hold a filesystem" % self.path)
        if self.data[DIR_BASE + 1] != SIGNATURE:
            raise FsError("%s is not a GordonOS filesystem (no $A5 signature at "
                          "bank 5 + $9001). Format it on the machine with "
                          "`format`, or seed one with tools/build-reu.ps1"
                          % self.path)

    def _read24(self, at):
        return self.data[at] | (self.data[at + 1] << 8) | (self.data[at + 2] << 16)

    def _write24(self, at, value):
        self.data[at] = value & 0xFF
        self.data[at + 1] = (value >> 8) & 0xFF
        self.data[at + 2] = (value >> 16) & 0xFF

    @property
    def next_free(self):
        return self._read24(DIR_BASE + H_OFFSET)

    @next_free.setter
    def next_free(self, value):
        self._write24(DIR_BASE + H_OFFSET, value)
        self.dirty = True

    @property
    def capacity(self):
        return self._read24(DIR_BASE + H_CAPACITY)

    @property
    def free(self):
        return max(0, self.capacity - self.next_free)

    @property
    def image_size(self):
        return len(self.data)

    # -- the directory -----------------------------------------------------
    def _slot_base(self, slot):
        return DIR_BASE + slot * ENTRY_SIZE

    def raw_entry(self, slot):
        base = self._slot_base(slot)
        flags = self.data[base + E_FLAGS]
        raw = self.data[base + E_NAME:base + E_NAME + NAME_FIELD]
        deleted = bool(flags & F_DELETED) or not any(b not in (0, 0x20) for b in raw)
        return Entry(slot, decode_name(raw), self._read24(base + E_OFFSET),
                     self.data[base + E_SIZE] | (self.data[base + E_SIZE + 1] << 8),
                     deleted, bool(flags & F_READONLY), bool(flags & F_HIDDEN))

    def entries(self, include_deleted=False):
        """Every entry, in slot order. A slot is dead when bit 7 is set or the
        name is blank (delete does both)."""
        out = []
        for slot in range(1, SLOT_COUNT):
            e = self.raw_entry(slot)
            if e.deleted and not include_deleted:
                continue
            if not e.deleted:
                out.append(e)
            elif include_deleted:
                out.append(e)
        return out

    def find(self, name):
        for e in self.entries():
            if e.name == name:
                return e
        return None

    # -- data --------------------------------------------------------------
    def get(self, name):
        """The bytes of `name`."""
        e = self.find(name)
        if e is None:
            raise FsError("no such file in the image: %s" % name)
        start = DATA_BASE + e.offset
        end = start + e.size
        if end > len(self.data):
            raise FsError("%s says %d bytes at %d, which runs past the end of "
                          "the image" % (name, e.size, e.offset))
        return bytes(self.data[start:end])

    def put(self, name, blob, overwrite=False, readonly=False, force=False):
        """Add a file, appended the way the OS appends one.

        `overwrite` deletes the live entry of that name first, which is what a
        file manager's "replace" means; the old bytes stay as a hole until
        `compact` runs on the machine, exactly as delete + save would leave.

        Every check that can refuse runs BEFORE anything is changed, and the
        delete is the last thing before the write. A refused replacement must
        leave the old file where it was: deleting first and then discovering
        there is no room would report "not enough room" and destroy the file the
        caller was trying to replace.

        A name over NAME_MAX is stored under `fit_name(name)`, and a character
        the C64 keyboard cannot type is dropped first (`clean_name`), so a
        transfer never needs the host file renamed by hand. Either way the
        caller can say what happened with `name_report`.

        `readonly` sets the entry's read-only bit (what tools/build-reu.ps1
        sets on the files an image is built with), and replacing a read-only
        entry needs `force`, the same refusal the machine's delete makes."""
        wanted = name
        name = store_name(name)
        if wanted and not name:
            raise FsError("'%s' keeps nothing a C64 keyboard can type" % wanted, 4)
        check_name(name)
        if not blob:
            raise FsError("a zero-length file cannot be stored -- the "
                          "filesystem reads size 0 as an empty slot", 4)
        if len(blob) > MAX_FILE:
            raise FsError("%d bytes is over the 16-bit size field's %d"
                          % (len(blob), MAX_FILE))
        existing = self.find(name)
        if existing is not None and not overwrite:
            raise FsError("'%s' is already in the image (slot %d); delete "
                          "it first, or use overwrite" % (name, existing.slot), 0)
        if existing is not None and existing.readonly and not force:
            raise FsError("'%s' is read-only: the image was built with it, and "
                          "the machine refuses to delete or rename it. Pass "
                          "force to replace it anyway" % name, 8)

        # The slot search comes before the delete: a tombstone keeps its extent,
        # so deleting does NOT free a slot and cannot make room here.
        slot = None
        for s in range(1, SLOT_COUNT):
            base = self._slot_base(s)
            if self.data[base + E_SIZE] == 0 and self.data[base + E_SIZE + 1] == 0:
                slot = s
                break
        if slot is None:
            raise FsError("the directory is full (all %d slots are live or "
                          "tombstoned). Run `compact` on the machine to reclaim "
                          "the deleted ones" % (SLOT_COUNT - 1), 2)

        offset = self.next_free
        end = offset + len(blob)
        if end > self.capacity:
            raise FsError("not enough room: %d bytes needed from offset %d, "
                          "capacity is %d (%d free)"
                          % (len(blob), offset, self.capacity, self.free), 1)
        start = DATA_BASE + offset
        stop = start + len(blob)
        if stop > len(self.data):
            raise FsError("the image is smaller than the filesystem's capacity: "
                          "writing to %d would run past its %d bytes"
                          % (stop, len(self.data)))

        if existing is not None:
            self.delete(name, force=True)   # nothing below this line can refuse

        self.data[start:stop] = blob
        base = self._slot_base(slot)
        self.data[base + E_FLAGS] = F_READONLY if readonly else 0
        padded = encode_name(name).ljust(NAME_FIELD, b"\x20")
        self.data[base + E_NAME:base + E_NAME + NAME_FIELD] = padded
        self._write24(base + E_OFFSET, offset)
        self.data[base + E_SIZE] = len(blob) & 0xFF
        self.data[base + E_SIZE + 1] = (len(blob) >> 8) & 0xFF
        self.data[base + E_SIZE + 2:base + ENTRY_SIZE] = b"\x00" * (
            ENTRY_SIZE - E_SIZE - 2)
        self.next_free = end
        return slot

    def delete(self, name, force=False):
        """Tombstone `name`: set bit 7 and blank the name, keeping the extent,
        which is what fsxDelete does.

        A read-only entry is refused the way the machine's delete refuses it;
        `force` takes the bit away with it (the host's way out, since an image
        has no `format` of its own other than rebuilding it)."""
        e = self.find(name)
        if e is None:
            raise FsError("no such file in the image: %s" % name)
        if e.readonly and not force:
            raise FsError("'%s' is read-only: the image was built with it, and "
                          "the machine refuses to delete or rename it. Pass "
                          "force to delete it anyway" % name, 8)
        base = self._slot_base(e.slot)
        self.data[base + E_FLAGS] = (self.data[base + E_FLAGS] & ~F_READONLY) | F_DELETED
        self.data[base + E_NAME:base + E_NAME + NAME_FIELD] = b"\x20" * NAME_FIELD
        self.dirty = True
        return e

    # -- deliberate damage, for testing `compact check` ---------------------
    def corrupt_offset(self, name, offset=0):
        """Point `name`'s entry at `offset`, keeping its size -- the state a
        crash leaves when it wrote the data but not the entry, so the entry
        describes bytes that are somewhere else. Nothing on the machine
        validates the directory until `compact`'s Pass 1 walks it, so this is
        how a test image for `compact check` is built: it must be reported, and
        left alone."""
        e = self.find(name)
        if e is None:
            raise FsError("no such file in the image: %s" % name)
        self._write24(self._slot_base(e.slot) + E_OFFSET, offset)
        self.dirty = True
        return e

    # -- persistence -------------------------------------------------------
    def save(self, force=False):
        """Write the image back atomically. Refused while a VICE process runs
        unless forced, because on Linux and macOS that write would silently
        leave the emulator holding the old image."""
        if not self.dirty:
            return False
        if not force:
            procs = running_vice()
            if procs:
                names = ", ".join(sorted({p[1] for p in procs}))
                raise FsError(
                    "a VICE emulator is running (%s), and it holds this image "
                    "mapped: changing it now would leave the emulator on the "
                    "old copy. Close VICE and try again, or pass --force if it "
                    "is only sitting at an idle prompt" % names)
        directory = os.path.dirname(os.path.abspath(self.path)) or "."
        fd, temp = tempfile.mkstemp(prefix=".reufs-", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(self.data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp, self.path)
        except BaseException:
            try:
                os.unlink(temp)
            except OSError:
                pass
            raise
        self.dirty = False
        return True

    # -- bulk --------------------------------------------------------------
    def export_to(self, directory, overwrite=False):
        """Write every live file into `directory`. Returns [(name, bytes)]."""
        os.makedirs(directory, exist_ok=True)
        done = []
        for e in self.entries():
            target = os.path.join(directory, e.name)
            if os.path.exists(target) and not overwrite:
                raise FsError("%s already exists -- pass overwrite to replace it"
                              % target)
            with open(target, "wb") as fh:
                fh.write(self.get(e.name))
            done.append((e.name, e.size))
        return done

    def import_from(self, directory, overwrite=False, force=False):
        """Add every regular file in `directory` (no recursion: the filesystem
        has no directories either). Returns [(HOST NAME, NAME AS STORED, bytes)]
        -- the two names differ when a character was dropped or the name cut."""
        done = []
        for name in sorted(os.listdir(directory)):
            path = os.path.join(directory, name)
            if not os.path.isfile(path):
                continue
            with open(path, "rb") as fh:
                blob = fh.read()
            self.put(name, blob, overwrite=overwrite, force=force)
            done.append((name, store_name(name), len(blob)))
        return done


# --- self test --------------------------------------------------------------
def _selftest():
    """Exercise every rule above on a synthetic image. Prints one line per
    check and 'selftest: OK'. No emulator, no image from the tree."""
    checks = 0
    failures = []

    def ok(label, cond):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(label)

    def refuses(label, fn, code=None):
        try:
            fn()
        except FsError as exc:
            good = code is None or exc.code == code
            ok("%s (refused: %s)" % (label, exc), good)
        else:
            ok("%s (NOT refused)" % label, False)

    # name codec: the exact bytes a real image holds
    ok("encode mush", encode_name("musedit.tsk") ==
       bytes([0x0D, 0x15, 0x13, 0x05, 0x04, 0x09, 0x14, 0x2E, 0x14, 0x13, 0x0B]))
    ok("encode underscore", encode_name("a_b.bin") ==
       bytes([0x01, 0x5F, 0x02, 0x2E, 0x02, 0x09, 0x0E]))
    ok("encode digits", encode_name("llama44.anm") ==
       bytes([0x0C, 0x0C, 0x01, 0x0D, 0x01, 0x34, 0x34, 0x2E, 0x01, 0x0E, 0x0D]))
    ok("encode the shifted glyphs []^ as the keyboard's screen codes",
       encode_name("a[b]^") == bytes([0x01, 0x1B, 0x02, 0x1D, 0x1E]))
    for probe in ("musedit.tsk", "a_b.bin", "llama44.anm", "MUSIC.MUS", "a", "a[b]^"):
        raw = encode_name(probe).ljust(NAME_FIELD, b"\x20")
        ok("round trip %s" % probe, decode_name(raw) == probe)

    # a name over the slot's 11 characters gives way in its BASE, never in its
    # extension: the extension is what tells the OS how to treat the file
    ok("fit keeps the extension", fit_name("alongname.xxx") == "alongna.xxx")
    ok("fit with no dot cuts at 11",
       fit_name("alongnamefile") == "alongnamefi")
    ok("fit keeps only the last extension",
       fit_name("alongname.tar.gz") == "alongnam.gz")
    ok("fit cuts whole when the extension alone leaves no base",
       fit_name("a.verylongext") == "a.verylonge")
    ok("fit protects nothing behind a leading dot",
       fit_name(".verylongname") == ".verylongna")
    ok("fit leaves a name that already fits", fit_name("musedit.tsk") ==
       "musedit.tsk" and fit_name("a") == "a")
    ok("a fitted name still encodes", encode_name(fit_name("alongname.xxx")) ==
       encode_name("alongna.xxx"))

    # a character the keyboard cannot type is dropped: screen code $5F is drawn
    # as a checkerboard by charsets/gordon.fnt, and no key sends it
    ok("clean drops the underscore", clean_name("Axel_F.mus") == "AxelF.mus")
    ok("clean drops every untypeable character",
       clean_name("a_b|c~d`e{f}g\\h.mus") == "abcdefgh.mus")
    ok("clean keeps what a name can hold",
       clean_name("a-z.AZ 0!\"#$%&'()*+,-.:;<=>?[]^") ==
       "a-z.AZ 0!\"#$%&'()*+,-.:;<=>?[]^")
    ok("clean drops @, which is screen code $00", clean_name("a@b") == "ab")
    ok("clean drops / which the kernel reads as a separator",
       clean_name("dir/file.bin") == "dirfile.bin")
    ok("clean leaves a clean name alone",
       clean_name("musedit.tsk") == "musedit.tsk")
    ok("store_name drops, then fits",
       store_name("A_very_long_name.xxx") == "Averylo.xxx")

    # a synthetic 4 KB filesystem
    path = os.path.join(tempfile.gettempdir(), "reufs-selftest.bin")
    blob = bytearray(DATA_BASE + 4096)
    blob[DIR_BASE + 1] = SIGNATURE
    for i, v in enumerate((0, 0, 0)):
        blob[DIR_BASE + H_OFFSET + i] = v
    for i, v in enumerate((0x00, 0x10, 0x00)):      # capacity 4096
        blob[DIR_BASE + H_CAPACITY + i] = v
    with open(path, "wb") as fh:
        fh.write(blob)

    fs = ReuImage(path)
    ok("empty filesystem", fs.entries() == [] and fs.next_free == 0
       and fs.capacity == 4096 and fs.free == 4096)

    ok("put a.bin", fs.put("a.bin", bytes(range(100))) == 1)
    ok("next_free advanced", fs.next_free == 100)
    e = fs.find("a.bin")
    ok("entry recorded", e is not None and e.offset == 0 and e.size == 100
       and e.slot == 1)
    ok("get round trip", fs.get("a.bin") == bytes(range(100)))

    ok("put b.bin", fs.put("b.bin", b"\xAA" * 200) == 2)
    ok("appended, not overwritten", fs.find("b.bin").offset == 100
       and fs.next_free == 300)
    ok("two entries", len(fs.entries()) == 2)

    refuses("duplicate name", lambda: fs.put("a.bin", b"x"), 0)
    refuses("empty name", lambda: fs.put("", b"x"), 4)
    refuses("zero-length file", lambda: fs.put("c.bin", b""), 4)
    refuses("over the 16-bit size", lambda: fs.put("c.bin", b"x" * 65536))
    refuses("no room", lambda: fs.put("c.bin", b"x" * 4000), 1)
    refuses("no such file", lambda: fs.get("zzz"))

    ok("overwrite replaces", fs.put("a.bin", b"NEW", overwrite=True) == 3)
    ok("overwrite kept one entry of that name",
       len([x for x in fs.entries() if x.name == "a.bin"]) == 1)
    ok("overwrite reads back", fs.get("a.bin") == b"NEW")
    ok("the old extent is a hole, not a reuse",
       fs.find("a.bin").offset == 300 and fs.find("b.bin").offset == 100)

    # A refused replacement must leave the file it was going to replace: the
    # delete has to happen after every check that can refuse, or "not enough
    # room" is reported by destroying the file.
    refuses("a replacement that does not fit",
            lambda: fs.put("a.bin", b"x" * 3800, overwrite=True), 1)
    ok("...and the file it would have replaced is still there",
       fs.find("a.bin") is not None and fs.get("a.bin") == b"NEW")

    done = fs.delete("b.bin")
    ok("delete tombstones", done.name == "b.bin" and fs.find("b.bin") is None)
    ok("tombstone keeps its extent", fs.raw_entry(done.slot).size == 200
       and fs.raw_entry(done.slot).deleted)
    ok("tombstone is not reused", fs.put("d.bin", b"Z" * 10) == 4
       and fs.find("d.bin").offset == 303)

    fs.save()
    again = ReuImage(path)
    ok("survives a reload", [x.name for x in again.entries()] == ["a.bin", "d.bin"]
       and again.get("a.bin") == b"NEW" and again.next_free == 313)

    # export / import
    out = os.path.join(tempfile.gettempdir(), "reufs-selftest-out")
    again.export_to(out, overwrite=True)
    ok("export wrote both", sorted(os.listdir(out)) == ["a.bin", "d.bin"])
    scratch = ReuImage(path)
    scratch.delete("a.bin")
    scratch.delete("d.bin")
    added = scratch.import_from(out)
    ok("import added both", len(added) == 2)
    ok("import reports the host and stored names",
       all(host == stored for host, stored, size in added))

    # A transfer never needs the host file renamed first: the name is fitted on
    # the way in, and the caller is told what it landed as.
    long_path = os.path.join(out, "alongname.xxx")
    with open(long_path, "wb") as fh:
        fh.write(b"LONG")
    fitted = scratch.import_from(out, overwrite=True)
    ok("import fitted a long name",
       ("alongname.xxx", "alongna.xxx", 4) in fitted)
    ok("the fitted name is what is stored",
       scratch.get("alongna.xxx") == b"LONG" and scratch.find("alongname.xxx") is None)
    os.unlink(long_path)

    # ...and a name with a character the machine cannot type is cleaned the same
    # way, which is what a transferred `Axel_F.mus` needs
    under_path = os.path.join(out, "Axel_F.mus")
    with open(under_path, "wb") as fh:
        fh.write(b"TUNE")
    cleaned = scratch.import_from(out, overwrite=True)
    ok("import dropped the underscore",
       ("Axel_F.mus", "AxelF.mus", 4) in cleaned)
    ok("the cleaned name is what is stored",
       scratch.get("AxelF.mus") == b"TUNE" and scratch.find("Axel_F.mus") is None)
    ok("the report says why",
       name_report("Axel_F.mus") ==
       ["removed '_': no C64 keyboard key types it"]
       and name_report("musedit.tsk") == [])
    refuses("a name with nothing typeable in it",
            lambda: scratch.put("___", b"x"), 4)
    refuses("a name that is only dropped characters",
            lambda: scratch.put("~|`", b"x"), 4)
    os.unlink(under_path)

    # read-only entries: flags bit 6. `put(readonly=True)` sets it, delete and
    # replace refuse with the kernel's code and leave the entry alone, and
    # `force` is the host's way past -- the machine's way is `format`.
    ro_path = os.path.join(tempfile.gettempdir(), "reufs-selftest-ro.bin")
    rob = bytearray(DATA_BASE + 4096)
    rob[DIR_BASE + 1] = SIGNATURE
    rob[DIR_BASE + H_CAPACITY + 1] = 0x10                # capacity 4096
    with open(ro_path, "wb") as fh:
        fh.write(rob)
    ro = ReuImage(ro_path)
    ok("put a read-only entry",
       ro.put("sys.dat", b"KEEP", readonly=True) == 1)
    ok("the entry reads back read-only",
       ro.find("sys.dat").readonly and ro.raw_entry(1).readonly)
    ok("its flags byte is bit 6 and nothing else",
       ro.data[DIR_BASE + ENTRY_SIZE] == F_READONLY)
    ok("a plain put leaves the bit clear",
       ro.put("usr.dat", b"U") == 2 and not ro.raw_entry(2).readonly)
    refuses("delete a read-only entry", lambda: ro.delete("sys.dat"), 8)
    refuses("replace a read-only entry",
            lambda: ro.put("sys.dat", b"NEW", overwrite=True), 8)
    ok("...and the read-only entry is untouched",
       ro.find("sys.dat") is not None and ro.get("sys.dat") == b"KEEP")
    ok("a writable entry still deletes",
       ro.delete("usr.dat").name == "usr.dat")
    ok("force replaces a read-only entry",
       ro.put("sys.dat", b"NEW", overwrite=True, readonly=True, force=True) == 3)
    ok("...and the replacement keeps the bit",
       ro.find("sys.dat").readonly and ro.get("sys.dat") == b"NEW")
    ro.save()
    ok("the bit survives a reload",
       ReuImage(ro_path).find("sys.dat").readonly)
    ok("force deletes a read-only entry",
       ro.delete("sys.dat", force=True).name == "sys.dat"
       and ro.find("sys.dat") is None)
    os.unlink(ro_path)

    for p in (path,):
        try:
            os.unlink(p)
        except OSError:
            pass
    for name in ("a.bin", "d.bin"):
        try:
            os.unlink(os.path.join(out, name))
        except OSError:
            pass
    try:
        os.rmdir(out)
    except OSError:
        pass

    for f in failures:
        print("  FAILED: %s" % f)
    print("selftest: %d checks, %d failed" % (checks, len(failures)))
    return 0 if not failures else 1


# --- command line -----------------------------------------------------------
def _fmt(nbytes):
    if nbytes < 1024:
        return "%d B" % nbytes
    return "%.1f KB" % (nbytes / 1024.0)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Read and write GordonOS's REU filesystem in an image.")
    ap.add_argument("-i", "--image", default=None,
                    help="the REU image (default: this repo's reu/REU.bin)")
    ap.add_argument("--force", action="store_true",
                    help="allow a change while a VICE emulator is running, or "
                         "replacement/deletion of a read-only entry")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ls", help="list the filesystem")
    p = sub.add_parser("get", help="write one file out of the image")
    p.add_argument("name")
    p.add_argument("out")
    p = sub.add_parser("put", help="add one file to the image")
    p.add_argument("file")
    p.add_argument("--name", default=None,
                   help="the name to store it under (default: the file's own). "
                        "A name over 11 characters is cut to fit, extension kept")
    p.add_argument("--readonly", action="store_true",
                   help="store the entry read-only (the machine will refuse "
                        "to delete or rename it, as it does for the files an "
                        "image is built with)")
    p = sub.add_parser("rm", help="delete one file")
    p.add_argument("name")
    p = sub.add_parser("export", help="write every file into a directory")
    p.add_argument("dir")
    p = sub.add_parser("import", help="add every file in a directory")
    p.add_argument("dir")
    sub.add_parser("selftest", help="check itself against the OS's rules")

    args = ap.parse_args(argv)
    if args.cmd == "selftest":
        return _selftest()

    fs = ReuImage(args.image)
    try:
        if args.cmd == "ls":
            entries = fs.entries()
            for e in sorted(entries, key=lambda x: x.name.lower()):
                print("%-14s %8s  offset %d%s%s"
                      % (e.name, _fmt(e.size), e.offset,
                         "  read-only" if e.readonly else "",
                         "  hidden" if e.hidden else ""))
            print("%d file(s), %s used of %s, %s free"
                  % (len(entries), _fmt(fs.next_free), _fmt(fs.capacity),
                     _fmt(fs.free)))
        elif args.cmd == "get":
            blob = fs.get(args.name)
            with open(args.out, "wb") as fh:
                fh.write(blob)
            print("wrote %s (%s) from %s" % (args.out, _fmt(len(blob)), args.name))
        elif args.cmd == "put":
            with open(args.file, "rb") as fh:
                blob = fh.read()
            wanted = args.name or os.path.basename(args.file)
            for line in name_report(wanted):
                print(line)
            stored = store_name(wanted)
            slot = fs.put(stored, blob, overwrite=True,
                          readonly=args.readonly, force=args.force)
            fs.save(force=args.force)
            note = "" if stored == wanted else " as '%s'" % stored
            print("put '%s'%s (%s) in slot %d%s"
                  % (wanted, note, _fmt(len(blob)), slot,
                     " read-only" if args.readonly else ""))
        elif args.cmd == "rm":
            e = fs.delete(args.name, force=args.force)
            fs.save(force=args.force)
            print("deleted %s (slot %d; the space returns with `compact`)"
                  % (e.name, e.slot))
        elif args.cmd == "export":
            done = fs.export_to(args.dir, overwrite=True)
            print("exported %d file(s) to %s" % (len(done), args.dir))
        elif args.cmd == "import":
            done = fs.import_from(args.dir, overwrite=True, force=args.force)
            fs.save(force=args.force)
            for host, stored, size in done:
                if host != stored:
                    for line in name_report(host):
                        print(line)
                    print("  '%s' -> '%s'" % (host, stored))
            print("imported %d file(s) from %s" % (len(done), args.dir))
    except FsError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
