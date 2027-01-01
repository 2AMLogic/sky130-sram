"""Check that every view of the macro names the same pins.

Five kinds of source, each read by its own parser into one pin list (a name,
an ``input`` / ``output`` / ``inout`` direction and, for a bus, its ``[hi:lo]``
range):

* ``markdown`` -- a spec or README pin table: the first GFM table whose header
  carries a ``Pin`` and a ``Direction`` column. A bus is ``NAME[hi:lo]`` in the
  Pin column, or a scalar name with a ``Width`` column above 1;
* ``verilog`` -- the ANSI header of ``module sram_256x32 (...)``;
* ``lef`` -- the ``PIN`` blocks of a ``MACRO`` (``A[0]``, ``A[1]`` ... group
  into the bus ``A`` through ``BUSBITCHARS``);
* ``liberty`` -- the ``pin ()``, ``bus ()`` (through its ``type``) and
  ``pg_pin ()`` groups of the one ``cell ()``;
* ``spice`` -- the ports of ``.subckt sram_256x32``, one per bus bit, with
  directions from the ``*.PININFO`` comment cards inside it.

Each source that is *missing* is an explicit skip carrying its reason -- never
a silent pass -- and the sources that are present must agree with the first of
them (the reference). A source that is present but does not read as one of the
shapes above is an error, never a skip: nothing unreadable is skipped over.

The ``iverilog`` smoke check compiles the model (and runs the self-checking
bench beside it when present); with no ``iverilog`` on PATH it skips, naming
the missing tool.

    python3 views/check_pinlist.py [--root DIR] [--spec PATH ...]

Exit 0 when the present sources agree and the smoke did not fail, else 1.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import NamedTuple

KINDS = ("markdown", "verilog", "lef", "liberty", "spice")
DIRECTIONS = ("input", "output", "inout")
MODULE = "sram_256x32"
README = "views/README.md"
MODEL = "views/sram_256x32.v"
BENCH = "views/tb_sram_256x32.v"
NETLIST = "design/macro/sram_256x32.spice"
SPEC = "spec/target-spec.md"
ROOT = Path(__file__).resolve().parent.parent
PASS_MARK = "TB-RESULT: PASS"
FAIL_MARK = "TB-RESULT: FAIL"


class PinError(ValueError):
    """A view is present but does not read as the shape this checker accepts."""


class Pin(NamedTuple):
    name: str
    direction: str
    lo: int | None = None
    hi: int | None = None

    @property
    def width(self) -> int:
        return 1 if self.lo is None else self.hi - self.lo + 1

    def __str__(self) -> str:
        return self.name if self.lo is None else f"{self.name}[{self.hi}:{self.lo}]"


class Source(NamedTuple):
    kind: str
    label: str
    text: str | None
    skip_reason: str = ""


class Report(NamedTuple):
    errors: list[str]  # the parse errors, then every pair's differences
    skips: list[str]
    compared: list[str]
    pairs: list[tuple[str, list[str]]]
    parse_errors: list[str]


class Smoke(NamedTuple):
    status: str  # "pass" | "fail" | "skip"
    detail: str


def _split_name(name: str) -> tuple[str, tuple[int, int] | None]:
    """``ADDR[7:0]`` -> ``("ADDR", (0, 7))``; ``CLK`` -> ``("CLK", None)``."""
    match = re.fullmatch(
        r"([A-Za-z_][\w$]*)\s*(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?", name.strip()
    )
    if not match:
        raise PinError(f"not a pin name: {name.strip()!r}")
    if match[2] is None:
        return match[1], None
    a, b = int(match[2]), int(match[3])
    return match[1], (min(a, b), max(a, b))


def _split_bit(
    name: str, opener: str = "[", closer: str = "]"
) -> tuple[str, int] | None:
    """``ADDR[3]`` -> ``("ADDR", 3)``; ``CLK`` -> ``None``."""
    match = re.fullmatch(
        rf"([A-Za-z_][\w$]*){re.escape(opener)}(\d+){re.escape(closer)}", name
    )
    return (match[1], int(match[2])) if match else None


def _index(pins: Iterable[Pin], label: str) -> list[Pin]:
    out, seen = [], set()
    for pin in pins:
        if pin.name in seen:
            raise PinError(f"{label}: duplicate pin {pin.name}")
        seen.add(pin.name)
        out.append(pin)
    return out


def _assemble(
    entries: Sequence[tuple[str, str, str | tuple[int, int] | None]],
    label: str,
    busbits: str = "[]",
) -> list[Pin]:
    """Group ``entries`` -- ``(name, direction, span)``, a span being ``"bit"``
    for one bit named ``NAME[i]`` (``i`` between the ``busbits`` characters), a
    declared ``(lo, hi)`` range or ``None`` for a scalar -- into one pin per
    name, in first-appearance order. Bits named twice, a name that is both a
    scalar and a bus, a bus whose bits disagree in direction or are not
    contiguous, and a direction outside :data:`DIRECTIONS` are refused."""
    order: list[str] = []
    scalars: set[str] = set()
    bits: dict[str, set[int]] = {}
    directions: dict[str, str] = {}

    def note(base: str, direction: str) -> None:
        if base not in directions:
            directions[base] = direction
            order.append(base)
        elif directions[base] != direction:
            raise PinError(
                f"{label}: {base} bits disagree in direction: {directions[base]!r} and {direction!r}"
            )

    for name, direction, span in entries:
        if direction not in DIRECTIONS:
            raise PinError(
                f"{label}: {name} direction {direction!r}, expected one of {', '.join(DIRECTIONS)}"
            )
        if span is None:
            note(name, direction)
            if name in scalars or name in bits:
                raise PinError(f"{label}: duplicate pin {name}")
            scalars.add(name)
            continue
        if isinstance(span, tuple):
            base = _split_name(name)[0]
            wanted = set(range(span[0], span[1] + 1))
        else:
            named = _split_bit(name, busbits[:1], busbits[1:2])
            if named is None:
                raise PinError(f"{label}: not a bus bit name: {name!r}")
            base, wanted = named[0], {named[1]}
        note(base, direction)
        if base in scalars:
            raise PinError(f"{label}: {base} is declared both as a scalar and as a bus")
        if bits.setdefault(base, set()) & wanted:
            raise PinError(
                f"{label}: duplicate pin {base} bit(s) {sorted(bits[base] & wanted)}"
            )
        bits[base] |= wanted

    pins = []
    for base in order:
        if base in scalars:
            pins.append(Pin(base, directions[base], None, None))
            continue
        lo, hi = min(bits[base]), max(bits[base])
        if sorted(bits[base]) != list(range(lo, hi + 1)):
            raise PinError(
                f"{label}: {base} bits are not contiguous: {sorted(bits[base])}"
            )
        pins.append(Pin(base, directions[base], lo, hi))
    return _index(pins, label)


def markdown_pins(text: str, label: str = "markdown") -> list[Pin]:
    _PIN, _WIDTH = (
        {"pin", "name", "port", "pin name", "port name"},
        {"width", "bits", "width (bits)"},
    )
    lines = text.splitlines()
    at = 0
    while at < len(lines):
        if not lines[at].strip().startswith("|"):
            at += 1
            continue
        end = at
        while end < len(lines) and lines[end].strip().startswith("|"):
            end += 1
        table, at = lines[at:end], end
        head = [
            cell.strip().strip("`").strip().lower()
            for cell in table[0].strip().strip("|").split("|")
        ]
        pin_at = next((i for i, cell in enumerate(head) if cell in _PIN), None)
        dir_at = next((i for i, cell in enumerate(head) if cell == "direction"), None)
        if pin_at is None or dir_at is None:
            continue
        width_at = next((i for i, cell in enumerate(head) if cell in _WIDTH), None)
        pins = []
        for row in table[1:]:
            cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                continue
            if len(cells) != len(head):
                raise PinError(f"{label}: ragged pin-table row: {row.strip()!r}")
            shown = cells[pin_at].strip("`")
            name, span = _split_name(shown)
            direction = cells[dir_at].lower()
            if direction not in DIRECTIONS:
                raise PinError(
                    f"{label}: {shown} direction {direction!r}, expected one of {', '.join(DIRECTIONS)}"
                )
            if width_at is not None:
                try:
                    width = int(cells[width_at].strip("`"))
                except ValueError:
                    width = 0
                width_of = 1 if span is None else span[1] - span[0] + 1
                if width != width_of and not (span is None and width > 1):
                    raise PinError(
                        f"{label}: {shown} is {width_of} bit(s), the {head[width_at]} column says {width}"
                    )
                if span is None and width > 1:
                    span = (0, width - 1)
            pins.append(Pin(name, direction, *(span or (None, None))))
        return _index(pins, label)
    raise PinError(
        f"{label}: no pin table (a header row with Pin and Direction columns)"
    )


_VERILOG_PORT = re.compile(
    r"\s*(?P<qualifiers>(?:(?:input|output|inout|wire|wand|wor|tri|tri0|tri1|"
    r"reg|logic|signed|unsigned|supply0|supply1|scalared|vectored)\b\s*)*)"
    r"(?:\[\s*(?P<left>\d+)\s*:\s*(?P<right>\d+)\s*\]\s*)?"
    r"(?P<name>[A-Za-z_][\w$]*)\s*"
)


def verilog_pins(text: str, label: str = "verilog") -> list[Pin]:
    """The ports of ``module sram_256x32 (...)``: an ANSI header with scalar
    ports or one literal packed range per declaration. A bare name in the same
    declaration (``input wire [7:0] ADDR, SPARE``) inherits the range and the
    direction before it; a declaration with qualifiers but no range is a
    scalar."""
    text = re.sub(r"//[^\n]*", " ", text)
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.DOTALL)
    header = re.search(
        r"\bmodule\s+" + re.escape(MODULE) + r"\s*\((.*?)\)\s*;", text, re.DOTALL
    )
    if not header:
        raise PinError(f"{label}: no module {MODULE}(...) header")
    entries = []
    span: int | tuple[int, int] | None = None
    direction = None
    for declaration in header[1].split(","):
        port = _VERILOG_PORT.fullmatch(declaration)
        if not port:
            raise PinError(
                f"{label}: unsupported port declaration in the {MODULE} header: {declaration.strip()!r}"
            )
        if port["left"] is not None:
            a, b = int(port["left"]), int(port["right"])
            span = (min(a, b), max(a, b))
        elif port["qualifiers"]:
            span = None
        declared = [q for q in port["qualifiers"].split() if q in DIRECTIONS]
        if declared:
            direction = declared[-1]
        if direction is None:
            raise PinError(
                f"{label}: port {port['name']} has no input/output/inout direction declared"
            )
        entries.append((port["name"], direction, span))
    return _assemble(entries, label)


_LEF_BLOCKS = ("MACRO", "PIN", "PORT", "OBS", "END")


def _lef_statements(text: str):
    """Split LEF text into statements, each a list of words: a line whose first
    word is a block keyword (``MACRO n``, ``PIN n``, ``PORT``, ``OBS``,
    ``END [n]``) is one statement; any other statement runs to its ``;``
    across line breaks. ``#`` starts a comment."""
    pending = ""
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if not pending and line.split()[0].upper() in _LEF_BLOCKS:
            yield line.split()
            continue
        pending = f"{pending} {line}".strip()
        if pending.endswith(";"):
            yield pending[:-1].split()
            pending = ""
    if pending:
        raise PinError(f"unterminated LEF statement {pending!r}")


