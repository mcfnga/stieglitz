"""Parse saved NGA 'Lifetime Exhibition' pages (current nga.gov Drupal layout) into schema records."""
import re, json, html, sys, glob, os
from common import read_text, exists

def clean(s):
    s = re.sub(r'<(?!/?i>)[^>]+>', '', s)          # keep only <i>
    s = html.unescape(s).replace('\xa0', ' ')
    s = re.sub(r'<i>\s*</i>', '', s)
    s = re.sub(r'</i>(\s*)<i>', r'\1', s)
    return re.sub(r'\s+', ' ', s).strip()

def plain(s):
    return re.sub(r'<[^>]+>', '', s)

MONTHS = {m: i for i, m in enumerate(['January','February','March','April','May','June','July','August',
                                       'September','October','November','December'], 1)}

def parse_dates(t, year):
    om = re.fullmatch(r'opened (.*)', t.strip())
    if om:
        s_, _ = parse_dates(om.group(1), year); return s_, None
    """Return (start, end) ISO partial dates from strings like '1 May–31 October', '4–15 January', 'April'."""
    t = t.strip().rstrip('.')
    M = '|'.join(MONTHS)
    m = re.fullmatch(rf'(\d{{1,2}})\s+({M})(?:\s+(\d{{4}}))?\s*[–-]\s*(\d{{1,2}})\s+({M})(?:\s+(\d{{4}}))?', t)
    if m:
        y1 = int(m.group(3) or year); y2 = int(m.group(6) or (y1 if MONTHS[m.group(5)] >= MONTHS[m.group(2)] else y1 + 1))
        return f'{y1}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}', f'{y2}-{MONTHS[m.group(5)]:02d}-{int(m.group(4)):02d}'
    m = re.fullmatch(rf'(\d{{1,2}})\s+({M})\s*[–-]\s*(?:early|mid|late)[- ]?({M})', t)
    if m:
        y = int(year); return f'{y}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}', f'{y}-{MONTHS[m.group(3)]:02d}'
    m = re.fullmatch(rf'(\d{{1,2}})\s*[–-]\s*(\d{{1,2}})\s+({M})(?:\s+(\d{{4}}))?', t)
    if m:
        y = int(m.group(4) or year); mo = MONTHS[m.group(3)]
        return f'{y}-{mo:02d}-{int(m.group(1)):02d}', f'{y}-{mo:02d}-{int(m.group(2)):02d}'
    m = re.fullmatch(rf'(\d{{1,2}})\s+({M})(?:\s+(\d{{4}}))?', t)
    if m:
        d = f'{int(m.group(3) or year)}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}'; return d, d
    m = re.fullmatch(rf'({M})(?:\s+(\d{{4}}))?\s*[–-]\s*({M})(?:\s+(\d{{4}}))?', t)
    if m:
        y1 = int(m.group(2) or year); y2 = int(m.group(4) or (y1 if MONTHS[m.group(3)] >= MONTHS[m.group(1)] else y1 + 1))
        return f'{y1}-{MONTHS[m.group(1)]:02d}', f'{y2}-{MONTHS[m.group(3)]:02d}'
    m = re.fullmatch(rf'(?:(?:early|late|mid)[- ])?({M})(?:\s+(\d{{4}}))?', t, re.I)
    if m and m.group(1) in MONTHS:
        d = f'{int(m.group(2) or year)}-{MONTHS[m.group(1)]:02d}'; return d, d
    return None, None

