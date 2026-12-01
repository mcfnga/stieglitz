"""Parse the saved 'The Key Set' essay pages (old NGA AEM layout, saved from the Wayback Machine)
into data/essays.js for the site."""
import re, json, csv, sys, html, copy
from bs4 import BeautifulSoup, NavigableString, Tag

csv.field_size_limit(10**9)
import os
from common import nga_rows, read_text, EDITION, work_path
SITE = json.load(open(work_path('keyset-items.json')))
acc2ks = {o['acc']: o['ks'] for o in SITE}
oid2acc, acc2oid = {}, {}
for r in nga_rows('objects'):
    oid2acc[r['objectid']] = r['accessionnum']; acc2oid[r['accessionnum']] = r['objectid']
img = {}
for r in nga_rows('published_images'):
    if r['viewtype'] == 'primary':
        img[r['depictstmsobjectid']] = r

PARTS = [
    ('intro', 'The Key Set', 'Introduction', os.path.join(EDITION, 'essays', 'The Key Set.html')),
    ('1884-1901', 'The Key Set: 1884–1901', '1884–1901', os.path.join(EDITION, 'essays', 'The Key Set_ 1884–1901.html')),
    ('1902-1917', 'The Key Set: 1902–1917', '1902–1917', os.path.join(EDITION, 'essays', 'The Key Set_ 1902–1917.html')),
    ('1918-1937', 'The Key Set: 1918–1937', '1918–1937', os.path.join(EDITION, 'essays', 'The Key Set_ 1918–1937.html')),
]
WB = re.compile(r'^https?://web\.archive\.org/web/\d+[a-z_]*/')
stats = {'ks_links': 0, 'nga_links': 0, 'ext_links': 0, 'figs_nga': 0, 'figs_other': 0}

def unwrap_url(u):
    return WB.sub('', u or '')

def object_link(oid, text):
    acc = oid2acc.get(oid)
    ks = acc2ks.get(acc)
    if ks:
        stats['ks_links'] += 1
        return f'<a href="#ks-{ks}">{text}</a>'
    if acc:
        stats['nga_links'] += 1
        return f'<a href="https://nga.gov/accession/{html.escape(acc)}" target="_blank" rel="noopener">{text}</a>'
    return text

def inline(node, part, notes_seen):
    """Serialize inline content to limited HTML."""
    out = []
    for ch in node.children:
        if isinstance(ch, NavigableString):
            out.append(html.escape(str(ch).replace('\xa0', ' '), quote=False)); continue
        if not isinstance(ch, Tag): continue
        name = ch.name
        if name == 'nga-page-footnote':
            m = ch.find('span', class_='figure-link')
            n = re.sub(r'\D', '', m.get_text()) if m else ''
            if n:
                notes_seen.append(int(n))
                out.append(f'<sup class="fn"><a id="fnref-{part}-{n}" href="#essay-{part}" data-jump="fn-{part}-{n}">{n}</a></sup>')
            continue
        if name == 'nga-tms-object':
            a = ch.find('a'); text = inline(a or ch, part, notes_seen)
            m = re.search(r'art-object-page\.(\d+)', (a.get('href') if a else '') or '')
            out.append(object_link(m.group(1), text) if m else text); continue
        if name == 'a':
            href = unwrap_url(ch.get('href'))
            text = inline(ch, part, notes_seen)
            m = re.search(r'art-object-page\.(\d+)', href)
            if m: out.append(object_link(m.group(1), text))
            elif href.startswith('http'):
                stats['ext_links'] += 1
                out.append(f'<a href="{html.escape(href)}" target="_blank" rel="noopener">{text}</a>')
            else: out.append(text)
            continue
        if name in ('i', 'em'): out.append(f'<i>{inline(ch, part, notes_seen)}</i>'); continue
        if name in ('b', 'strong'): out.append(f'<b>{inline(ch, part, notes_seen)}</b>'); continue
        if name == 'sup': out.append(f'<sup>{inline(ch, part, notes_seen)}</sup>'); continue
        if name == 'sub': out.append(f'<sub>{inline(ch, part, notes_seen)}</sub>'); continue
        if name == 'br': out.append('<br>'); continue
        if name == 'span' and 'display: none' in (ch.get('style') or ''): continue
        out.append(inline(ch, part, notes_seen))
    s = ''.join(out)
    s = re.sub(r'</i>(\s*)<i>', r'\1', s)
    s = re.sub(r'[ \t\r\n]+', ' ', s)
    return s.strip()

def figure_from(caption_tag, part, el=None):
    if caption_tag is None:
        srcs = [i.get('src', '') for i in (el.find_all('img') if el else [])]
        print('  figure without caption in', part, srcs[:2])
        return None
    cap = inline(caption_tag, part, [])
    cap = re.sub(r'^\s*(?:<br>\s*)+|(?:\s*<br>)+\s*$', '', cap)
    label = None
    m = re.match(r'^(Figures? [\d, ]+?)\s*<br>\s*', cap)
    if m: label = m.group(1).strip(); cap = cap[m.end():]
    plain = re.sub(r'<[^>]+>', '', cap)
    oid = None
    lm = re.search(r'art-object-page\.(\d+)', str(caption_tag))
    ksm = re.search(r'Key Set number (\d+)', plain)
    accm = re.search(r'National Gallery of Art, Washington,.*?(\d{4}\.\d+\.\d+(?:\.\d+)*)', plain)
    acc = accm.group(1) if accm else None
    if lm: oid = lm.group(1)
    elif acc: oid = acc2oid.get(acc) or acc2oid.get(acc.rsplit('.', 1)[0])
    r = img.get(oid) if oid else None
    if acc is None and oid: acc = oid2acc.get(oid)
    ks = int(ksm.group(1)) if ksm else acc2ks.get(acc)
    # link a bare "Key Set number N" in the caption to the object page
    cap = re.sub(r'Key Set number (\d+)', lambda m_: f'Key Set number <a href="#ks-{m_.group(1)}">{m_.group(1)}</a>' if int(m_.group(1)) in {o['ks'] for o in SITE} and '#ks-' not in cap else m_.group(0), cap)
    f = {'t': 'fig', 'label': label, 'cap': cap, 'ks': ks, 'acc': acc,
         'nga': bool(r and accm), 'img': r['iiifurl'].rsplit('/', 1)[-1] if (r and accm) else None,
         'w': int(r['width']) if r and r['width'] else None, 'h': int(r['height']) if r and r['height'] else None,
         'alt': (r['assistivetext'] if r else '') or re.sub(r'\s+', ' ', plain)[:200]}
    stats['figs_nga' if f['img'] else 'figs_other'] += 1
    return f

