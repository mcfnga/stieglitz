"""Automated WCAG 2.2 A/AA checks with axe-core (tests/vendor/axe.min.js, MPL-2.0), plus checks axe cannot make.

Automated tools find only part of the accessibility problems; see ACCESSIBILITY.md for the manual review."""
import os
import pytest
from conftest import ROOT, _page

AXE = open(os.path.join(ROOT, 'tests', 'vendor', 'axe.min.js'), encoding='utf-8').read()
TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']
PAGES = ['index.html#home', 'index.html#browse', 'index.html?essayq=steerage', 'photographs/', 'photographs/264/',
         'essays/', 'essays/1884-1901/', 'pages/people/', 'pages/practices-chronology/', 'pages/authors/',
         'pages/practices-carbon-prints/', 'exhibitions/', 'exhibitions/1921-new-york/', 'biography/', 'about/']


@pytest.mark.parametrize('scheme,width', [('light', 1280), ('dark', 390)])
def test_axe(browser, base_url, scheme, width):
    pg = _page(browser, width)
    pg.emulate_media(color_scheme=scheme)
    problems = []
    for path in PAGES:
        pg.goto(f'{base_url}/{path}'); pg.wait_for_timeout(600 if path.startswith('index') else 150)
        pg.add_script_tag(content=AXE)
        v = pg.evaluate("tags => axe.run(document, {runOnly: {type: 'tag', values: tags}}).then(r => r.violations.map(v => v.id + ': ' + v.nodes.slice(0, 3).map(n => n.target.join(' ')).join(', ')))", TAGS)
        problems += [f'{path}: {x}' for x in v]
    assert not problems, '\n'.join(problems)
    pg.context.close()


def test_no_horizontal_scroll_at_320px(browser, base_url):
    """WCAG 1.4.10 Reflow: content fits a 320 CSS px wide window."""
    pg = _page(browser, 320)
    for path in PAGES:
        pg.goto(f'{base_url}/{path}'); pg.wait_for_timeout(300 if path.startswith('index') else 50)
        assert pg.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth'), path
    pg.context.close()


def test_keyboard_focus_is_visible_and_not_hidden(browser, base_url):
    """WCAG 2.4.7 and 2.4.11: every focused control shows an indicator and is not covered by the sticky header."""
    for width in (390, 1280):
        pg = _page(browser, width)
        for path in ['essays/1884-1901/', 'exhibitions/', 'pages/people/', 'index.html#browse']:
            pg.goto(f'{base_url}/{path}'); pg.wait_for_timeout(500)
            for _ in range(80):
                pg.keyboard.press('Tab')
                bad = pg.evaluate("""() => {
                    const e = document.activeElement; if (!e || e === document.body) return null;
                    const box = e.closest('.search') || e, cs = getComputedStyle(box), r = e.getBoundingClientRect();
                    const shown = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none';
                    const h = document.querySelector('header.top').getBoundingClientRect();
                    const covered = !e.closest('header.top, .nga-ribbon, .skip') && r.bottom <= h.bottom + 1;
                    return !shown || covered ? (e.outerHTML.slice(0, 80) + (covered ? ' [covered]' : ' [no indicator]')) : null; }""")
                assert not bad, (width, path, bad)
        pg.context.close()


def test_status_messages(page, base_url):
    """WCAG 4.1.3: result counts are announced through a live region."""
    page.goto(base_url + '/#browse'); page.wait_for_selector('#results .card')
    page.locator('aside.filters label', has_text='Clouds').first.click()
    page.wait_for_function("document.getElementById('status').textContent.includes('photograph')")
    page.goto(base_url + '/exhibitions/'); page.fill('#xq', 'dresden')
    page.wait_for_function("[...document.querySelectorAll('[role=status]')].some(s => s.textContent.startsWith('2 exhibitions'))")