def lef_pins(text: str, label: str = "lef") -> list[Pin]:
    macro = pin = section = direction = None
    macros = 0
    busbits = "[]"
    closed: list[tuple[str, str]] = []
    for words in _lef_statements(text):
        keyword = words[0].upper()
        if keyword == "BUSBITCHARS":
            busbits = " ".join(words[1:]).strip('"') or "[]"
        elif keyword == "MACRO":
            macros += 1
            macro = words[1]
        elif keyword == "PIN":
            if pin is not None or section is not None or len(words) != 2:
                raise PinError(
                    f"{label}: PIN {' '.join(words[1:])!r} nested or without one name"
                )
            if macro is None:
                raise PinError(
                    f"{label}: PIN {words[1]} outside a MACRO (no MACRO is open)"
                )
            pin, direction = words[1], None
        elif keyword in ("PORT", "OBS"):
            if section is not None:
                raise PinError(f"{label}: {keyword} inside a {section}")
            section = keyword
        elif keyword == "END":
            name = words[1] if len(words) > 1 else None
            if name is None and section is not None:
                section = None
            elif name is None:
                raise PinError(f"{label}: END closes nothing that is open")
            elif section is None and pin is not None and name == pin:
                if direction is None:
                    raise PinError(f"{label}: PIN {pin} has no DIRECTION")
                closed.append((pin, direction))
                pin = None
            elif pin is not None or section is not None:
                raise PinError(
                    f"{label}: PIN {pin} is unclosed (END {name} reached inside it)"
                )
            elif name == macro:
                macro = None
            elif name != "LIBRARY":
                raise PinError(f"{label}: END {name} closes nothing that is open")
        elif keyword == "DIRECTION":
            if pin is None or section is not None or len(words) != 2:
                raise PinError(f"{label}: DIRECTION outside a PIN")
            direction = words[1].lower()
    if macro is not None or pin is not None or section is not None:
        raise PinError(f"{label}: unclosed block at the end of the LEF")
    if macros == 0:
        raise PinError(f"{label}: no MACRO in the LEF")
    entries = []
    for name, direction in closed:
        entries.append(
            (
                name,
                direction,
                "bit" if _split_bit(name, busbits[:1], busbits[1:2]) else None,
            )
        )
    return _assemble(entries, label, busbits)


