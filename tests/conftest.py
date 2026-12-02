"""Shared fixtures: a local web server for the repository and a Chromium browser.

NGA's image service is replaced with a local placeholder image so the tests run offline.
Set CHROME=/path/to/chrome to use an installed Chrome instead of Playwright's Chromium."""
import functools, http.server, io, os, threading
import pytest
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _stub_jpeg():
    from PIL import Image
    b = io.BytesIO(); Image.new('RGB', (400, 500), (120, 110, 100)).save(b, 'JPEG'); return b.getvalue()


@pytest.fixture(scope='session')
def base_url():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def handle(self):
            try: super().handle()
            except (BrokenPipeError, ConnectionResetError): pass
    handler = functools.partial(Quiet, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{srv.server_address[1]}'
    srv.shutdown()


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        yield b
        b.close()


def _page(browser, width=1280, js=True):
    ctx = browser.new_context(viewport={'width': width, 'height': 900}, java_script_enabled=js)
    jpeg = _stub_jpeg()
    ctx.route('**/api.nga.gov/**', lambda r: r.fulfill(body=jpeg, content_type='image/jpeg'))
    pg = ctx.new_page()
    pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    return pg


@pytest.fixture
def page(browser):
    pg = _page(browser)
    yield pg
    assert not pg.errors, pg.errors
    pg.context.close()
