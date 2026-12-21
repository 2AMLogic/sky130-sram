"""Replay a retained ngspice deck from a recorded run, from wherever its
evidence bundle lives now.

GENERIC CORE: a recorded ``run`` keeps each point's composed deck beside its
raw log in ``sim/<slug>/corners/<record-id>/`` and freezes the exact
``tb.json`` and netlist fragment bytes into that bundle's ``frozen/``. The
deck names those inputs, and the PDK's model library, by *absolute* path --
which is what ties a sweep to the captured bytes, and what breaks once the
checkout moves or the producing directory is gone. :func:`rebind_deck`
rewrites exactly those harness-owned ``.include`` / ``.lib`` lines to where
the frozen fragment and the locally resolved PDK live now, and leaves every
other line (model sections, options, stimulus, seed) as recorded;
:func:`run_replay` simulates that scratch copy and compares its measurements
with the retained log's. Nothing is written into the bundle, so the retained
deck, log and record stay byte-identical (``cli`` checks that they did).

Before anything is simulated :func:`locate` binds the deck to a finished
record of the same bundle, :func:`read_record` reads the input hashes and
the raw-evidence index the record states, :func:`verify_frozen` checks the
bundle's frozen inputs against those hashes and :func:`check_pdk` refuses a
PDK that is not the one the record names. A missing or altered frozen input
is refused (:class:`ReplayError`), never replayed around.

The record is Markdown (``report.render_markdown``), so :func:`parse_record`
is that writer's inverse for the fields a replay needs; a change to the
provenance, raw-evidence or environment layout there must keep it in step
(``tests/test_replay.py`` round-trips the two).
"""

from __future__ import annotations

import hashlib
import math
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from .pdk import Pdk
from .report import EVIDENCE_DIR, RECORDS_DIR, RECORD_ID_RE, record_exists
from .runner import (
    ACCEPTED_EXIT_CODES,
    DEFAULT_TIMEOUT_S,
    NGSPICE,
    NgspiceMissing,
    _ERROR_RE,
    _timeout_stream,
    absolute_path,
    parse_measurements,
)
from .testbench import directive_kind


class ReplayError(RuntimeError):
    """A retained deck cannot be replayed as the evidence it claims to be."""


@dataclass(frozen=True)
class RetainedDeck:
    """A retained deck's place in the evidence layout: ``path`` is
    ``<experiment_dir>/corners/<record_id>/<corner_id>.spice``."""

    path: Path
    experiment_dir: Path
    record_id: str
    bundle: Path
    corner_id: str
    record_path: Path


@dataclass(frozen=True)
class RawEvidence:
    """One point in the record's raw-evidence index: its status and the
    experiment-relative paths of its log and deck, as the record states
    them."""

    corner_id: str
    status: str
    log: str
    deck: str


@dataclass
class RecordProvenance:
    """What a finished record states about its inputs, its PDK and its raw
    evidence -- the fields a replay needs (:func:`parse_record`)."""

    record_id: str
    experiment: str
    manifest_sha256: str
    netlist_sha256: str
    retained_manifest: str
    retained_netlist: str
    pdk_name: str
    pdk_variant: str
    pdk_version: str
    ngspice: str
    points: dict[str, RawEvidence] = field(default_factory=dict)


_HEADING = re.compile(r"^#{1,6} ")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_TITLE = "# "
_EXPERIMENT = "**Experiment**: "
_RAW_POINT = re.compile(
    r"^- `(?P<corner_id>[^`]+)` (?P<status>\w+): "
    r"log `(?P<log>[^`]+)`, deck `(?P<deck>[^`]+)`(?: — .*)?$"
)
_PDK_LINE = re.compile(
    r"^- PDK: (?P<name>\S+) (?P<variant>\S+) \((?P<version>.+), via (?P<via>.+)\)$"
)
_NGSPICE_LINE = re.compile(r"^- ngspice: (?P<version>.+)$")


