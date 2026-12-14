# AI-Powered Data Analysis Agent

GitHub repository: [vatsalkalra1710-beep/data-analysis-agent](https://github.com/vatsalkalra1710-beep/data-analysis-agent).

A beginner-friendly Streamlit app for asking questions about CSV and Excel datasets. The model selects among predefined analysis tools; it cannot run generated Python or access arbitrary files. Analysis is performed with pandas, and charts are built from validated chart requests.

## Quick start (Windows PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Add an OpenAI API key to `.env` to enable natural-language chat. Never commit `.env`.

```text
OPENAI_API_KEY=your-key-here
OPENAI_MODEL=gpt-4.1-mini
AGENT_MAX_ITERATIONS=5
```

Run the tests and app:

```powershell
python -m pytest
python -m ruff check .
streamlit run app.py
```

Try `data/sample_sales.csv` or upload your own CSV, `.xlsx`, or `.xls` file. Example questions: “What is the average revenue?”, “Which department has the highest total revenue?”, “Show revenue versus units as a scatter plot”, or “Are there outliers in revenue?”

## How the pieces fit

```text
Streamlit app.py
  ├─ ingestion.py: in-memory file reading and validation
  ├─ agent.py: bounded OpenAI tool-call loop
  │    └─ tools.py: allowlisted JSON argument dispatch
  │         ├─ analysis.py: deterministic pandas operations
  │         └─ visualization.py: chart validation and rendering
  └─ persistence.py: SQLite chat text (dataset files are not stored)
```

The supported analyses include overview, numeric and categorical summaries, missing values, exact duplicate rows, Pearson/Spearman/Kendall correlations, 1.5-IQR outliers, and grouped sum/mean/median/min/max/count. Chart tools support histograms, bars, scatter plots, and box plots. Charts use at most 5,000 non-missing rows.

## Safety and limitations

- Uploads are parsed in memory and are not saved to disk. Limits are 50 MB, 1,000,000 rows, and 500 columns.
- The model can only call registered analysis functions. Tool names, JSON shape, columns, operations, and chart types are validated. No LLM-generated code is executed.
- Chat text is stored in `data/chat_history.db`; dataset contents are not persisted there. The current UI keeps the active conversation in Streamlit session state.
- Numeric answers are grounded in tool outputs, but an LLM can still misstate results. Review important calculations against the displayed summary or exported data.
- The included tests use synthetic data and a fake OpenAI client. A real API call requires a valid key, network access, and model availability.
- CSV delimiter/encoding inference is delegated to pandas. Excel reads the first worksheet only.

## Learning map

- `data_agent/ingestion.py`: bytes streams, file suffixes, validation, pandas DataFrames.
- `data_agent/analysis.py`: independent functions and pandas operations; easiest place to add analyses.
- `data_agent/tools.py`: JSON schemas and the allowlist that forms the model's safe tool boundary.
- `data_agent/agent.py`: model request → tool call → Python result → final response, bounded by a maximum number of tool turns.
- `data_agent/visualization.py`: validates chart choices before Matplotlib/Seaborn rendering.
- `data_agent/persistence.py`: parameterized SQLite operations.
- `app.py`: upload, dataset display, chat history, and chart presentation.
- `tests/`: small synthetic DataFrames and a fake model client; run with `python -m pytest`.

## GitHub readiness

The local Git repository is initialized. The linked GitHub repository is public. Inspect `git status`, and confirm `.env` is ignored before committing. The sample dataset is synthetic and safe to include.
