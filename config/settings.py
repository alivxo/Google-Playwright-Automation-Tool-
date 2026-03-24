# ============================================================
# config/settings.py
#
# PURPOSE: One single place to control the entire project's
#          behaviour. Change a value here and it applies
#          everywhere — you never have to hunt through test files.
#
# BEGINNER TIP: Think of this file as the "control panel" for
#               your automation project.
# ============================================================

# ----- Target Application -----
# The website we are automating. All tests start here.
BASE_URL = "https://www.google.com"

# ----- Browser Choice -----
# Which browser engine to use.
# Options: "chromium" (Chrome/Edge), "firefox", "webkit" (Safari)
BROWSER = "chromium"

# ----- Visibility -----
# HEADLESS = False  →  a real browser window opens so you can watch every step.
# HEADLESS = True   →  the browser runs invisibly in the background (faster, used in CI).
# We keep it False so beginners can SEE what the script is doing.
HEADLESS = False

# ----- Speed Control -----
# slow_mo adds a pause (in milliseconds) between every Playwright action.
# 800 ms = 0.8 seconds — slow enough to follow along visually.
# Set to 0 for maximum speed once you are confident in your tests.
SLOW_MO = 800

# ----- Timeouts -----
# How long (ms) Playwright will wait for an element before failing.
# 30 000 ms = 30 seconds.
DEFAULT_TIMEOUT = 30_000

# ----- Viewport -----
# The browser window size in pixels.
VIEWPORT_WIDTH  = 1280
VIEWPORT_HEIGHT = 720

# ----- MCP Server -----
# The port our local MCP server listens on.
# Claude (or any MCP client) connects to this address.
MCP_HOST = "localhost"
MCP_PORT = 8765

# ----- Paths -----
import os
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR  = os.path.join(PROJECT_ROOT, "reports")
SCREENSHOTS_DIR = os.path.join(REPORTS_DIR, "screenshots")
