"""Agent-a download helper: cached, logged, retried HTTP GETs (see CONVENTIONS.md section 2-3)."""
from __future__ import annotations

import datetime as dt
import subprocess
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
LOG = RAW / "_logs" / "a.log"
UA = "Mozilla/5.0 (housing-research)"
TIMEOUT = 180
RETRIES = 4
PACE = 1.2
REFRESH = False

_last = [0.0]


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(url: str, status, nbytes: int, note: str = "") -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{utcnow()}\t{status}\t{nbytes}\t{url}\t{note}\n")


def _pace() -> None:
    wait = PACE - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()


def _get_requests(url: str) -> tuple[int, bytes]:
    r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
    return r.status_code, r.content


def _get_curl(url: str) -> tuple[int, bytes]:
    """Fallback for hosts whose responses the proxy handles poorly with urllib3 (e.g. FRED)."""
    p = subprocess.run(
        ["curl", "-s", "--http1.1", "-A", UA, "--max-time", str(TIMEOUT), "-w", "\n%{http_code}", url],
        capture_output=True, timeout=TIMEOUT + 30,
    )
    body, _, code = p.stdout.rpartition(b"\n")
    return int(code or 0), body


def fetch(url: str, dest: Path, *, retries: int = RETRIES, use_curl: bool = False,
          validate=None, refresh: bool | None = None) -> Path | None:
    """Download url to dest unless cached. Returns path or None on failure.
    validate(bytes)->bool rejects bodies that are error pages."""
    refresh = REFRESH if refresh is None else refresh
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(retries):
        _pace()
        try:
            status, body = (_get_curl if use_curl else _get_requests)(url)
        except Exception as e:  # noqa: BLE001
            log(url, "ERR", 0, f"attempt {attempt + 1}: {type(e).__name__}: {str(e)[:150]}")
            time.sleep(2 ** (attempt + 1))
            continue
        ok = status == 200 and len(body) > 0 and (validate is None or validate(body))
        log(url, status, len(body), f"attempt {attempt + 1}" + ("" if ok else " rejected"))
        if ok:
            dest.write_bytes(body)
            return dest
        if status in (403, 404, 410):
            break
        time.sleep(2 ** (attempt + 1))
    return None
