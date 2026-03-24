# ============================================================
# utils/report_helper.py
#
# PURPOSE: Central reporting hub for the Google Playwright suite.
#
# RESPONSIBILITIES:
#   1. Track which test is currently running so screenshots
#      can be automatically linked to the right test.
#   2. Collect screenshots per test via register_screenshot().
#   3. At session end, generate a fully self-contained HTML report:
#        • Green badge  = PASSED
#        • Red badge    = FAILED / ERROR
#        • Orange badge = SKIPPED
#        • Embedded screenshots (base64 inline — no external files)
#        • Full test source code in a dark code block
#        • Error tracebacks for any failing test
#        • Timestamped filename so every run produces a NEW file
#
# HOW IT CONNECTS TO THE REST OF THE PROJECT:
#   conftest.py      → calls set_current_test() before each test
#   browser_helper   → calls register_screenshot() after every screenshot
#   conftest.py      → calls generate_report() when the session ends
# ============================================================

import os
import base64
import datetime
import html as _html_mod

from config.settings import REPORTS_DIR


# ══════════════════════════════════════════════════════════════════════════════
# MODULE-LEVEL STATE
# These three dictionaries act as an in-memory database for the current run.
# They are populated by set_current_test() and register_screenshot() during
# the test session, then consumed by generate_report() at the very end.
# ══════════════════════════════════════════════════════════════════════════════

_current_nodeid      = None   # nodeid of the test that is executing right now
_screenshot_registry = {}     # { nodeid: ["/path/to/img1.png", ...] }
_source_registry     = {}     # { nodeid: "def test_foo(browser_page): ..." }
_run_session_folder  = None   # Path to the current run session folder


# ── Public API called by conftest.py ─────────────────────────────────────────

def _set_run_session(folder: str) -> None:
    """
    Called by pytest_configure in conftest.py to set the run session folder.
    All artifacts (report, screenshots, videos) will be stored in this folder.
    """
    global _run_session_folder
    _run_session_folder = folder


def _get_screenshots_dir() -> str:
    """
    Returns the screenshots directory for the current run session.
    Falls back to legacy SCREENSHOTS_DIR if no session folder is set.
    """
    if _run_session_folder:
        return os.path.join(_run_session_folder, "screenshots")
    from config.settings import SCREENSHOTS_DIR
    return SCREENSHOTS_DIR


def set_current_test(nodeid: str) -> None:
    """
    Mark `nodeid` as the currently-running test.
    Called by the _report_track autouse fixture in conftest.py
    at the start of every test function.
    """
    global _current_nodeid
    _current_nodeid = nodeid
    _screenshot_registry.setdefault(nodeid, [])


def register_screenshot(path: str) -> None:
    """
    Attach a screenshot file to the currently-running test.
    Called by browser_helper.take_screenshot() automatically —
    you never need to call this manually.
    """
    if _current_nodeid and path and os.path.isfile(path):
        _screenshot_registry.setdefault(_current_nodeid, []).append(path)


# ══════════════════════════════════════════════════════════════════════════════
# DATA MODEL
# ══════════════════════════════════════════════════════════════════════════════

class TestResult:
    """
    Holds everything we know about a single test after it finishes.

    Attributes
    ----------
    nodeid      : full pytest node id  (e.g. "tests/test_search.py::test_foo")
    outcome     : "passed" | "failed" | "error" | "skipped"
    duration    : wall-clock seconds the test took
    longrepr    : traceback / skip-reason string (empty string if passed)
    source      : Python source code of the test function
    markers     : list of marker names (e.g. ["search", "smoke"])
    file_path   : path portion of nodeid (e.g. "tests/test_search.py")
    test_name   : human-readable name extracted from nodeid
    screenshots : list of absolute paths to PNG screenshots captured during this test
    """

    def __init__(self, *, nodeid, outcome, duration, longrepr,
                 source, markers, file_path, test_name):
        self.nodeid      = nodeid
        self.outcome     = outcome
        self.duration    = duration or 0.0
        self.longrepr    = longrepr or ""
        self.source      = source or "Source code not available."
        self.markers     = markers or []
        self.file_path   = file_path or ""
        self.test_name   = test_name or nodeid
        # Snapshot screenshots at the moment this result is created
        self.screenshots = list(_screenshot_registry.get(nodeid, []))


# ══════════════════════════════════════════════════════════════════════════════
# REPORT GENERATOR — entry point called from conftest.pytest_sessionfinish
# ══════════════════════════════════════════════════════════════════════════════