class _Group(NamedTuple):
    kind: str
    arg: str | None
    attrs: dict[str, str]
    groups: list[_Group]


_TOKEN = re.compile(
    r"(?P<skip>\s+|\\[ \t]*\r?\n|/\*.*?\*/|//[^\n]*)"
    r'|(?P<string>"(?:[^"\\\n]|\\[^\n])*")'
    r"|(?P<punct>[(){};:,])"
    r"|(?P<word>[^\s(){};:,\"\\/]+|[/\\])",
    re.DOTALL,
)
_ESCAPE = re.compile(r"\\(.)", re.DOTALL)


def liberty_pins(text: str, label: str = "liberty") -> list[Pin]:
    """The pins of the one ``cell ()`` of the ``library ()``: ``pin (NAME)``
    groups (a bit named ``NAME[i]`` joins its bus), ``bus (NAME)`` groups
    through their ``type``'s ``bit_from`` / ``bit_to`` / ``bit_width``, and
    ``pg_pin`` groups as ``inout``. Comments, backslash line continuations and
    simple and complex attributes are read; a group with another name is left
    alone."""
    tokens = [m.group() for m in _TOKEN.finditer(text) if m.lastgroup != "skip"]
    position = 0

    def unquote(token: str) -> str:
        return _ESCAPE.sub(r"\1", token[1:-1]) if token.startswith('"') else token

    def body(kind: str, arg: str | None, root: bool = False) -> _Group:
        nonlocal position
        attrs: dict[str, str] = {}
        groups: list[_Group] = []
        while True:
            if position >= len(tokens):
                if root:
                    return _Group(kind, arg, attrs, groups)
                raise PinError(f"{label}: unexpected end of file inside {kind!r}")
            token = tokens[position]
            if token == "}":
                if root:
                    raise PinError(f"{label}: unmatched '}}'")
                position += 1
                return _Group(kind, arg, attrs, groups)
            name = unquote(token)
            position += 1
            if position >= len(tokens):
                raise PinError(f"{label}: unexpected end of file after {name!r}")
            if tokens[position] == ":":
                if position + 1 >= len(tokens):
                    raise PinError(f"{label}: unexpected end of file after {name!r} :")
                attrs[name] = unquote(tokens[position + 1])
                position += 2
                if position < len(tokens) and tokens[position] == ";":
                    position += 1
            elif tokens[position] == "(":
                position += 1
                depth, args = 1, []
                while position < len(tokens) and depth:
                    inner = tokens[position]
                    if inner == "(":
                        depth += 1
                    elif inner == ")":
                        depth -= 1
                    elif depth == 1 and inner != ",":
                        args.append(unquote(inner))
                    position += 1
                if depth:
                    raise PinError(f"{label}: unterminated '(' after {name!r}")
                if position < len(tokens) and tokens[position] == "{":
                    position += 1
                    groups.append(body(name, args[0] if args else None))
                elif position < len(tokens) and tokens[position] == ";":
                    position += 1
            else:
                raise PinError(
                    f"{label}: expected ':' or '(' after {name!r}, found {tokens[position]!r}"
                )

    libraries = [g for g in body("", None, root=True).groups if g.kind == "library"]
    cells = [g for library in libraries for g in library.groups if g.kind == "cell"]
    if not cells:
        raise PinError(f"{label}: no cell() group in the library")
    if len(cells) > 1:
        raise PinError(
            f"{label}: expected one cell() per Liberty view, found {len(cells)}"
        )
    types = {
        g.arg: g.attrs
        for library in libraries
        for g in library.groups
        if g.kind == "type"
    }
    entries = []
    for group in cells[0].groups:
        name = group.arg or ""
        if group.kind == "pg_pin":
            entries.append((name, "inout", None))
        elif group.kind == "pin":
            entries.append(
                (
                    name,
                    group.attrs.get("direction", "").lower(),
                    "bit" if _split_bit(name) else None,
                )
            )
        elif group.kind == "bus":
            kind = types.get(group.attrs.get("bus_type"))
            try:
                lo, hi = int(kind["bit_to"]), int(kind["bit_from"])
                width = int(kind["bit_width"])
            except (KeyError, TypeError, ValueError):
                raise PinError(
                    f"{label}: bus {group.arg} has no bus_type with a bit range "
                    f"(bus_type {group.attrs.get('bus_type')!r})"
                ) from None
            if kind.get("base_type") != "array" or width != abs(hi - lo) + 1:
                raise PinError(
                    f"{label}: bus {group.arg}: type {group.attrs['bus_type']} bit_width {width} "
                    f"disagrees with its range [{hi}:{lo}]"
                )
            entries.append(
                (
                    name,
                    group.attrs.get("direction", "").lower(),
                    (min(lo, hi), max(lo, hi)),
                )
            )
    return _assemble(entries, label)


