"""Read ngspice wrdata tables written with wr_singlescale and wr_vecnames."""

import math


def read_traces(path, signals):
    """Return the independent axis and the requested voltage columns in file order."""
    with path.open() as src:
        header = src.readline().split()[1:]  # independent variable, then saved vectors
        if header != [f"v({s})" for s in signals]:
            raise ValueError(f"{path}: unexpected waveform columns")
        rows = [tuple(map(float, line.split())) for line in src]
    if not rows or any(
        len(row) != len(signals) + 1 or not all(map(math.isfinite, row)) for row in rows
    ):
        raise ValueError(f"{path}: empty, ragged or nonfinite waveform")
    axis, *columns = zip(*rows, strict=True)
    return axis, dict(zip(signals, columns, strict=True))
