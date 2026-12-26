"""Shared by survey.py and audit_tour.py: find a browser, serve a folder, run a copy of an app, do page actions."""
import contextlib
import functools
import http.server
import os
import shlex
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ACTIONS = ("click", "fill", "select", "press", "check", "goto", "wait")
PAIRS = ("fill", "select")
NOT_COPIED = {".git", ".next", ".cache", "dist", "coverage", "__pycache__"}


class BadInput(Exception):
    """The run cannot start. The message says what to change."""


def check_actions(actions):
    if not isinstance(actions, list):
        raise BadInput(f"Actions must be a list. Received: {str(actions)[:80]}")
    for action in actions:
        if not isinstance(action, dict) or len(action) != 1 or next(iter(action)) not in ACTIONS:
            raise BadInput(f"Unknown action {str(action)[:120]}. Use one of: {', '.join(ACTIONS)}.")
        (kind, value), = action.items()
        if kind in PAIRS and not (isinstance(value, list) and len(value) == 2):
            raise BadInput(f'"{kind}" takes two values: [selector, text]. Received: {str(value)[:80]}')


def act(page, actions):
    """Real input. Raises Playwright's own error when a person could not do it either."""
    for action in actions:
        (kind, value), = action.items()
        if kind == "fill":
            page.fill(value[0], value[1], timeout=4000)
        elif kind == "select":
            page.select_option(value[0], **(value[1] if isinstance(value[1], dict) else {"value": value[1]}), timeout=4000)
        elif kind == "press":
            page.keyboard.press(value)
        elif kind == "goto":
            page.goto(value)
        elif kind == "wait":
            page.wait_for_timeout(value)
        else:
            getattr(page, kind)(value, timeout=4000)


def serve_folder(folder):
    """Serve static files from memory of this process. Writes nothing into the folder."""
    if not Path(folder).is_dir():
        raise BadInput(f"--serve needs a folder. Received: {folder}")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def answers(url):
    try:
        with urllib.request.urlopen(url, timeout=2):
            return True
    except urllib.error.HTTPError:
        return True
    except (OSError, ValueError):
        return False


@contextlib.contextmanager
def running_copy(command, folder, url):
    """Copy the app to a temporary folder, start it there, and stop it and delete the copy at the end."""
    source = Path(folder).resolve()
    if not source.is_dir():
        raise BadInput(f"--app needs a folder. Received: {folder}")
    if answers(url):
        raise BadInput(f"Something already answers at {url}. If that is the app, leave out --run and --app. If not, use another port.")
    with tempfile.TemporaryDirectory(prefix="guided-app-") as room:
        copy = Path(room) / "app"
        shutil.copytree(source, copy, symlinks=True, ignore=lambda here, names: [n for n in names if n in NOT_COPIED or (n in ("node_modules", ".venv") and Path(here) == source)])
        for name in ("node_modules", ".venv"):
            if (source / name).is_dir():
                (copy / name).symlink_to(source / name)
        log = open(Path(room) / "log.txt", "w+", encoding="utf-8", errors="replace")
        process = None
        try:
            try:
                process = subprocess.Popen(shlex.split(command), cwd=copy, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                           env={**os.environ, "BROWSER": "none", "PYTHONDONTWRITEBYTECODE": "1"}, start_new_session=True)
            except (OSError, ValueError) as error:
                raise BadInput(f"Cannot run {command!r}: {error}") from error
            until = time.monotonic() + 45
            while not answers(url):
                if process.poll() is not None or time.monotonic() > until:
                    log.seek(0)
                    raise BadInput(f"{command!r} did not answer at {url}. Its last lines:\n" + "\n".join(log.read().splitlines()[-8:]))
                time.sleep(0.2)
            yield
        finally:
            if process:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(5)
                except subprocess.TimeoutExpired:
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(process.pid, signal.SIGKILL)
            log.close()


@contextlib.contextmanager
def app_address(url, serve=None, run=None, app=None):
    """The full address to open, with the app served or started when asked."""
    if (run is None) != (app is None):
        raise BadInput('--run and --app belong together, such as --run "npm start" --app .')
    if serve:
        yield serve_folder(serve) + url.lstrip("/")
        return
    if "://" not in url:
        raise BadInput(f"The url must be a full address, or use --serve DIR. Received: {url}")
    if run:
        with running_copy(run, app, url):
            yield url
    else:
        yield url


def add_source_options(parser):
    parser.add_argument("--serve", metavar="DIR", help="serve this folder of static files on a free local port. url is then a path in it")
    parser.add_argument("--run", metavar="COMMAND", help="start the app with this command, in a temporary copy. Stopped and deleted at the end")
    parser.add_argument("--app", metavar="DIR", help="the app's folder, for --run. Nothing is written into it")
    parser.add_argument("--headed", action="store_true", help="show the browser window")


def load_playwright():
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError as error:
        raise BadInput("Playwright for Python is not installed. Inject the .js file beside this script with another browser tool instead.") from error
    return Error, sync_playwright


def open_browser(playwright, headed=False):
    failures = []
    for channel in (None, "chrome", "msedge"):
        try:
            return playwright.chromium.launch(channel=channel, headless=not headed)
        except Exception as error:
            failures.append(str(error).splitlines()[0])
    raise BadInput("No browser could start. Install Chrome, or run: python3 -m playwright install chromium\n  " + failures[0])


if __name__ == "__main__":
    print(f"usage: import guided_browser  (not a command)\n\n{__doc__}\nStart with: guide.py --help")
