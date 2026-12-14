from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_streamlit_app_renders_without_uploaded_file():
    app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=20)
    assert not app.exception
    assert any("Upload a CSV or Excel file" in item.value for item in app.info)
