"""Launch a standalone embedded Web View preview for the UC simulator.

This helper runs in its own process because pywebview owns a native GUI event loop,
which must not share the simulator's Tkinter event loop.
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox


def main() -> int:
    if len(sys.argv) < 5:
        return 2

    url, title, width, height = sys.argv[1:5]
    zoom = int(sys.argv[5]) if len(sys.argv) > 5 else 100

    try:
        import webview
    except Exception as ex:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Web View preview unavailable",
            "The embedded browser dependency could not be loaded.\n\n"
            "Install the project requirements and ensure the Microsoft Edge "
            "WebView2 Runtime is installed.\n\n"
            f"Details: {ex}",
        )
        root.destroy()
        return 1

    window = webview.create_window(
        title or "UC Web View",
        url,
        width=int(width),
        height=int(height),
        min_size=(360, 480),
        resizable=True,
    )

    def apply_zoom() -> None:
        # Keep zoom application in the browser process and avoid passing any
        # authentication material through command-line arguments.
        if zoom != 100:
            window.evaluate_js(
                "document.documentElement.style.zoom = "
                + repr(f"{zoom}%")
            )

    webview.start(apply_zoom)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
