"""Read and validate user-provided tabular files."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd


class DatasetError(ValueError):
    """Raised when an uploaded dataset cannot be read or is not usable."""


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_ROWS = 1_000_000
MAX_COLUMNS = 500


def load_dataset(file_name: str, content: bytes) -> pd.DataFrame:
    """Load CSV or Excel bytes without writing the upload to disk."""
    suffix = Path(file_name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise DatasetError("Unsupported file type. Upload a CSV or Excel (.xlsx, .xls) file.")
    if not content:
        raise DatasetError("The uploaded file is empty.")
    if len(content) > MAX_FILE_BYTES:
        raise DatasetError("The file exceeds the 50 MB upload limit.")

    try:
        stream = BytesIO(content)
        if suffix == ".csv":
            frame = pd.read_csv(stream, low_memory=False)
        else:
            frame = pd.read_excel(stream)
    except (UnicodeDecodeError, pd.errors.ParserError, ValueError, ImportError) as exc:
        raise DatasetError(f"Could not read the uploaded file: {exc}") from exc
    except Exception as exc:
        # Excel engines can surface several format-specific exceptions.
        raise DatasetError(f"Could not read the uploaded file: {exc}") from exc

    validate_dataset(frame)
    return frame


def validate_dataset(frame: pd.DataFrame) -> None:
    """Reject empty or excessively large tables and normalize column labels."""
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        raise DatasetError("The file must contain at least one data row and one column.")
    if frame.shape[0] > MAX_ROWS or frame.shape[1] > MAX_COLUMNS:
        raise DatasetError(
            f"Dataset is too large ({frame.shape[0]} rows, {frame.shape[1]} columns). "
            f"Limits are {MAX_ROWS:,} rows and {MAX_COLUMNS} columns."
        )
    if frame.columns.isna().any():
        raise DatasetError("Column names cannot be empty.")
    names = [str(column).strip() for column in frame.columns]
    if any(not name for name in names):
        raise DatasetError("Column names cannot be empty.")
    if len(set(names)) != len(names):
        raise DatasetError("Column names must be unique.")
    frame.columns = names


def dataset_overview(frame: pd.DataFrame) -> dict:
    """Return compact metadata useful to both the UI and the LLM."""
    return {
        "rows": int(frame.shape[0]),
        "columns": int(frame.shape[1]),
        "column_names": list(frame.columns),
        "data_types": {column: str(dtype) for column, dtype in frame.dtypes.items()},
        "missing_values": {column: int(count) for column, count in frame.isna().sum().items()},
        "duplicate_rows": int(frame.duplicated().sum()),
    }
