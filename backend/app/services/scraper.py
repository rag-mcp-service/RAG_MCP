"""
Playwright-based web scraper that extracts element locators from live pages.

Locator priority (highest to lowest):
  1. data-testid
  2. id
  3. name
  4. className
  5. tagName
  6. CSS selector
  7. XPath

Uses sync Playwright API in a thread pool to avoid asyncio event loop conflicts
on Windows.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass, field, asdict

from playwright.sync_api import sync_playwright, Page, Browser, TimeoutError as PwTimeout

log = logging.getLogger(__name__)

INTERACTIVE_SELECTOR = (
    "input, button, a, select, textarea, "
    "[role], [data-testid], [data-test-id], [data-test], "
    "[onclick], [id]"
)

MAX_ELEMENTS = 300


@dataclass
class ElementLocator:
    tag: str = ""
    text: str = ""
    element_type: str = ""
    role: str = ""
    locators: dict[str, str] = field(default_factory=dict)
    best_locator: str = ""
    best_strategy: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _css_escape(value: str) -> str:
    return re.sub(r'([\"\'\\])', r'\\\1', value)


def _build_css(tag: str, attrs: dict[str, str]) -> str:
    if attrs.get("data_testid"):
        return f'[data-testid="{_css_escape(attrs["data_testid"])}"]'
    if attrs.get("id"):
        return f"#{attrs['id']}"
    if attrs.get("name"):
        return f'{tag}[name="{_css_escape(attrs["name"])}"]'
    if attrs.get("class_name"):
        first_cls = attrs["class_name"].split()[0]
        return f"{tag}.{first_cls}"
    return tag


def _build_xpath(tag: str, attrs: dict[str, str], text: str) -> str:
    if attrs.get("data_testid"):
        return f'//{tag}[@data-testid="{attrs["data_testid"]}"]'
    if attrs.get("id"):
        return f'//{tag}[@id="{attrs["id"]}"]'
    if attrs.get("name"):
        return f'//{tag}[@name="{attrs["name"]}"]'
    if text and len(text) < 60:
        safe = _css_escape(text.strip())
        return f'//{tag}[normalize-space()="{safe}"]'
    return f"//{tag}"


def _to_usable_selector(strategy: str, raw_value: str, tag: str = "") -> str:
    """Convert a raw attribute value into a copy-paste-ready CSS selector."""
    if strategy == "data_testid":
        return f'[data-testid="{_css_escape(raw_value)}"]'
    if strategy == "id":
        return f"#{raw_value}"
    if strategy == "name":
        return f'[name="{_css_escape(raw_value)}"]'
    if strategy == "class_name":
        first_cls = raw_value.split()[0]
        return f"{tag}.{first_cls}" if tag else f".{first_cls}"
    if strategy in ("css", "xpath", "tag_name"):
        return raw_value
    return raw_value


def _pick_best(locators: dict[str, str], tag: str = "") -> tuple[str, str]:
    """Return (strategy_name, usable_selector) using strict priority order."""
    priority = [
        "data_testid",
        "id",
        "name",
        "class_name",
        "tag_name",
        "css",
        "xpath",
    ]
    for key in priority:
        val = locators.get(key)
        if val:
            return key, _to_usable_selector(key, val, tag)
    return "xpath", locators.get("xpath", f"//{tag or '*'}")


JS_EXTRACT = """() => {
    const SELECTOR = %s;
    const MAX = %d;
    const seen = new Set();
    const results = [];
    const els = document.querySelectorAll(SELECTOR);

    for (const el of els) {
        if (results.length >= MAX) break;

        const rect = el.getBoundingClientRect();
        if (rect.width === 0 && rect.height === 0) continue;

        const tag = el.tagName.toLowerCase();
        const text = (el.innerText || el.textContent || '').trim().substring(0, 120);
        const elType = el.getAttribute('type') || '';
        const role = el.getAttribute('role') || '';

        const dataTestId = el.getAttribute('data-testid')
            || el.getAttribute('data-test-id')
            || el.getAttribute('data-test')
            || '';
        const id = el.getAttribute('id') || '';
        const name = el.getAttribute('name') || '';
        const className = el.className && typeof el.className === 'string'
            ? el.className : '';
        const ariaLabel = el.getAttribute('aria-label') || '';
        const placeholder = el.getAttribute('placeholder') || '';
        const href = el.getAttribute('href') || '';

        const sig = `${tag}|${id}|${name}|${dataTestId}|${text.substring(0,30)}`;
        if (seen.has(sig)) continue;
        seen.add(sig);

        results.push({
            tag, text, elType, role,
            dataTestId, id, name, className,
            ariaLabel, placeholder, href
        });
    }
    return results;
}"""


def _build_elements(raw: list[dict]) -> list[dict]:
    elements: list[dict] = []
    for r in raw:
        tag = r["tag"]
        attrs = {
            "data_testid": r["dataTestId"],
            "id": r["id"],
            "name": r["name"],
            "class_name": r["className"],
        }

        locators: dict[str, str] = {}
        if attrs["data_testid"]:
            locators["data_testid"] = f'[data-testid="{_css_escape(attrs["data_testid"])}"]'
        if attrs["id"]:
            locators["id"] = f'#{attrs["id"]}'
        if attrs["name"]:
            locators["name"] = f'[name="{_css_escape(attrs["name"])}"]'
        if attrs["class_name"]:
            first_cls = attrs["class_name"].split()[0]
            locators["class_name"] = f"{tag}.{first_cls}"
        locators["tag_name"] = tag
        locators["css"] = _build_css(tag, attrs)
        locators["xpath"] = _build_xpath(tag, attrs, r["text"])

        strategy, value = _pick_best(locators, tag)

        label_parts: list[str] = []
        if r["text"]:
            label_parts.append(r["text"][:60])
        elif r["ariaLabel"]:
            label_parts.append(r["ariaLabel"])
        elif r["placeholder"]:
            label_parts.append(r["placeholder"])

        elem = ElementLocator(
            tag=tag,
            text=" | ".join(label_parts) if label_parts else "",
            element_type=r["elType"],
            role=r["role"],
            locators=locators,
            best_locator=value,
            best_strategy=strategy,
        )
        elements.append(elem.to_dict())

    return elements


def _perform_login_sync(
    page: Page,
    login_url: str,
    username: str,
    password: str,
    username_selector: str,
    password_selector: str,
    submit_selector: str,
) -> None:
    page.goto(login_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_load_state("networkidle", timeout=15000)

    user_el = page.locator(username_selector).first
    user_el.fill(username)

    pass_el = page.locator(password_selector).first
    pass_el.fill(password)

    submit_el = page.locator(submit_selector).first
    submit_el.click()

    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except PwTimeout:
        log.warning("Login navigation did not reach networkidle, continuing anyway")


def _scrape_page_sync(
    url: str,
    login_url: str | None = None,
    login_username: str | None = None,
    login_password: str | None = None,
    username_selector: str | None = None,
    password_selector: str | None = None,
    submit_selector: str | None = None,
) -> dict:
    """Sync version that runs Playwright in its own thread."""
    js_code = JS_EXTRACT % (repr(INTERACTIVE_SELECTOR), MAX_ELEMENTS)

    with sync_playwright() as pw:
        browser: Browser = pw.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            ignore_https_errors=True,
        )
        page = context.new_page()

        try:
            if login_url and login_username and login_password:
                _perform_login_sync(
                    page,
                    login_url,
                    login_username,
                    login_password,
                    username_selector=username_selector or "input[name='username'], input[type='email'], #username, #email",
                    password_selector=password_selector or "input[name='password'], input[type='password'], #password",
                    submit_selector=submit_selector or "button[type='submit'], input[type='submit'], button:has-text('Log in'), button:has-text('Sign in')",
                )

            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except PwTimeout:
                log.warning("networkidle timeout for %s, extracting anyway", url)

            raw = page.evaluate(js_code)
            elements = _build_elements(raw)
            page_title = page.title()
            final_url = page.url

        except PwTimeout:
            log.warning("Timeout navigating to %s", url)
            raw = page.evaluate(js_code)
            elements = _build_elements(raw)
            page_title = page.title()
            final_url = page.url
        finally:
            browser.close()

    return {
        "url": final_url,
        "page_title": page_title,
        "element_count": len(elements),
        "elements": elements,
    }


async def scrape_page(
    url: str,
    login_url: str | None = None,
    login_username: str | None = None,
    login_password: str | None = None,
    username_selector: str | None = None,
    password_selector: str | None = None,
    submit_selector: str | None = None,
) -> dict:
    """
    Async wrapper: runs the sync Playwright scraper in a thread so it
    works correctly inside FastAPI's asyncio loop on all platforms.
    """
    return await asyncio.to_thread(
        _scrape_page_sync,
        url,
        login_url,
        login_username,
        login_password,
        username_selector,
        password_selector,
        submit_selector,
    )


def detect_urls_from_code(documents: list[dict]) -> list[str]:
    """Scan ingested code chunks for URL patterns."""
    url_pattern = re.compile(
        r"""(?:base_url|BASE_URL|baseUrl|baseURL|url|URL)\s*[:=]\s*["']"""
        r"""(https?://[^"'\s]+)["']"""
    )
    http_pattern = re.compile(r'(https?://[^\s"\'<>,;)\]]+)')

    found: set[str] = set()

    for doc in documents:
        content = doc.get("content", "")
        for m in url_pattern.finditer(content):
            found.add(m.group(1).rstrip("/"))
        for m in http_pattern.finditer(content):
            candidate = m.group(1).rstrip("/")
            if not any(skip in candidate for skip in (
                "github.com", "npmjs.com", "pypi.org", "googleapis.com",
                "schema.org", "w3.org", "mozilla.org", "example.com",
                "placeholder", "localhost:0",
            )):
                found.add(candidate)

    return sorted(found)


