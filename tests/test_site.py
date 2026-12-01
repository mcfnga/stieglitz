"""Browser tests for the interactive site and the static pages (Playwright, Chromium).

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
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    handler.log_message = lambda *a: None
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


def test_home(page, base_url):
    page.goto(base_url + '/#home'); page.wait_for_selector('.hero2 h1')
    assert page.locator('.subjects a').count() == 12
    assert page.locator('.hero2 .dl').get_attribute('href') == 'downloads/alfred-stieglitz-key-set-2019.pdf'
    assert page.locator('.nga-ribbon a').get_attribute('href') == 'https://www.nga.gov/'


def test_browse_show_more_and_filter(page, base_url):
    page.goto(base_url + '/#browse'); page.wait_for_selector('#results .card')
    assert '1,642 of 1,642' in page.text_content('.count')
    more = page.locator('#more')
    assert more.is_visible() and '1,546 remaining' in more.text_content()
    for _ in range(6): more.click()
    page.goto(base_url + '/#home'); page.locator('.subjects a', has_text='Animals').click()
    page.wait_for_function("document.querySelector('.count') && document.querySelector('.count').textContent.startsWith('81 ')")
    assert not page.locator('#more').is_visible()          # regression: negative "remaining" count


def test_search_no_results(page, base_url):
    page.goto(base_url + '/#browse'); page.wait_for_selector('#results .card')
    page.fill('#q', 'zzzqqqxx'); page.keyboard.press('Enter')
    page.wait_for_selector('#empty', state='visible')
    assert not page.locator('#more').is_visible()


def test_query_parameters_open_filters(page, base_url):
    for q, n in [('?subject=Clouds', None), ('?medium=Autochrome', None), ('?person=Bly%2C%20George', '2 ')]:
        page.goto(base_url + '/index.html' + q); page.wait_for_selector('#results')
        assert page.url.endswith('#browse')
        if n: assert page.text_content('.count').startswith(n)


def test_old_links_redirect_to_pages(page, base_url):
    for old, new in [('#ks-264', '/photographs/264/'), ('#essay-1902-1917--f-9', '/essays/1902-1917/#f-9'),
                     ('#page-people', '/pages/people/'), ('#ex-1921-new-york', '/exhibitions/1921-new-york/'),
                     ('#exhibitions-1910', '/exhibitions/#y-1910'), ('#about', '/about/')]:
        page.goto(base_url + '/index.html' + old); page.wait_for_url('**' + new.split('#')[0] + '*')
        assert page.url.endswith(new), (old, page.url)


def test_app_links_point_at_pages(page, base_url):
    page.goto(base_url + '/#browse'); page.wait_for_selector('#results a.card')
    assert page.locator('#results a.card').first.get_attribute('href') == 'photographs/1/'
    assert page.locator('nav.main a[data-nav=exhibitions]').get_attribute('href') == 'exhibitions/'


def test_essay_search_opens_results(page, base_url):
    page.goto(base_url + '/essays/'); page.fill('#esq', 'steerage'); page.press('#esq', 'Enter')
    page.wait_for_selector('.hits a.hit')
    assert page.url.endswith('/index.html#essays')
    href = page.locator('.hits a.hit').first.get_attribute('href')
    assert href.startswith('essays/') and '#p-' in href, href


def test_essay_anchor_clears_header(browser, base_url):
    for width in (390, 1280):
        pg = _page(browser, width)
        pg.goto(base_url + '/essays/1884-1901/#f-21'); pg.wait_for_timeout(800)
        top, hdr = pg.evaluate("[document.getElementById('f-21').getBoundingClientRect().top, document.querySelector('header.top').getBoundingClientRect().bottom]")
        assert top >= hdr - 1, (width, top, hdr)
        assert not pg.errors, pg.errors
        pg.context.close()


def test_static_pages_render(page, base_url):
    for path in ['essays/', 'essays/intro/', 'essays/1918-1937/', 'pages/people/', 'pages/practices-chronology/',
                 'pages/authors/', 'exhibitions/', 'exhibitions/1921-new-york/', 'biography/', 'about/']:
        page.goto(f'{base_url}/{path}')
        assert page.locator('main#app h1').count() >= 1, path
        assert page.locator('link[rel=canonical]').get_attribute('href').endswith('/' + path)


def test_page_enhancements(page, base_url):
    page.goto(base_url + '/exhibitions/')
    page.fill('#xq', 'dresden'); assert page.locator('.exrow:not([hidden])').count() == 2
    page.fill('#xq', ''); page.click('.exlist [data-kind=checklist]')
    assert page.text_content('.exlist .rhead .count').startswith('126 ')
    page.goto(base_url + '/pages/people/')
    page.fill('#pfind', 'bly'); assert 1 <= page.locator('.person:not(.hide)').count() < 10


def test_static_page_without_javascript(browser, base_url):
    pg = _page(browser, js=False)
    pg.goto(base_url + '/photographs/264/')
    assert pg.text_content('h1') == 'Kitty and Emmy Stieglitz'
    assert pg.locator('link[rel=canonical]').get_attribute('href').endswith('/photographs/264/')
    assert pg.locator('meta[property="og:image"]').count() == 1
    pg.locator('a[rel=next]').click(); assert pg.url.endswith('/photographs/265/')
    pg.goto(base_url + '/photographs/'); assert pg.locator('.allphotos li').count() == 1642
    pg.goto(base_url + '/index.html')
    assert pg.text_content('main h1') == 'Alfred Stieglitz Key Set'          # the homepage is in index.html
    assert pg.locator('.hero2 a.btn.primary').get_attribute('href') == 'photographs/'
    for path in ['essays/1884-1901/', 'pages/people/', 'exhibitions/', 'exhibitions/1921-new-york/']:
        pg.goto(f'{base_url}/{path}')
        assert pg.locator('main#app h1').count() == 1, path
        assert not pg.locator('#xq').is_visible() and not pg.locator('#pfind').is_visible()   # filters need JavaScript
    pg.context.close()


def test_photograph_keeps_its_proportions(browser, base_url):
    """Regression: the width/height attributes on photograph pages must not distort the image."""
    for width in (390, 1280):
        pg = _page(browser, width)
        pg.goto(base_url + '/photographs/1383/')     # a tall photograph
        ratio = pg.evaluate("""async () => {
            const i = document.querySelector('.plate img'), w = +i.getAttribute('width'), h = +i.getAttribute('height');
            const c = document.createElement('canvas'); c.width = w; c.height = h;       // a stand-in with the real proportions
            i.removeAttribute('srcset'); i.src = c.toDataURL(); await i.decode();
            const b = i.getBoundingClientRect(); return [b.width / b.height, w / h];
        }""")
        assert abs(ratio[0] - ratio[1]) < 0.01, (width, ratio)
        pg.context.close()
