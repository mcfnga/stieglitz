"""Parse the additional NGA Key Set pages (career overview, practices, chronology, portfolios,
people, forewords, credits) into data/pages.js. Reuses figure/link logic from parse_essays."""
import os, re, json, csv, sys, html, shutil, collections, urllib.parse
from bs4 import BeautifulSoup, NavigableString, Tag
import parse_essays as pe

from common import EDITION, EXHIBITIONS_JSON, FIGURES, read_text, exists
M = os.path.join(EDITION, 'more') + '/'
M2 = os.path.join(EDITION, 'more2') + '/'
PAGES = [
    # id, section, short title, file, kind
    ('forewords', 'about', 'Forewords', 'Forewards/Forewords.html', 'article'),
    ('credits', 'about', 'Credits and Acknowledgments', 'Credits_and_Acknowledgments/Credits and Acknowledgments.html', 'article'),
    ('career-1886-1894', 'career', 'Early Europe, 1886–1894', 'Career_Overview/Stieglitz Career Overview_ Early Europe, 1886–1894.html', 'article'),
    ('career-1890-1904', 'career', 'Early New York, 1890–1904', 'Career_Overview/Stieglitz Career Overview_ Early New York, 1890–1904.html', 'article'),
    ('career-1905-1917', 'career', 'The 291 Years, 1905–1917', 'Career_Overview/Stieglitz Career Overview_ The 291 Years, 1905–1917.html', 'article'),
    ('career-1918-1920', 'career', 'Georgia O’Keeffe, 1918–1920', "Career_Overview/Stieglitz Career Overview_ Georgia O'Keeffe, 1918–1920.html", 'article'),
    ('career-1920s', 'career', 'The 1920s', 'Career_Overview/Stieglitz Career Overview_ The 1920s.html', 'article'),
    ('career-1930s', 'career', 'The 1930s', 'Career_Overview/Stieglitz Career Overview_ The 1930s.html', 'article'),
    ('portfolios', 'essays', 'Portfolios and Other Published Photographs', 'Portfolio_and_other_published_photographs/Stieglitz’s Portfolios and Other Published Photographs.html', 'article'),
    ('practices', 'practices', 'Practices and Processes', 'Practices_and_processes/Practices and Processes.html', 'article'),
    ('practices-introduction', 'practices', 'Introduction', 'Practices_and_processes/Introduction to practice and processes.html', 'article'),
    ('practices-chronology', 'practices', 'Chronology of Processes and Techniques', 'Chronology_of_processes/Chronology of Stieglitz’s Processes and Techniques.html', 'chronology'),
    ('people', 'people', 'People in the Key Set', 'People_in_the_key_set/People in the Key Set.html', 'people'),
    ('practices-autochromes', 'practices', 'Autochromes', M2 + 'Practiceds/Autochromes.html', 'article'),
    ('practices-carbon-prints', 'practices', 'Carbon Prints', M2 + 'Practiceds/Carbon Prints.html', 'article'),
    ('practices-gelatin-silver-prints', 'practices', 'Gelatin Silver Prints', M2 + 'Practiceds/Gelatin Silver Prints.html', 'article'),
    ('practices-lantern-slides', 'practices', 'Lantern Slides', M2 + 'Practiceds/Lantern Slides.html', 'article'),
    ('practices-palladium-prints', 'practices', 'Palladium Prints', M2 + 'Practiceds/Palladium Prints.html', 'article'),
    ('practices-platinum-prints', 'practices', 'Platinum Prints', M2 + 'Practiceds/Platinum Prints.html', 'article'),
    ('practices-silver-platinum-prints', 'practices', 'Silver-Platinum Prints', M2 + 'Practiceds/Silver-Platinum Prints.html', 'article'),
    ('notes-to-the-reader', 'about', 'Notes to the Reader', M2 + 'Notes_to_reader/Notes to the Reader.html', 'article'),
]
AUTHORS = ['Sarah Greenough', 'Mark Levitch', 'Julia Thompson', 'Janet Blyberg', 'Constance McCabe', 'Joan M. Walker', 'Sarah S. Wagner', 'Courtney Helion']
BASE = 'research/online-editions/alfred-stieglitz-key-set'
INTERNAL = {
    f'{BASE}.html': '#home',
    f'{BASE}/essay.html': '#essay-intro',
    f'{BASE}/essay/1884-1901.html': '#essay-1884-1901',
    f'{BASE}/essay/1902-1917.html': '#essay-1902-1917',
    f'{BASE}/essay/1918-1937.html': '#essay-1918-1937',
    f'{BASE}/lifetime-exhibitions.html': '#exhibitions',
    f'{BASE}/highlights.html': '#browse',
    f'{BASE}/browse-the-key-set.html': '#browse',
    f'{BASE}/forewords.html': '#page-forewords',
    f'{BASE}/credits-acknowledgments.html': '#page-credits',
    f'{BASE}/biographies.html': '#page-people',
    f'{BASE}/portfolios-and-published-photographs.html': '#page-portfolios',
    f'{BASE}/practices-and-processes.html': '#page-practices',
    f'{BASE}/practices-and-processes/introduction.html': '#page-practices-introduction',
    f'{BASE}/practices-and-processes/chronology.html': '#page-practices-chronology',
    f'{BASE}/notes-to-the-reader.html': '#page-notes-to-the-reader',
    f'{BASE}/practices-and-processes/autochromes.html': '#page-practices-autochromes',
    f'{BASE}/practices-and-processes/carbon-print.html': '#page-practices-carbon-prints',
    f'{BASE}/practices-and-processes/gelatin-silver-prints.html': '#page-practices-gelatin-silver-prints',
    f'{BASE}/practices-and-processes/lantern-slides.html': '#page-practices-lantern-slides',
    f'{BASE}/practices-and-processes/palladium-prints.html': '#page-practices-palladium-prints',
    f'{BASE}/practices-and-processes/platinum-prints.html': '#page-practices-platinum-prints',
    f'{BASE}/practices-and-processes/silver-platinum-prints.html': '#page-practices-silver-platinum-prints',
    'research/online-editions/authors/sarah-greenough.html': '#page-authors--sarah-greenough',
    'research/online-editions/authors/mark-levitch.html': '#page-authors--mark-levitch',
    'research/online-editions/authors/julia-thompson.html': '#page-authors--julia-thompson',
    'research/online-editions/authors/janet-blyberg.html': '#page-authors--janet-blyberg',
    'research/online-editions/authors/constance-mccabe.html': '#page-authors--constance-mccabe',
    'research/online-editions/authors/joan-walker.html': '#page-authors--joan-m-walker',
    'research/online-editions/authors/sarah-wagner.html': '#page-authors--sarah-s-wagner',
    'research/online-editions/authors/courtney-helion.html': '#page-authors--courtney-helion',
    f'{BASE}/stieglitz-career-overview.html': '#page-career-1886-1894',
    f'{BASE}/stieglitz-career-overview/stieglitz-career-overview-early-new-york.html': '#page-career-1890-1904',
    f'{BASE}/stieglitz-career-overview/stieglitz-career-overview-the-291-years.html': '#page-career-1905-1917',
    f'{BASE}/stieglitz-career-overview/stieglitz-career-overview-georgia-o-keeffe.html': '#page-career-1918-1920',
    f'{BASE}/stieglitz-career-overview/stieglitz-career-overview-the-1920s.html': '#page-career-1920s',
    f'{BASE}/stieglitz-career-overview/stieglitz-career-overview-the-1930s.html': '#page-career-1930s',
}
EXIDS = {e['id'] for e in json.load(open(EXHIBITIONS_JSON))['exhibitions']}
stats = collections.Counter()
PEOPLE_KEYS = set()