_SPICE_DIRECTIONS = {"I": "input", "O": "output", "B": "inout"}


def spice_pins(text: str, label: str = "spice") -> list[Pin]:
    """The ports of ``.subckt sram_256x32``, every bus bit a port of its own
    (``ADDR[3]``). SPICE carries no direction, so each port needs one from a
    ``*.PININFO NAME:I|O|B`` comment card inside the subcircuit. A ``+`` line
    continues the last card that is not a comment, as a simulator reads it."""
    ports: list[str] | None = None
    info: dict[str, str] = {}
    inside = header = False
    for raw in text.splitlines():
        line = raw.strip()
        words = line.split()
        if not words:
            continue
        keyword = words[0].lower()
        if line.startswith("*"):
            if inside and keyword == "*.pininfo":
                for word in words[1:]:
                    name, _, letter = word.rpartition(":")
                    if not name or letter not in _SPICE_DIRECTIONS or name in info:
                        raise PinError(
                            f"{label}: *.PININFO entry {word!r} is repeated or not "
                            "NAME:I, NAME:O or NAME:B"
                        )
                    info[name] = _SPICE_DIRECTIONS[letter]
            continue
        if line.startswith("+"):
            if header:
                ports += line[1:].split()
            continue
        header = False
        if keyword == ".subckt":
            inside = header = len(words) > 1 and words[1] == MODULE
            if inside:
                if ports is not None:
                    raise PinError(f"{label}: .subckt {MODULE} is defined twice")
                ports = words[2:]
        elif keyword == ".ends":
            inside = False
    if ports is None:
        raise PinError(f"{label}: no .subckt {MODULE}")
    undirected = [name for name in ports if name not in info]
    if undirected:
        raise PinError(
            f"{label}: no *.PININFO direction for {', '.join(undirected)}"
        )
    unknown = [name for name in info if name not in ports]
    if unknown:
        raise PinError(
            f"{label}: *.PININFO names {', '.join(unknown)}, not a port of {MODULE}"
        )
    return _assemble(
        [(name, info[name], "bit" if _split_bit(name) else None) for name in ports],
        label,
    )


