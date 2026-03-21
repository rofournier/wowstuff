"""
HTTP client for Wowhead: prefer curl_cffi (Chrome TLS/JA3 fingerprint) over plain requests.

Wowhead uses CloudFront; datacenter IPs often get 403 with urllib/requests alone.
curl_cffi impersonates a real browser stack and fixes many false positives.

Env:
  WOWHEAD_HTTP_BACKEND=auto|curl_cffi|requests  (default: auto = curl_cffi if installed)
  WOWHEAD_IMPERSONATE=chrome131                   (curl_cffi impersonate profile)
  WOWHEAD_PROXY=http://host:port                  (optional)
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional, Protocol, runtime_checkable


@runtime_checkable
class _RespLike(Protocol):
    status_code: int
    text: str
    headers: Any


_DEFAULT_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _base_headers() -> Dict[str, str]:
    ua = os.environ.get("WOWHEAD_USER_AGENT", _DEFAULT_BROWSER_UA)
    h: Dict[str, str] = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": os.environ.get("WOWHEAD_ACCEPT_LANGUAGE", "en-US,en;q=0.9"),
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
    }
    cookie = os.environ.get("WOWHEAD_COOKIE", "").strip()
    if cookie:
        h["Cookie"] = cookie
    return h


def _proxies() -> Optional[Dict[str, str]]:
    p = os.environ.get("WOWHEAD_PROXY", "").strip()
    if not p:
        return None
    return {"http": p, "https": p}


class WowheadHttpSession:
    """Unified .get() for requests or curl_cffi."""

    def __init__(self) -> None:
        backend = os.environ.get("WOWHEAD_HTTP_BACKEND", "auto").lower()
        self._impersonate = os.environ.get("WOWHEAD_IMPERSONATE", "chrome131")
        self._proxies = _proxies()

        if backend == "requests":
            use_curl = False
        elif backend == "curl_cffi":
            try:
                import curl_cffi  # noqa: F401
            except ImportError as e:
                raise RuntimeError(
                    "WOWHEAD_HTTP_BACKEND=curl_cffi but curl_cffi is not installed. "
                    "Run: pip install curl-cffi"
                ) from e
            use_curl = True
        else:
            # auto: use Chrome TLS fingerprint when curl_cffi is available
            try:
                import curl_cffi  # noqa: F401

                use_curl = True
            except ImportError:
                use_curl = False

        self._use_curl = use_curl
        if use_curl:
            from curl_cffi import requests as cr

            self._session = cr.Session()
            self._session.headers.update(_base_headers())
        else:
            import requests

            self._session = requests.Session()
            self._session.headers.update(_base_headers())

    def get(
        self,
        url: str,
        *,
        timeout: float,
        headers: Optional[Dict[str, str]] = None,
    ) -> _RespLike:
        merged: Dict[str, str] = {}
        merged.update(dict(self._session.headers))
        if headers:
            merged.update(headers)
        kw: Dict[str, Any] = {"timeout": timeout, "headers": merged}
        if self._proxies:
            kw["proxies"] = self._proxies
        if self._use_curl:
            kw["impersonate"] = self._impersonate
        return self._session.get(url, **kw)


def fetch_error_detail(resp: _RespLike) -> str:
    detail = f"HTTP {resp.status_code}"
    ct = ""
    try:
        hdr = getattr(resp, "headers", None)
        if hdr is not None:
            ct = (hdr.get("Content-Type") or "").lower()
    except Exception:  # noqa: BLE001
        pass
    if "html" in ct or "text" in ct or not ct:
        snippet = resp.text[:400].replace("\n", " ").strip()
        if snippet:
            detail += f" — body: {snippet!r}"
    return detail
