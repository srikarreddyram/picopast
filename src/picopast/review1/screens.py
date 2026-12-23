"""Screenshots of the running Explorer for the UI design document (headless Chromium via Playwright)."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


def _wait(url: str, timeout: float = 60.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if urllib.request.urlopen(url + "/_stcore/health", timeout=2).read() == b"ok":
                return
        except OSError:
            time.sleep(1)
    raise RuntimeError("Explorer did not start")


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def stop(proc: subprocess.Popen) -> None:
    """Stop ``picopast serve`` and the Streamlit server it starts (same process group)."""
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def capture(out: Path, demo: bool = False, port: int = 8611, storm_label: str | None = None) -> dict:
    """Start ``picopast serve`` and save screenshots of both views; returns {name: path, 'load_seconds': x}."""
    from playwright.sync_api import sync_playwright

    if not port_free(port):
        raise RuntimeError(f"port {port} is already in use; stop the other server first")
    out.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "picopast.cli", "serve", "--port", str(port)] + (["--demo"] if demo else [])
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    shots = {}
    try:
        url = f"http://localhost:{port}"
        _wait(url)
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={"width": 1500, "height": 2300}, device_scale_factor=1)
            t0 = time.monotonic()
            page.goto(url)
            page.get_by_text("Storm Explorer", exact=True).first.wait_for(timeout=60000)
            page.locator(".js-plotly-plot").first.wait_for(timeout=60000)
            shots["load_seconds"] = round(time.monotonic() - t0, 1)
            time.sleep(4)
            if storm_label:
                page.get_by_text(storm_label).first.click() if page.get_by_text(storm_label).count() else None
            shots["storm"] = out / "ui_storm_explorer.png"
            page.screenshot(path=str(shots["storm"]))
            page.get_by_text("Picophytoplankton records").first.click()
            page.locator(".js-plotly-plot").first.wait_for(timeout=60000)
            time.sleep(5)
            shots["records"] = out / "ui_picophytoplankton_records.png"
            page.screenshot(path=str(shots["records"]))
            b.close()
    finally:
        stop(proc)
    return shots
