#!/usr/bin/env python3
# ============================================================
# mcp_server/server.py
#
# PURPOSE: An MCP (Model Context Protocol) server that exposes
#          your Playwright automation project to Claude (or any
#          other MCP-compatible AI client).
#
# WHAT IS MCP?
#   MCP is an open protocol that lets AI models talk to external
#   tools using a standard "plug-in" interface.  Think of it like
#   USB — any device (AI model) can plug into any port (MCP server)
#   using the same connector.
#
# WHAT THIS SERVER DOES:
#   It gives Claude three "tools" it can call:
#     1. run_tests        — executes pytest and returns results
#     2. get_screenshots  — lists the screenshots saved by tests
#     3. get_test_status  — returns a quick summary of the last run
#
#   It also exposes two "resources" Claude can read:
#     • project://config  — the current settings
#     • project://readme  — the beginner guide
#
# HOW TO START THE SERVER:
#   python mcp_server/server.py
#
# HOW TO CONNECT CLAUDE CODE TO IT:
#   Add this block to your claude_desktop_config.json (or .mcp.json):
#   {
#     "mcpServers": {
#       "googleplaywright": {
#         "command": "python",
#         "args": ["mcp_server/server.py"],
#         "cwd": "<path-to-this-project>"
#       }
#     }
#   }
#
# BEGINNER TIP: You don't NEED the MCP server to run the tests.
#               The server is an optional bridge that lets Claude
#               run and inspect your tests interactively.
# ============================================================

import json
import os
import subprocess
import sys
import glob as glob_module
from datetime import datetime
from pathlib import Path

# ── Make sure the project root is on the Python path ──────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ── Import the MCP library ─────────────────────────────────────────────────────
try:
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    from mcp import types
except ImportError:
    print(
        "ERROR: The 'mcp' package is not installed.\n"
        "Fix: pip install mcp\n",
        file=sys.stderr,
    )
    sys.exit(1)


# ── Constants ──────────────────────────────────────────────────────────────────
REPORTS_DIR     = PROJECT_ROOT / "reports"
SCREENSHOTS_DIR = REPORTS_DIR / "screenshots"
TESTS_DIR       = PROJECT_ROOT / "tests"

# ── Create the MCP server instance ────────────────────────────────────────────
#   The name "googleplaywright" is how clients identify this server.
server = Server("googleplaywright")


