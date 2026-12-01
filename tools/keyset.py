"""Build data/keyset.js: the 1,642 catalogue entries, NGA image records, subjects and exhibition links.

Inputs: .build/catalogue.json (from the PDF), sources/nga-opendata/, data/source/stieglitz-lifetime-exhibitions.json."""
import json, re, collections
from common import nga_rows

# The twelve subjects of the 2019 edition's "Browse by subject" page, from NGA open-data terms.
# Each is a Keyword, except Europe (Place Executed) and Animals (several animal keywords).
SUBJECTS = [
    ('Animals', 'Keyword', {'Horses', 'Goat', 'Dog', 'Birds', 'Cattle', 'Sheep', 'Horse races'}),
    ('Architecture', 'Keyword', {'Architecture'}),
    ('Clouds', 'Keyword', {'Clouds'}),
    ('Europe', 'Place Executed', {'Germany', 'Italy', 'Netherlands', 'France', 'Austria', 'Switzerland', 'England', 'Europe'}),
    ("Georgia O'Keeffe", 'Keyword', {"O'Keeffe, Georgia"}),
    ('Lake George', 'Keyword', {'Lake George'}),
    ('Landscape', 'Keyword', {'Landscape'}),
    ('New York City', 'Keyword', {'New York City'}),
    ('Portraits', 'Keyword', {'Portrait'}),
    ('Transportation', 'Keyword', {'Transportation'}),
    ('Trees', 'Keyword', {'Trees'}),
    ('Weather', 'Keyword', {'Weather'}),
]

def mcat(m):
    m = m.lower()
    if m.startswith('gelatin silver'): return 'Gelatin silver print'
    if m.startswith('platinum'): return 'Platinum print'
    if m.startswith('palladium'): return 'Palladium print'
    if m.startswith('photogravure'): return 'Photogravure'
    if m.startswith('carbon'): return 'Carbon print'
    if m.startswith('autochrome'): return 'Autochrome'
    return 'Other'



def build(catalogue, exhibitions):
    """catalogue: parsed PDF ({'biography','entries'}); exhibitions: the exhibition data set. Returns {'bio','items'}."""
    global terms
    E = catalogue['entries']
    acc2oid = {r['accessionnum']: r['objectid'] for r in nga_rows('objects')}
    for e in E:
        a = e['acc']
        e['_oid'] = acc2oid.get(a) or acc2oid.get(a.rsplit('.', 1)[0])
    need = {e['_oid'] for e in E}
    img = {}
    for r in nga_rows('published_images'):
        if r['depictstmsobjectid'] in need and r['viewtype'] == 'primary':
            img[r['depictstmsobjectid']] = r
    terms = collections.defaultdict(set)
    for r in nga_rows('objects_terms'):
        if r['objectid'] in need:
            terms[r['objectid']].add((r['termtype'], r['term']))

    def subjects_of(oid):
        t = terms[oid]
        return [name for name, kind, values in SUBJECTS if any(k == kind and v in values for k, v in t)]

    out = []
    for e in E:
        r = img.get(e['_oid'])
        yrs = re.findall(r'\d{4}', e['date'])
        o = {
            'ks': e['ks'], 't': e['title'], 'd': e['date'], 'y': int(yrs[0]) if yrs else None,
            'm': e['medium'], 'mc': mcat(e['medium']), 'dim': e['dims'], 'acc': e['acc'],
            'est': e.get('estate', ''), 'cr': e.get('credit', ''), 'mk': e['makers'],
            'rel': [[r_['ks'], r_['note']] for r_ in e['related']],
            'g': subjects_of(e['_oid']),
            'img': r['iiifurl'].rsplit('/', 1)[-1] if r else '',
            'w': int(r['width']) if r and r['width'] else 0, 'h': int(r['height']) if r and r['height'] else 0,
            'alt': r['assistivetext'] if r else '',
        }
        for k, kk in [('remarks', 'rem'), ('note', 'note'), ('inscription', 'ins'), ('provenance', 'prov'),
                      ('exhibitions', 'exh')]:
            if e.get(k): o[kk] = e[k]
        for k, kk in [('stieglitz_collections', 'sc'), ('other_collections', 'oc'),
                      ('lifetime_exhibitions', 'le'), ('lifetime_publications', 'lp')]:
            if e.get(k):
                items = []
                for it in e[k]['items']:
                    if items and items[-1].rstrip().endswith(','): items[-1] = items[-1].rstrip() + ' ' + it
                    else: items.append(it)
                o[kk] = [e[k]['intro'], items]
        o['bib'] = [[b['year'], b['text']] for b in e['bibliography']]
        out.append(o)


    out.sort(key=lambda o: o['ks'])
    # Lifetime exhibitions: the exhibition id for each listed line (None where a line is not linked)
    refs = collections.defaultdict(dict)
    for r in exhibitions['key_set_references']:
        refs[r['key_set_number']][r['raw_html']] = r['exhibition_id']
    for o in out:
        if 'le' in o:
            o['lex'] = [refs[o['ks']].get(t) for t in o['le'][1]]
    print('  no image:', [o['ks'] for o in out if not o['img']])
    print('  subjects:', dict(collections.Counter(g for o in out for g in o['g'])), '| none:', sum(1 for o in out if not o['g']))
    return {'bio': catalogue['biography'], 'items': out}


def people(items, keys):
    """People in the Key Set -> Key Set numbers, from NGA's name keywords. A key also matches a longer
    form of the same name (e.g. 'Bly, George' matches 'Bly, George Albert')."""
    acc2ks = {o['acc']: o['ks'] for o in items}
    oid2ks = {r['objectid']: acc2ks[r['accessionnum']] for r in nga_rows('objects') if r['accessionnum'] in acc2ks}
    kw = collections.defaultdict(set)
    for r in nga_rows('objects_terms'):
        if r['termtype'] == 'Keyword' and r['objectid'] in oid2ks:
            kw[r['term']].add(oid2ks[r['objectid']])
    out = {}
    for k in keys:
        hit = kw.get(k) or set().union(*[v for t, v in kw.items() if t.startswith(k + ' ') or t.startswith(k + '.')] or [set()])
        out[k] = sorted(hit)
    return out