def _section(text: str, title: str) -> list[str]:
    """The lines under ``## <title>`` up to the next heading; ``[]`` if absent."""
    lines = text.splitlines()
    start = next(
        (i + 1 for i, line in enumerate(lines) if line.strip() == f"## {title}"), None
    )
    if start is None:
        return []
    end = next((i for i in range(start, len(lines)) if _HEADING.match(lines[i])), len(lines))
    return lines[start:end]


def _field(lines: list[str], label: str) -> str:
    """The back-quoted value of the record's ``- **<label>**: `value``` line."""
    prefix = f"- **{label}**: `"
    for line in lines:
        if line.startswith(prefix) and line.endswith("`"):
            return line[len(prefix):-1]
    raise ReplayError(f"the record does not state {label!r}")


def _one(text: str, prefix: str, what: str) -> str:
    """The first line of ``text`` that starts with ``prefix``, without it."""
    line = next((l for l in text.splitlines() if l.startswith(prefix)), None)
    if line is None or not line[len(prefix):].strip():
        raise ReplayError(f"the record has no {what}")
    return line[len(prefix):].strip()


def parse_record(text: str) -> RecordProvenance:
    """Read the provenance, raw-evidence and environment fields a replay
    needs out of a rendered record, or raise :class:`ReplayError` naming the
    first one that is missing or malformed. The inverse of
    ``report.render_markdown`` for those fields; nothing is defaulted."""
    record_id = _one(text, _TITLE, "title (record id)")
    experiment = _one(text, _EXPERIMENT, "**Experiment** line")
    provenance = _section(text, "Input provenance")
    hashes = {
        label: _field(provenance, label)
        for label in ("Manifest SHA-256", "Netlist fragment SHA-256")
    }
    for label, value in hashes.items():
        if not _SHA256.fullmatch(value):
            raise ReplayError(f"the record's {label!r} is not a SHA-256 digest: {value!r}")
    raw = _section(text, "Raw evidence")
    points: dict[str, RawEvidence] = {}
    for line in raw:
        match = _RAW_POINT.match(line)
        if match:
            points[match["corner_id"]] = RawEvidence(
                match["corner_id"], match["status"], match["log"], match["deck"]
            )
    environment = _section(text, "Environment")
    pdk = next((m for m in map(_PDK_LINE.match, environment) if m), None)
    if pdk is None:
        raise ReplayError("the record's Environment section does not state its PDK")
    ngspice = next((m for m in map(_NGSPICE_LINE.match, environment) if m), None)
    if ngspice is None:
        raise ReplayError("the record's Environment section does not state its ngspice")
    return RecordProvenance(
        record_id=record_id,
        experiment=experiment,
        manifest_sha256=hashes["Manifest SHA-256"],
        netlist_sha256=hashes["Netlist fragment SHA-256"],
        retained_manifest=_field(provenance, "Retained manifest"),
        retained_netlist=_field(provenance, "Retained netlist fragment"),
        pdk_name=pdk["name"],
        pdk_variant=pdk["variant"],
        pdk_version=pdk["version"],
        ngspice=ngspice["version"],
        points=points,
    )


def locate(deck: str | Path) -> RetainedDeck:
    """Bind ``deck`` to the evidence layout, or refuse.

    A retained deck is ``sim/<experiment-slug>/corners/<record-id>/<deck>.spice``
    whose bundle has a finished record ``records/<record-id>.md``. A scratch
    deck (``--no-write``, ``selftest``) and a bundle left ``INCOMPLETE`` are
    diagnostics, not evidence, and are refused here, before any input is
    read or simulated.
    """
    deck = absolute_path(deck)
    if not deck.is_file():
        raise ReplayError(f"no deck at {deck}")
    if deck.suffix != ".spice":
        raise ReplayError(f"{deck} is not a .spice deck")
    bundle = deck.parent
    record_id = bundle.name
    experiment_dir = bundle.parent.parent
    if bundle.parent.name != EVIDENCE_DIR or not RECORD_ID_RE.fullmatch(record_id):
        raise ReplayError(
            f"{deck} is not a retained deck: expected the evidence layout "
            f"sim/<experiment-slug>/{EVIDENCE_DIR}/<record-id>/<deck>.spice "
            "(a --no-write or selftest deck is scratch, not evidence)"
        )
    record_path = experiment_dir / RECORDS_DIR / f"{record_id}.md"
    if not record_exists(experiment_dir, record_id):
        raise ReplayError(
            f"no finished record at {record_path}: a bundle without its record "
            "is INCOMPLETE diagnostics, not evidence to replay"
        )
    return RetainedDeck(deck, experiment_dir, record_id, bundle, deck.stem, record_path)


