"""Rebuild the site's data files and static photograph pages from the sources in this repository.

  python3 tools/build.py             rebuild everything in place
  python3 tools/build.py --check     rebuild into a temporary folder and report any difference from the
                                     committed files (exit code 1 if they differ); used by CI
  python3 tools/build.py --only catalogue|keyset|exhibitions|essays|pages|photos|static

Steps
  catalogue    downloads/…pdf → .build/catalogue.json                 (extract_pdf.py, parse_catalogue.py)
  exhibitions  sources/exhibition-pages + data set → data/source/stieglitz-lifetime-exhibitions.json,
               data/exhibitions.js                                     (parse_exhibition_pages.py, link_exhibitions.py)
  keyset       catalogue + NGA open data + exhibition links → data/keyset.js   (keyset.py)
  essays       sources/edition/essays → data/essays.js                (parse_essays.py)
  pages        sources/edition/more, more2 → data/pages.js (pages and people)   (parse_pages.py)
  photos       data → photographs/<n>/index.html                       (photo_pages.py)
  static       the app renders every other page → essays/, pages/, exhibitions/, biography/, about/,
               the homepage inside index.html, sitemap.xml            (prerender.py; needs Playwright)
"""
import argparse, csv, filecmp, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

STEPS = ['catalogue', 'exhibitions', 'keyset', 'essays', 'pages', 'photos', 'static']
GENERATED = ['data/keyset.js', 'data/exhibitions.js', 'data/essays.js', 'data/pages.js',
             'data/source/stieglitz-lifetime-exhibitions.json', 'sitemap.xml', 'index.html',
             'photographs', 'essays', 'pages', 'exhibitions', 'biography', 'about']


def run(steps):
    import common as C
    say = lambda m: print(f'\n== {m}', flush=True)
    cat_json = C.work_path('catalogue.json')

    if 'catalogue' in steps or not os.path.exists(cat_json):
        say('catalogue: extracting the PDF (takes a minute)')
        lines = C.work_path('lines.jsonl')
        subprocess.run([sys.executable, os.path.join(HERE, 'extract_pdf.py'), C.PDF, lines], check=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'parse_catalogue.py'), lines, cat_json], check=True)
    catalogue = json.load(open(cat_json))

    ex_out = C.out_path('data', 'source', 'stieglitz-lifetime-exhibitions.json')
    if 'exhibitions' in steps:
        say('exhibitions')
        import parse_exhibition_pages as pp, link_exhibitions as lk, keyset
        D = json.load(open(C.EXHIBITIONS_JSON))
        for i, ex in enumerate(D['exhibitions']):
            path = os.path.join(C.EXHIBITION_PAGES, ex['id'] + '.html')
            if C.exists(path):
                D['exhibitions'][i] = pp.parse_page(path, ex)
        items = {o['ks']: o for o in keyset.build(json.loads(json.dumps(catalogue)), D)['items']}
        lk.link(D, items)
        with open(ex_out, 'w', encoding='utf-8') as f:
            json.dump(D, f, ensure_ascii=False, indent=1)
        C.write_js(C.out_path('data', 'exhibitions.js'), [('EXHIBITIONS', exhibitions_js(D))])
    exhibitions = json.load(open(ex_out if os.path.exists(ex_out) else C.EXHIBITIONS_JSON))

    if 'keyset' in steps:
        say('keyset')
        import keyset
        K = keyset.build(catalogue, exhibitions)
        C.write_js(C.out_path('data', 'keyset.js'), [('KEYSET', K)])
    K = C.read_js(os.path.join(C.OUT, 'data', 'keyset.js'), 'KEYSET') if os.path.exists(os.path.join(C.OUT, 'data', 'keyset.js')) \
        else C.read_js(os.path.join(C.DATA, 'keyset.js'), 'KEYSET')
    with open(C.work_path('keyset-items.json'), 'w') as f:
        json.dump(K['items'], f, ensure_ascii=False)

    if 'essays' in steps:
        say('essays')
        import parse_essays
        ES = parse_essays.build()
        local_figures(ES)
        C.write_js(C.out_path('data', 'essays.js'), [('ESSAYS', ES)])

    if 'pages' in steps:
        say('pages and people')
        import parse_pages, keyset
        PG, keys = parse_pages.build()
        local_figures(PG)
        C.write_js(C.out_path('data', 'pages.js'), [('PAGES', PG), ('PEOPLE', keyset.people(K['items'], keys))])

    if 'photos' in steps:
        say('photograph pages')
        import photo_pages
        photo_pages.build(C.OUT)

    if 'static' in steps:
        say('static pages')
        import prerender
        prerender.build(C.OUT)


