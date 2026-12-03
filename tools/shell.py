"""The page frame shared by every static page: NGA ribbon, site header, footer and <head> tags."""
import html, os, re

SITE_URL = os.environ.get('KEYSET_SITE_URL', 'https://mcfnga.github.io/stieglitz/')
# Search engines: False while the edition is experimental. Every page then carries <meta name="robots"
# content="noindex, nofollow"> and no sitemap.xml is written. Set True (and remove the same tag from
# index.html) only once the edition is approved for public discovery.
INDEXABLE = False
ROBOTS = '' if INDEXABLE else '<meta name="robots" content="noindex, nofollow">\n'
esc = lambda s: html.escape(str(s if s is not None else ''), quote=True)
STATIC_DIRS = ['essays', 'pages', 'exhibitions', 'biography', 'about', 'photographs']


def ribbon(index_html, up):
    """The notice banner from index.html."""
    return re.search(r'<div class="nga-ribbon"[^>]*>.*?</div></div>', index_html, re.S).group(0)


def fix_links(s, up):
    """Rewrite index.html's header/footer links for a page `up` levels below the root."""
    s = re.sub(r'(href|src|action)="(?!#|/|[a-zA-Z][a-zA-Z0-9+.-]*:)([^"]*)"', lambda m: f'{m.group(1)}="{up}{m.group(2)}"', s)
    return s.replace('href="#home"', f'href="{up}index.html"').replace('href="#browse"', f'href="{up}index.html#browse"')


def search_form(header, up):
    """The header search box becomes a plain form: the interactive site reads ?q= and opens the results."""
    header = re.sub(r'<label class="search" id="searchbox">(.*?)<input id="q" type="search"(.*?)</label>',
                    lambda m: f'<form class="search" id="searchbox" action="{up}index.html" method="get" role="search" aria-label="Search the Key Set">'
                              f'<label class="sr" for="q">Search the Key Set</label>'
                              + m.group(1).replace('<span class="sr">Search the Key Set</span>', '')
                              + f'<input id="q" name="q" type="search"{re.sub(r" value=\"[^\"]*\"", "", m.group(2))}</form>', header, flags=re.S)
    return header.replace('<kbd>/</kbd>', '')


def header_footer(index_html, up):
    header = re.search(r'<header class="top">.*?</header>', index_html, re.S).group(0)
    footer = re.search(r'<footer>.*?</footer>', index_html, re.S).group(0)
    return search_form(fix_links(header, up), up), fix_links(footer, up)


def page(title, desc, path, body, ribbon_html, header, footer, up, image=None, extra_head='', main_attrs='id="app" tabindex="-1"'):
    canonical = SITE_URL + path
    og = ['<meta property="og:type" content="website">', '<meta property="og:site_name" content="Alfred Stieglitz Key Set">',
          f'<meta property="og:title" content="{esc(title)}">', f'<meta property="og:description" content="{esc(desc)}">',
          f'<meta property="og:url" content="{esc(canonical)}">']
    if image:
        og += [f'<meta property="og:image" content="{esc(image)}">', '<meta name="twitter:card" content="summary_large_image">']
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{ROBOTS}<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
{chr(10).join(og)}
<link rel="stylesheet" href="{up}assets/styles.css">
{extra_head}</head>
<body class="static">
<a class="skip" href="#app">Skip to content</a>
{ribbon_html}
{header}
<main {main_attrs}>
{body}
</main>
{footer}
<script src="{up}assets/page.js" defer></script>
</body>
</html>
'''


def write_sitemap(out_root):
    path = os.path.join(out_root, 'sitemap.xml')
    if not INDEXABLE:
        if os.path.exists(path): os.remove(path)
        return 0
    urls = [SITE_URL]
    for d in STATIC_DIRS:
        base = os.path.join(out_root, d)
        for dirpath, _, files in sorted(os.walk(base)):
            if 'index.html' in files:
                rel = os.path.relpath(dirpath, out_root).replace(os.sep, '/')
                urls.append(SITE_URL + rel + '/')
    key = lambda u: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', u)]
    urls = [urls[0]] + sorted(set(urls[1:]), key=key)
    with open(os.path.join(out_root, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
    return len(urls)