def person_from_url(href):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
    subj = (q.get('artobj_subject') or [''])[0]
    m = re.search(r'Named People/Organizations-::-(.+)$', subj)
    return m.group(1).split('-::-')[-1].strip() if m else None

def map_link(href, text):
    href = pe.unwrap_url(href)
    m = re.search(r'art-object-page\.(\d+)', href)
    if m: return pe.object_link(m.group(1), text)
    who = person_from_url(href) if 'collection-search-result' in href else None
    if who:
        stats['person_links'] += 1; PEOPLE_KEYS.add(who)
        return f'<a href="#browse" data-person="{html.escape(who)}">{text}</a>'
    proc = (urllib.parse.parse_qs(urllib.parse.urlparse(html.unescape(href)).query).get('artobj_photoProcess') or [''])[0] if 'collection-search-result' in href else ''
    if proc:
        stats['medium_links'] += 1
        cat = {'carbon print': 'Carbon print', 'platinum print': 'Platinum print', 'palladium print': 'Palladium print',
               'gelatin silver print': 'Gelatin silver print', 'autochrome': 'Autochrome', 'photogravure': 'Photogravure'}.get(proc.lower())
        return f'<a href="#browse" data-medium="{html.escape(cat)}">{text}</a>' if cat else f'<a href="#browse" data-q="{html.escape(proc)}">{text}</a>'
    if 'collection-search-result' in href and 'Key%20Set' in href or 'Key Set' in urllib.parse.unquote(href) and 'collection-search' in href:
        stats['search_links'] += 1
        return f'<a href="#browse">{text}</a>'
    path = re.sub(r'^https?://(www\.)?nga\.gov/', '', href).split('#')[0]
    if path in INTERNAL:
        stats['internal_links'] += 1
        return f'<a href="{INTERNAL[path]}">{text}</a>'
    em = re.match(BASE + r'/lifetime-exhibitions/(.+)\.html$', path)
    if em and em.group(1) in EXIDS:
        stats['internal_links'] += 1
        return f'<a href="#ex-{em.group(1)}">{text}</a>'
    if href.startswith('http'):
        stats['ext_links'] += 1
        return f'<a href="{html.escape(href)}" target="_blank" rel="noopener">{text}</a>'
    return text

