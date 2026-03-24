# ============================================================
# utils/visual_helper.py
#
# PURPOSE: Show a small floating popup window on screen that
#          tells you WHICH test is currently running and WHAT
#          it is doing — so a beginner watching the screen is
#          never confused about what the browser is doing.
#
# HOW IT WORKS:
#   • We use Python's built-in tkinter library (no extra install)
#     to draw a semi-transparent "notification card" in the
#     top-right corner of the screen.
#   • Because tkinter must run on the main thread we run it in
#     a background daemon thread so it doesn't block pytest.
#   • The popup automatically destroys itself when each test ends.
#
# BEGINNER TIP: You don't need to understand threading deeply —
#               just know that we spin up a tiny separate window
#               that runs alongside the browser without freezing it.
# ============================================================

import threading
import tkinter as tk
from tkinter import ttk


# ── Colour palette used by the popup ──────────────────────────────────────────
COLOURS = {
    "search" : {"bg": "#1a73e8", "fg": "#ffffff"},   # Google-blue  for search tests
    "click"  : {"bg": "#34a853", "fg": "#ffffff"},   # Google-green for click tests
    "default": {"bg": "#202124", "fg": "#ffffff"},   # Dark grey    for anything else
}

# ── Icon labels shown next to the test name ───────────────────────────────────
ICONS = {
    "search" : "🔍",
    "click"  : "🖱️",
    "default": "⚙️",
}


class TestOverlay:
    """
    A floating "Now Testing" card that pops up during each test.

    Usage (inside a test or fixture):
        overlay = TestOverlay("Search Feature", "search")
        overlay.show()          # display the popup
        ... run your test ...
        overlay.update_step("Typing search query")
        ... do more steps ...
        overlay.close()         # remove the popup
    """

    def __init__(self, test_name: str, test_type: str = "default"):
        """
        Parameters
        ----------
        test_name : str
            The human-readable name shown at the top of the popup.
        test_type : str
            One of "search", "click", or "default".
            Controls the colour scheme.
        """
        self.test_name = test_name
        self.test_type = test_type.lower()
        self._root   = None          # The tkinter window object
        self._label  = None          # The "current step" label widget
        self._thread = None          # Background thread running tkinter
        self._ready  = threading.Event()   # Signals when the window is drawn

    # ── Public API ────────────────────────────────────────────────────────────

    def show(self):
        """
        Launch the popup in a background thread and wait until it is
        fully drawn before returning.  This guarantees the window is
        visible before the first Playwright action runs.
        """
        self._thread = threading.Thread(target=self._build_window, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3)   # Wait up to 3 s for the window to appear

    def update_step(self, step_text: str):
        """
        Change the "Current Step" line inside the popup.
        Call this before each meaningful action so the watcher knows
        what Playwright is about to do.
        """
        if self._root and self._label:
            # `after` schedules the update on the tkinter main loop safely
            self._root.after(0, lambda: self._label.config(text=f"Step: {step_text}"))

    def close(self):
        """
        Gracefully destroy the popup window when the test finishes.
        """
        if self._root:
            self._root.after(0, self._root.destroy)

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _build_window(self):
        """Runs inside the background thread — builds and starts the tkinter loop."""
        colours = COLOURS.get(self.test_type, COLOURS["default"])
        icon    = ICONS.get(self.test_type,   ICONS["default"])

        # ── Create the top-level window ──
        self._root = tk.Tk()
        self._root.title("Test Running")

        # Remove the default title bar for a cleaner look
        self._root.overrideredirect(True)

        # Always sit on top of other windows
        self._root.attributes("-topmost", True)

        # Make the window slightly transparent (0 = invisible, 1 = opaque)
        self._root.attributes("-alpha", 0.93)

        # ── Position: top-right corner of the primary monitor ──
        screen_w = self._root.winfo_screenwidth()
        win_w, win_h = 380, 130
        x = screen_w - win_w - 20   # 20 px from right edge
        y = 20                       # 20 px from top edge
        self._root.geometry(f"{win_w}x{win_h}+{x}+{y}")

        # ── Outer frame (gives us a coloured background) ──
        frame = tk.Frame(self._root, bg=colours["bg"], padx=16, pady=12)
        frame.pack(fill="both", expand=True)

        # ── Header row: icon + "NOW TESTING" label ──
        header = tk.Label(
            frame,
            text=f"{icon}  NOW TESTING",
            bg=colours["bg"],
            fg=colours["fg"],
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        )
        header.pack(fill="x")

        # ── Test name (large, prominent) ──
        name_lbl = tk.Label(
            frame,
            text=self.test_name,
            bg=colours["bg"],
            fg=colours["fg"],
            font=("Segoe UI", 14, "bold"),
            anchor="w",
            wraplength=350,
        )
        name_lbl.pack(fill="x", pady=(4, 0))

        # ── Thin divider line ──
        divider = tk.Frame(frame, bg=colours["fg"], height=1)
        divider.pack(fill="x", pady=6)

        # ── Current step label (updated dynamically) ──
        self._label = tk.Label(
            frame,
            text="Step: Initialising...",
            bg=colours["bg"],
            fg=colours["fg"],
            font=("Segoe UI", 9),
            anchor="w",
            wraplength=350,
        )
        self._label.pack(fill="x")

        # Signal that the window is ready so show() can return
        self._root.after(100, self._ready.set)

        # Start the tkinter event loop (blocks this thread until close())
        self._root.mainloop()


# ── Convenience: inject a visible highlight border into the browser page ──────

def highlight_element(page, locator, colour: str = "#1a73e8", duration_ms: int = 1500):
    """
    Draw a coloured border around a Playwright element inside the browser page
    so the viewer knows WHICH element is about to be interacted with.

    Parameters
    ----------
    page     : playwright.sync_api.Page
    locator  : playwright.sync_api.Locator  — the element to highlight
    colour   : CSS colour string (default Google-blue)
    duration_ms : how long the border stays visible (milliseconds)
    """
    # Get the element's bounding box so we can position a highlight div
    box = locator.bounding_box()
    if not box:
        return   # Element not visible — skip the highlight

    # Inject a JavaScript snippet that draws a div overlay over the element
    page.evaluate(
        """
        ([x, y, width, height, colour, duration]) => {
            const div = document.createElement('div');
            div.style.cssText = `
                position: fixed;
                left:   ${x}px;
                top:    ${y}px;
                width:  ${width}px;
                height: ${height}px;
                border: 3px solid ${colour};
                border-radius: 4px;
                box-shadow: 0 0 8px ${colour};
                pointer-events: none;
                z-index: 999999;
                animation: pulseHighlight ${duration}ms ease-in-out forwards;
            `;
            const style = document.createElement('style');
            style.textContent = `
                @keyframes pulseHighlight {
                    0%   { opacity: 1;   transform: scale(1); }
                    50%  { opacity: 0.7; transform: scale(1.02); }
                    100% { opacity: 0;   transform: scale(1); }
                }
            `;
            document.head.appendChild(style);
            document.body.appendChild(div);
            setTimeout(() => { div.remove(); style.remove(); }, duration);
        }
        """,
        [box["x"], box["y"], box["width"], box["height"], colour, duration_ms],
    )