PARSERS: dict[str, Callable[..., list[Pin]]] = {
    "markdown": markdown_pins,
    "verilog": verilog_pins,
    "lef": lef_pins,
    "liberty": liberty_pins,
    "spice": spice_pins,
}


def compare(
    reference: Sequence[Pin], other: Sequence[Pin], *, ref_label: str, label: str
) -> list[str]:
    """How ``other``'s pins differ from ``reference``'s: one message for the
    pins missing and extra (a renamed pin is both), then one per pin whose
    direction or bus range differs."""
    want = {pin.name: pin for pin in reference}
    got = {pin.name: pin for pin in other}
    errors = []
    missing = [name for name in want if name not in got]
    extra = [name for name in got if name not in want]
    if missing or extra:
        parts = []
        if missing:
            parts.append(
                f"missing {', '.join(str(want[n]) for n in missing)} (in {ref_label})"
            )
        if extra:
            parts.append(
                f"extra {', '.join(str(got[n]) for n in extra)} (not in {ref_label})"
            )
        if missing and extra:
            parts.append("a renamed pin?")
        errors.append(f"{label}: " + "; ".join(parts))
    for name, pin in want.items():
        if name not in got:
            continue
        mine = got[name]
        if mine.direction != pin.direction:
            errors.append(
                f"{label}: {name} direction {mine.direction!r}, {ref_label} says {pin.direction!r}"
            )
        if (mine.lo, mine.hi) != (pin.lo, pin.hi):
            errors.append(
                f"{label}: {mine} ({mine.width} bits), {ref_label} says {pin} ({pin.width} bits)"
            )
    return errors


