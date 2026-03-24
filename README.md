# Google Playwright Automation — Beginner's Complete Guide

A production-ready Python + Playwright automation project that tests
Google's **search** and **click** features, with a live visual popup,
an MCP server for Claude integration, and an HTML test report.

---

## Architecture — How Everything Connects

```
┌─────────────────────────────────────────────────────────────────────┐
│                        YOUR MACHINE                                 │
│                                                                     │
│  ┌──────────────┐   stdio/JSON-RPC   ┌──────────────────────────┐  │
│  │  Claude Code │ ◄────────────────► │   MCP Server             │  │
│  │  (AI Client) │                    │   mcp_server/server.py   │  │
│  └──────────────┘                    └────────────┬─────────────┘  │
│                                                   │ subprocess     │
│                                                   ▼                │
│                                      ┌──────────────────────────┐  │
│  ┌──────────────┐    fixtures        │   pytest Test Runner     │  │
│  │  conftest.py │ ◄────────────────► │   tests/test_search.py   │  │
│  │  (setup /    │                    │   tests/test_click.py    │  │
│  │   teardown)  │                    └────────────┬─────────────┘  │
│  └──────────────┘                                 │ Playwright API │
│                                                   ▼                │
│  ┌──────────────┐    element ops     ┌──────────────────────────┐  │
│  │ utils/       │ ◄────────────────► │   Playwright Engine      │  │
│  │ visual_helper│                    │   (controls the browser) │  │
│  │ browser_     │                    └────────────┬─────────────┘  │
│  │ helper       │                                 │ CDP Protocol   │
│  └──────────────┘                                 ▼                │
│                                      ┌──────────────────────────┐  │
│  ┌──────────────┐    tkinter popup   │  Chromium Browser Window │  │
│  │  Popup       │ ◄────────────────► │  (visible on screen)     │  │
│  │  Overlay     │    (side-by-side)  └────────────┬─────────────┘  │
│  └──────────────┘                                 │ HTTPS          │
│                                                   ▼                │
│                                      ┌──────────────────────────┐  │
│                                      │   google.com             │  │
│                                      │   (the web application   │  │
│                                      │    being tested)         │  │
│                                      └──────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘

Data flow for a single test:
  pytest → conftest.py (opens browser) → test function runs
        → visual_helper shows popup  → Playwright clicks/types
        → browser_helper takes screenshot → test asserts result
        → conftest.py closes context → report generated
```

---

## Project Structure

```
googleplaywright/
│
├── README.md                ← You are here — the full guide
├── requirements.txt         ← pip packages to install
├── pytest.ini               ← pytest settings
├── .mcp.json                ← tells Claude Code where the MCP server is
│
├── config/
│   └── settings.py          ← ONE place to control all settings
│
├── tests/
│   ├── conftest.py          ← shared fixtures (browser setup/teardown)
│   ├── test_search.py       ← 4 tests for the Google search feature
│   └── test_click.py        ← 5 tests for click interactions
│
├── utils/
│   ├── visual_helper.py     ← floating popup + element highlighter
│   └── browser_helper.py   ← reusable Playwright helpers
│
├── mcp_server/
│   └── server.py            ← MCP server (Claude ↔ tests bridge)
│
└── reports/
    ├── report.html          ← auto-generated HTML test report
    ├── screenshots/         ← PNG screenshots taken during tests
    └── videos/              ← MP4 recordings of each test
```

---

## Step 1 — Install Python

If you don't already have Python:

1. Go to https://python.org/downloads
2. Download Python 3.11 or newer
3. During install, check **"Add Python to PATH"**
4. Verify in a terminal:

```bash
python --version
# Should print: Python 3.11.x (or newer)
```

---

## Step 2 — Create a Virtual Environment

A virtual environment is an isolated box for your project's packages.
It prevents conflicts with other Python projects on your machine.

```bash
# Navigate to the project folder
cd C:\ASDE

# Create the virtual environment (only do this once)
python -m venv .venv

# Activate it — Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Activate it — Windows (Command Prompt)
.venv\Scripts\activate.bat

# You'll see (.venv) at the start of your prompt when it's active
```

---

## Step 3 — Install the Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- **playwright** — the browser automation engine
- **pytest** — the test runner
- **pytest-playwright** — connects pytest to playwright
- **pytest-html** — generates an HTML report after each run
- **mcp** — the Model Context Protocol library for Claude integration

---

## Step 4 — Download Browser Binaries

Playwright ships its own browser binaries (Chromium, Firefox, WebKit).
You need to download them once:

```bash
playwright install chromium
```

This downloads a ~120 MB Chromium binary managed by Playwright.
You only need to do this **once**.

---

## Step 5 — Run Your First Test

