"""
Browser connection utilities.

Handles launching Chrome with remote debugging enabled
and connecting to it via Selenium WebDriver.
"""

import os
import time
import socket
import subprocess

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from src.logger import log

# Standard Chrome installation paths on Windows
CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]


def _is_port_open(port: int) -> bool:
    """Check if a TCP port is accepting connections on localhost."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def _find_chrome() -> str:
    """Locate the Chrome executable on the system."""
    for path in CHROME_PATHS:
        if os.path.exists(path):
            return path
    raise RuntimeError(
        "Chrome not found. Please install Google Chrome or update CHROME_PATHS."
    )


def launch_chrome(port: int = 9222) -> None:
    """
    Terminate existing Chrome instances and launch a new one
    with remote debugging enabled on the specified port.
    """
    # Terminate existing Chrome processes
    subprocess.call(
        ["taskkill", "/F", "/IM", "chrome.exe"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Wait for processes to fully exit
    for _ in range(20):
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq chrome.exe"],
            capture_output=True,
            text=True,
        )
        if "chrome.exe" not in result.stdout:
            break
        time.sleep(0.5)

    chrome_exe = _find_chrome()
    profile_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "chrome_profile",
    )

    log(f"Launching Chrome with debug port {port}...")
    subprocess.Popen([
        chrome_exe,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--new-window",
        "https://www.chess.com",
    ])

    # Wait for Chrome to start accepting connections
    log("Waiting for Chrome to be ready...")
    for _ in range(40):
        if _is_port_open(port):
            log("Chrome is ready.")
            return
        time.sleep(0.5)

    raise RuntimeError(f"Chrome did not open debug port {port} in time.")


def connect_chrome(port: int = 9222) -> webdriver.Chrome:
    """
    Connect to a running Chrome instance via remote debugging.
    If Chrome is not running, launch it automatically.
    """
    driver_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "chromedriver.exe",
    )
    service = Service(executable_path=driver_path)

    if not _is_port_open(port):
        launch_chrome(port)

    opts = Options()
    opts.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")

    for attempt in range(1, 7):
        try:
            driver = webdriver.Chrome(service=service, options=opts)
            log(f"Connected to Chrome on port {port}.")
            return driver
        except Exception:
            log(f"Connection attempt {attempt}/6 failed — retrying in 3s...")
            time.sleep(3)

    raise RuntimeError(f"Could not connect to Chrome on port {port}.")
