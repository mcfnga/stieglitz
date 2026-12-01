"""Shared paths and helpers for the build scripts. All paths are relative to the repository root."""
import csv, gzip, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, 'sources')
EDITION = os.path.join(SOURCES, 'edition')                # saved pages of the 2019 online edition (gzipped)
EXHIBITION_PAGES = os.path.join(SOURCES, 'exhibition-pages')
NGA = os.path.join(SOURCES, 'nga-opendata')                # Key Set subset of NGA open data
DATA = os.path.join(ROOT, 'data')
EXHIBITIONS_JSON = os.path.join(DATA, 'source', 'stieglitz-lifetime-exhibitions.json')
FIGURES = os.path.join(ROOT, 'assets', 'figures')
PDF = os.path.join(ROOT, 'downloads', 'alfred-stieglitz-key-set-2019.pdf')
WORK = os.environ.get('KEYSET_WORK') or os.path.join(ROOT, '.build')   # intermediate files (not committed)
OUT = os.environ.get('KEYSET_OUT') or ROOT                             # where generated site files are written

csv.field_size_limit(10 ** 9)


def read_text(path):
    """Read a saved page, transparently using the .gz copy kept in sources/."""
    if not os.path.exists(path) and os.path.exists(path + '.gz'):
        path += '.gz'
    if path.endswith('.gz'):
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            return f.read()
    with open(path, encoding='utf-8') as f:
        return f.read()


def exists(path):
    return os.path.exists(path) or os.path.exists(path + '.gz')


def nga_rows(name):
    """Rows of one NGA open-data CSV (objects, published_images, objects_terms)."""
    with open(os.path.join(NGA, name + '.csv'), encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)


def out_path(*parts):
    p = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def work_path(*parts):
    p = os.path.join(WORK, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def write_js(path, assignments):
    """Write data as `window.NAME=<json>;` lines, the format the site loads with <script> tags."""
    with open(path, 'w', encoding='utf-8') as f:
        for name, value in assignments:
            f.write(f'window.{name}=' + json.dumps(value, ensure_ascii=False, separators=(',', ':')) + ';\n')


def read_js(path, name):
    s = open(path, encoding='utf-8').read()
    i = s.index(f'window.{name}=') + len(f'window.{name}=')
    j = s.index(';\nwindow.', i) if ';\nwindow.' in s[i:] else s.rindex(';')
    return json.loads(s[i:j])