```bash
# Run ALL tests
pytest

# Run only search tests
pytest tests/test_search.py -v

# Run only click tests
pytest tests/test_click.py -v

# Run only "smoke" tests (quick sanity checks)
pytest -m smoke -v

# Run a single test by name
pytest tests/test_search.py::test_search_with_enter_key -v
```

When you run the tests you will see:
1. A **Chromium browser window** open and navigate to Google
2. A **coloured popup card** in the top-right corner telling you which
   test is running and what step it is on
3. A **glowing border highlight** around each element before it is clicked
4. Screenshots saved to `reports/screenshots/`
5. An HTML report at `reports/report.html`

---

## Step 6 — Read the HTML Report

After the tests finish, open the report in any browser:

```bash
# Windows
start reports\report.html

# macOS / Linux
open reports/report.html
```

The report shows:
- Each test name with PASSED / FAILED status
- Duration of each test
- Any error messages with stack traces

---

## Step 7 — Connect Claude (Optional MCP Integration)

The MCP server lets Claude run your tests, list screenshots, and check
results — all through natural language.

### Start the MCP server manually

```bash
python mcp_server/server.py
```

### Register it with Claude Code

The `.mcp.json` file at the project root is automatically picked up by
Claude Code.  Claude gains these tools:

| Tool | What it does |
|------|-------------|
| `run_tests` | Runs pytest (with optional filter) |
| `get_screenshots` | Lists saved screenshots |
| `get_test_status` | Returns the last run's pass/fail summary |

### Example prompts you can give Claude after connecting:

```
"Run the smoke tests and tell me if they passed"
"Run only the search tests with the browser visible"
"Show me all the screenshots from the last run"
"What was the status of the last test run?"
```

---

## Understanding the Key Concepts

### What is a Playwright Locator?

A locator is how Playwright finds an element on the page.

```python
# By CSS attribute selector
page.locator('textarea[name="q"]')   # Finds <textarea name="q">

# By role (accessible name)
page.get_by_role("button", name="Google Search")

# By text content
page.get_by_text("I'm Feeling Lucky")
```

### What is a Fixture?

A fixture is a reusable setup/teardown helper in pytest.

```python
# DEFINED in conftest.py:
@pytest.fixture
def browser_page(browser_context):
    page = browser_context.new_page()
    page.goto("https://www.google.com")
    yield page          # <-- test runs here
    page.close()        # <-- this runs after the test

# USED in a test file:
def test_title(browser_page):          # pytest injects the page automatically
    assert "Google" in browser_page.title()
```

### What is scope in a fixture?

```
scope="session"   → created ONCE for the whole test run  (e.g. Playwright instance)
scope="function"  → created ONCE per test function       (e.g. browser page / context)
```

### What is a marker?

Markers are tags you put on tests to filter them.

```python
@pytest.mark.smoke          # Tag this test as "smoke"
@pytest.mark.search         # Tag as "search"
def test_example():
    ...

# Run only smoke-tagged tests:
pytest -m smoke
```

---

## Modifying the Project

### Change the browser

In `config/settings.py`:
```python
BROWSER = "firefox"   # or "webkit" for Safari
```

### Make the browser invisible (faster)

```python
HEADLESS = True
```

### Speed up or slow down the tests

```python
SLOW_MO = 0      # Maximum speed
SLOW_MO = 1500   # Very slow (1.5 s between actions) — good for demos
```

### Add a new test

1. Open `tests/test_search.py` (or `test_click.py`).
2. Copy an existing test function as a template.
3. Rename the function so it starts with `test_`.
4. Change the steps inside to do what you want to test.
5. Run `pytest` — your new test is picked up automatically.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: playwright` | Run `pip install -r requirements.txt` |
| Browser doesn't open | Check `HEADLESS = False` in `config/settings.py` |
| `TimeoutError` on an element | The selector may have changed — inspect the page and update the selector in the test file |
| MCP server won't start | Run `pip install mcp` then retry |
| Tests pass locally but fail in CI | Set `HEADLESS = True` for CI environments |
| Popup window doesn't appear | Make sure `tkinter` is available: `python -c "import tkinter"` |

---

## Quick Reference — Most Used Commands

```bash
# Install everything
pip install -r requirements.txt && playwright install chromium

# Run all tests (browser visible, with report)
pytest

# Run only search tests
pytest tests/test_search.py -v

# Run only click tests
pytest tests/test_click.py -v

# Run smoke tests only
pytest -m smoke -v

# Run headless (no browser window)
HEADLESS=1 pytest          # Linux/macOS
set HEADLESS=1 && pytest   # Windows CMD

# Start the MCP server
python mcp_server/server.py

# View the HTML report
start reports\report.html
```
