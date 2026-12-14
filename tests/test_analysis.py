from io import BytesIO

import pandas as pd
import pytest

from data_agent.analysis import (
    correlations,
    describe,
    duplicates,
    group_aggregate,
    missing_values,
    outliers,
)
from data_agent.ingestion import DatasetError, dataset_overview, load_dataset, validate_dataset
from data_agent.tools import execute_tool
from data_agent.visualization import chart_spec, render_chart


@pytest.fixture
def sample():
    return pd.DataFrame({
        "department": ["A", "A", "B", "B", "B"],
        "salary": [10, 20, 30, 40, 1000],
        "score": [1, 2, 3, 4, 5],
        "note": [None, "x", "x", "y", "y"],
    })


def test_csv_ingestion_and_overview():
    frame = load_dataset("tiny.csv", b"name,value\nalpha,2\nbeta,3\n")
    assert frame.shape == (2, 2)
    assert dataset_overview(frame)["rows"] == 2


def test_excel_ingestion():
    workbook = BytesIO()
    pd.DataFrame({"amount": [2, 3]}).to_excel(workbook, index=False)
    frame = load_dataset("tiny.xlsx", workbook.getvalue())
    assert frame["amount"].tolist() == [2, 3]


def test_ingestion_rejects_unsupported_and_empty():
    with pytest.raises(DatasetError):
        load_dataset("data.json", b"{}")
    with pytest.raises(DatasetError):
        load_dataset("empty.csv", b"")


def test_validate_rejects_duplicate_column_names():
    with pytest.raises(DatasetError, match="unique"):
        validate_dataset(pd.DataFrame([[1, 2]], columns=["x", "x"]))


def test_missing_duplicates_and_describe(sample):
    assert missing_values(sample)["total_missing"] == 1
    assert duplicates(pd.concat([sample, sample.iloc[[0]]]))["count"] == 1
    assert describe(sample, "salary")["salary"]["mean"] == 220


def test_correlation_and_iqr_outlier(sample):
    result = correlations(sample)
    assert result["matrix"]["salary"]["score"] > 0
    assert outliers(sample, "salary")["salary"]["count"] == 1


def test_group_aggregate(sample):
    result = group_aggregate(sample, "department", "salary", "mean")
    assert result["results"][0] == {"group": "B", "value": pytest.approx(356.6666667)}


def test_invalid_columns_and_operations(sample):
    with pytest.raises(ValueError, match="Unknown column"):
        group_aggregate(sample, "missing", "salary")
    with pytest.raises(ValueError, match="operation"):
        group_aggregate(sample, "department", "salary", "median-ish")


def test_tools_are_allowlisted_and_argument_checked(sample):
    assert '"mean"' in execute_tool("describe_data", '{"column":"salary"}', sample)
    with pytest.raises(ValueError, match="not allowed"):
        execute_tool("run_python", "{}", sample)
    with pytest.raises(ValueError, match="Invalid arguments"):
        execute_tool("get_overview", '{"anything":1}', sample)


def test_chart_validation(sample):
    spec = chart_spec(sample, "scatter", "salary", "score")
    assert spec["chart_type"] == "scatter"
    with pytest.raises(ValueError, match="numeric x"):
        chart_spec(sample, "scatter", "department", "score")
    figure = render_chart(chart_spec(sample, "histogram", "salary"))
    assert figure.axes