def inline(node, part, notes_seen):
    out = []
    for ch in node.children:
        if isinstance(ch, NavigableString):
            out.append(html.escape(str(ch).replace('\xa0', ' ').replace('\u2028', ' '), quote=False)); continue
        if not isinstance(ch, Tag): continue
        n = ch.name
        if n == 'nga-page-footnote':
            m = ch.find('span', class_='figure-link'); k = re.sub(r'\D', '', m.get_text()) if m else ''
            if k:
                notes_seen.append(int(k))
                out.append(f'<sup class="fn"><a id="fnref-{part}-{k}" href="#page-{part}" data-jump="fn-{part}-{k}">{k}</a></sup>')
            continue
        if n == 'nga-tms-object':
            a = ch.find('a'); t = inline(a or ch, part, notes_seen)
            m = re.search(r'art-object-page\.(\d+)', (a.get('href') if a else '') or '')
            out.append(pe.object_link(m.group(1), t) if m else t); continue
        if n == 'a':
            out.append(map_link(ch.get('href') or '', inline(ch, part, notes_seen))); continue
        if n in ('i', 'em'): out.append(f'<i>{inline(ch, part, notes_seen)}</i>'); continue
        if n in ('b', 'strong'): out.append(f'<b>{inline(ch, part, notes_seen)}</b>'); continue
        if n in ('sup', 'sub'): out.append(f'<{n}>{inline(ch, part, notes_seen)}</{n}>'); continue
        if n == 'br': out.append('<br>'); continue
        if n == 'span' and 'display: none' in (ch.get('style') or ''): continue
        out.append(inline(ch, part, notes_seen))
    s = ''.join(out)
    s = re.sub(r'</i>(\s*)<i>', r'\1', s); s = re.sub(r'</b>(\s*)<b>', r'\1', s)
    s = re.sub(r'[ \t\r\n]+', ' ', s)
    s = re.sub(r'(\s*<br>\s*)+$', '', s)
    return s.strip()

pe.inline = inline   # figure captions use the same link mapping

import os, shutil
LOCAL_OUT = FIGURES + '/'
def local_image(f, el, path, pid):
    """Use the saved copy of NGA's own technical images (details, spectra) on practices pages."""
    if f.get('img') or not pid.startswith('practices-'): return
    plain = re.sub(r'<[^>]+>', '', f['cap'])
    if re.search(r'Museum|Library|collection|Collection|©|Photo:', plain): return
    img = el.find('img')
    if not img or not img.get('src'): return
    src = os.path.join(os.path.dirname(path if path.startswith('/') else M + path), urllib.parse.unquote(img['src']))
    name = f"{pid}-{os.path.basename(src)}".replace(' ', '_')
    if os.path.exists(src):          # the saved page's image folder is available: copy the image in
        os.makedirs(LOCAL_OUT, exist_ok=True)
        shutil.copy(src, LOCAL_OUT + name)
    elif not os.path.exists(LOCAL_OUT + name):
        print('  missing local image', src); return
    f['local'] = 'assets/figures/' + name
    stats['local_images'] += 1