def parse_descriptor(desc, year):
    """'Venue, “Title” (organized by X), dates'  -> fields; every part optional."""
    out = {'venue': None, 'title': None, 'title_supplement': None, 'organizer': None, 'dates_text': None,
           'start_date': None, 'end_date': None}
    t = plain(desc).strip()
    m = re.search(r'“(.+)”', t)
    if m:
        before, title, after = t[:m.start()], m.group(1).rstrip(','), t[m.end():]
        out['title'] = title.rstrip(',').strip()
        v = before.strip().rstrip(',').strip()
        out['venue'] = v or None
    else:
        before, after = '', t
        # no quoted title: 'Venue, dates' -> split before the first date-like part
        dm = re.search(r',\s*(?=(?:opened |\d|(?:early |mid-?|late )?(?:%s)\b|Spring|Summer|Autumn|Fall|Winter))' % '|'.join(MONTHS), t)
        if dm:
            out['venue'] = t[:dm.start()].strip() or None; after = t[dm.end():]
    after = after.lstrip(',').strip()
    sm = re.match(r'^\[(.*?)\]\s*,?\s*', after)
    if sm:
        out['title_supplement'] = sm.group(1); after = after[sm.end():]
    om = re.search(r'\((?:organized|sponsored) by (?:the )?(.*?)\)', after, re.I)
    if om:
        out['organizer'] = om.group(1).strip(); after = (after[:om.start()] + after[om.end():]).strip()
    after = after.strip().lstrip(',').strip()
    if after:
        out['dates_text'] = after
        s, e = parse_dates(after, year)
        out['start_date'], out['end_date'] = s, e
    if not m and not out['dates_text']:
        out['dates_text'] = None
    return out

WORK_RE = re.compile(r'^(\d+[a-z]?(?:\.[0-9a-z]+)*(?:\s*[–-]\s*\d+[a-z]?)?)\s+(.*)$')

def parse_work(line, section):
    raw = line
    txt = line.strip()
    w = {'catalogue_number': None, 'catalogue_number_range': None, 'title_as_listed': None, 'translation': None,
         'date_as_listed': None, 'annotation': None, 'editorial_marks': [], 'section': section, 'raw_html': raw,
         'key_set_numbers': []}
    m = WORK_RE.match(plain(txt))
    body = txt
    if m:
        w['catalogue_number'] = m.group(1).replace(' ', '')
        r = re.fullmatch(r'(\d+)[–-](\d+)', w['catalogue_number'])
        if r: w['catalogue_number_range'] = [int(r.group(1)), int(r.group(2))]
        # remove the number from the html body
        body = re.sub(r'^\s*' + re.escape(m.group(1)) + r'\s+', '', txt)
    marks = re.findall(r'\[sic\]', body)
    w['editorial_marks'] = marks
    b = re.sub(r'\s*\[sic\]', '', body).strip()
    tr = re.search(r'\s\[([^\]]+)\]', b)
    if tr:
        w['translation'] = tr.group(1).strip(); b = (b[:tr.start()] + b[tr.end():]).strip()
    an = re.search(r'\s\(([^()]*)\)\s*$', b)
    if an:
        w['annotation'] = an.group(1).strip(); b = b[:an.start()].strip()
    dt = re.search(r',\s*((?:c\.\s*)?\d{4}(?:[–/-]\d{2,4})?)$', plain(b))
    if dt:
        w['date_as_listed'] = dt.group(1); b = b[:len(b) - len(dt.group(0))].rstrip(', ').strip()
    w['title_as_listed'] = re.sub(r'\s+', ' ', b).strip() or None
    return w

CIT_RE = re.compile(r'^(?:(?P<author>[^“]+?),\s*)?“(?P<title>.+?),?”\s*(?P<rest>.*)$')

def parse_review(p):
    r = {'citation_html': p, 'author': None, 'article_title': None, 'periodical': None, 'volume_issue': None,
         'date_text': None, 'pages': None, 'section': None, 'editorial_note': None, 'continued_in': None}
    t = p
    cm = re.search(r';\s*continued in (.*)$', t)
    if cm: r['continued_in'] = clean(cm.group(1)); t = t[:cm.start()]
    m = CIT_RE.match(plain(t))
    if m:
        r['author'] = (m.group('author') or '').strip() or None
        r['article_title'] = m.group('title').strip()
        rest = m.group('rest')
        en = re.search(r'\[([^\]]+)\]', rest)
        if en and not re.match(r'^\[?(New York|London|Boston|Philadelphia|Chicago)\]', en.group(1)):
            r['editorial_note'] = en.group(1)
        it = re.search(r'<i>(.*?)</i>', t[t.find('”'):] if '”' in t else t)
        if it: r['periodical'] = clean(it.group(1)).strip(', ')
        pm = re.search(r'\(([^()]*\d{4}[^()]*)\)', rest)
        if pm:
            r['date_text'] = pm.group(1)
            pre = rest[:pm.start()]
            vm = re.search(r'([\dIVXivx]+(?::[\d]+)?(?:,? (?:no\.|vol\.) ?\d+)*)\s*$', pre.strip())
            if vm: r['volume_issue'] = vm.group(1)
            post = rest[pm.end():].strip().lstrip(',').strip()
            sm = re.match(r'(section [^,]+),\s*', post)
            if sm: r['section'] = sm.group(1); post = post[sm.end():]
            post = re.sub(r'\s*\[[^\]]*\]\s*$', '', post).strip()
            r['pages'] = post.rstrip('.') or None
    return r