def _in_bundle(ref: str, record_id: str) -> bool:
    """Does the experiment-relative ``ref`` name a file inside this bundle?"""
    return ".." not in Path(ref).parts and ref.startswith(f"{EVIDENCE_DIR}/{record_id}/")


def read_record(retained: RetainedDeck) -> RecordProvenance:
    """Parse the bundle's record, checking it describes this bundle.

    The record must carry the bundle's record id, name the experiment the
    deck sits under, and keep every retained input and raw-evidence file
    it names inside this bundle -- so a deck cannot be replayed against
    the record of another bundle, or through a path that escapes it.
    """
    try:
        text = retained.record_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ReplayError(f"could not read {retained.record_path}: {exc}") from exc
    provenance = parse_record(text)
    if provenance.record_id != retained.record_id:
        raise ReplayError(
            f"{retained.record_path} is record {provenance.record_id}, "
            f"not {retained.record_id}"
        )
    if provenance.experiment != retained.experiment_dir.name:
        raise ReplayError(
            f"record {retained.record_id} belongs to experiment {provenance.experiment!r}, "
            f"but the deck sits under {retained.experiment_dir}"
        )
    named = [("retained manifest", provenance.retained_manifest),
             ("retained netlist fragment", provenance.retained_netlist)]
    named += [
        (f"{point.corner_id} {kind}", ref)
        for point in provenance.points.values()
        for kind, ref in (("log", point.log), ("deck", point.deck))
    ]
    for label, ref in named:
        if not _in_bundle(ref, retained.record_id):
            raise ReplayError(
                f"record {retained.record_id} names its {label} at {ref!r}, "
                f"which is not inside this bundle ({EVIDENCE_DIR}/{retained.record_id}/)"
            )
    return provenance