# ══════════════════════════════════════════════════════════════════════════════
# TOOLS  — callable functions that Claude can invoke
# ══════════════════════════════════════════════════════════════════════════════

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    """
    Tell the MCP client which tools this server provides.
    Claude reads this list and decides which tool to call.
    """
    return [
        types.Tool(
            name="run_tests",
            description=(
                "Run the Playwright automation tests against Google. "
                "Optionally filter by test file or pytest marker. "
                "Returns the pytest output and a pass/fail summary."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "filter": {
                        "type": "string",
                        "description": (
                            "Optional pytest filter. Examples: "
                            "'tests/test_search.py' to run only search tests, "
                            "'-m smoke' to run only smoke-marked tests, "
                            "or '' to run everything."
                        ),
                    },
                    "headed": {
                        "type": "boolean",
                        "description": "Show the browser window (true) or run headless (false). Default: true.",
                    },
                },
                "required": [],
            },
        ),
        types.Tool(
            name="get_screenshots",
            description=(
                "List all screenshot files saved by the last test run. "
                "Returns file names, sizes, and timestamps."
            ),
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
        types.Tool(
            name="get_test_status",
            description=(
                "Return a quick status summary of the last test run: "
                "how many passed, failed, and skipped."
            ),
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """
    Route incoming tool calls to the correct handler function.
    This is the main dispatcher — it runs every time Claude calls a tool.
    """

    if name == "run_tests":
        return await _handle_run_tests(arguments)

    elif name == "get_screenshots":
        return await _handle_get_screenshots()

    elif name == "get_test_status":
        return await _handle_get_test_status()

    else:
        return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


# ── Tool handlers ──────────────────────────────────────────────────────────────

async def _handle_run_tests(arguments: dict) -> list[types.TextContent]:
    """
    Run pytest and return the output.

    HOW IT WORKS:
        1. Build the pytest command from the arguments.
        2. Run it as a subprocess (a child process).
        3. Capture its stdout / stderr.
        4. Return the output as a text result.
    """
    filter_arg = arguments.get("filter", "")
    headed     = arguments.get("headed", True)

    # Build the command list
    cmd = [sys.executable, "-m", "pytest", "-v", "--tb=short"]

    if filter_arg:
        # Split on spaces so "-m smoke" becomes ["-m", "smoke"]
        cmd.extend(filter_arg.split())

    # Override headless setting via environment variable if requested
    env = os.environ.copy()
    env["PLAYWRIGHT_HEADLESS"] = "0" if headed else "1"

    start_time = datetime.now()

    # Run pytest — cwd is the project root so imports resolve correctly
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(PROJECT_ROOT),
        env=env,
        timeout=300,   # 5-minute safety timeout
    )

    duration = (datetime.now() - start_time).total_seconds()

    output = (
        f"=== Test Run Results ===\n"
        f"Command  : {' '.join(cmd)}\n"
        f"Duration : {duration:.1f}s\n"
        f"Exit code: {result.returncode} ({'PASSED' if result.returncode == 0 else 'FAILED'})\n\n"
        f"--- STDOUT ---\n{result.stdout}\n"
        f"--- STDERR ---\n{result.stderr}"
    )

    return [types.TextContent(type="text", text=output)]


async def _handle_get_screenshots() -> list[types.TextContent]:
    """
    List all PNG screenshots saved in reports/screenshots/.
    Returns a formatted table of file info.
    """
    screenshot_files = list(SCREENSHOTS_DIR.glob("*.png")) if SCREENSHOTS_DIR.exists() else []

    if not screenshot_files:
        return [types.TextContent(
            type="text",
            text="No screenshots found. Run the tests first to generate them."
        )]

    # Sort by modification time, newest first
    screenshot_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    lines = ["=== Screenshots ===\n"]
    for i, f in enumerate(screenshot_files, 1):
        stat = f.stat()
        size_kb  = stat.st_size / 1024
        modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        lines.append(f"{i:2}. {f.name:<55} {size_kb:6.1f} KB  {modified}")

    lines.append(f"\nTotal: {len(screenshot_files)} screenshots")
    return [types.TextContent(type="text", text="\n".join(lines))]


async def _handle_get_test_status() -> list[types.TextContent]:
    """
    Parse the latest pytest HTML report (if available) for a summary,
    or fall back to reading the last run's console output from the
    reports/ directory.
    """
    report_path = REPORTS_DIR / "report.html"

    if not report_path.exists():
        return [types.TextContent(
            type="text",
            text=(
                "No test report found yet.\n"
                "Run the tests first:  pytest  (or use the run_tests tool)"
            )
        )]

    stat     = report_path.stat()
    modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")

    # Read the first few KB of the HTML to extract the summary line
    try:
        content = report_path.read_text(encoding="utf-8", errors="ignore")[:8000]
    except Exception as e:
        return [types.TextContent(type="text", text=f"Could not read report: {e}")]

    # The pytest-html report contains a summary string like "5 passed, 1 failed in 12.34s"
    import re
    match = re.search(r"(\d+ passed[\w\s,]*in [\d.]+ seconds?)", content)
    summary = match.group(1) if match else "Summary not found in report"

    result = (
        f"=== Last Test Run Status ===\n"
        f"Report   : {report_path}\n"
        f"Generated: {modified}\n"
        f"Summary  : {summary}\n\n"
        f"Screenshots: {len(list(SCREENSHOTS_DIR.glob('*.png'))) if SCREENSHOTS_DIR.exists() else 0} files\n"
        f"Full report: open {report_path} in a browser"
    )

    return [types.TextContent(type="text", text=result)]


# ══════════════════════════════════════════════════════════════════════════════
# RESOURCES — read-only data that Claude can request
# ══════════════════════════════════════════════════════════════════════════════

@server.list_resources()
async def list_resources() -> list[types.Resource]:
    """Tell the MCP client which resources this server exposes."""
    return [
        types.Resource(
            uri="project://config",
            name="Project Configuration",
            description="Current automation settings (browser, headless mode, timeouts, etc.)",
            mimeType="application/json",
        ),
        types.Resource(
            uri="project://readme",
            name="Beginner Guide",
            description="Step-by-step guide to this automation project",
            mimeType="text/plain",
        ),
    ]


@server.read_resource()
async def read_resource(uri: str) -> str:
    """Return the content of a requested resource."""

    if uri == "project://config":
        # Read and return the settings file as JSON
        settings_path = PROJECT_ROOT / "config" / "settings.py"
        if settings_path.exists():
            return settings_path.read_text(encoding="utf-8")
        return json.dumps({"error": "settings.py not found"})

    elif uri == "project://readme":
        readme_path = PROJECT_ROOT / "README.md"
        if readme_path.exists():
            return readme_path.read_text(encoding="utf-8")
        return "README.md not found — run the project setup first."

    return f"Unknown resource URI: {uri}"


# ══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

async def main():
    """Start the MCP server using stdio transport."""
    print(f"[MCP Server] googleplaywright starting on stdio...", file=sys.stderr)
    print(f"[MCP Server] Project root: {PROJECT_ROOT}", file=sys.stderr)

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
