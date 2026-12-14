# Manual continuation guide

## 1. Objective and architecture

Build a Streamlit app for CSV/Excel upload and natural-language, data-grounded analysis. The main flow is `app.py` → `ingestion.py` → `agent.py` → allowlisted JSON tools in `tools.py` → deterministic pandas functions in `analysis.py`. Chart requests pass through `visualization.py`; chat text is optionally recorded in SQLite by `persistence.py`. The model never executes generated code.

## 2. Complete project structure

```text
.
├── .env.example
├── .gitignore
├── MANUAL_HANDOFF.md
├── README.md
├── app.py
├── pyproject.toml
├── data/
│   └── sample_sales.csv
├── data_agent/
│   ├── __init__.py
│   ├── agent.py
│   ├── analysis.py
│   ├── ingestion.py
│   ├── persistence.py
│   ├── tools.py
│   └── visualization.py
└── tests/
    ├── test_agent_persistence.py
    ├── test_analysis.py
    └── test_app.py
```

Runtime chat will create `data/chat_history.db`, which Git ignores via `*.db`.

## 3. Technologies and dependencies

Python 3.10+ (verified on Python 3.13.7), pandas, NumPy, Matplotlib, Seaborn, OpenAI Python SDK, Streamlit, openpyxl, python-dotenv; development: pytest and Ruff. Versions are bounded by minimums in `pyproject.toml`, not pinned.

## 4. Successfully implemented

- CSV and Excel uploads are parsed from memory; file type, emptiness, size, shape, and column names are validated.
- Overview, statistics, missing-value counts, duplicate rows, numeric correlations, IQR outlier detection, and group aggregates.
- Allowlisted model tools with JSON parsing, strict operation/column validation, and no arbitrary Python execution.
- Bounded OpenAI Chat Completions loop, configuration from environment, injectable client, and tool error handling.
- Session conversation state in Streamlit and SQLite storage of user/assistant text.
- Validated histogram, bar, scatter, and box chart specs, rendered in Streamlit.
- UI for upload, preview, types, summaries, missing values, and follow-up chat.
- Synthetic sample CSV and tests for operations, validation, tool dispatch, mock agent cycle, chart rendering, and SQLite.

## 5. Not implemented / limitations

- No live OpenAI API call has been made; a key/model must be configured to exercise the hosted path.
- SQLite records session turns, but the UI does not yet offer a session browser to reopen previous chats after a fresh browser session. Active follow-up context works during the Streamlit session.
- Excel uses the first worksheet; there is no worksheet selector.
- No deployment, authentication, multi-user isolation policy, or GitHub remote has been configured.
- Large-scale benchmarking, adversarial upload testing, and broad browser/UI integration tests remain to do.

## 6. Important files

- `app.py`: Streamlit flow and presentation.
- `data_agent/ingestion.py`: parsers, limits, and dataset validation.
- `data_agent/analysis.py`: reusable deterministic operations.
- `data_agent/tools.py`: schemas, allowlist, and validated tool execution.
- `data_agent/agent.py`: bounded tool-calling loop and response.
- `data_agent/visualization.py`: chart validation/specification and rendering.
- `data_agent/persistence.py`: parameterized SQLite CRUD helpers.
- `tests/`: synthetic tests; `README.md`: install and usage guide.

## 7. Exact setup and run commands (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
# Edit .env and set OPENAI_API_KEY to use AI answers.
python -m pytest
python -m ruff check .
streamlit run app.py
```

## 8. Current errors / unresolved issues

No known failing tests or lint issues in the last run. Live provider behavior remains unverified because no API credentials were supplied. Python setup initially lacked pytest; installing `pip install -e ".[dev]"` resolved that environment issue. The local Git repository is on `main`, tracking `origin/main` at the public GitHub repository `vatsalkalra1710-beep/data-analysis-agent`.

## 9. Tests completed and results

Latest verification: `python -m pytest` — 13 passed; `python -m ruff check .` — all checks passed. The UI smoke test renders the no-upload screen in Streamlit `AppTest` with no exceptions.

## 10. Exact next development steps

1. Run pytest and Ruff to confirm the latest test changes.
2. Start `streamlit run app.py`, upload `data/sample_sales.csv`, and check preview and summary tabs.
3. If an API key is available, test an average question, group aggregate, follow-up, chart request, invalid column, and provider error.
4. Consider a conversation-history browser that selects prior SQLite session IDs.
5. Add Excel worksheet selection and broader malformed-file/resource tests.
6. Inspect `git status` and `.env` ignore behavior before making any further commits. The source upload uses the GitHub connector rather than a local Git push.

## 11. API keys and environment

`.env.example` documents `OPENAI_API_KEY`, `OPENAI_MODEL` (default `gpt-4.1-mini`), and `AGENT_MAX_ITERATIONS` (default 5). Secret values are never committed or included in this guide. Only the API key is needed for agent responses.

## 12. Design decisions and assumptions

- File suffix chooses parser; uploads remain in memory. Limits: 50 MB, one million rows, 500 columns.
- First Excel worksheet only. Duplicate/empty names are rejected to keep tool column arguments unambiguous.
- Only enumerated tools and chart types are callable; data operations are Python, not generated code.
- Correlations are calculated only on numeric columns; outliers use the common 1.5-IQR rule.
- The app stores only chat text in SQLite, never dataset files. Active conversation context is also held in Streamlit session state.
- The app is a learning project, not a hosted multi-user service; no authentication is included.

## Exact next manual task

Run `python -m pytest` and `python -m ruff check .`, then launch the app with the sample CSV. Add an API key only if you want to verify the live OpenAI path.

## Ready-to-copy continuation prompt

> Continue the project in the current workspace. Read `MANUAL_HANDOFF.md` and `README.md` first. Re-run `python -m pytest` and `python -m ruff check .`, fix any regressions, and report the actual results. Then inspect the Streamlit UI path and improve recovery of prior SQLite conversations by adding a simple session selector, with tests for session listing/loading. Preserve the allowlisted-tool design, keep uploads in memory, never execute LLM-generated code, and update both documentation files with the work performed. Do not claim live OpenAI verification unless a real configured API call succeeds.