def sha256_of(path: Path) -> str:
    """SHA-256 of ``path``'s bytes, as the record states its input hashes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_frozen(
    experiment_dir: Path, provenance: RecordProvenance
) -> tuple[Path, Path]:
    """The bundle's frozen manifest and fragment, checked against the record.

    Raises :class:`ReplayError` naming the file when either is missing or
    its SHA-256 is not the one the record states. Returns the two paths;
    nothing is simulated around a refused input.
    """
    located: list[Path] = []
    checks = (
        ("manifest", provenance.retained_manifest, provenance.manifest_sha256),
        ("netlist fragment", provenance.retained_netlist, provenance.netlist_sha256),
    )
    for label, ref, expected in checks:
        path = experiment_dir / ref
        if not path.is_file():
            raise ReplayError(
                f"the bundle's frozen {label} is missing: {path}; the recorded "
                "inputs are not available to replay"
            )
        actual = sha256_of(path)
        if actual != expected:
            raise ReplayError(
                f"the bundle's frozen {label} does not match the record: {path}\n"
                f"  record SHA-256: {expected}\n"
                f"  file SHA-256:   {actual}"
            )
        located.append(path)
    return located[0], located[1]


def check_pdk(pdk: Pdk, provenance: RecordProvenance) -> str | None:
    """Is ``pdk`` the install the record names?

    A different PDK name or variant is refused. A different install revision
    of the same variant is reported as the returned warning (the models may
    differ; the measurement comparison shows whether they did), ``None``
    when it matches.
    """
    if (pdk.name, pdk.variant) != (provenance.pdk_name, provenance.pdk_variant):
        raise ReplayError(
            f"the resolved PDK {pdk.name}/{pdk.variant} is not the one the record "
            f"names, {provenance.pdk_name}/{provenance.pdk_variant}; replay needs "
            "a matching install"
        )
    if pdk.version != provenance.pdk_version:
        return (
            f"the resolved {pdk.variant} install is revision {pdk.version}, the "
            f"record's was {provenance.pdk_version}; the models may differ"
        )
    return None


_LIB_LINE = re.compile(r'^(\.lib(?:rary)?\s+)"([^"]*)"(\s+\S+\s*)$', re.IGNORECASE)
_INCLUDE_LINE = re.compile(r'^(\.inc(?:lude)?\s+)"([^"]*)"(\s*)$', re.IGNORECASE)


def _names_a_file(line: str) -> bool:
    """Does ``line`` start with an ``.include`` / ``.lib`` card, in any
    spelling ngspice honors (``testbench.directive_kind``)?"""
    words = line.lstrip().split(None, 1)
    return bool(words) and directive_kind(words[0]) in (".include", ".lib")


def rebind_deck(text: str, pdk: Pdk, frozen_netlist: Path) -> str:
    """``text`` with its harness-owned file references pointed at ``pdk`` and
    ``frozen_netlist``; every other line byte-for-byte as recorded.

    The harness owns exactly three kinds of line in a composed deck: the
    PDK design include, one ``.lib`` per corner section, and the testbench
    include of the frozen fragment. Each is rewritten to where that file
    lives now. All model library cards must name the same recorded absolute
    path ending in the configured variant and model library path. A file
    card that is none of these -- a block-specific include or library, a
    design include the resolved PDK config does not name, or a spelling
    the patterns do not cover -- is refused rather than left pointing at
    a stale path.
    """
    fragment = frozen_netlist.name
    design = Path(pdk.design_include_rel).name if pdk.design_include_rel else None
    model_parts = (Path(pdk.variant) / pdk.model_lib_rel).parts
    recorded_lib: Path | None = None
    out: list[str] = []
    for line in text.split("\n"):
        lib = _LIB_LINE.match(line)
        if lib:
            old_lib = Path(lib.group(2))
            if (not old_lib.is_absolute()
                    or old_lib.parts[-len(model_parts):] != model_parts
                    or (recorded_lib is not None and old_lib != recorded_lib)):
                raise ReplayError(
                    f"the retained deck loads library {old_lib}, which does not name the "
                    "recorded PDK model library; the replay only rebinds the "
                    "file references the harness owns"
                )
            recorded_lib = old_lib
            out.append(f'{lib.group(1)}"{absolute_path(pdk.model_lib)}"{lib.group(3)}')
            continue
        include = _INCLUDE_LINE.match(line)
        if include:
            old = include.group(2)
            name = Path(old).name
            if name == fragment:
                target = absolute_path(frozen_netlist)
            elif design is None:
                raise ReplayError(
                    f"the retained deck includes the PDK design include {old}, but the "
                    f"resolved {pdk.name}/{pdk.variant} names no design_include; the "
                    "recorded models cannot be reproduced"
                )
            elif name == design:
                target = absolute_path(pdk.design_include)
            else:
                raise ReplayError(
                    f"the retained deck includes {old}, which is neither the frozen "
                    "fragment nor the PDK design include; the replay only rebinds the "
                    "file references the harness owns"
                )
            out.append(f'{include.group(1)}"{target}"{include.group(3)}')
            continue
        if _names_a_file(line):
            raise ReplayError(
                f"deck line {line.strip()!r} names a file the replay could not rebind; "
                "refusing to run it against a stale path"
            )
        out.append(line)
    return "\n".join(out)


@dataclass
class ReplayResult:
    """Outcome of one replayed deck. ``status`` is ``ok`` (the simulator ran
    clean and every measurement equals the retained log's), ``mismatch`` (it
    ran clean but the measurements differ) or ``failed`` (the simulator did
    not run clean); only ``ok`` is a successful replay."""

    status: str
    measurements: dict[str, float] = field(default_factory=dict)
    retained: dict[str, float] = field(default_factory=dict)
    seconds: float = 0.0
    deck: Path | None = None
    log: Path | None = None
    message: str = ""


def run_replay(
    text: str,
    retained_log: str,
    corner_id: str,
    workdir: Path,
    timeout_s: int = DEFAULT_TIMEOUT_S,
) -> ReplayResult:
    """Simulate the (already rebound) deck ``text`` in ``workdir`` and compare.

    The deck is written to ``workdir/<corner_id>.spice`` and ngspice's
    output to ``workdir/<corner_id>.log`` -- both scratch, never the bundle.
    Measurements are parsed from both that output and ``retained_log`` (the
    bundle's raw log of the recorded run) with the runner's own parser, so
    the two are compared on equal terms. Never raises for simulation
    failure; a missing simulator raises :class:`NgspiceMissing`.
    """
    workdir = absolute_path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    deck = workdir / f"{corner_id}.spice"
    log = workdir / f"{corner_id}.log"
    deck.write_text(text)
    retained = parse_measurements(retained_log)
    refs = {"deck": deck, "log": log}
    started = time.monotonic()
    try:
        proc = subprocess.run(
            [NGSPICE, "-b", str(deck)],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            cwd=workdir,
            check=False,
        )
        output = proc.stdout + "\n" + proc.stderr
        returncode = proc.returncode
    except FileNotFoundError as exc:
        raise NgspiceMissing(str(exc)) from exc
    except subprocess.TimeoutExpired as exc:
        partial = "".join(
            chunk if chunk.endswith("\n") else chunk + "\n"
            for chunk in (
                _timeout_stream(exc.stdout), _timeout_stream(exc.stderr)
            )
            if chunk
        )
        log.write_text(partial + f"TIMEOUT after {timeout_s}s\n")
        return ReplayResult(
            "failed", retained=retained, seconds=time.monotonic() - started,
            message=f"ngspice timed out after {timeout_s}s", **refs,
        )
    elapsed = time.monotonic() - started
    log.write_text(output)

    measurements = parse_measurements(output)
    first_error = next(
        (line.strip() for line in output.splitlines() if _ERROR_RE.match(line)), ""
    )
    bad_exit = returncode not in ACCEPTED_EXIT_CODES
    nonfinite = [n for n, v in measurements.items() if not math.isfinite(v)]
    if first_error or bad_exit:
        message = first_error or f"ngspice exit {returncode}"
        if first_error and bad_exit:
            message = f"ngspice exit {returncode}: {first_error}"
        return ReplayResult(
            "failed", measurements, retained, elapsed, message=message, **refs
        )
    if nonfinite:
        return ReplayResult(
            "failed", measurements, retained, elapsed,
            message="nonfinite measurement(s): "
            + ", ".join(f"{n}={measurements[n]!r}" for n in nonfinite),
            **refs,
        )
    if measurements != retained:
        return ReplayResult(
            "mismatch", measurements, retained, elapsed,
            message="replayed measurements differ from the retained log", **refs,
        )
    return ReplayResult("ok", measurements, retained, elapsed, **refs)


def snapshot(*roots: Path) -> dict[str, str]:
    """``absolute path -> SHA-256`` for every regular file under each root
    (a file root is one entry). Two snapshots of the same roots are equal
    only if no file was added, removed or rewritten between them -- the
    check that a replay left the retained evidence byte-identical."""
    files: list[Path] = []
    for root in roots:
        root = absolute_path(root)
        if root.is_dir():
            files.extend(sorted(p for p in root.rglob("*") if p.is_file()))
        else:
            files.append(root)
    return {str(path): sha256_of(path) for path in files}
