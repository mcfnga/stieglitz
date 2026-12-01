"""Write a static HTML page for every Key Set photograph, an index of all photographs, and sitemap.xml.

The pages need no JavaScript: search engines, link previews, screen readers and browsers with scripts
turned off all get the full catalogue entry. They share the interactive site's header, styles and footer
(taken from index.html when the build runs) and link back into it for searching and filtering.

  photographs/<Key Set number>/index.html     e.g. photographs/264/
  photographs/index.html                      every photograph, by Key Set number
"""
import html, json, os, re, shutil, sys
from urllib.parse import quote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, DATA, read_js

SITE_URL = os.environ.get('KEYSET_SITE_URL', 'https://mcfnga.github.io/stieglitz/')
UP = '../../'                                   # from photographs/<n>/ to the site root
esc = lambda s: html.escape(str(s if s is not None else ''), quote=True)
strip = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).strip()
IIIF = lambda id, s: f'https://api.nga.gov/iiif/{id}/full/!{s},{s}/0/default.jpg'
NGA_URL = lambda acc: 'https://nga.gov/accession/' + acc.replace(' ', '%20')


def shell(index_html, up):
    """Ribbon, header and footer from index.html, with in-site links pointing at the interactive site."""
    ribbon = re.search(r'<div class="nga-ribbon">.*?</div></div>', index_html, re.S).group(0)
    # Use the logo file rather than the inline SVG: it is the same picture and keeps 1,642 pages ~12 KB smaller each
    ribbon = re.sub(r'<svg class="nga-logo".*?</svg>', f'<img class="nga-logo" src="{up}assets/nga-logo-white.svg" alt="National Gallery of Art" width="149" height="14">', ribbon, flags=re.S)
    header = re.search(r'<header class="top">.*?</header>', index_html, re.S).group(0)
    footer = re.search(r'<footer>.*?</footer>', index_html, re.S).group(0)
    fix = lambda s: s.replace('href="#', f'href="{up}index.html#')
    header = fix(header)
    # The search box becomes a plain form: the interactive site reads ?q= and opens the results
    header = re.sub(r'<label class="search" id="searchbox">(.*?)<input id="q" type="search"(.*?)</label>',
                    lambda m: f'<form class="search" id="searchbox" action="{up}index.html" method="get" role="search">'
                              f'<label class="sr" for="q">Search the Key Set</label>'
                              + m.group(1).replace('<span class="sr">Search the Key Set</span>', '')
                              + f'<input id="q" name="q" type="search"{m.group(2)}</form>', header, flags=re.S)
    header = header.replace('<kbd>/</kbd>', '')
    return ribbon, header, fix(footer)


