"""Consistency checks on the generated data and static pages. Fast; no browser needed."""
import json, os, re, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from common import read_js  # noqa: E402

SUBJECTS = ['Animals', 'Architecture', 'Clouds', 'Europe', "Georgia O'Keeffe", 'Lake George', 'Landscape',
            'New York City', 'Portraits', 'Transportation', 'Trees', 'Weather']


@pytest.fixture(scope='module')
def D():
    return {
        'K': read_js(os.path.join(ROOT, 'data/keyset.js'), 'KEYSET'),
        'E': read_js(os.path.join(ROOT, 'data/exhibitions.js'), 'EXHIBITIONS'),
        'ES': read_js(os.path.join(ROOT, 'data/essays.js'), 'ESSAYS'),
        'PG': read_js(os.path.join(ROOT, 'data/pages.js'), 'PAGES'),
        'PEOPLE': read_js(os.path.join(ROOT, 'data/pages.js'), 'PEOPLE'),
    }


def test_catalogue_complete(D):
    items = D['K']['items']
    assert [o['ks'] for o in items] == list(range(1, 1643))
    for o in items:
        assert o['t'] and o['acc'] and o['img'], o['ks']
        assert re.fullmatch(r'[0-9a-f-]{36}', o['img']), o['ks']


def test_subjects(D):
    for o in D['K']['items']:
        assert all(g in SUBJECTS for g in o['g']), o['ks']
        assert o['g'] == sorted(o['g'], key=SUBJECTS.index), o['ks']
    counts = {s: sum(s in o['g'] for o in D['K']['items']) for s in SUBJECTS}
    assert all(counts.values()), counts


def test_related_and_people_point_at_real_photographs(D):
    ks = {o['ks'] for o in D['K']['items']}
    for o in D['K']['items']:
        assert all(k in ks for k, _ in o['rel']), o['ks']
    for name, lst in D['PEOPLE'].items():
        assert lst and all(k in ks for k in lst), name


def test_exhibition_links_both_ways(D):
    ex = {e['id']: e for e in D['E']['exhibitions']}
    assert len(ex) == 180
    ks = {o['ks'] for o in D['K']['items']}
    for o in D['K']['items']:
        if 'le' in o:
            assert len(o['lex']) == len(o['le'][1]), o['ks']
            for x in o['lex']:
                assert x is None or x in ex, (o['ks'], x)
                if x: assert o['ks'] in ex[x]['ks'], (o['ks'], x)
    for e in ex.values():
        assert all(k in ks for k in e['ks']), e['id']
        for w in e['works']:
            assert all(k in e['ks'] for k in w[3]), (e['id'], w[0])


def test_figures(D):
    for doc in D['ES'] + D['PG']:
        for b in doc['blocks']:
            if b['t'] != 'fig': continue
            if b.get('local'):
                assert os.path.exists(os.path.join(ROOT, b['local'])), (doc['id'], b['local'])
            if b.get('ks'):
                assert any(o['ks'] == b['ks'] for o in D['K']['items']), (doc['id'], b['ks'])


def test_internal_routes_in_text_exist(D):
    """#essay-, #page-, #ks- and #ex- links inside the essays and pages point at things that exist."""
    ids = {'essay': {e['id'] for e in D['ES']}, 'page': {p['id'] for p in D['PG']},
           'ks': {str(o['ks']) for o in D['K']['items']}, 'ex': {e['id'] for e in D['E']['exhibitions']}}
    text = json.dumps(D['ES'] + D['PG'], ensure_ascii=False)
    for kind, ident in re.findall(r'href=\\"#(essay|page|ks|ex)-([^"\\]+?)(?:--[^"\\]*)?\\"', text):
        assert ident in ids[kind], f'#{kind}-{ident}'


def test_static_photograph_pages(D):
    items = D['K']['items']
    for o in items:
        p = os.path.join(ROOT, 'photographs', str(o['ks']), 'index.html')
        assert os.path.exists(p), p
    pages = sum(1 for d in ('essays', 'pages', 'exhibitions', 'biography', 'about') for _, _, f in os.walk(os.path.join(ROOT, d)) if 'index.html' in f)
    assert pages == 1 + len(D['ES']) + len(D['PG']) + 1 + len(D['E']['exhibitions']) + 2
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from shell import INDEXABLE
    if INDEXABLE:
        sitemap = open(os.path.join(ROOT, 'sitemap.xml')).read()
        assert sitemap.count('<loc>') == 1 + len(items) + 1 + pages
    else:                                   # experimental: every page asks search engines to stay away
        assert not os.path.exists(os.path.join(ROOT, 'sitemap.xml'))
        for p in ['index.html', 'photographs/264/index.html', 'essays/intro/index.html', 'exhibitions/index.html']:
            assert 'name="robots" content="noindex, nofollow"' in open(os.path.join(ROOT, p), encoding='utf-8').read(), p


def test_static_page_links_resolve():
    """Every relative link and in-page anchor on every static page (and index.html) points at something that exists."""
    bad = []
    walk = [(ROOT, [], ['index.html'])] + [w for d in ('photographs', 'essays', 'pages', 'exhibitions', 'biography', 'about') for w in os.walk(os.path.join(ROOT, d))]
    for d, _, files in walk:
        for f in files:
            if not f.endswith('.html'): continue
            html = open(os.path.join(d, f), encoding='utf-8').read()
            ids = set(re.findall(r'\sid="([^"]+)"', html))
            for href in set(re.findall(r'(?:href|src|action)="(?![a-z]+:)([^"?]*)', html)):
                path, _, anchor = href.partition('#')
                if not path:
                    if anchor and anchor not in ids and not (d == ROOT and anchor in ('home', 'browse')):
                        bad.append((os.path.relpath(d, ROOT), href))
                    continue
                target = os.path.normpath(os.path.join(d, path))
                if path.endswith('/'): target = os.path.join(target, 'index.html')
                if not os.path.exists(target): bad.append((os.path.relpath(d, ROOT), href)); continue
                if anchor and target.endswith('.html') and target != os.path.join(ROOT, 'index.html'):   # index.html#browse is an app route
                    other = open(target, encoding='utf-8').read() if target != os.path.join(d, f) else html
                    if f'id="{anchor}"' not in other: bad.append((os.path.relpath(d, ROOT), href))
    assert not bad, bad[:10]
