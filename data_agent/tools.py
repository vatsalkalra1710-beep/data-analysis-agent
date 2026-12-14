"""Allowlisted, argument-validated operations exposed to the language model."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import pandas as pd

from . import analysis
from .visualization import chart_spec

TOOL_DEFINITIONS = [
    {"type": "function", "function": {"name": "get_overview", "description": "Get dataset shape, columns, types, missing values, duplicate count, and a small preview.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "describe_data", "description": "Get descriptive statistics for all columns or one named column.", "parameters": {"type": "object", "properties": {"column": {"type": ["string", "null"], "description": "Optional exact column name."}}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "analyze_missing_values", "description": "Count missing values overall and by column.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "find_duplicates", "description": "Count exact duplicate rows and report up to 100 row indices.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "correlation_analysis", "description": "Calculate correlations among numeric columns.", "parameters": {"type": "object", "properties": {"method": {"type": "string", "enum": ["pearson", "spearman", "kendall"]}}, "required": ["method"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "detect_outliers", "description": "Find numeric outliers using the 1.5 IQR rule, optionally for one column.", "parameters": {"type": "object", "properties": {"column": {"type": ["string", "null"]}}, "additionalProperties": False}}},
    {"type": "function", "function": {"name": "group_aggregate", "description": "Group by a categorical column and aggregate a metric.", "parameters": {"type": "object", "properties": {"group_by": {"type": "string"}, "metric": {"type": "string"}, "operation": {"type": "string", "enum": ["sum", "mean", "median", "min", "max", "count"]}}, "required": ["group_by", "metric", "operation"], "additionalProperties": False}}},
    {"type": "function", "function": {"name": "create_chart", "description": "Create a chart when a visual helps. Use histogram for one numeric column, bar for category counts or aggregation, scatter for numeric relationships, and box for numeric values by category.", "parameters": {"type": "object", "properties": {"chart_type": {"type": "string", "enum": ["histogram", "bar", "scatter", "box"]}, "x": {"type": "string"}, "y": {"type": ["string", "null"]}}, "required": ["chart_type", "x", "y"], "additionalProperties": False}}},
]

TOOL_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "get_overview": analysis.overview,
    "describe_data": analysis.describe,
    "analyze_missing_values": analysis.missing_values,
    "find_duplicates": analysis.duplicates,
    "correlation_analysis": analysis.correlations,
    "detect_outliers": analysis.outliers,
    "group_aggregate": analysis.group_aggregate,
    "create_chart": chart_spec,
}


def execute_tool(name: str, arguments: str | dict[str, Any], frame: pd.DataFrame) -> str:
    """Run only a registered analysis function and return JSON-safe text."""
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Tool '{name}' is not allowed.")
    try:
        parsed = json.loads(arguments) if isinstance(arguments, str) else arguments
    except json.JSONDecodeError as exc:
        raise ValueError("Tool arguments must be valid JSON.") from exc
    if not isinstance(parsed, dict):
        raise TypeError("Tool arguments must be a JSON object.")
    try:
        result = TOOL_FUNCTIONS[name](frame, **parsed)
    except TypeError as exc:
        raise ValueError(f"Invalid arguments for {name}: {exc}") from exc
    return json.dumps(result, ensure_ascii=False, allow_nan=False, default=str)