def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:60]

def parse(pid, section, short, path, kind):
    soup = BeautifulSoup(read_text(path if path.startswith('/') else M + path), 'html.parser')
    root = soup.select_one('div.parmain')
    notes = []
    fol = soup.select_one('ol.footnotes')
    if fol:
        for li in fol.find_all('li', recursive=False):
            for p in li.find_all('p'):
                if not p.get_text(strip=True): p.decompose()
            notes.append(inline(li, pid, []))
        fol.decompose()
    h1 = root.find('h1'); title = h1.get_text(' ', strip=True) if h1 else short
    blocks, seen, pending = [], [], []
    author = None; epigraph = []
    used_ids = set()
    def add_head(level, text_html):
        if re.fullmatch(r'[A-Z ]{4,40}', re.sub(r'<[^>]+>', '', text_html)): text_html = text_html.capitalize()
        hid = slug(re.sub(r'<[^>]+>', '', text_html)) or 'section'
        base, k = hid, 2
        while hid in used_ids: hid = f'{base}-{k}'; k += 1
        used_ids.add(hid)
        blocks.append({'t': level, 'h': text_html, 'id': hid})
    for el in root.find_all(['h2', 'h3', 'h4', 'p', 'figure', 'div', 'blockquote', 'ul', 'ol']):
        if el.find_parent(['figure', 'figcaption', 'blockquote', 'li']) or el.find_parent(class_='caption'): continue
        if el.find_parent('div', class_='side-nav') or el.find_parent('div', class_='reference'): continue
        cls = el.get('class') or []
        if el.name == 'figure':
            if el.find('figcaption') is None: pending.append(el); continue
            f = pe.figure_from(el.find('figcaption'), pid, el)
            if f:
                local_image(f, el, path, pid)
                blocks.append(f)
            continue
        if el.name == 'div' and 'image' in cls and el.get('data-image-id'):
            f = pe.figure_from(el.find(class_='caption'), pid, el)
            if f: blocks.append(f)
            continue
        if el.name == 'div': continue
        if el.find_parent('div', class_='image'): continue
        if el.name in ('h2', 'h3', 'h4'):
            t = inline(el, pid, seen)
            if not t: continue
            if kind == 'people':
                if 'period' in cls: add_head('h2', t)            # one letter heading per group
                continue
            if kind == 'chronology':
                add_head('h2' if 'period' in cls else 'h3', t); continue
            add_head('h2' if el.name == 'h2' else 'h3', t); continue
        if el.name in ('ul', 'ol'):
            items = [inline(li, pid, seen) for li in el.find_all('li', recursive=False)]
            if items: blocks.append({'t': el.name, 'items': items})
            continue
        if el.name == 'blockquote':
            blocks.append({'t': 'quote', 'h': inline(el, pid, seen)}); continue
        if el.name != 'p': continue
        if el.find('span', class_='rte-caption') and pending:
            f = pe.figure_from(el.find('span', class_='rte-caption'), pid, el)
            f['t'] = 'figgroup'; f['items'] = []; pending = []
            blocks.append(f); continue
        h = inline(el, pid, seen)
        if not h or h == '<br>': continue
        text = el.get_text(' ', strip=True)
        # navigation-only paragraphs (e.g. a link back to the section home)
        if re.fullmatch(r'<a [^>]+>[^<]+</a>', h) and ('Section Home' in text or text.endswith('Home')): continue
        st = el.find('span', class_=['rte-title', 'rte-subtitle'])
        if st and st.get_text(strip=True) == text:
            add_head('h2' if 'rte-title' in st['class'] else 'h3', inline(st, pid, seen)); continue
        names = [x.strip() for x in re.split(r',\s*(?:and\s+)?|\s+and\s+', text) if x.strip()]
        if author is None and not any(x['t'] == 'p' for x in blocks) and kind != 'people' and (
                (names and all(n in AUTHORS for n in names)) or (len(text.split()) <= 4 and not re.search(r'[.,:;]', text))):
            author = re.sub(r'</?i>', '', h); continue
        if kind == 'article' and re.fullmatch(r'<b>[^<]{2,60}</b>', h) and not text.endswith('.'):
            add_head('h2', html.escape(text)); continue
        if 'center' in (el.get('style') or '') and not any(b['t'] == 'p' for b in blocks):
            epigraph.append(h); continue
        if kind == 'people':
            b = el.find('b')
            a = el.find('a', href=re.compile('collection-search-result'))
            key = person_from_url(a['href']) if a else None
            if b and el.contents and (el.contents[0] == b or (isinstance(el.contents[0], NavigableString) and not el.contents[0].strip() and b in el.contents[:3])):
                blocks.append({'t': 'person', 'h': h, 'name': b.get_text(' ', strip=True), 'key': key, 'id': 'person-' + slug(b.get_text(' ', strip=True))})
                continue
            if blocks and blocks[-1]['t'] == 'person':
                blocks[-1]['h'] += '<br>' + h
                if key and not blocks[-1].get('key'): blocks[-1]['key'] = key
                continue
        blocks.append({'t': 'p', 'h': h})
    nref = sorted(set(seen))
    ok = nref == list(range(1, len(notes) + 1))
    return {'id': pid, 'section': section, 'short': short, 'title': title, 'author': author, 'epigraph': epigraph,
            'kind': kind, 'blocks': blocks, 'notes': notes}, ok

