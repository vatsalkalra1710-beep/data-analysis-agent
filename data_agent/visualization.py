"""Safe chart specifications and Matplotlib rendering helpers."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from .ingestion import validate_dataset


def chart_spec(frame: pd.DataFrame, chart_type: str, x: str, y: str | None = None) -> dict:
    """Validate an LLM-requested chart and return a bounded set of source values."""
    validate_dataset(frame)
    if chart_type not in {"histogram", "bar", "scatter", "box"}:
        raise ValueError("chart_type must be histogram, bar, scatter, or box")
    if x not in frame.columns or (y is not None and y not in frame.columns):
        raise ValueError("Chart columns must match the dataset column names.")
    if chart_type == "histogram" and not pd.api.types.is_numeric_dtype(frame[x]):
        raise ValueError("Histogram requires a numeric x column.")
    if chart_type in {"scatter", "box"} and (y is None or not pd.api.types.is_numeric_dtype(frame[y])):
        raise ValueError(f"{chart_type} requires a numeric y column.")
    if chart_type == "scatter" and not pd.api.types.is_numeric_dtype(frame[x]):
        raise ValueError("Scatter requires numeric x and y columns.")
    data = frame[[x] + ([y] if y and y != x else [])].head(5000).dropna()
    return {
        "chart_type": chart_type, "x": x, "y": y,
        "data": data.astype(object).where(pd.notna(data), None).to_dict(orient="records"),
        "sampled": len(frame) > len(data),
    }


def render_chart(spec: dict):
    """Create a Matplotlib figure from a previously validated chart specification."""
    data = pd.DataFrame(spec["data"])
    chart_type, x, y = spec["chart_type"], spec["x"], spec.get("y")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    if chart_type == "histogram":
        sns.histplot(data=data, x=x, ax=ax)
    elif chart_type == "bar":
        if y:
            sns.barplot(data=data, x=x, y=y, errorbar=None, ax=ax)
        else:
            data[x].value_counts().head(30).plot(kind="bar", ax=ax)
    elif chart_type == "scatter":
        sns.scatterplot(data=data, x=x, y=y, ax=ax)
    elif chart_type == "box":
        sns.boxplot(data=data, x=x, y=y, ax=ax)
    ax.set_title(f"{y} by {x}" if y else f"Distribution of {x}")
    fig.tight_layout()
    return fig
