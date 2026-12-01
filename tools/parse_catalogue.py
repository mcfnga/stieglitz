import json, re, sys, html, collections

L = [json.loads(l) for l in open(sys.argv[1])]
L = [l for l in L if 90 < l['y'] < 720]   # drop running header/footer

HEADINGS = {'KEY SET ENTRY', 'INSCRIPTION', 'PROVENANCE', 'EXHIBITION HISTORY', 'BIBLIOGRAPHY'}
SUBS = {'Related Key Set Photographs', 'Remarks', 'Other Collections', 'Stieglitz Collections',
        'Lifetime Exhibitions', 'Lifetime Publications', 'Note'}
DIM_RE = re.compile(r'^[a-z][A-Za-z ()/\-,]*:\s.*\d')
ACC_RE = re.compile(r'^(.*?)\s*(\d{4}\.\d+\.\d+(?:\.[0-9a-z]+)?)\s*$')


def rich(l):
    """Line text as HTML with italics preserved."""
    out = []
    for font, size, t in l['f']:
        e = html.escape(html.unescape(t), quote=False)
        if 'It' in font and t.strip():
            out.append('<i>' + e + '</i>')
        else:
            out.append(e)
    s = ''.join(out)
    s = re.sub(r'</i>(\s*)<i>', r'\1', s)
    return re.sub(r'\s+', ' ', s)


def join(lines):
    s = ''
    for t in lines:
        t = t.strip()
        if not s:
            s = t
        elif re.search(r'[-—]$', re.sub(r'<[^>]+>', '', s)) and not s.endswith(' -'):
            s += t
        else:
            s += ' ' + t
    s = re.sub(r'</i>(\s*)<i>', r'\1', s)
    return re.sub(r'<i>\s*</i>', '', s).strip()


# ---- split into entries -------------------------------------------------
starts = []
_seen_title = True
for i, l in enumerate(L):
    if 'f' not in l: continue
    if l['f'][0][0] == 'ProximaNova-Regular' and l['f'][0][1] == 12.0:
        if _seen_title: starts.append(i)
        _seen_title = False
    elif l['f'][0][1] == 30.0:
        _seen_title = True
bio_start = next(i for i, l in enumerate(L) if l['t'] == 'BIOGRAPHY')
bio_lines = L[bio_start + 1:starts[0]]


YEAR_ITEM = re.compile(r'^(c\. |about |possibly |probably )?\d{4}(/\d{2,4}|–\d{2,4})?, ')


def blocks(lines, gap=20, split_re=None):
    """Group lines into paragraphs: split on spacers, big y-gaps."""
    out, cur, prev = [], [], None
    for l in lines:
        if l.get('sp') or l.get('img'):
            if cur: out.append(cur); cur = []
            prev = None
            continue
        if prev is not None:
            if split_re and l['x'] < 60 and (split_re.match(l['t'].strip()) or (l['p'] == prev['p'] and prev['x1'] < 300)
                    or (prev['t'].rstrip().endswith(')') and re.match(r'^[A-Z“"‘]', l['t'].strip()))):
                out.append(cur); cur = []
            elif l['p'] == prev['p'] and l['y'] - prev['y'] > gap:
                out.append(cur); cur = []
            elif l['p'] != prev['p'] and prev['x1'] < 300 and not prev['t'].rstrip().endswith((',', ';')):
                out.append(cur); cur = []
        cur.append(l); prev = l
    if cur: out.append(cur)
    return out


def paras(lines, gap=20, split_re=None):
    return [join(rich(x) for x in b) for b in blocks(lines, gap, split_re)]


bio = paras(bio_lines)