def generate_report(results: list, run_session_folder: str = None) -> str:
    """
    Build a fully self-contained HTML report and save it to the run session folder.

    If run_session_folder is provided, the report is saved as 'report.html' inside that folder.
    Otherwise, falls back to REPORTS_DIR with timestamp (legacy behavior).

    Returns the absolute path to the generated report.
    """
    now = datetime.datetime.now()

    if run_session_folder:
        # New behavior: save as report.html in the run session folder
        os.makedirs(run_session_folder, exist_ok=True)
        output_path = os.path.join(run_session_folder, "report.html")
    else:
        # Legacy behavior: save with timestamp in REPORTS_DIR
        timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")
        os.makedirs(REPORTS_DIR, exist_ok=True)
        output_path = os.path.join(REPORTS_DIR, f"report_{timestamp}.html")

    html_content = _build_html(results, now)
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(html_content)

    return output_path


# ══════════════════════════════════════════════════════════════════════════════
# PRIVATE HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _esc(text: str) -> str:
    """HTML-escape a plain string so it is safe to embed in HTML."""
    return _html_mod.escape(str(text))


def _img_to_data_uri(path: str) -> str:
    """
    Read a PNG file and return a data: URI string so the image can be
    embedded directly inside the HTML without referencing an external file.
    Returns an empty string if the file cannot be read.
    """
    try:
        with open(path, "rb") as fh:
            b64 = base64.b64encode(fh.read()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception:
        return ""


def _outcome_label(outcome: str) -> str:
    labels = {
        "passed" : "PASSED",
        "failed" : "FAILED",
        "error"  : "ERROR",
        "skipped": "SKIPPED",
    }
    return labels.get(outcome, outcome.upper())


def _short_name(test_name: str) -> str:
    """
    Turn a verbose pytest node-id test name into something readable.
    Strips the file path prefix and any BDD scenario suffixes in [brackets].
    """
    # Remove everything up to and including the last "::"
    name = test_name.split("::")[-1]
    # Remove BDD parametrize suffix like "[Scenario name here]"
    if "[" in name:
        name = name[:name.index("[")]
    # Replace underscores with spaces for readability
    return name.replace("_", " ")


# ── HTML sections ─────────────────────────────────────────────────────────────

def _build_html(results: list, run_time: datetime.datetime) -> str:
    passed  = [r for r in results if r.outcome == "passed"]
    failed  = [r for r in results if r.outcome in ("failed", "error")]
    skipped = [r for r in results if r.outcome == "skipped"]
    total   = len(results)

    total_duration = sum(r.duration for r in results)
    run_time_str   = run_time.strftime("%B %d, %Y  ·  %H:%M:%S")
    pass_pct       = round(len(passed)  / total * 100) if total else 0

    cards_html = "\n".join(_build_card(r, i) for i, r in enumerate(results))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Test Report — {_esc(run_time.strftime('%Y-%m-%d %H:%M:%S'))}</title>
  {_css()}
</head>
<body>

<!-- ═══════════════════════ HEADER ═══════════════════════ -->
<header class="header">
  <div class="header-inner">
    <div class="header-title">
      <span class="header-logo">🧪</span>
      <div>
        <h1 class="header-h1">Google Playwright Test Report</h1>
        <p class="header-sub">Run on {_esc(run_time_str)} &nbsp;·&nbsp; Total duration: {total_duration:.2f}s</p>
      </div>
    </div>

    <!-- Summary stat cards -->
    <div class="stat-grid">
      <div class="stat-card stat-total">
        <span class="stat-number">{total}</span>
        <span class="stat-label">Total</span>
      </div>
      <div class="stat-card stat-pass">
        <span class="stat-number">{len(passed)}</span>
        <span class="stat-label">Passed</span>
      </div>
      <div class="stat-card stat-fail">
        <span class="stat-number">{len(failed)}</span>
        <span class="stat-label">Failed</span>
      </div>
      <div class="stat-card stat-skip">
        <span class="stat-number">{len(skipped)}</span>
        <span class="stat-label">Skipped</span>
      </div>
    </div>

    <!-- Pass/fail progress bar -->
    <div class="progress-wrap">
      <div class="progress-bar">
        <div class="progress-pass"  style="width:{pass_pct}%"></div>
        <div class="progress-fail"  style="width:{round(len(failed)/total*100) if total else 0}%"></div>
        <div class="progress-skip"  style="width:{round(len(skipped)/total*100) if total else 0}%"></div>
      </div>
      <span class="progress-label">{pass_pct}% passed</span>
    </div>
  </div>
</header>

<!-- ═══════════════════════ MAIN ════════════════════════ -->
<main class="container">

  <!-- Filter buttons -->
  <div class="filter-bar">
    <button class="filter-btn btn-all active"  onclick="filterTests('all')">All ({total})</button>
    <button class="filter-btn btn-pass"        onclick="filterTests('passed')">✅ Passed ({len(passed)})</button>
    <button class="filter-btn btn-fail"        onclick="filterTests('failed')">❌ Failed ({len(failed)})</button>
    <button class="filter-btn btn-skip"        onclick="filterTests('skipped')">⏭ Skipped ({len(skipped)})</button>
    <span class="spacer"></span>
    <button class="expand-btn" onclick="expandAll()">Expand All</button>
    <button class="expand-btn" onclick="collapseAll()">Collapse All</button>
  </div>

  <!-- Test cards -->
  <div class="test-list" id="testList">
    {cards_html}
  </div>

</main>

<footer class="footer">
  <p>Generated by <strong>Google Playwright Test Suite</strong> &nbsp;·&nbsp; {_esc(run_time_str)}</p>
</footer>

{_js()}
</body>
</html>"""


def _build_card(result: TestResult, index: int) -> str:
    outcome  = result.outcome if result.outcome != "error" else "failed"
    label    = _outcome_label(result.outcome)
    name     = _short_name(result.test_name)
    duration = f"{result.duration:.2f}s"
    markers  = "  ".join(f'<span class="marker">@{_esc(m)}</span>'
                         for m in result.markers) if result.markers else ""

    # ── Source code block ──
    source_html = f"""
    <div class="section">
      <div class="section-title">📋 Test Source Code</div>
      <pre class="code-block">{_esc(result.source)}</pre>
    </div>"""

    # ── Screenshots block ──
    if result.screenshots:
        shot_items = ""
        for i, path in enumerate(result.screenshots):
            uri      = _img_to_data_uri(path)
            basename = os.path.basename(path)
            label_ss = _esc(basename.replace("_", " ").replace(".png", ""))
            if uri:
                shot_items += f"""
          <div class="screenshot-item">
            <img src="{uri}" alt="{_esc(basename)}"
                 onclick="openLightbox(this.src)" title="Click to enlarge">
            <span class="screenshot-label">Step {i+1}: {label_ss}</span>
          </div>"""
        screenshots_html = f"""
    <div class="section">
      <div class="section-title">📸 Screenshots ({len(result.screenshots)})</div>
      <div class="screenshot-grid">{shot_items}
      </div>
    </div>"""
    else:
        screenshots_html = """
    <div class="section">
      <div class="section-title">📸 Screenshots</div>
      <p class="no-content">No screenshots were captured during this test.</p>
    </div>"""

    # ── Error / traceback block (only for failed tests) ──
    error_html = ""
    if result.outcome in ("failed", "error") and result.longrepr:
        error_html = f"""
    <div class="section">
      <div class="section-title error-title">❌ Error &amp; Traceback</div>
      <pre class="traceback-block">{_esc(result.longrepr)}</pre>
    </div>"""

    # ── Skip reason block ──
    skip_html = ""
    if result.outcome == "skipped" and result.longrepr:
        skip_html = f"""
    <div class="section">
      <div class="section-title skip-title">⏭ Skip Reason</div>
      <pre class="skip-block">{_esc(result.longrepr)}</pre>
    </div>"""

    # ── File path chip ──
    file_chip = f'<span class="file-chip">{_esc(result.file_path)}</span>' \
                if result.file_path else ""

    return f"""
  <div class="test-card outcome-{outcome}" data-outcome="{outcome}" id="card-{index}">
    <div class="card-header" onclick="toggleCard({index})">
      <div class="card-left">
        <span class="status-badge badge-{outcome}">{label}</span>
        <div class="card-info">
          <span class="card-name">{_esc(name)}</span>
          <div class="card-meta">{file_chip}{markers}</div>
        </div>
      </div>
      <div class="card-right">
        <span class="duration-chip">{duration}</span>
        <span class="toggle-icon" id="icon-{index}">▶</span>
      </div>
    </div>
    <div class="card-body" id="body-{index}" style="display:none">
      {source_html}
      {screenshots_html}
      {error_html}
      {skip_html}
    </div>
  </div>"""


# ══════════════════════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════════════════════

def _css() -> str:
    return """<style>
/* ── Reset & Base ─────────────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: #f0f2f7;
  color: #1a1a2e;
  min-height: 100vh;
}

/* ── Header ──────────────────────────────────────────────────────────── */
.header {
  background: linear-gradient(135deg, #0d1b2a 0%, #1b2d45 60%, #16213e 100%);
  color: #fff;
  padding: 32px 0 24px;
  box-shadow: 0 4px 20px rgba(0,0,0,.35);
}
.header-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 28px;
}
.header-title {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-bottom: 28px;
}
.header-logo { font-size: 2.6rem; line-height: 1; }
.header-h1   { font-size: 1.75rem; font-weight: 700; letter-spacing: -0.3px; }
.header-sub  { font-size: 0.85rem; color: #94a3b8; margin-top: 4px; }

/* ── Summary Stat Cards ──────────────────────────────────────────────── */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 22px;
}
.stat-card {
  border-radius: 12px;
  padding: 16px 20px;
  text-align: center;
  backdrop-filter: blur(8px);
}
.stat-total { background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.15); }
.stat-pass  { background: rgba(0,200,83,.18);   border: 1px solid rgba(0,200,83,.4); }
.stat-fail  { background: rgba(244,67,54,.18);  border: 1px solid rgba(244,67,54,.4); }
.stat-skip  { background: rgba(255,152,0,.18);  border: 1px solid rgba(255,152,0,.4); }
.stat-number { display: block; font-size: 2.2rem; font-weight: 800; line-height: 1; }
.stat-label  { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 1px;
               color: #94a3b8; margin-top: 4px; display: block; }

/* ── Progress Bar ────────────────────────────────────────────────────── */
.progress-wrap  { display: flex; align-items: center; gap: 14px; }
.progress-bar   {
  flex: 1; height: 10px; border-radius: 999px;
  background: rgba(255,255,255,.12); overflow: hidden;
  display: flex;
}
.progress-pass { background: #00c853; height: 100%; border-radius: 999px 0 0 999px; transition: width .5s; }
.progress-fail { background: #f44336; height: 100%; transition: width .5s; }
.progress-skip { background: #ff9800; height: 100%; border-radius: 0 999px 999px 0; transition: width .5s; }
.progress-label { font-size: 0.82rem; color: #94a3b8; white-space: nowrap; }

/* ── Container ───────────────────────────────────────────────────────── */
.container { max-width: 1200px; margin: 0 auto; padding: 28px 28px 60px; }

/* ── Filter Bar ──────────────────────────────────────────────────────── */
.filter-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 20px;
}
.spacer { flex: 1; }
.filter-btn {
  padding: 8px 18px;
  border-radius: 999px;
  border: 2px solid transparent;
  font-size: 0.84rem;
  font-weight: 600;
  cursor: pointer;
  transition: all .2s;
  background: #fff;
  color: #555;
  box-shadow: 0 1px 4px rgba(0,0,0,.08);
}
.filter-btn:hover { transform: translateY(-1px); box-shadow: 0 3px 10px rgba(0,0,0,.12); }
.filter-btn.active, .btn-all.active { border-color: #1b2d45; color: #1b2d45; background: #e8edf5; }
.filter-btn.btn-pass:hover, .filter-btn.btn-pass.active { border-color:#00a152; color:#00a152; background:#e8faf0; }
.filter-btn.btn-fail:hover, .filter-btn.btn-fail.active { border-color:#c62828; color:#c62828; background:#ffebee; }
.filter-btn.btn-skip:hover, .filter-btn.btn-skip.active { border-color:#e65100; color:#e65100; background:#fff3e0; }
.expand-btn {
  padding: 8px 16px;
  border-radius: 8px;
  border: 1px solid #d0d7de;
  background: #fff;
  color: #555;
  font-size: 0.82rem;
  cursor: pointer;
  transition: all .2s;
}
.expand-btn:hover { background: #f6f8fa; }

/* ── Test Cards ──────────────────────────────────────────────────────── */
.test-card {
  background: #fff;
  border-radius: 12px;
  margin-bottom: 10px;
  box-shadow: 0 1px 6px rgba(0,0,0,.07);
  border-left: 5px solid #ccc;
  overflow: hidden;
  transition: box-shadow .2s;
}
.test-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,.12); }
.outcome-passed { border-left-color: #00c853; }
.outcome-failed { border-left-color: #f44336; }
.outcome-skipped{ border-left-color: #ff9800; }

/* ── Card Header (clickable) ─────────────────────────────────────────── */
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  cursor: pointer;
  user-select: none;
  gap: 12px;
}
.card-header:hover { background: #f9fafb; }
.card-left  { display: flex; align-items: center; gap: 14px; flex: 1; min-width: 0; }
.card-right { display: flex; align-items: center; gap: 12px; flex-shrink: 0; }

/* ── Status Badge ────────────────────────────────────────────────────── */
.status-badge {
  padding: 5px 14px;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: .8px;
  text-transform: uppercase;
  white-space: nowrap;
  flex-shrink: 0;
}
.badge-passed  { background: #e8faf0; color: #00693e; border: 1.5px solid #00c853; }
.badge-failed  { background: #ffebee; color: #c62828; border: 1.5px solid #f44336; }
.badge-skipped { background: #fff3e0; color: #bf360c; border: 1.5px solid #ff9800; }

/* ── Card Info ───────────────────────────────────────────────────────── */
.card-info  { min-width: 0; }
.card-name  { font-size: 0.97rem; font-weight: 600; color: #1a1a2e;
              display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.card-meta  { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
.file-chip  { font-size: 0.72rem; background: #f0f2f7; color: #555;
              padding: 2px 8px; border-radius: 4px; font-family: monospace; }
.marker     { font-size: 0.7rem; background: #e8edf8; color: #3949ab;
              padding: 2px 7px; border-radius: 4px; font-weight: 600; }
.duration-chip { font-size: 0.78rem; color: #777; background: #f4f6f9;
                 padding: 3px 10px; border-radius: 6px; }
.toggle-icon { font-size: 0.75rem; color: #999; transition: transform .25s; }
.toggle-icon.open { transform: rotate(90deg); }

/* ── Card Body ───────────────────────────────────────────────────────── */
.card-body { padding: 0 20px 20px; }

/* ── Sections inside Card Body ───────────────────────────────────────── */
.section       { margin-top: 20px; }
.section-title {
  font-size: 0.82rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: .6px;
  color: #555;
  margin-bottom: 10px;
  padding-bottom: 6px;
  border-bottom: 1px solid #eef0f3;
}
.error-title { color: #c62828; border-bottom-color: #ffcdd2; }
.skip-title  { color: #bf360c; border-bottom-color: #ffe0b2; }

/* ── Code Block (source code) ────────────────────────────────────────── */
.code-block {
  background: #0d1117;
  color: #e6edf3;
  font-family: "Cascadia Code", "Fira Code", "Consolas", monospace;
  font-size: 0.82rem;
  line-height: 1.65;
  padding: 18px 20px;
  border-radius: 10px;
  overflow-x: auto;
  white-space: pre;
  border: 1px solid #21262d;
  max-height: 480px;
  overflow-y: auto;
}

/* ── Traceback Block (error output) ─────────────────────────────────── */
.traceback-block {
  background: #2d1215;
  color: #ff9898;
  font-family: "Cascadia Code", "Fira Code", "Consolas", monospace;
  font-size: 0.80rem;
  line-height: 1.55;
  padding: 16px 18px;
  border-radius: 10px;
  overflow-x: auto;
  white-space: pre-wrap;
  border: 1px solid #5a1a1a;
  max-height: 400px;
  overflow-y: auto;
}

/* ── Skip Block ──────────────────────────────────────────────────────── */
.skip-block {
  background: #2d1f0d;
  color: #ffcc80;
  font-family: monospace;
  font-size: 0.80rem;
  padding: 14px 16px;
  border-radius: 10px;
  white-space: pre-wrap;
  border: 1px solid #5a3a0a;
}

/* ── Screenshot Grid ─────────────────────────────────────────────────── */
.screenshot-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 14px;
}
.screenshot-item {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
  background: #f8fafc;
  transition: box-shadow .2s;
}
.screenshot-item:hover { box-shadow: 0 4px 16px rgba(0,0,0,.15); }
.screenshot-item img {
  width: 100%;
  display: block;
  cursor: zoom-in;
  aspect-ratio: 16/10;
  object-fit: cover;
  border-bottom: 1px solid #e2e8f0;
}
.screenshot-label {
  display: block;
  font-size: 0.72rem;
  color: #666;
  padding: 6px 10px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.no-content { font-size: 0.84rem; color: #999; font-style: italic; }

/* ── Lightbox ────────────────────────────────────────────────────────── */
#lightbox {
  display: none;
  position: fixed; inset: 0;
  background: rgba(0,0,0,.88);
  z-index: 9999;
  justify-content: center;
  align-items: center;
  cursor: zoom-out;
}
#lightbox.open { display: flex; }
#lightbox img {
  max-width: 92vw;
  max-height: 92vh;
  border-radius: 8px;
  box-shadow: 0 8px 40px rgba(0,0,0,.6);
}
#lightbox-close {
  position: fixed; top: 20px; right: 24px;
  color: #fff; font-size: 2rem; cursor: pointer;
  background: none; border: none;
  line-height: 1;
}

/* ── Footer ──────────────────────────────────────────────────────────── */
.footer {
  text-align: center;
  padding: 20px;
  font-size: 0.78rem;
  color: #94a3b8;
  border-top: 1px solid #e2e8f0;
  background: #f8fafc;
}

/* ── Responsive ──────────────────────────────────────────────────────── */
@media (max-width: 640px) {
  .stat-grid { grid-template-columns: repeat(2,1fr); }
  .screenshot-grid { grid-template-columns: 1fr; }
  .card-name { font-size: 0.88rem; }
}
</style>"""


# ══════════════════════════════════════════════════════════════════════════════
# JAVASCRIPT
# ══════════════════════════════════════════════════════════════════════════════

def _js() -> str:
    return """
<!-- Lightbox overlay for enlarged screenshots -->
<div id="lightbox" onclick="closeLightbox()">
  <button id="lightbox-close" onclick="closeLightbox()">✕</button>
  <img id="lightbox-img" src="" alt="Screenshot enlarged">
</div>

<script>
// ── Card toggle ──────────────────────────────────────────────────────────────
function toggleCard(index) {
  const body = document.getElementById('body-' + index);
  const icon = document.getElementById('icon-' + index);
  const isOpen = body.style.display !== 'none';
  body.style.display = isOpen ? 'none' : 'block';
  icon.classList.toggle('open', !isOpen);
}

// ── Expand / Collapse all ────────────────────────────────────────────────────
function expandAll() {
  document.querySelectorAll('.card-body').forEach((b, i) => {
    b.style.display = 'block';
    const icon = document.getElementById('icon-' + i);
    if (icon) icon.classList.add('open');
  });
}
function collapseAll() {
  document.querySelectorAll('.card-body').forEach((b, i) => {
    b.style.display = 'none';
    const icon = document.getElementById('icon-' + i);
    if (icon) icon.classList.remove('open');
  });
}

// ── Filter by outcome ────────────────────────────────────────────────────────
function filterTests(outcome) {
  // Update active button highlight
  document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
  const clicked = event ? event.currentTarget : null;
  if (clicked) clicked.classList.add('active');
  else {
    // fallback: find by text
    document.querySelectorAll('.filter-btn').forEach(btn => {
      if (btn.getAttribute('onclick') && btn.getAttribute('onclick').includes(outcome))
        btn.classList.add('active');
    });
  }

  // Show / hide cards
  document.querySelectorAll('.test-card').forEach(card => {
    const cardOutcome = card.getAttribute('data-outcome');
    if (outcome === 'all') {
      card.style.display = '';
    } else if (outcome === 'failed') {
      card.style.display = (cardOutcome === 'failed') ? '' : 'none';
    } else {
      card.style.display = (cardOutcome === outcome) ? '' : 'none';
    }
  });
}

// ── Lightbox ─────────────────────────────────────────────────────────────────
function openLightbox(src) {
  document.getElementById('lightbox-img').src = src;
  document.getElementById('lightbox').classList.add('open');
  event.stopPropagation();
}
function closeLightbox() {
  document.getElementById('lightbox').classList.remove('open');
  document.getElementById('lightbox-img').src = '';
}
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeLightbox(); });

// Auto-expand failed tests on page load
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.test-card.outcome-failed').forEach(card => {
    const index = card.id.replace('card-', '');
    const body  = document.getElementById('body-' + index);
    const icon  = document.getElementById('icon-' + index);
    if (body) body.style.display = 'block';
    if (icon) icon.classList.add('open');
  });
});
</script>"""
