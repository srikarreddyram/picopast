"""Screenshots of the running app for the UI design document and the deck (headless Chromium via Playwright)."""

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


DEMO_CYCLONE = "Amphan"                       # one well-seen cyclone carries the whole demonstration
VIEWS = {  # key -> (view, its heading, plots drawn, page height)
    "zone": ("Hospitable water", "Hospitable water", 3, 1620), "coming": ("The coming days", "The coming days", 1, 1300),
    "storm": ("Storm Explorer", "Storm Explorer", 5, 1780),
    "records": ("Picophytoplankton records", "PicoPast Explorer", 2, 1480)}
NAMES = {"zone": "ui_hospitable_water.png", "coming": "ui_coming_days.png", "storm": "ui_storm_explorer.png",
         "records": "ui_picophytoplankton_records.png"}
MAPS = {"x": 350, "y": 70, "width": 1130, "height": 760}                          # question, numbers and maps, for the deck


def capture(out: Path, demo: bool = False, port: int = 8611) -> dict:
    """Start ``picopast serve`` and photograph its four views, after one named cyclone where real data are shown.

    The views load side by side. Returns {"zone", "zone_maps", "coming", "storm", "records": path, "load_seconds": time to the first
    maps of the opening view, alone}."""
    from playwright.sync_api import sync_playwright

    if not port_free(port):
        raise RuntimeError(f"port {port} is already in use; stop the other server first")
    out.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "picopast.cli", "serve", "--port", str(port)] + (["--demo"] if demo else [])
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    shots: dict = {}
    try:
        url = f"http://localhost:{port}"
        _wait(url)
        with sync_playwright() as p:
            b = p.chromium.launch()
            pages = {k: b.new_page(viewport={"width": 1500, "height": h}, device_scale_factor=1.4)
                     for k, (_, _, _, h) in VIEWS.items()}
            t0 = time.monotonic()
            pages["zone"].goto(url)
            pages["zone"].locator(".js-plotly-plot").nth(2).wait_for(timeout=60000)
            shots["load_seconds"] = round(time.monotonic() - t0, 1)
            for k in ("coming", "storm", "records"):
                pages[k].goto(url)
            for k in ("coming", "storm", "records"):
                pages[k].get_by_text(VIEWS[k][0], exact=True).first.click(timeout=60000)
            for k, (_, heading, plots, _) in VIEWS.items():
                pages[k].get_by_role("heading", name=heading).first.wait_for(timeout=60000)
                pages[k].locator(".js-plotly-plot").nth(plots - 1).wait_for(timeout=60000)
            if not demo:
                for k in ("zone", "storm"):                                       # both lists hold the same cyclone
                    box = pages[k].get_by_role("combobox").first
                    box.click()
                    box.fill(DEMO_CYCLONE)
                    pages[k].keyboard.press("Enter")
            time.sleep(5)                                                         # let every page finish drawing
            for k, name in NAMES.items():
                shots[k] = out / name
                pages[k].screenshot(path=str(shots[k]))
            shots["zone_maps"] = out / "ui_hospitable_maps.png"
            pages["zone"].screenshot(path=str(shots["zone_maps"]), clip=MAPS)
            b.close()
    finally:
        stop(proc)
    return shots
