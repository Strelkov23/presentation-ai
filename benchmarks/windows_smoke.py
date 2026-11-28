"""Windows end-to-end installation and editor smoke check for CI."""
import base64
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def run_launcher(name, callback, timeout=180):
    port = free_port()
    env = dict(os.environ, PRESENTATION_PORT=str(port), PYTHONUTF8="1")
    url = f"http://127.0.0.1:{port}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    log = ROOT / (name + ".log")
    with log.open("wb") as stream:
        process = subprocess.Popen(
            ["cmd.exe", "/d", "/c", name], cwd=ROOT, env=env,
            stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"{name} exited with {process.returncode}")
                try:
                    with opener.open(url + "/", timeout=2) as response:
                        if response.status == 200 and b"<html" in response.read().lower():
                            break
                except OSError:
                    time.sleep(1)
            else:
                raise TimeoutError(f"{name} did not start the studio")
            callback(url)
        finally:
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                check=False, timeout=20,
            )
            process.wait(timeout=20)
    print(f"PASS: {name}", flush=True)


def check_install(url):
    assert (ROOT / ".venv" / "Scripts" / "python.exe").is_file()
    subprocess.run(
        [str(ROOT / ".venv" / "Scripts" / "python.exe"), "-c", "import pypdf, openpyxl"],
        check=True, timeout=30,
    )


def check_editor(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            errors = []
            external = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("dialog", lambda dialog: dialog.accept())

            def local_only(route):
                target = route.request.url
                if target.startswith(url + "/") or target.startswith(("data:", "blob:")):
                    route.continue_()
                else:
                    external.append(target)
                    route.abort()

            page.route("**/*", local_only)
            page.goto(url, wait_until="load")
            page.click("#generate")
            page.fill("#topic", "Windows smoke test")
            page.select_option("#genTheme", "science")
            page.click("#make")
            page.wait_for_function("document.getElementById('gen').hidden")
            assert page.evaluate("project.slides.length") >= 2
            assert page.evaluate("project.slides[0].heading") == "Windows smoke test"
            page.select_option("#layout", "free")
            page.click("#addText")
            page.fill("#elementText", "Editable smoke test")
            page.locator("#elementText").press("Tab")
            encoded = page.evaluate("async () => await makePptx().write({outputType:'base64'})")
            with tempfile.TemporaryDirectory() as directory:
                exported = Path(directory) / "smoke.pptx"
                exported.write_bytes(base64.b64decode(encoded))
                deck = Presentation(exported)
                assert len(deck.slides) == page.evaluate("project.slides.length")
                assert any(
                    getattr(shape, "text", "") == "Editable smoke test"
                    for shape in deck.slides[0].shapes
                )
            assert not errors, errors
            assert not external, external
        finally:
            browser.close()


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("This smoke test requires Windows.")
    if (ROOT / ".venv").exists():
        raise SystemExit("Use a fresh checkout for the installation smoke test.")
    run_launcher("Setup-Presentation.cmd", check_install)
    run_launcher("Start-Presentation.cmd", check_editor, timeout=45)