entries = []
problems = collections.Counter()
for n, si in enumerate(starts):
    seg = L[si:starts[n + 1] if n + 1 < len(starts) else len(L)]
    E = {}
    artists = []
    # header: lines at header x until "Key Set Number"
    hx = seg[0]['x']
    i = 0
    nat, title, date, rest = [], [], [], []
    while i < len(seg):
        l = seg[i]; i += 1
        if 'f' not in l or abs(l['x'] - hx) > 3:
            continue
        font, size = l['f'][0][0], l['f'][0][1]
        if font == 'ProximaNova-Regular' and size == 12.0 and not title: artists.append([l['t'].strip(), '']); continue
        if size == 30.0: title.append(l['t'].strip())
        elif font == 'MinionPro-Regular' and size == 12.0: date.append(l['t'].strip())
        elif not title:
            if artists: artists[-1][1] = (artists[-1][1] + ' ' + l['t'].strip()).strip()
        else:
            rest.append(l['t'].strip())
            if l['t'].strip().startswith('Key Set Number'): break
    E['makers'] = artists
    E['artist'] = artists[0][0]
    E['title'] = html.unescape(join(title))
    E['date'] = ' '.join(date)
    medium, dims = [], []
    for t in rest:
        m = ACC_RE.match(t)
        if t.startswith('Key Set Number'):
            E['ks'] = int(re.search(r'\d+', t).group())
        elif t.startswith('Stieglitz Estate Number'):
            E['estate'] = t.replace('Stieglitz Estate Number', '').strip()
        elif m and not DIM_RE.match(t):
            E['credit'] = m.group(1).strip(); E['acc'] = m.group(2)
        elif DIM_RE.match(t) or dims:
            if DIM_RE.match(t) or not dims: dims.append(t)
            else: dims[-1] += ' ' + t
        else:
            medium.append(t)
    E['medium'] = ' '.join(medium)
    E['dims'] = dims
    body = seg[i:]
    # drop lines belonging to header column that were skipped (none expected after Key Set Number)
    # ---- sectionize body ---------------------------------------------
    secs = collections.OrderedDict()
    cur = None
    for l in body:
        t = l['t'].strip()
        if 'f' in l and t in HEADINGS and l['f'][0][0] == 'ProximaNova-Bold':
            cur = t; secs.setdefault(cur, []); continue
        if cur is None:
            continue
        secs[cur].append(l)
    # KEY SET ENTRY: split into subsections
    ke = secs.get('KEY SET ENTRY', [])
    subs = collections.OrderedDict(); sc = None
    for j, l in enumerate(ke):
        t = l['t'].strip()
        t = {x.lower(): x for x in SUBS}.get(t.lower(), t)
        prev_sp = j == 0 or ke[j - 1].get('sp') or ke[j - 1].get('img') or ke[j-1]['p'] != l['p']
        next_sp = j + 1 >= len(ke) or ke[j + 1].get('sp') or ke[j + 1].get('img') or ke[j+1]['p'] != l['p']
        if t in SUBS and l['x'] < 60 and l['t'].strip() != 'REMARKS' and prev_sp and (next_sp or t == 'Related Key Set Photographs'):
            sc = t; subs.setdefault(sc, []); continue
        if sc: subs[sc].append(l)
        elif 'f' in l: problems['ke_orphan'] += 1; print('ORPHAN', E.get('ks'), l['t'][:90])
    # related photographs
    rel = []
    rl = [l for l in subs.get('Related Key Set Photographs', [])]
    cols = collections.defaultdict(list)
    for l in rl:
        if l.get('sp'): continue
        cols[(round(l['x'] / 20))].append(l)
    for col in cols.values():
        col.sort(key=lambda l: (l['p'], l['y']))
        item = None; img_y = None
        for l in col:
            if l.get('img'):
                item = None; img_y = l['y']; continue
            m = re.match(r'^Key Set Number (\d+)', l['t'].strip())
            if m:
                item = {'ks': int(m.group(1)), 'note': [], '_p': l['p'], '_y': img_y if img_y is not None else l['y'], '_x': l['x']}
                rel.append(item)
            elif item is not None:
                if l['t'].strip() in SUBS: item = None; problems['rel_sub_leak'] += 1; continue
                item['note'].append(l['t'].strip())
    rel.sort(key=lambda r: (r['_p'], round(r['_y'] / 25), r['_x']))
    E['related'] = []
    extra_remarks = []
    for r in rel:
        note = ' '.join(r['note'])
        if note.startswith('REMARKS '):
            extra_remarks.append(note[8:]); note = ''
        E['related'].append({'ks': r['ks'], 'note': note})
    for name, key in [('Remarks', 'remarks'), ('Note', 'note'), ('Other Collections', 'other_collections'),
                      ('Stieglitz Collections', 'stieglitz_collections'),
                      ('Lifetime Exhibitions', 'lifetime_exhibitions'),
                      ('Lifetime Publications', 'lifetime_publications')]:
        if name in subs:
            ps = paras(subs[name], split_re=YEAR_ITEM if 'Lifetime' in name else None)
            if key == 'remarks' or key == 'note':
                E[key] = ps
            else:
                # first paragraph is the standard intro sentence
                E[key] = {'intro': ps[0] if ps else '', 'items': ps[1:]}
    if extra_remarks: E['remarks'] = extra_remarks + E.get('remarks', [])
    E['inscription'] = paras(secs.get('INSCRIPTION', []), gap=18)
    E['provenance'] = paras(secs.get('PROVENANCE', []))
    E['exhibitions'] = paras(secs.get('EXHIBITION HISTORY', []), gap=18)
    # bibliography: year at x 55, text at x 90
    bib = []
    for l in secs.get('BIBLIOGRAPHY', []):
        if l.get('sp') or l.get('img'): continue
        if l['x'] < 60 and re.match(r'^\d{4}', l['t'].strip()):
            bib.append({'year': l['t'].strip(), 'lines': []})
        elif bib:
            bib[-1]['lines'].append(rich(l))
        else:
            problems['bib_orphan'] += 1
    E['bibliography'] = [{'year': b['year'], 'text': join(b['lines'])} for b in bib]
    entries.append(E)

json.dump({'biography': bio, 'entries': entries}, open(sys.argv[2], 'w'), ensure_ascii=False)
print(len(entries), 'entries', dict(problems))