def page(title, desc, canonical, body, ribbon, header, footer, up, image=None, extra_head=''):
    og = [f'<meta property="og:type" content="website">', f'<meta property="og:site_name" content="Alfred Stieglitz Key Set">',
          f'<meta property="og:title" content="{esc(title)}">', f'<meta property="og:description" content="{esc(desc)}">',
          f'<meta property="og:url" content="{esc(canonical)}">']
    if image:
        og += [f'<meta property="og:image" content="{esc(image)}">', '<meta name="twitter:card" content="summary_large_image">']
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
{chr(10).join(og)}
<link rel="stylesheet" href="{up}assets/styles.css">
{extra_head}</head>
<body class="static">
<a class="skip" href="#main">Skip to content</a>
{ribbon}
{header}
<main id="main" tabindex="-1">
{body}
</main>
{footer}
</body>
</html>
'''


def build(out_root):
    K = read_js(os.path.join(out_root, 'data', 'keyset.js'), 'KEYSET') if os.path.exists(os.path.join(out_root, 'data', 'keyset.js')) \
        else read_js(os.path.join(DATA, 'keyset.js'), 'KEYSET')
    E = read_js(os.path.join(DATA, 'exhibitions.js'), 'EXHIBITIONS')
    PEOPLE = read_js(os.path.join(DATA, 'pages.js'), 'PEOPLE')
    if os.path.exists(os.path.join(out_root, 'data', 'pages.js')):
        PEOPLE = read_js(os.path.join(out_root, 'data', 'pages.js'), 'PEOPLE')
    index_html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    items = K['items']; BY = {o['ks']: o for o in items}
    EXBY = {e['id']: e for e in E['exhibitions']}
    pp = {}
    for name, ks in PEOPLE.items():
        for k in ks: pp.setdefault(k, []).append(name)
    label = lambda n: ' '.join(reversed(re.split(r',\s*', n, 1))) if ',' in n else n

    def link_ks(h):
        """Link Key Set numbers mentioned in catalogue text, as the interactive site does."""
        def nums(m):
            return m.group(1) + re.sub(r'\d{1,4}', lambda n: f'<a href="../{int(n.group(0))}/">{n.group(0)}</a>'
                                       if int(n.group(0)) in BY else n.group(0), m.group(2))
        return re.sub(r'(Key Set (?:numbers?|nos?\.)\s+)((?:\d{1,4}(?:\s*[–-]\s*\d{1,4})?(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or)\s+)?)+)', nums, h)

    def paras(arr): return ''.join(f'<p>{link_ks(p)}</p>' for p in arr)

    def list_sec(id, title, v, links=None):
        if not v: return ''
        lis = []
        for n, i in enumerate(v[1]):
            exid = links[n] if links and n < len(links) else None
            lis.append(f'<li><a href="{UP}index.html#ex-{esc(exid)}">{link_ks(i)}</a></li>' if exid in EXBY else f'<li>{link_ks(i)}</li>')
        intro = f'<p class="intro">{v[0]}</p>' if v[0] else ''
        return f'<section class="sec" id="s-{id}"><h2>{title}</h2>{intro}<ul>{"".join(lis)}</ul></section>'

    ribbon, header, footer = shell(index_html, UP)
    dest = os.path.join(out_root, 'photographs')
    if os.path.isdir(dest): shutil.rmtree(dest)
    for i, o in enumerate(items):
        prev, nxt = (items[i - 1] if i else None), (items[i + 1] if i + 1 < len(items) else None)
        people = pp.get(o['ks'], [])
        exs = list(dict.fromkeys(x for x in (o.get('lex') or []) if x))
        facts = [('Medium', esc(o['m']))]
        for d in o['dim']:
            k = d.find(':'); facts.append((esc(d[:k][:1].upper() + d[1:k]), esc(d[k + 1:].strip())))
        facts += [('Credit', esc(o['cr'])), ('Accession', esc(o['acc']))]
        if o.get('est'): facts.append(('Stieglitz Estate no.', esc(o['est'])))
        facts.append(('Key Set no.', o['ks']))
        if people:
            facts.append(('People pictured', ', '.join(f'<a href="{UP}index.html?person={quote(n)}#browse">{esc(label(n))}</a>' for n in people)))
        if exs: facts.append(('Lifetime exhibitions', f'<a href="#s-le">{len(exs)}</a>'))
        rel = ''
        if o['rel']:
            cards = []
            for k, note in o['rel']:
                r = BY.get(k)
                if not r: continue
                cards.append(f'<div><a class="card" href="../{k}/"><div class="thumb"><img loading="lazy" src="{IIIF(r["img"], 300)}" alt="{esc(r["alt"] or r["t"])}"></div>'
                             f'<div class="meta"><div class="k">Key Set {k}</div><div class="t">{esc(r["t"])}</div><div class="k">{esc(r["d"])}</div></div></a>'
                             + (f'<div class="note">{esc(note)}</div>' if note else '') + '</div>')
            rel = f'<section class="sec" id="s-rel"><h2>Related Key Set photographs</h2><div class="rel">{"".join(cards)}</div></section>'
        secs = [
            ('rel', 'Related', rel),
            ('rem', 'Remarks', f'<section class="sec" id="s-rem"><h2>Remarks</h2>{paras(o["rem"])}</section>' if o.get('rem') else ''),
            ('note', 'Note', f'<section class="sec" id="s-note"><h2>Note</h2>{paras(o["note"])}</section>' if o.get('note') else ''),
            ('sc', 'Stieglitz collections', list_sec('sc', 'Stieglitz collections', o.get('sc'))),
            ('oc', 'Other collections', list_sec('oc', 'Other collections', o.get('oc'))),
            ('le', 'Lifetime exhibitions', list_sec('le', 'Lifetime exhibitions', o.get('le'), o.get('lex'))),
            ('lp', 'Lifetime publications', list_sec('lp', 'Lifetime publications', o.get('lp'))),
            ('ins', 'Inscription', f'<section class="sec" id="s-ins"><h2>Inscription</h2>{paras(o["ins"])}</section>' if o.get('ins') else ''),
            ('prov', 'Provenance', f'<section class="sec" id="s-prov"><h2>Provenance</h2>{paras(o["prov"])}</section>' if o.get('prov') else ''),
            ('exh', 'Exhibition history', f'<section class="sec" id="s-exh"><h2>Exhibition history</h2>{paras(o["exh"])}</section>' if o.get('exh') else ''),
            ('bib', 'Bibliography', '<section class="sec" id="s-bib"><h2>Bibliography</h2><div class="bib">'
             + ''.join(f'<div>{esc(y)}</div><div>{t}</div>' for y, t in o['bib']) + '</div></section>' if o['bib'] else ''),
        ]
        secs = [s for s in secs if s[2]]
        jump = ('<nav class="jump" aria-label="Sections">' + ''.join(f'<a href="#s-{id}">{l}</a>' for id, l, _ in secs) + '</nav>') if len(secs) > 2 else ''
        makers = '<br>'.join(esc(n) + (f'<span>{esc(nat)}</span>' if nat else '') for n, nat in o['mk'])
        tags = ''.join(f'<a class="chip" href="{UP}index.html?subject={quote(g)}#browse">{esc(g)}</a>' for g in o['g'])
        body = f'''<div class="onav">
  <a class="btn" href="../">← All photographs</a>
  <span class="pos">Key Set {o["ks"]} of {len(items):,}</span>
  <span class="pn">{f'<a class="btn" rel="prev" href="../{prev["ks"]}/">‹ {prev["ks"]}</a>' if prev else ''}{f'<a class="btn" rel="next" href="../{nxt["ks"]}/">{nxt["ks"]} ›</a>' if nxt else ''}</span>