# ---------------------------------------------------------------------------
# Login info detection from framework code
# ---------------------------------------------------------------------------

_LOGIN_URL_PATTERNS = [
    re.compile(r'(?:login[_\s]*url|LOGIN[_\s]*URL|loginUrl|loginURL)\s*[:=]\s*["\']([^"\']+)["\']', re.I),
    re.compile(r'(?:signIn[_\s]*url|SIGNIN[_\s]*URL)\s*[:=]\s*["\']([^"\']+)["\']', re.I),
    re.compile(r'(https?://[^\s"\']+/login)\b'),
    re.compile(r'(https?://[^\s"\']+/signin)\b', re.I),
]

_USERNAME_PATTERNS = [
    re.compile(r'(?:username|user_name|userName|login_user|loginUser|user|email|admin_user)\s*[:=]\s*["\']([^"\']+)["\']'),
    re.compile(r'(?:USERNAME|USER_NAME|LOGIN_USER|ADMIN_USER|USER_EMAIL)\s*[:=]\s*["\']([^"\']+)["\']'),
    re.compile(r'getProperty\(\s*["\'](?:username|user\.name|user\.email|email|login\.user)["\'](?:\s*,\s*["\']([^"\']+)["\'])?\)', re.I),
]

_PASSWORD_PATTERNS = [
    re.compile(r'(?:password|pass_word|passWord|login_password|loginPassword|admin_password)\s*[:=]\s*["\']([^"\']+)["\']'),
    re.compile(r'(?:PASSWORD|PASS_WORD|LOGIN_PASSWORD|ADMIN_PASSWORD|USER_PASSWORD)\s*[:=]\s*["\']([^"\']+)["\']'),
    re.compile(r'getProperty\(\s*["\'](?:password|user\.password|login\.password)["\'](?:\s*,\s*["\']([^"\']+)["\'])?\)', re.I),
]

