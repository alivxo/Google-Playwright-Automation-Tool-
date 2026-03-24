# ============================================================
# utils/browser_helper.py
#
# PURPOSE: Reusable browser utilities that every test can share.
#          Instead of repeating the same Playwright code in every
#          test file, we put it here once and import it.
#
# BEGINNER TIP: Think of this file as a "toolbox."  Each function
#               is a single-purpose tool you can pick up and use
#               anywhere in your project.
# ============================================================

import os
import datetime
from playwright.sync_api import Page
from utils import report_helper   # registers screenshots into the HTML report


def take_screenshot(page: Page, name: str) -> str:
    """
    Save a screenshot of the current browser state.

    Parameters
    ----------
    page : playwright.sync_api.Page
        The Playwright page object (represents the open browser tab).
    name : str
        A short label used in the file name (e.g. "after_search").

    Returns
    -------
    str
        The full file path where the screenshot was saved.

    HOW IT WORKS:
        1. Build a timestamped file name so screenshots never overwrite
           each other even if you run the same test many times.
        2. Create the screenshots folder if it doesn't exist yet.
        3. Tell Playwright to capture the full page and save it.
    """
    # Step 1 — Build the file name using the current date and time
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"{name}_{timestamp}.png"

    # Step 2 — Get the current run session screenshots folder
    screenshots_dir = report_helper._get_screenshots_dir()
    os.makedirs(screenshots_dir, exist_ok=True)

    # Step 3 — Compose the full path and capture the screenshot
    filepath = os.path.join(screenshots_dir, filename)
    page.screenshot(path=filepath, full_page=True)

    print(f"\n📸 Screenshot saved: {filepath}")

    # Step 4 — Register with the report so this image appears in the HTML report
    report_helper.register_screenshot(filepath)

    return filepath


def wait_and_click(page: Page, selector: str, timeout: int = 10_000):
    """
    Wait until an element is visible, then click it.

    WHY we do this instead of a plain click():
        Web pages load asynchronously.  An element might not exist the
        instant we look for it.  `wait_for_selector` pauses the script
        until the element appears (or raises an error after `timeout` ms).

    Parameters
    ----------
    selector : str
        A CSS selector or text locator (e.g. 'input[name="q"]').
    timeout  : int
        Maximum wait time in milliseconds before giving up.
    """
    # Wait for the element to be visible in the DOM
    page.wait_for_selector(selector, state="visible", timeout=timeout)
    # Now it's safe to click
    page.click(selector)


def clear_and_type(page: Page, selector: str, text: str):
    """
    Click an input field, clear any existing text, then type new text.

    WHY we clear first:
        If the field already has a value from a previous test or autofill,
        our new text would be appended instead of replacing it.  Clearing
        first gives us a clean, predictable starting state.
    """
    element = page.locator(selector)
    element.click()
    element.clear()          # Remove any existing content
    element.type(text)       # Type character by character (realistic user input)


def get_page_title(page: Page) -> str:
    """
    Return the current <title> of the page.

    Useful for assertions: after a search we expect the title to contain
    the search term, which confirms we landed on the results page.
    """
    return page.title()


def is_element_visible(page: Page, selector: str) -> bool:
    """
    Check whether an element exists AND is visible on screen.

    Returns True  if the element is present and visible.
    Returns False if it's hidden, missing, or the query times out.

    WHY this instead of a plain assertion:
        Sometimes you want to conditionally do something (e.g. close a
        cookie banner) without failing the test if the element isn't there.
    """
    try:
        element = page.locator(selector)
        return element.is_visible(timeout=3_000)
    except Exception:
        return False


def scroll_to_element(page: Page, selector: str):
    """
    Scroll the page until the target element is in view.

    Playwright can click off-screen elements but this makes it
    invisible to a human watching.  Scrolling first = better demo.
    """
    page.locator(selector).scroll_into_view_if_needed()