def parse_authors():
    blocks = []
    order = sorted(AUTHORS, key=lambda n: n.split()[-1])
    files = {'Joan M. Walker': 'Joan M. Walker', 'Sarah S. Wagner': 'Sarah S. Wagner'}
    for name in order:
        soup = BeautifulSoup(read_text(M2 + f'Authors/{name}.html'), 'html.parser')
        root = soup.select_one('div.parmain')
        blocks.append({'t': 'h2', 'h': html.escape(name), 'id': slug(name), 'author': name})
        for p in root.find_all('p'):
            h = inline(p, 'authors', [])
            if h: blocks.append({'t': 'p', 'h': h})
    return {'id': 'authors', 'section': 'about', 'short': 'Authors', 'title': 'Authors', 'author': None, 'epigraph': [],
            'kind': 'authors', 'blocks': blocks, 'notes': []}

def build():
    """Return (pages, people keys)."""
    out = []
    for p in PAGES:
        rec, ok = parse(*p)
        b = rec['blocks']
        print(f"{rec['id']:24} {rec['title'][:44]!r:48} author={rec['author']!r:20} p={sum(x['t']=='p' for x in b):3} h2={sum(x['t']=='h2' for x in b):2} h3={sum(x['t']=='h3' for x in b):2} "
              f"figs={sum(x['t'] in ('fig','figgroup') for x in b)} (nga {sum(1 for x in b if x.get('img'))}) people={sum(x['t']=='person' for x in b)} notes={len(rec['notes'])} notes_ok={ok}")
        out.append(rec)
    out.append(parse_authors())
    ORDER = ['forewords', 'notes-to-the-reader', 'credits', 'authors',
             'career-1886-1894', 'career-1890-1904', 'career-1905-1917', 'career-1918-1920', 'career-1920s', 'career-1930s',
             'portfolios', 'practices', 'practices-introduction', 'practices-chronology', 'practices-autochromes',
             'practices-carbon-prints', 'practices-gelatin-silver-prints', 'practices-lantern-slides',
             'practices-palladium-prints', 'practices-platinum-prints', 'practices-silver-platinum-prints', 'people']
    assert sorted(ORDER) == sorted(p['id'] for p in out), set(ORDER) ^ {p['id'] for p in out}
    out.sort(key=lambda p: ORDER.index(p['id']))
    print('authors page:', sum(b['t'] == 'h2' for b in out[-1]['blocks']), 'authors')
    print(dict(stats), {k: v for k, v in pe.stats.items()})
    return out, sorted(PEOPLE_KEYS)
