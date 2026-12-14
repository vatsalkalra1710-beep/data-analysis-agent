"""Deterministic analysis operations used by the UI and agent tools."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from .ingestion import validate_dataset


def overview(frame: pd.DataFrame) -> dict[str, Any]:
    validate_dataset(frame)
    return {
        "rows": len(frame),
        "columns": len(frame.columns),
        "column_names": list(frame.columns),
        "data_types": {str(k): str(v) for k, v in frame.dtypes.items()},
        "missing_values": {str(k): int(v) for k, v in frame.isna().sum().items()},
        "duplicate_rows": int(frame.duplicated().sum()),
        "sample": _json_safe(frame.head(5).to_dict(orient="records")),
    }


def describe(frame: pd.DataFrame, column: str | None = None) -> dict[str, Any]:
    validate_dataset(frame)
    if column is not None:
        _require_column(frame, column)
        columns = [column]
    else:
        columns = list(frame.columns)
    result = {}
    for name in columns:
        series = frame[name]
        if pd.api.types.is_numeric_dtype(series):
            stats = series.describe().to_dict()
            result[name] = {str(k): _number(v) for k, v in stats.items()}
        else:
            counts = series.astype("string").value_counts(dropna=False).head(10)
            result[name] = {
                "unique": int(series.nunique(dropna=True)),
                "top_values": {str(k): int(v) for k, v in counts.items()},
                "missing": int(series.isna().sum()),
            }
    return result


def missing_values(frame: pd.DataFrame) -> dict[str, Any]:
    validate_dataset(frame)
    counts = frame.isna().sum()
    return {
        "total_missing": int(counts.sum()),
        "by_column": {str(k): int(v) for k, v in counts.items()},
        "percent_by_column": {
            str(k): round(float(v / len(frame) * 100), 2) for k, v in counts.items()
        },
    }


def duplicates(frame: pd.DataFrame) -> dict[str, Any]:
    validate_dataset(frame)
    mask = frame.duplicated(keep="first")
    return {"count": int(mask.sum()), "row_indices": [int(i) for i in frame.index[mask][:100]]}


def correlations(frame: pd.DataFrame, method: str = "pearson") -> dict[str, Any]:
    validate_dataset(frame)
    if method not in {"pearson", "spearman", "kendall"}:
        raise ValueError("method must be pearson, spearman, or kendall")
    numeric = frame.select_dtypes(include="number")
    if numeric.shape[1] < 2:
        return {"method": method, "matrix": {}, "note": "At least two numeric columns are required."}
    matrix = numeric.corr(method=method).replace({np.nan: None})
    return {"method": method, "matrix": _json_safe(matrix.to_dict())}


def outliers(frame: pd.DataFrame, column: str | None = None) -> dict[str, Any]:
    validate_dataset(frame)
    numeric = frame.select_dtypes(include="number")
    columns = [column] if column is not None else list(numeric.columns)
    result = {}
    for name in columns:
        _require_column(frame, name)
        if not pd.api.types.is_numeric_dtype(frame[name]):
            raise ValueError(f"Column '{name}' is not numeric.")
        values = frame[name].dropna()
        if values.empty:
            result[name] = {"count": 0, "lower_bound": None, "upper_bound": None, "values": []}
            continue
        q1, q3 = values.quantile([0.25, 0.75])
        spread = q3 - q1
        lower, upper = float(q1 - 1.5 * spread), float(q3 + 1.5 * spread)
        mask = (frame[name] < lower) | (frame[name] > upper)
        rows = frame.loc[mask, [name]].head(100)
        result[name] = {
            "count": int(mask.sum()), "lower_bound": lower, "upper_bound": upper,
            "values": [{"index": int(i), "value": _number(v)} for i, v in rows[name].items()],
        }
    return result


def group_aggregate(
    frame: pd.DataFrame, group_by: str, metric: str, operation: str = "mean"
) -> dict[str, Any]:
    validate_dataset(frame)
    _require_column(frame, group_by)
    _require_column(frame, metric)
    if operation not in {"sum", "mean", "median", "min", "max", "count"}:
        raise ValueError("operation must be sum, mean, median, min, max, or count")
    if operation != "count" and not pd.api.types.is_numeric_dtype(frame[metric]):
        raise ValueError(f"Metric '{metric}' must be numeric for {operation}.")
    grouped = frame.groupby(group_by, dropna=False)[metric]
    values = getattr(grouped, operation)().sort_values(ascending=False)
    return {
        "group_by": group_by, "metric": metric, "operation": operation,
        "results": [{"group": _json_safe(key), "value": _number(value)} for key, value in values.items()],
    }


def _require_column(frame: pd.DataFrame, column: str) -> None:
    if column not in frame.columns:
        raise ValueError(f"Unknown column '{column}'. Available columns: {', '.join(frame.columns)}")


def _number(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    return value


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, (np.integer, np.floating)):
        return _number(value)
    if pd.isna(value) if not isinstance(value, (dict, list, tuple)) else False:
        return None
    if isinstance(value, (pd.Timestamp, np.datetime64)):
        return str(value)
    return value
