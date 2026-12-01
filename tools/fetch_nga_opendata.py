"""Refresh sources/nga-opendata/: the rows of NGA's open data that this site uses.

NGA publishes its collection data at https://github.com/NationalGalleryOfArt/opendata (CC0).
The full files are large (objects.csv alone is about 80 MB), so the repository keeps only:
  - objects.csv          rows for the Key Set objects and every NGA object linked from the edition's pages
  - published_images.csv image records for those objects
  - objects_terms.csv    keywords and places for the Key Set objects (used for subjects and people)

Usage:
  python3 tools/fetch_nga_opendata.py                    download the latest data from GitHub
  python3 tools/fetch_nga_opendata.py --ref <commit>     download a specific commit
  python3 tools/fetch_nga_opendata.py --from <folder>    use a local copy of opendata/data/
Run `python3 tools/build.py` afterwards to rebuild the site data from the refreshed rows.
"""
import argparse, csv, glob, io, json, os, re, sys, urllib.request, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import NGA, EDITION, read_text, work_path

REPO = 'NationalGalleryOfArt/opendata'
FILES = ['objects', 'published_images', 'objects_terms']


def latest_commit():
    with urllib.request.urlopen(f'https://api.github.com/repos/{REPO}/commits/main') as r:
        return json.load(r)['sha']


def open_source(name, args):
    if args.source:
        return open(os.path.join(args.source, name + '.csv'), encoding='utf-8', newline='')
    url = f'https://raw.githubusercontent.com/{REPO}/{args.ref}/data/{name}.csv'
    print('  downloading', url)
    return io.TextIOWrapper(urllib.request.urlopen(url), encoding='utf-8', newline='')


def wanted_ids():
    """Key Set accession numbers (from the parsed catalogue) and NGA objects linked from the saved pages."""
    cat = work_path('catalogue.json')
    if not os.path.exists(cat):
        sys.exit('Run `python3 tools/build.py --only catalogue` first (needs .build/catalogue.json).')
    accs = {e['acc'] for e in json.load(open(cat))['entries']}
    accs |= {a.rsplit('.', 1)[0] for a in accs}            # parent records of multi-part objects
    oids = set()
    for f in glob.glob(os.path.join(EDITION, '**', '*.html.gz'), recursive=True):
        oids |= set(re.findall(r'art-object-page\.(\d+)', read_text(f)))
    return accs, oids


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--from', dest='source', help='folder holding objects.csv, published_images.csv, objects_terms.csv')
    ap.add_argument('--ref', help='opendata commit to download (default: latest on main)')
    args = ap.parse_args()
    if not args.source and not args.ref:
        args.ref = latest_commit()
    csv.field_size_limit(10 ** 9)
    accs, oids = wanted_ids()
    os.makedirs(NGA, exist_ok=True)

    keyset_oids, keep_oids = set(), set(oids)
    with open_source('objects', args) as f:
        rd = csv.DictReader(f)
        rows = [r for r in rd if r['accessionnum'] in accs or r['objectid'] in oids]
        fields = rd.fieldnames
    for r in rows:
        keep_oids.add(r['objectid'])
        if r['accessionnum'] in accs: keyset_oids.add(r['objectid'])
    write('objects', fields, rows)

    with open_source('published_images', args) as f:
        rd = csv.DictReader(f)
        write('published_images', rd.fieldnames, [r for r in rd if r['depictstmsobjectid'] in keep_oids])
    with open_source('objects_terms', args) as f:
        rd = csv.DictReader(f)
        write('objects_terms', rd.fieldnames, [r for r in rd if r['objectid'] in keyset_oids])

    with open(os.path.join(NGA, 'SOURCE.md'), 'w') as f:
        f.write(f'# NGA open data subset\n\nSource: https://github.com/{REPO} (CC0)\n'
                f'Commit: {args.ref or "local copy: " + args.source}\nExtracted: {datetime.date.today().isoformat()}\n\n'
                f'Rows kept: {len(rows)} objects ({len(keyset_oids)} Key Set records), plus their image records and keywords.\n'
                'Regenerate with `python3 tools/fetch_nga_opendata.py`.\n')
    print(f'objects: {len(rows)} (Key Set {len(keyset_oids)}), linked objects: {len(oids)}')


def write(name, fields, rows):
    # rows stay in NGA's order: where an object has several primary images, the scripts use the last one, as before
    with open(os.path.join(NGA, name + '.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        w.writeheader(); w.writerows(rows)
    print(f'  {name}.csv: {len(rows)} rows')


if __name__ == '__main__':
    main()
