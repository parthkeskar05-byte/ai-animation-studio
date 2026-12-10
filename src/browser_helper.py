#!/usr/bin/env python3
"""
Shared Playwright browser launch/context helpers for the upload scripts.

Used by upload_youtube.py and upload_instagram.py so browser launch,
headless/headful handling, health checks and human-like pacing live in one place.
"""
from __future__ import annotations

import random
import time
from pathlib import Path
from typing import Optional, Tuple

try:
    from playwright.sync_api import sync_playwright, BrowserContext, Page  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise SystemExit("playwright is not installed: pip install playwright") from exc

DEFAULT_PROFILE = Path.home() / ".brahma_ai" / "playwright_profile"

# Anti-detection / stability flags for the persistent Chromium context.
BASE_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--disable-infobars",
    "--disable-dev-shm-usage",
]


def default_profile_dir() -> Path:
    return DEFAULT_PROFILE


def resolve_profile(cfg) -> Path:
    b = cfg["browser"]
    profile = b.get("profile") or str(default_profile_dir())
    return Path(profile)


def is_fresh_profile(profile: Path) -> bool:
    """A fresh profile dir means the first run: launch headful to complete login."""
    return not (profile / "Default").exists()


def launch_context(cfg) -> Tuple[BrowserContext, object]:
    """
    Launch a persistent Chromium context using the configured profile.

    First run (fresh profile) is headful so the login/consent state can be
    completed; later runs honour the configured headless flag.

    Returns (context, playwright) — caller must call close_context() when done.
    """
    b = cfg["browser"]
    profile = resolve_profile(cfg)
    fresh = is_fresh_profile(profile)
    headless = bool(b.get("headless", False)) and not fresh
    viewport = b.get("viewport") or {"width": 1440, "height": 900}
    playwright = sync_playwright().start()
    context = playwright.chromium.launch_persistent_context(
        user_data_dir=str(profile),
        channel="chrome",
        headless=headless,
        viewport=viewport,
        args=BASE_ARGS,
        slow_mo=b.get("slowMo", 100),
    )
    context.set_default_timeout(b.get("timeoutMs", 120000))
    context._playwright_instance = playwright  # type: ignore[attr-defined]
    return context, playwright


def close_context(context: BrowserContext) -> None:
    """Close the browser context and stop the Playwright instance."""
    try:
        context.close()
    except Exception:
        pass
    try:
        pw = getattr(context, "_playwright_instance", None)
        if pw is not None:
            pw.stop()
    except Exception:
        pass


def open_page(context: BrowserContext, cfg, url: str) -> Page:
    """Create a page from context, set default timeout, goto url."""
    b = cfg["browser"]
    page = context.new_page()
    page.set_default_timeout(b.get("timeoutMs", 120000))
    page.goto(url)
    return page


def human_delay(cfg, lo: Optional[float] = None, hi: Optional[float] = None):
    """Human-like pacing delay between actions (random in [lo, hi])."""
    b = cfg["browser"]
    lo = b.get("pacingMinSec", 3) if lo is None else lo
    hi = b.get("pacingMaxSec", 10) if hi is None else hi
    hi = max(hi, lo)
    time.sleep(random.uniform(lo, hi))


def is_auth_redirect(url: str) -> bool:
    return "/login" in url or "/challenge" in url or "/accounts/" in url


def health_check(page: Page, platform: str, timeout: int = 10000) -> Tuple[bool, str]:
    """Wait for the page to settle; return (ok, reason).

    ok is False when the page was redirected to a login/verification page.
    """
    try:
        page.wait_for_load_state("domcontentloaded", timeout=timeout)
    except Exception:
        pass
    url = page.url
    if is_auth_redirect(url):
        return False, "auth_redirect: " + url
    return True, "ok"


def safe_click(page: Page, locator, timeout: int = 10000) -> bool:
    """Click a locator if it becomes visible; never raise."""
    try:
        locator.wait_for(state="visible", timeout=timeout)
        locator.click(timeout=timeout)
        return True
    except Exception:
        return False


def safe_fill(page: Page, locator, value: str, timeout: int = 10000) -> bool:
    """Fill a locator; click first if the element is not fillable."""
    try:
        locator.fill(value, timeout=timeout)
        return True
    except Exception:
        pass
    try:
        if safe_click(page, locator, timeout=timeout):
            locator.fill(value, timeout=timeout)
            return True
    except Exception:
        pass
    return False


def safe_set_input_files(page: Page, locator, paths, timeout: int = 30000) -> bool:
    """Set files on a file input (works even when the input is hidden)."""
    try:
        if not isinstance(paths, (list, tuple)):
            paths = [paths]
        locator.set_input_files([str(p) for p in paths], timeout=timeout)
        return True
    except Exception:
        return False


def first_locator(page: Page, candidates, timeout: int = 3000):
    """Return the first candidate locator that becomes visible."""
    for c in candidates:
        try:
            loc = c if hasattr(c, "wait_for") else page.locator(c)
            loc.wait_for(state="visible", timeout=timeout)
            return loc
        except Exception:
            continue
    return None


def locator_for(page: Page, *selectors):
    """Build a Playwright locator from selector string(s)."""
    return page.locator(selectors[0]) if len(selectors) == 1 else page.locator(", ".join(selectors))