def exhibitions_js(D):
    """The compact form of the exhibition data set that the site loads."""
    F = ['id', 'year', 'place', 'index_title', 'label', 'disambiguation', 'venue', 'title', 'title_supplement',
         'organizer', 'dates_text', 'start_date', 'end_date', 'descriptor_html', 'notes', 'has_checklist',
         'symbol_notes', 'installation_photographs']

    def one(e):
        o = {k: e[k] for k in F}
        o['works'] = [[w['catalogue_number'], w['section'], w['raw_html'], w['key_set_numbers']] for w in e['works_exhibited']]
        o['reviews'] = [r['citation_html'] for r in e['reviews']]
        o['ks'] = sorted({p['key_set_number'] for p in e['key_set_photographs']})
        o['url'] = e['source'].get('current_url') or e['source']['url']
        o['archived_url'] = e['source']['archived_url']
        return o
    col = {k: v for k, v in D['collection'].items() if k not in ('grouping', 'exhibition_count')}
    return {'collection': col, 'exhibitions': [one(e) for e in D['exhibitions']]}


def local_figures(docs):
    """Point figures listed in sources/local-figures.csv at their image in assets/figures/."""
    import common as C
    from PIL import Image
    norm = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t)).strip()
    rows = list(csv.DictReader(open(os.path.join(C.SOURCES, 'local-figures.csv'), encoding='utf-8')))
    by_id = {d['id']: d for d in docs}
    for r in rows:
        d = by_id.get(r['page'])
        if not d: continue
        hits = [b for b in d['blocks'] if b['t'] in ('fig', 'figgroup') and norm(b.get('cap', '')).startswith(r['caption_starts'])]
        if len(hits) != 1:
            sys.exit(f"local-figures.csv: {r['page']} / {r['caption_starts']!r} matches {len(hits)} figures")
        path = os.path.join(C.FIGURES, r['file'])
        w, h = Image.open(path).size
        hits[0].update({'local': 'assets/figures/' + r['file'], 'w_local': w, 'h_local': h})


def check():
    """Copy the repository to a temp folder, rebuild everything there, and compare with the committed files."""
    root = os.path.dirname(HERE)
    tmp = tempfile.mkdtemp(prefix='keyset-check-')
    shutil.rmtree(tmp)
    shutil.copytree(root, tmp, ignore=shutil.ignore_patterns('.git', '.build', '__pycache__', '.pytest_cache'))
    env = {k: v for k, v in os.environ.items() if k not in ('KEYSET_OUT', 'KEYSET_WORK')}
    subprocess.run([sys.executable, os.path.join(tmp, 'tools', 'build.py')], check=True, env=env)
    diffs = []
    for g in GENERATED:
        a, b = os.path.join(root, g), os.path.join(tmp, g)
        if os.path.isdir(b):
            cmp = filecmp.dircmp(a, b) if os.path.isdir(a) else None
            if cmp is None: diffs.append(g + ' (missing)'); continue
            stack = [(g, cmp)]
            while stack:
                p, c = stack.pop()
                diffs += [f'{p}/{x}' for x in c.left_only + c.right_only + c.diff_files]
                stack += [(f'{p}/{k}', v) for k, v in c.subdirs.items()]
        elif not os.path.exists(a) and not os.path.exists(b):
            continue                     # e.g. sitemap.xml while the site is not indexable
        elif not os.path.exists(a) or not os.path.exists(b) or not filecmp.cmp(a, b, shallow=False):
            diffs.append(g)
    shutil.rmtree(tmp)
    if diffs:
        print('\nGenerated files differ from the committed ones:\n  ' + '\n  '.join(diffs[:50]))
        print('Run `python3 tools/build.py` and commit the result.')
        sys.exit(1)
    print('\nAll generated files match the committed ones.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--only', choices=STEPS, action='append')
    a = ap.parse_args()
    check() if a.check else run(a.only or STEPS)
