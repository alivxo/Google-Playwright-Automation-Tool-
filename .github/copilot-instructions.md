## Quick orientation for code-writing agents

- Project purpose: Python + Playwright end-to-end automation that tests Google search/click flows, shows a live tkinter popup during runs, and exposes an MCP server so an AI (Claude) can run and inspect tests.
- Top-level layout: `config/settings.py` (single source of truth), `tests/` (fixtures + BDD features in `tests/features/`), `tests/step_defs/` (pytest-bdd step definitions), `utils/` (helpers), `mcp_server/server.py` (MCP bridge), `reports/` (screenshots, videos, report.html).

## Important design patterns & conventions

- Single config source: change `config/settings.py` for BROWSER, HEADLESS, SLOW_MO, timeouts and path constants. Agents should modify that file when altering runtime behaviour.
- Playwright lifecycle:
  - `tests/conftest.py` exposes: `playwright_instance` (session), `browser_instance` (session), `browser_context` (function), `browser_page` (function). Respect fixture scopes: only create reusable resources at the same or broader scope.
  - Tests use the `browser_page` fixture and assume it has navigated to `BASE_URL`.
- BDD files: human-readable scenarios live in `tests/features/*.feature` and are wired to Python step implementations in `tests/step_defs/*.py` via `scenarios()`.

## Utilities & small APIs to reuse (examples)

- `utils/browser_helper.py`:
  - `take_screenshot(page, name)` → returns path saved under `reports/screenshots/`.
  - `wait_and_click(page, selector, timeout)` / `clear_and_type(...)` — prefer these for stable interactions.
- `utils/visual_helper.py`:
  - `TestOverlay(test_name, test_type)` → `show()`, `update_step(text)`, `close()` to display the on-screen popup used by tests.
  - `highlight_element(page, locator, colour, duration_ms)` to visually mark elements.

## How tests are run (developer workflows)

- Local dev (visible browser):
  - Create/activate venv, pip install -r requirements.txt, then run `playwright install chromium` once.
  - Run: `pytest` (runs all tests, opens browser window since default HEADLESS=False).
- Headless / CI: set env `PLAYWRIGHT_HEADLESS=1` or change `config/settings.py` HEADLESS = True. The MCP server also overrides headless by setting `PLAYWRIGHT_HEADLESS` when running pytest.
- Run specific tests:
  - File: `pytest tests/test_search.py -v` or `pytest tests/step_defs/test_search_bdd.py -v` (BDD scenarios are registered as tests).
  - By marker: `pytest -m smoke -v`.

## MCP server integration (key facts agents should use)

- `mcp_server/server.py` exposes three callable tools: `run_tests`, `get_screenshots`, `get_test_status`, plus resources `project://config` and `project://readme`.
- `run_tests` builds the pytest command and sets `PLAYWRIGHT_HEADLESS` in the subprocess env. Example filter values: `"tests/test_search.py"`, or `"-m smoke"`.

## Where output and artifacts live

- HTML report: `reports/report.html` — used by `get_test_status` to summarize runs.
- Screenshots: `reports/screenshots/*.png` — created by `take_screenshot` and the `browser_page` teardown.
- Videos (per-test): `reports/videos/` (configured in `conftest.py` new_context record_video_dir).

## Common pitfalls discovered in the codebase

- `tkinter` is required for the visual popup. If tkinter is missing on the environment, the popup will fail (tests still run); prefer editing `config/settings.py` to HEADLESS=True in CI.
- Playwright browsers must be installed via `playwright install chromium` before first run.
- The MCP server depends on the `mcp` package; if missing, `mcp_server/server.py` exits with an ImportError message.

## Useful code pointers for edits & examples

- To change browsers or headless mode: edit `config/settings.py` (BROWSER, HEADLESS, SLOW_MO).
- To add a new test: add a `test_` function in `tests/` (or a `.feature` + step in `tests/step_defs/`), use `browser_page` fixture, and call `utils/browser_helper.take_screenshot(page, name)` for artifacts.
- To make the MCP `run_tests` use a filter, see `_handle_run_tests` in `mcp_server/server.py` which appends `filter.split()` to the pytest cmd.

If anything here is unclear or you want me to include examples for specific edit tasks (e.g., add a new helper, change CI headless behavior, or wire a new MCP tool), tell me which area to expand and I'll iterate.