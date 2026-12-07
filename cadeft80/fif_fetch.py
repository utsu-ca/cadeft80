"""Find and download the latest Payments Canada Banks Numeric List PDF."""

from __future__ import annotations

import re
import tempfile
import urllib.request
from urllib.parse import urljoin

from . import CadeftError

DIRECTORY_URL = "https://www.payments.ca/payment-resources/directories?field_directory_type=11"
LISTS = ("Banks", "Credit_Union_Caisse_Populaires", "Trust_Companies")
_LINK = re.compile(r"""href=["']([^"']*?(\d{4}-\d{2}-\d{2})-(%s)_Numeric_List\.pdf)["']""" % "|".join(LISTS), re.I)
_HEADERS = {"User-Agent": "Mozilla/5.0 (cadeft80)"}


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers=_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except OSError as exc:
        raise CadeftError(f"could not fetch {url}: {exc}") from exc


def find_latest_urls(html: str, base: str = DIRECTORY_URL) -> list[str]:
    """Newest YYYY-MM-DD-<list>_Numeric_List.pdf link for each of the Banks, Credit Union and Trust lists."""
    best: dict[str, tuple[str, str]] = {}
    for href, date, name in _LINK.findall(html):
        key = name.lower()
        best[key] = max(best.get(key, ("", "")), (date, urljoin(base, href)))
    if not best:
        raise CadeftError("no '*_Numeric_List.pdf' links found on the directories page")
    return [url for _, url in best.values()]


def find_latest_url(html: str, base: str = DIRECTORY_URL) -> str:
    """Newest link across all lists."""
    return max(find_latest_urls(html, base), key=lambda u: re.search(r"\d{4}-\d{2}-\d{2}", u)[0])


def download_latest(page_url: str = DIRECTORY_URL) -> list[str]:
    """Downloads the latest PDF of each list to temporary files and returns their paths."""
    paths = []
    for url in find_latest_urls(_get(page_url).decode("utf-8", "replace"), page_url):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as out:
            out.write(_get(url))
        paths.append(out.name)
    return paths