def validate(sources: Sequence[Source]) -> Report:
    """Parse every present source and compare each with the first of them.
    A source whose ``text`` is ``None`` is skipped, and must say why in
    ``skip_reason``; a source that does not parse is an error."""
    skips, present, parse_errors = [], [], []
    for source in sources:
        if source.kind not in PARSERS:
            raise ValueError(
                f"{source.label}: unknown source kind {source.kind!r}, expected one of {KINDS}"
            )
        if source.text is None:
            if not source.skip_reason:
                raise ValueError(
                    f"{source.label}: a missing source needs a skip_reason; a skip is never silent"
                )
            skips.append(f"{source.label}: {source.skip_reason}")
            continue
        try:
            present.append((source, PARSERS[source.kind](source.text, source.label)))
        except PinError as exc:
            parse_errors.append(str(exc))
    compared, pairs = [], []
    if present:
        reference, want = present[0]
        for source, pins in present[1:]:
            pair = f"{reference.label} <-> {source.label}"
            compared.append(pair)
            pairs.append(
                (
                    pair,
                    compare(want, pins, ref_label=reference.label, label=source.label),
                )
            )
    differences = [line for _, pair_errors in pairs for line in pair_errors]
    return Report(parse_errors + differences, skips, compared, pairs, parse_errors)


