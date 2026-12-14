"""CSV export helpers (export time is never included in any measurement)."""

from __future__ import annotations

import io

import numpy as np
import pandas as pd

from algorithms import ArithmeticResult

STATUS_LABELS = np.array(["Composite", "Prime", "Neither"])


def result_columns(result: ArithmeticResult) -> dict[str, np.ndarray]:
    """Zero-copy NumPy views of a result's arrays for indices 1..N."""
    n_max = result.n_max
    columns: dict[str, np.ndarray] = {"Number": np.arange(1, n_max + 1, dtype=np.int64)}
    status = np.frombuffer(bytes(result.is_prime), dtype=np.uint8)[1:].astype(np.int8)
    status[0] = 2  # n = 1 is neither prime nor composite
    columns["status_code"] = status
    for name, label in (("phi", "φ(n)"), ("tau", "τ(n)"), ("sigma", "σ(n)")):
        values = getattr(result, name)
        if values is not None:
            columns[label] = np.frombuffer(values, dtype=np.int64)[1:]
    return columns


def frame_from_columns(columns: dict[str, np.ndarray], index: np.ndarray | slice) -> pd.DataFrame:
    """Build a display DataFrame for the given row selection only."""
    data = {"Number": columns["Number"][index],
            "Prime Status": STATUS_LABELS[columns["status_code"][index]]}
    for label in ("φ(n)", "τ(n)", "σ(n)"):
        if label in columns:
            data[label] = columns[label][index]
    return pd.DataFrame(data)


def result_to_csv_bytes(result: ArithmeticResult, index: np.ndarray | slice | None = None) -> bytes:
    """Serialise all (or the selected) rows of a result to UTF-8 CSV with BOM (Excel friendly)."""
    columns = result_columns(result)
    frame = frame_from_columns(columns, slice(None) if index is None else index)
    frame = frame.rename(columns={"φ(n)": "phi(n)", "τ(n)": "tau(n)", "σ(n)": "sigma(n)"})
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8-sig")


def dataframe_to_csv_bytes(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False).encode("utf-8-sig")