</div>
<article class="obj">
  <figure class="plate"><a href="{IIIF(o["img"], 2400)}"><img src="{IIIF(o["img"], 1200)}" srcset="{IIIF(o["img"], 800)} 800w, {IIIF(o["img"], 1200)} 1200w, {IIIF(o["img"], 1800)} 1800w" sizes="(max-width:900px) 92vw, 55vw" width="{o["w"] or ""}" height="{o["h"] or ""}" alt="{esc(o["alt"] or o["t"])}"></a></figure>
  <div class="tomb">
    <div class="mk">{makers}</div>
    <h1>{esc(o["t"])}</h1>
    <div class="date">{esc(o["d"])}</div>
    <dl class="facts">{"".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)}</dl>
    <a class="ext" href="{NGA_URL(o["acc"])}">View {esc(o["acc"])} on nga.gov ↗</a>
    <p class="interactive"><a href="{UP}index.html#ks-{o["ks"]}">Open in the interactive catalogue</a></p>
    <div class="tags">{tags}</div>
    {jump}
    {"".join(s[2] for s in secs)}
  </div>
</article>'''
        maker = o['mk'][0][0] if o['mk'] else 'Alfred Stieglitz'
        title = f'{o["t"]}, {o["d"]} (Key Set {o["ks"]}) · Alfred Stieglitz Key Set'
        desc = f'{maker}, {o["t"]}, {o["d"]}, {o["m"]}. National Gallery of Art, {o["cr"]}, {o["acc"]}. Key Set number {o["ks"]}.'
        url = f'{SITE_URL}photographs/{o["ks"]}/'
        ld = {'@context': 'https://schema.org', '@type': 'Photograph', 'name': strip(o['t']), 'dateCreated': o['d'],
              'creator': [{'@type': 'Person', 'name': n} for n, _ in o['mk']], 'artMedium': o['m'],
              'identifier': o['acc'], 'url': url, 'image': IIIF(o['img'], 1200),
              'isPartOf': {'@type': 'Collection', 'name': 'Alfred Stieglitz Key Set', 'url': SITE_URL},
              'holdingArchive': {'@type': 'Museum', 'name': 'National Gallery of Art', 'url': 'https://www.nga.gov/'},
              'sameAs': NGA_URL(o['acc'])}
        extra = ('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>\n')
        if prev: extra += f'<link rel="prev" href="../{prev["ks"]}/">\n'
        if nxt: extra += f'<link rel="next" href="../{nxt["ks"]}/">\n'
        path = os.path.join(dest, str(o['ks']), 'index.html')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(page(title, desc, url, body, ribbon, header, footer, UP, image=IIIF(o['img'], 1200), extra_head=extra))

    # Index of all photographs
    r1, h1, f1 = shell(index_html, '../')
    rows = ''.join(f'<li><a href="{o["ks"]}/"><span class="n">{o["ks"]}</span> {esc(o["t"])}</a> <span class="d">{esc(o["d"])}</span></li>' for o in items)
    body = f'''<div class="pg static-index"><h1>All {len(items):,} photographs in the Key Set</h1>
<p class="lead">Each photograph has its own page with the full catalogue entry. To search and filter the photographs, use the <a href="../index.html#browse">interactive catalogue</a>.</p>
<ol class="allphotos">{rows}</ol></div>'''
    with open(os.path.join(dest, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page('All photographs · Alfred Stieglitz Key Set', f'All {len(items):,} photographs in the Alfred Stieglitz Key Set at the National Gallery of Art, each with its catalogue entry.',
                     SITE_URL + 'photographs/', body, r1, h1, f1, '../'))

    # sitemap.xml and robots.txt
    urls = [SITE_URL, SITE_URL + 'photographs/'] + [f'{SITE_URL}photographs/{o["ks"]}/' for o in items]
    with open(os.path.join(out_root, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    print(f'  {len(items)} photograph pages, photographs/index.html, sitemap.xml ({len(urls)} URLs)')


if __name__ == '__main__':
    build(os.environ.get('KEYSET_OUT') or ROOT)
