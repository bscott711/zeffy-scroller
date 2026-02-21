"""
Auto-scrolling display script for Zeffy Silent Auction.

This script opens a Chromium browser window, navigates to your auction, and
continuously scrolls down the page. Once it reaches the bottom, it
refreshes the page to load the newest bids and repeats the process.
"""

import sys
import time

from playwright.sync_api import sync_playwright


def start_auction_display(url: str, scroll_step: float = 0.5) -> None:
    """
    Open a browser, navigate to the URL, and continuously scroll and refresh.

    Args:
        url: The URL of the Zeffy auction.
        scroll_step: Pixels to scroll per frame (e.g., 1.0 or 0.5 for slower).
    """
    with sync_playwright() as p:
        # Launch non-headless so it acts as a display monitor.
        # --start-maximized expands the window on most operating systems.
        browser = p.chromium.launch(headless=False, args=["--start-maximized"])
        context = browser.new_context(no_viewport=True)
        page = context.new_page()

        print(f"Loading {url}...")
        # Use domcontentloaded to avoid hanging on slow images/scripts
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        print("Starting auto-scroll loop. Press Ctrl+C in terminal to stop.")

        try:
            while True:
                # Let the page load and allow time for viewers to see the top items
                time.sleep(2)

                # Smoothly scroll down using browser-native requestAnimationFrame
                # This eliminates the IPC stutter from Python controlling every step
                page.evaluate(
                    f"""
                    () => new Promise(resolve => {{
                        let stuckCounter = 0;
                        const scroll = () => {{
                            const lastScroll = window.scrollY;
                            window.scrollBy(0, {scroll_step});

                            // Allow a few frames buffer for sub-pixel accumulation
                            if (window.scrollY === lastScroll) {{
                                stuckCounter++;
                            }} else {{
                                stuckCounter = 0;
                            }}

                            const bottom = document.body.scrollHeight;
                            const current = window.innerHeight + window.scrollY;
                            const isAtBottom = Math.ceil(current) >= bottom;

                            if (stuckCounter > 5 || isAtBottom) {{
                                resolve();
                            }} else {{
                                requestAnimationFrame(scroll);
                            }}
                        }};
                        requestAnimationFrame(scroll);
                    }})
                    """
                )

                # Pause at the bottom so folks can read the last item
                time.sleep(2)

                # Smoothly scroll back up to the top natively
                page.evaluate(
                    f"""
                    () => new Promise(resolve => {{
                        let stuckCounter = 0;
                        const scroll = () => {{
                            const lastScroll = window.scrollY;
                            window.scrollBy(0, -{scroll_step});

                            if (window.scrollY === lastScroll) {{
                                stuckCounter++;
                            }} else {{
                                stuckCounter = 0;
                            }}

                            if (stuckCounter > 5 || window.scrollY <= 0) {{
                                resolve();
                            }} else {{
                                requestAnimationFrame(scroll);
                            }}
                        }};
                        requestAnimationFrame(scroll);
                    }})
                    """
                )

                # Pause at the top before refreshing
                time.sleep(2)

                # Reload to fetch the newest bids (this resets scroll to top)
                print("Refreshing page for newest bids...")
                page.reload(wait_until="domcontentloaded", timeout=60000)

        except KeyboardInterrupt:
            print("\nDisplay stopped by user.")
            sys.exit(0)


if __name__ == "__main__":
    # Replace this string with your actual Zeffy silent auction URL
    ZEFFY_URL = "https://www.zeffy.com/en-US/ticketing/rally-for-the-valley"

    start_auction_display(ZEFFY_URL)
