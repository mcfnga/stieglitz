"""Check the outside resources the site depends on.

  - every photograph's image on NGA's IIIF image service (api.nga.gov)
  - every figure image from that service used in the essays and pages
  - the nga.gov page of every exhibition and of every photograph (nga.gov/accession/…)

Exits with code 1 if an image is missing or a page is gone (HTTP 404 or 410). Pages that refuse
automated requests (HTTP 403 or 429) are reported but do not fail the check.

  python3 tools/check_links.py              everything
  python3 tools/check_links.py --images     images only (about 1,700 small requests)
"""
import argparse, concurrent.futures as cf, os, sys, time, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, read_js

UA = 'Mozilla/5.0 (Stieglitz Key Set link check; +https://github.com/mcfnga/stieglitz)'


def status(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Range': 'bytes=0-1023'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if e.code in (404, 410) or i == tries - 1: return e.code
        except Exception as e:  # network error: retry, then report
            if i == tries - 1: return f'error: {e.__class__.__name__}'
        time.sleep(2 * (i + 1))


def run(urls, label, workers=8):
    print(f'Checking {len(urls)} {label}…', flush=True)
    with cf.ThreadPoolExecutor(workers) as ex:
        res = dict(zip(urls, ex.map(status, [u for u, _ in urls])))
    bad = [(what, u, s) for (u, what), s in res.items() if s not in (200, 206)]
    for what, u, s in bad: print(f'  {s}  {what}  {u}')
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--images', action='store_true', help='check images only')
    a = ap.parse_args()
    K = read_js(os.path.join(DATA, 'keyset.js'), 'KEYSET')['items']
    iiif = lambda id: f'https://api.nga.gov/iiif/{id}/full/!100,100/0/default.jpg'
    imgs = [(iiif(o['img']), f'Key Set {o["ks"]}') for o in K]
    for name, var in [('essays.js', 'ESSAYS'), ('pages.js', 'PAGES')]:
        for d in read_js(os.path.join(DATA, name), var):
            for b in d['blocks']:
                for f in [b] + b.get('items', []):
                    if f.get('img'): imgs.append((iiif(f['img']), f'{d["id"]} figure'))
    failures = run(sorted(set(imgs)), 'images')
    if not a.images:
        E = read_js(os.path.join(DATA, 'exhibitions.js'), 'EXHIBITIONS')['exhibitions']
        pages = [(e['url'], f'exhibition {e["id"]}') for e in E] + [(f'https://nga.gov/accession/{o["acc"]}', f'Key Set {o["ks"]}') for o in K]
        bad = run(pages, 'nga.gov pages', workers=4)
        failures += [b for b in bad if b[2] in (404, 410)]
        blocked = [b for b in bad if b[2] not in (404, 410)]
        if blocked: print(f'{len(blocked)} pages could not be checked (blocked or network errors); see above.')
    print(f'\n{len(failures)} broken.' if failures else '\nNo broken images or pages.')
    sys.exit(1 if failures else 0)


if __name__ == '__main__':
    main()