_SELECTOR_PATTERNS = {
    "username_selector": [
        re.compile(r'(?:username[_\s]*(?:field|input|selector|locator|element|xpath|css))\s*[:=]\s*["\']([^"\']+)["\']', re.I),
        re.compile(r'(?:findElement|By\.(?:id|name|xpath|cssSelector|css))\s*\(\s*["\']([^"\']*(?:user|email|login)[^"\']*)["\']', re.I),
        re.compile(r'\$\(\s*["\']([^"\']*(?:user|email|login)[^"\']*)["\']', re.I),
    ],
    "password_selector": [
        re.compile(r'(?:password[_\s]*(?:field|input|selector|locator|element|xpath|css))\s*[:=]\s*["\']([^"\']+)["\']', re.I),
        re.compile(r'(?:findElement|By\.(?:id|name|xpath|cssSelector|css))\s*\(\s*["\']([^"\']*(?:pass|password)[^"\']*)["\']', re.I),
        re.compile(r'\$\(\s*["\']([^"\']*(?:pass|password)[^"\']*)["\']', re.I),
    ],
    "submit_selector": [
        re.compile(r'(?:(?:login|signin|submit)[_\s]*(?:button|btn|selector|locator|element|xpath|css))\s*[:=]\s*["\']([^"\']+)["\']', re.I),
        re.compile(r'(?:findElement|By\.(?:id|name|xpath|cssSelector|css))\s*\(\s*["\']([^"\']*(?:submit|login|sign)[^"\']*)["\']', re.I),
    ],
}


def _first_match(patterns: list[re.Pattern], texts: list[str]) -> str:
    for text in texts:
        for pat in patterns:
            m = pat.search(text)
            if m:
                val = m.group(1) if m.group(1) else (m.group(2) if m.lastindex and m.lastindex >= 2 else "")
                if val:
                    return val
    return ""


def detect_login_info_from_code(documents: list[dict]) -> dict:
    """
    Scan ingested framework code for login credentials, login URL, and
    field selectors. Returns whatever it finds; empty strings for anything
    not detected.
    """
    all_text = [doc.get("content", "") for doc in documents]

    login_url = _first_match(_LOGIN_URL_PATTERNS, all_text)
    username = _first_match(_USERNAME_PATTERNS, all_text)
    password = _first_match(_PASSWORD_PATTERNS, all_text)

    selectors: dict[str, str] = {}
    for key, pats in _SELECTOR_PATTERNS.items():
        selectors[key] = _first_match(pats, all_text)

    return {
        "login_url": login_url,
        "login_username": username,
        "login_password": password,
        "username_selector": selectors.get("username_selector", ""),
        "password_selector": selectors.get("password_selector", ""),
        "submit_selector": selectors.get("submit_selector", ""),
        "detected": bool(login_url or username or password),
    }