def smoke_iverilog(
    model: str | os.PathLike[str],
    bench: str | os.PathLike[str] | None = None,
    *,
    which: Callable[[str], str | None] = shutil.which,
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> Smoke:
    """Compile ``model`` with ``iverilog``, then run ``bench`` beside it through
    ``vvp`` and require its ``TB-RESULT: PASS`` verdict. A tool that is not on
    PATH is a skip naming it; a missing file, a compiler error, a non-zero
    ``vvp`` or a missing pass verdict is a failure."""
    needed = ["iverilog"] + (["vvp"] if bench else [])
    absent = next((tool for tool in needed if which(tool) is None), None)
    if absent:
        return Smoke(
            "skip",
            f"{absent} is not on PATH -- {os.path.basename(model)} was not compiled",
        )
    for path in (model, bench) if bench else (model,):
        if not os.path.isfile(path):
            return Smoke("fail", f"file not found: {path}")
    with tempfile.TemporaryDirectory() as scratch:
        image = os.path.join(scratch, "model.vvp")
        command = ["iverilog", "-g2012", "-Wall", "-o", image, os.fspath(model)]
        if bench:
            command.append(os.fspath(bench))
        done = run(command, capture_output=True, text=True)
        if done.returncode != 0:
            return Smoke(
                "fail", f"iverilog exited {done.returncode}\n{done.stderr.strip()}"
            )
        if not bench:
            return Smoke("pass", done.stderr.strip())
        done = run(["vvp", image], capture_output=True, text=True)
        if (
            done.returncode != 0
            or FAIL_MARK in done.stdout
            or PASS_MARK not in done.stdout
        ):
            return Smoke(
                "fail",
                f"vvp exited {done.returncode}\n{done.stdout.strip()}\n{done.stderr.strip()}",
            )
        verdict = next(
            line.strip() for line in done.stdout.splitlines() if PASS_MARK in line
        )
        return Smoke("pass", verdict)


def collect(root: Path, specs: Sequence[str] = ()) -> list[Source]:
    """The sources under ``root``, in reference order: the spec pin table(s),
    the views README, the model, the macro netlist, every ``views/*.lef`` and
    every ``views/**/*.lib``. Each one that is absent comes back as a skip with
    its reason."""
    sources = []

    def read(kind: str, path: Path, label: str, reason: str) -> None:
        if path.is_file():
            sources.append(Source(kind, label, path.read_text(encoding="utf-8")))
        else:
            sources.append(Source(kind, label, None, reason))

    for spec in specs or [SPEC]:
        read(
            "markdown",
            root / spec,
            f"spec:{spec}",
            f"{spec} not found -- no ratified pin table yet",
        )
    read("markdown", root / README, f"readme:{README}", f"{README} not found")
    read(
        "verilog",
        root / MODEL,
        f"verilog:{MODEL}",
        f"{MODEL} not found -- no behavioural model",
    )
    read(
        "spice",
        root / NETLIST,
        f"spice:{NETLIST}",
        f"{NETLIST} not found -- no macro netlist generated yet",
    )
    views = root / "views"
    lefs = sorted(views.glob("*.lef"))
    if not lefs:
        sources.append(
            Source(
                "lef",
                "lef:views",
                None,
                "no *.lef under views/ -- no abstract view generated yet",
            )
        )
    for path in lefs:
        read("lef", path, f"lef:{path.relative_to(root)}", "not found")
    libs = sorted(views.rglob("*.lib"))
    if not libs:
        sources.append(
            Source(
                "liberty",
                "liberty:views",
                None,
                "no *.lib under views/ -- no Liberty view generated yet",
            )
        )
    for path in libs:
        read("liberty", path, f"liberty:{path.relative_to(root)}", "not found")
    return sources


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check the macro's pin lists agree across its views."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="repository root (default: the one this file is in)",
    )
    parser.add_argument(
        "--spec",
        action="append",
        default=None,
        metavar="PATH",
        help="a spec Markdown file with a pin table, relative to --root (repeatable; default: "
        + SPEC
        + ")",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()

    report = validate(collect(root, args.spec))
    for line in report.skips:
        print(f"SKIP {line}")
    for line in report.parse_errors:
        print(f"FAIL {line}")
    for pair, pair_errors in report.pairs:
        if pair_errors:
            for line in pair_errors:
                print(f"FAIL {line}")
        else:
            print(f"PASS {pair}: pins agree")
    if not report.compared and report.skips:
        print(
            "NOTE: fewer than two sources are present and readable -- no pin list was cross-checked"
        )

    model = root / MODEL
    if model.is_file():
        smoke = smoke_iverilog(
            model, root / BENCH if (root / BENCH).is_file() else None
        )
    else:
        smoke = Smoke("skip", f"no model to compile -- {MODEL} not found")
    print(
        f"{smoke.status.upper()} iverilog"
        + (f": {smoke.detail}" if smoke.detail.strip() else "")
    )
    return 1 if report.errors or smoke.status == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
