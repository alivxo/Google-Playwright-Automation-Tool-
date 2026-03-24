# ============================================================
# tests/conftest.py
#
# PURPOSE: pytest reads this file automatically before running
#          any tests.  We use it to define "fixtures" — reusable
#          setup/teardown helpers that every test can request
#          simply by naming them as parameters.
#
# WHAT WAS ADDED vs the original:
#   • _report_track   autouse fixture — tells report_helper which
#                     test is running and captures its source code.
#   • pytest_runtest_makereport hook — records pass/fail/skip for
#                     every test and stores the result object.
#   • pytest_sessionfinish hook — generates the timestamped HTML
#                     report once the entire suite has finished.
#
# BEGINNER TIP: A fixture is like a helper that does the boring
#               setup work so each test can focus on its own logic.
#               Example: instead of every test opening a browser,
#               we open it once in a fixture and share it.
#
# HOW PYTEST FIXTURES WORK:
#   1. A test function declares a fixture by adding its name as a
#      parameter:  def test_something(browser_page):
#   2. pytest automatically calls the fixture function and passes
#      the return value as the argument.
#   3. Code after `yield` runs AFTER the test (teardown / cleanup).
# ============================================================

import os
import inspect
import pytest
import datetime
import webbrowser
from playwright.sync_api import sync_playwright

from config.settings import (
    BASE_URL, BROWSER, HEADLESS, SLOW_MO,
    DEFAULT_TIMEOUT, VIEWPORT_WIDTH, VIEWPORT_HEIGHT,
    SCREENSHOTS_DIR, REPORTS_DIR,
)
from utils import report_helper


# ── Module-level list that accumulates one TestResult per test ────────────────
# pytest_runtest_makereport fills this list during the run;
# pytest_sessionfinish reads it at the very end to build the report.
_test_results = []

# ── Module-level session run folder ──────────────────────────────────────────
# This folder is created at session start and contains all artifacts for this run
_session_run_folder = None


# ══════════════════════════════════════════════════════════════════════════════
# PYTEST HOOKS
# ══════════════════════════════════════════════════════════════════════════════