def parse(pid, title, short, path):
    soup = BeautifulSoup(read_text(path), 'html.parser')
    root = soup.select_one('div.parmain')
    # endnotes
    note_list = []
    fol = soup.select_one('ol.footnotes')
    if fol:
        for i, li in enumerate(fol.find_all('li', recursive=False), 1):
            for p in li.find_all('p'):
                if not p.get_text(strip=True): p.decompose()
            note_list.append(inline(li, pid, []))
        fol.decompose()
    blocks, seen = [], []
    pending = []
    h1 = root.find('h1')
    author, epigraph = None, []
    done = set()
    for el in root.find_all(['h2', 'h3', 'h4', 'p', 'figure', 'div', 'blockquote', 'ul', 'ol']):
        if id(el) in done: continue
        if el.find_parent(['figure', 'figcaption', 'blockquote', 'li']) or el.find_parent(class_='caption'):
            continue
        if el.find_parent('div', class_='side-nav') or el.find_parent('div', class_='reference'):
            continue
        cls = el.get('class') or []
        if el.name == 'figure':
            if el.find('figcaption') is None:
                pending.append(el); continue
            f = figure_from(el.find('figcaption'), pid, el)
            if f: blocks.append(f)
            continue
        if el.name == 'div' and 'image' in cls and el.get('data-image-id'):
            f = figure_from(el.find(class_='caption'), pid, el)
            if f: blocks.append(f)
            continue
        if el.name == 'div': continue
        if el.find_parent('div', class_='image'): continue
        if el.name in ('h2', 'h3', 'h4'):
            t = inline(el, pid, seen)
            if t: blocks.append({'t': el.name, 'h': t})
            continue
        if el.name == 'blockquote':
            blocks.append({'t': 'quote', 'h': inline(el, pid, seen)}); continue
        if el.name in ('ul', 'ol'):
            items = [inline(li, pid, seen) for li in el.find_all('li', recursive=False)]
            if items: blocks.append({'t': el.name, 'items': items})
            for li in el.find_all('li'): done.add(id(li))
            continue
        if el.name == 'p' and el.find('span', class_='rte-caption') and pending:
            f = figure_from(el.find('span', class_='rte-caption'), pid, el)
            f['t'] = 'figgroup'; f['count'] = len(pending)
            plain = re.sub(r'<[^>]+>', '', f['cap'])
            rm = re.search(r'Key Set numbers (\d+)[–-](\d+)', plain)
            kss = list(range(int(rm.group(1)), int(rm.group(2)) + 1)) if rm else []
            by = {o['ks']: o for o in SITE}
            f['items'] = [{'ks': k, 'img': by[k]['img'], 'alt': by[k]['alt'] or by[k]['t']} for k in kss if k in by and by[k]['img']]
            f['cap'] = re.sub(r'Key Set numbers (\d+)[–-](\d+)', lambda m_: 'Key Set numbers ' + f'<a href="#ks-{m_.group(1)}">{m_.group(1)}</a>–<a href="#ks-{m_.group(2)}">{m_.group(2)}</a>', f['cap'])
            if len(f['items']) != len(pending): print('  group mismatch', pid, f['label'], len(f['items']), len(pending))
            stats['figs_nga'] += 0
            blocks.append(f); pending = []
            continue
        if el.name == 'p':
            h = inline(el, pid, seen)
            if not h or h in ('<br>',): continue
            txt = el.get_text(' ', strip=True)
            if author is None and not blocks and re.fullmatch(r'<i>[^<]+</i>', h):
                author = re.sub(r'</?i>', '', h); continue
            if 'center' in (el.get('style') or '') and not any(b['t'] == 'p' for b in blocks):
                epigraph.append(h); continue
            blocks.append({'t': 'p', 'h': h})
    return {'id': pid, 'title': h1.get_text(strip=True) if h1 else title, 'short': short, 'author': author,
            'epigraph': epigraph, 'blocks': blocks, 'notes': note_list, 'note_refs': seen}

def build():
    out = [parse(*p) for p in PARTS]
    for e in out:
        nref = sorted(set(e['note_refs']))
        figs = [b for b in e['blocks'] if b['t'] == 'fig']
        print(f"{e['id']:10} title={e['title']!r} author={e['author']!r} epigraph={len(e['epigraph'])} paras={sum(b['t']=='p' for b in e['blocks'])} "
              f"heads={sum(b['t'] in ('h2','h3','h4') for b in e['blocks'])} figs={len(figs)} (nga {sum(1 for f in figs if f['img'])}) notes={len(e['notes'])} refs={len(nref)} "
              f"refs_ok={nref == list(range(1, len(e['notes']) + 1))}")
        del e['note_refs']
    print(stats)
    return out