def parse_page(path, index_rec):
    s = read_text(path)
    body = re.search(r'gesso:wysiwyg"[^>]*>\s*<div class="l-grid">(.*?)</div>\s*</div>', s, re.S).group(1)
    label = re.search(r'c-section-header__title">(.*?)</h2>', s, re.S)
    h1 = re.search(r'c-article-header__main-title">(.*?)</h1>', s, re.S)
    pub = re.search(r'Published online\s+([A-Z][a-z]+ \d{1,2}, \d{4})', s)
    paras = [p.strip() for p in re.findall(r'<p>(.*?)</p>', body, re.S)]
    rec = dict(index_rec)
    rec['label'] = clean(label.group(1)).replace('Alfred Stieglitz Lifetime Exhibition: ', '') if label else None
    rec['disambiguation'] = None
    if h1:
        dm = re.search(r'\((.*)\)\s*$', clean(h1.group(1)))
        if dm: rec['disambiguation'] = dm.group(1)
    desc = None
    if paras and ('rte-title' in paras[0] or not re.match(r'^<b>', paras[0])):
        desc = clean(paras[0]); paras = paras[1:]
    rec['descriptor_html'] = desc
    rec.update(parse_descriptor(desc or '', rec['year']))
    sec = None; sub = None
    notes, works, reviews, sym = [], [], [], []
    for p in paras:
        hb = re.fullmatch(r'<b>(.*?)</b>', p.strip(), re.S)
        if hb and clean(hb.group(1)) in ('Works Exhibited', 'Select Reviews', 'Notes'):
            sec = clean(hb.group(1)); sub = None; continue
        sm = re.match(r'^<sup>(†+)</sup>\s*(.*)$', p, re.S)
        if sm:
            sym.append({'symbol': sm.group(1), 'text_html': clean(sm.group(2)), 'position_after': sec}); continue
        if sec == 'Works Exhibited':
            # split by <br>; bold/italic lines are subsection headings
            p = re.sub(r'(<br\s*/?>)(\s*(?:</(?:b|i|strong|em)>\s*)+)', r'\2\1', p)
            for line in re.split(r'<br\s*/?>', p):
                line = line.strip()
                if not line: continue
                hm = re.match(r'^<b>(?:<i>)?(.*?)(?:</i>)?</b>\s*(.*)$', line, re.S)
                if hm:
                    sub = clean(hm.group(1)) or sub
                    line = hm.group(2).strip()
                    if not line: continue
                works.append(parse_work(clean(line), sub))
        elif sec == 'Select Reviews':
            if clean(p): reviews.append(parse_review(clean(p)))
        elif clean(p):
            notes.append(clean(p))
    rec['notes'] = notes
    rec['has_checklist'] = bool(works)
    rec['works_exhibited'] = works
    rec['reviews'] = reviews
    rec['symbol_notes'] = sym
    kinds = {x['symbol'] for x in sym}
    rec['installation_photographs'] = ('unpublished' if '†' in kinds else 'none')
    if '††' in kinds: rec['installation_photographs'] = 'reproduced_in_review' if '†' not in kinds else 'both'
    rec['source'] = dict(rec['source'], current_url=None, published_online=None)
    if pub:
        mo, d, y = re.match(r'([A-Za-z]+) (\d+), (\d{4})', pub.group(1)).groups()
        rec['source']['published_online'] = f'{y}-{MONTHS[mo]:02d}-{int(d):02d}'
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', s)
    if canon: rec['source']['current_url'] = canon.group(1)
    rec['detail_status'] = 'complete'
    return rec

if __name__ == '__main__':
    data = json.load(open(sys.argv[1]))
    folder = sys.argv[2]
    for i, ex in enumerate(data['exhibitions']):
        path = os.path.join(folder, ex['id'] + '.html')
        if exists(path):
            data['exhibitions'][i] = parse_page(path, ex)
    json.dump(data, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