def pytest_configure(config):
    """
    Called once before the session starts.
    Creates a timestamped run folder to contain all artifacts for this execution.
    """
    global _session_run_folder

    # Create timestamped run folder: reports/run_YYYY-MM-DD_HH-MM-SS/
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    _session_run_folder = os.path.join(REPORTS_DIR, f"run_{timestamp}")

    # Create subdirectories for this run
    os.makedirs(_session_run_folder, exist_ok=True)
    screenshots_dir = os.path.join(_session_run_folder, "screenshots")
    videos_dir = os.path.join(_session_run_folder, "videos")
    os.makedirs(screenshots_dir, exist_ok=True)
    os.makedirs(videos_dir, exist_ok=True)

    # Make these paths available immediately to report_helper
    report_helper._set_run_session(_session_run_folder)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Called after EACH phase of a test (setup → call → teardown).

    We only care about the "call" phase (the actual test body) and the
    "setup" phase when the result is "skipped" (skip markers are applied
    during setup before the test body ever runs).

    HOW IT WORKS:
      1. `yield` lets pytest run the test phase and produce a report.
      2. We then inspect that report and store a TestResult object.
    """
    outcome = yield                    # let pytest execute the phase
    report  = outcome.get_result()     # grab the result object

    want_call  = call.when == "call"
    want_skip  = call.when == "setup" and report.outcome == "skipped"

    if not (want_call or want_skip):
        return   # ignore setup/teardown results (except skips)

    # ── Gather test metadata ──────────────────────────────────────────────────
    nodeid    = item.nodeid
    file_path = str(item.fspath.relto(item.config.rootdir)) \
                if hasattr(item.fspath, "relto") else item.fspath.basename
    test_name = item.nodeid.split("::")[-1]
    markers   = [m.name for m in item.own_markers]
    duration  = getattr(report, "duration", 0.0) or 0.0

    # ── Grab the traceback / skip reason as a plain string ───────────────────
    longrepr = ""
    if report.longrepr:
        try:
            longrepr = report.longrepr.getrepr() \
                       if hasattr(report.longrepr, "getrepr") \
                       else str(report.longrepr)
        except Exception:
            longrepr = str(report.longrepr)

    # ── Get source code captured by the autouse fixture ──────────────────────
    source = report_helper._source_registry.get(nodeid, "")

    # ── Build and store the result ────────────────────────────────────────────
    result = report_helper.TestResult(
        nodeid    = nodeid,
        outcome   = report.outcome,   # "passed" | "failed" | "skipped" | "error"
        duration  = duration,
        longrepr  = longrepr,
        source    = source,
        markers   = markers,
        file_path = file_path,
        test_name = test_name,
    )
    _test_results.append(result)


def pytest_sessionfinish(session, exitstatus):
    """
    Called once after ALL tests have finished.

    Generates the custom HTML report inside the run session folder
    and prints its path to the console.
    """
    if not _test_results:
        return   # Nothing to report (e.g. collection error with 0 tests)

    report_path = report_helper.generate_report(_test_results, _session_run_folder)

    # Count test outcomes
    passed  = len([r for r in _test_results if r.outcome == "passed"])
    failed  = len([r for r in _test_results if r.outcome in ("failed", "error")])
    skipped = len([r for r in _test_results if r.outcome == "skipped"])
    total   = len(_test_results)

    print(f"\n\n{'='*75}")
    print(f"  [REPORT]  TEST RUN SESSION COMPLETE")
    print(f"  [PASS] Total Tests: {total}  |  Passed: {passed}  |  Failed: {failed}  |  Skipped: {skipped}")
    print(f"  [FOLDER]  Session Folder: {_session_run_folder}")
    print(f"  [FILE]  Report: {report_path}")
    print(f"{'='*75}\n")

    # ── Automatically open the report in the default browser ──────────────────────
    try:
        webbrowser.open(f"file://{os.path.abspath(report_path)}")
        print(f"  [BROWSER] Opening report in your default browser...\n")
    except Exception as e:
        print(f"  [WARNING]  Could not auto-open browser: {e}\n")


# ══════════════════════════════════════════════════════════════════════════════
# AUTOUSE REPORTING FIXTURE
# ══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(autouse=True)
def _report_track(request):
    """
    Runs automatically for EVERY test (autouse=True means you never
    need to add it as a parameter — pytest injects it silently).

    WHAT IT DOES:
      1. Tells report_helper which test is running (so screenshots
         taken during this test get attached to the right report card).
      2. Captures the Python source code of the test function and
         stores it so the HTML report can display it.

    The `yield` separates setup (before the test) from teardown (after).
    """
    nodeid = request.node.nodeid

    # ── 1. Register with report_helper ───────────────────────────────────────
    report_helper.set_current_test(nodeid)

    # ── 2. Capture source code ────────────────────────────────────────────────
    source = _get_source(request.node)
    report_helper._source_registry[nodeid] = source

    yield  # ← test runs here

    # (nothing in teardown — screenshots are already registered live)


def _get_source(node) -> str:
    """
    Try multiple strategies to get human-readable source code for a test.

    Strategy A: inspect.getsource(node.function)
        Works perfectly for plain pytest tests.
        For pytest-bdd generated functions the result is minimal but
        still shows the function signature and scenario name.

    Strategy B: read the .feature file (BDD only)
        If the test lives in a step_defs/ folder we also try to find
        and append the relevant .feature file contents.

    Returns a plain string (never raises).
    """
    lines = []

    # ── Strategy A: Python source ─────────────────────────────────────────────
    try:
        raw = inspect.getsource(node.function)
        lines.append(raw)
    except (OSError, TypeError):
        lines.append(f"# Source not available for: {node.nodeid}")

    # ── Strategy B: .feature file for BDD tests ───────────────────────────────
    try:
        fspath = str(node.fspath)
        if "step_defs" in fspath:
            # Walk sibling "features" directory and find all .feature files
            features_dir = os.path.join(os.path.dirname(fspath), "..", "features")
            features_dir = os.path.normpath(features_dir)
            if os.path.isdir(features_dir):
                for fname in sorted(os.listdir(features_dir)):
                    if fname.endswith(".feature"):
                        fpath = os.path.join(features_dir, fname)
                        with open(fpath, encoding="utf-8") as fh:
                            content = fh.read()
                        lines.append(f"\n# {'─'*55}\n# Feature file: {fname}\n# {'─'*55}\n")
                        lines.append(content)
    except Exception:
        pass  # Feature file reading is best-effort

    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════════
# PLAYWRIGHT FIXTURES
# ══════════════════════════════════════════════════════════════════════════════

# ── Session-scoped run folder fixture ───────────────────────────────────────
@pytest.fixture(scope="session")
def run_session_folder():
    """
    Provides the run session folder path to tests that need it.
    This folder contains all artifacts for the current test run.
    """
    return _session_run_folder


# ── Function-scoped screenshots directory fixture ───────────────────────────
@pytest.fixture(scope="function")
def session_screenshots_dir():
    """
    Returns the screenshots directory for the current run session.
    """
    return os.path.join(_session_run_folder, "screenshots")


# ── Session-scoped Playwright instance ────────────────────────────────────────
@pytest.fixture(scope="session")
def playwright_instance():
    """
    Start ONE Playwright manager for the entire test session.

    scope="session" means this fixture is created once and shared
    across ALL test files and test functions.  This is efficient
    because starting Playwright is relatively slow.
    """
    with sync_playwright() as pw:
        # `yield` hands the playwright object to any test that needs it.
        # Everything after yield runs when the session ends (cleanup).
        yield pw


# ── Session-scoped browser instance ───────────────────────────────────────────
@pytest.fixture(scope="session")
def browser_instance(playwright_instance):
    """
    Launch ONE browser for the entire test session.

    WHY session scope: opening/closing a browser is expensive.
    We open it once and every test shares the same browser process.

    The `headless=False` setting in config/settings.py is what makes
    the browser window VISIBLE on screen.
    """
    # Choose the browser engine based on the config setting
    if BROWSER == "firefox":
        browser = playwright_instance.firefox.launch(
            headless=HEADLESS, slow_mo=SLOW_MO
        )
    elif BROWSER == "webkit":
        browser = playwright_instance.webkit.launch(
            headless=HEADLESS, slow_mo=SLOW_MO
        )
    else:
        # Default: Chromium (Chrome/Edge compatible)
        browser = playwright_instance.chromium.launch(
            headless=HEADLESS, slow_mo=SLOW_MO
        )

    yield browser

    # ── TEARDOWN: runs after all tests finish ──
    browser.close()


# ── Function-scoped browser context (like an incognito window) ─────────────────
@pytest.fixture(scope="function")
def browser_context(browser_instance):
    """
    Create a fresh browser CONTEXT for each individual test function.

    A context is like a private/incognito window — it has its own:
      • Cookies
      • Local storage
      • Session history

    WHY per-function: this isolates tests from each other.  A cookie
    set in test_A won't accidentally affect test_B.

    scope="function" means a new context is created before each test
    and destroyed after it finishes.
    """
    videos_dir = os.path.join(_session_run_folder, "videos")
    os.makedirs(videos_dir, exist_ok=True)

    context = browser_instance.new_context(
        viewport={"width": VIEWPORT_WIDTH, "height": VIEWPORT_HEIGHT},
        # Record a video of every test — saved in the run session videos folder
        record_video_dir=videos_dir,
    )
    context.set_default_timeout(DEFAULT_TIMEOUT)

    yield context

    # ── TEARDOWN: close the context (saves the video) ──
    context.close()


# ── Function-scoped page (a single browser tab) ────────────────────────────────
@pytest.fixture(scope="function")
def browser_page(browser_context):
    """
    Open a NEW TAB (page) inside the browser context.
    Navigate it to BASE_URL (Google) right away.

    This is the fixture most test functions will use — they just
    declare `browser_page` as a parameter and get a ready-to-use
    page already open on Google.

    Example:
        def test_homepage_title(browser_page):
            assert "Google" in browser_page.title()
    """
    page = browser_context.new_page()

    # Navigate to Google and wait until the page is fully loaded
    page.goto(BASE_URL, wait_until="domcontentloaded")

    yield page

    # ── TEARDOWN: take a final screenshot then close the tab ──
    screenshot_path = os.path.join(
        _session_run_folder,
        "screenshots",
        f"final_{page.title()[:20].replace(' ', '_')}.png",
    )
    try:
        page.screenshot(path=screenshot_path)
        # Register this final screenshot too so it appears in the report
        report_helper.register_screenshot(screenshot_path)
    except Exception:
        pass   # Don't fail teardown if screenshot errors

    page.close()
