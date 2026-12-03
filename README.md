# Alfred Stieglitz Key Set — interactive edition

A static website that combines two National Gallery of Art online publications:

- **Alfred Stieglitz Key Set** by Sarah Greenough (NGA Online Editions, 2019): all 1,642 photographs with their full catalogue entries, and her four-part essay “The Key Set”
- **Alfred Stieglitz Lifetime Exhibitions** by Janet Blyberg (originally published 2002): 180 exhibitions of Stieglitz’s work held during his lifetime, 1888–1944

Photographs and exhibitions are linked both ways. Each photograph page lists the lifetime exhibitions it appeared in, and each exhibition page shows its checklist with the matching Key Set prints.

This is an independent edition and is not published by the National Gallery of Art.

## Features

- **Homepage:** featured photographs, browsing by subject, an exhibitions-per-year timeline, and the most-exhibited prints
- **Photographs:** full-text search, plus filters for subject, date made, medium, lifetime exhibition and what an entry includes; grid and list views
- **Menu:** Photographs · Essays ▾ · Practices ▾ · Exhibitions · People · About ▾ (Forewords, Notes to the Reader, Credits and Acknowledgments, Authors, About this edition)
- **Practices and Processes:** introduction, chronology, and pages on Autochromes, Carbon Prints, Gelatin Silver Prints, Lantern Slides, Palladium Prints, Platinum Prints, and Silver-Platinum Prints; each “View all” link opens the photograph browser filtered by that process
- **Authors:** biographies of the eight authors, each with a list of their contributions; every byline links to its author’s section
- **Career Overview** (Mark Levitch, six periods), **Portfolios and Other Published Photographs** (Julia Thompson), **Practices and Processes** with its introduction (Sarah Greenough) and the **Chronology of Stieglitz’s Processes and Techniques** (Julia Thompson), **People in the Key Set**, **Forewords**, and **Credits and Acknowledgments**
- **In-page navigation** on longer pages: a sticky “On this page” panel with section tracking, an A–Z bar and name finder on People, and decade and year navigation on the Chronology
- **Person filter:** each of the 103 people links to the Key Set photographs they appear in, using the people keywords in NGA’s open data; photograph pages list the people pictured
- **Essays:** the four parts of “The Key Set” with linked notes, figures from NGA’s image service, Key Set numbers linked to photograph pages, and full-text search across the essays
- **A page for each photograph:** catalogue data, related prints, remarks, collections, linked lifetime exhibitions, provenance and bibliography, and a link to `nga.gov/accession/<accession number>`
- **Exhibitions:** a decade and year index with search and filters
- **A page for each exhibition:** venue, organizer, dates, works exhibited (with matching Key Set prints), installation-photograph notes and reviews
- **Biography and About pages**
- **Readable without JavaScript:** every page except the photograph browser is plain HTML (see below)
- Keyboard shortcuts: `/` to search, ← → for the previous or next item

## Structure

```
index.html                 homepage and photograph browser (the homepage is also pre-rendered into it)
assets/app.js              the photograph browser and search; also renders the static pages at build time
assets/page.js             small enhancements for the static pages (menus, filters, section highlight)
assets/styles.css          styles for every page (light and dark mode)
assets/figures/            all images not served by the NGA IIIF service (figures and technical images)
photographs/<n>/           a page for each photograph (generated)
photographs/index.html     a list of all 1,642 photographs (generated)
essays/, essays/<part>/    the essays index and the four parts of the essay (generated)
pages/<id>/                career overview, practices, people, portfolios, forewords, notes, credits, authors (generated)
exhibitions/, exhibitions/<id>/   the exhibition history and a page per exhibition (generated)
biography/, about/         (generated)
sitemap.xml                every page, for search engines (generated)
data/keyset.js             Key Set catalogue data (window.KEYSET, generated)
data/exhibitions.js        exhibition data (window.EXHIBITIONS, generated)
data/essays.js             essay text, figures and notes (window.ESSAYS, generated)
data/pages.js              other essays and pages (window.PAGES) and people → photographs (window.PEOPLE), generated
data/source/               the full exhibition data set (JSON) and its JSON Schema
downloads/                 the original 2019 publication as a PDF (also the source of the catalogue data)
sources/                   everything else the data is built from (see below)
tools/                     the build scripts and the link checker
tests/                     automated tests
.github/workflows/         checks that run on GitHub (see below)
.nojekyll                  tells GitHub Pages to serve files as-is
```

The data is loaded with `<script>` tags rather than `fetch()`, so the photograph browser also works when you open `index.html` straight from your disk.

## How the site is built

Only the photograph browser and search run as an app (`index.html#browse`). Every other page is a plain HTML file:
the essays, the other pages, the exhibitions, the biography, the About page and a page per photograph. These pages:

- can be read with JavaScript turned off, and load quickly (they do not download the 3 MB catalogue data);
- have their own addresses, so search engines can index them and shared links show a proper preview (`<title>`, description, canonical URL, Open Graph image); `sitemap.xml` lists them all once the site is opened to search engines (see below);
- load `assets/page.js` (about 6 KB) for the extras that need a script: menu behaviour, the "On this page" highlight, the People name finder, and the exhibition search and filters. Without it those two filters are hidden and everything else works.

The essay, page, exhibition, biography and About pages are rendered by the app's own code in a headless browser at build time (`tools/prerender.py`), so they always match the app's layout. The photograph pages are written by `tools/photo_pages.py` and also carry schema.org data. The homepage is written into `index.html` the same way, for readers and search engines without JavaScript; with JavaScript the app takes over.

Links between pages are ordinary links (`essays/1884-1901/#f-6`). Old in-app links still work: `index.html#essay-1884-1901--f-6`, `#ks-264`, `#page-people`, `#ex-1921-new-york` and so on are redirected to the matching page. The browser accepts searches and filters in its address: `index.html?q=steerage`, `?subject=Clouds`, `?medium=Autochrome`, `?person=Bly, George`, `?exhibition=1921-new-york`, `?sort=exh`; and `?essayq=…` searches the essays and texts.

## Rebuilding the data

All generated files can be rebuilt from the sources in this repository:

```
pip install -r tools/requirements.txt
python3 -m playwright install chromium   # for the static step and the browser tests
python3 tools/build.py            # rebuild everything (about 20 seconds)
python3 tools/build.py --check    # rebuild into a temporary folder and compare with the committed files
```

| Step | Reads | Writes |
|---|---|---|
| catalogue | `downloads/alfred-stieglitz-key-set-2019.pdf` | `.build/catalogue.json` (not committed) |
| exhibitions | `sources/exhibition-pages/`, `data/source/stieglitz-lifetime-exhibitions.json` | the same data set, `data/exhibitions.js` |
| keyset | catalogue, `sources/nga-opendata/`, exhibition links | `data/keyset.js` |
| essays | `sources/edition/essays/`, `sources/local-figures.csv` | `data/essays.js` |
| pages | `sources/edition/more*/`, `sources/local-figures.csv` | `data/pages.js` |
| photos | the data files, `index.html` | `photographs/` |
| static | the data files, `assets/app.js`, `index.html` | `essays/`, `pages/`, `exhibitions/`, `biography/`, `about/`, the homepage in `index.html`, `sitemap.xml` |

What is in `sources/`:

- `edition/` and `exhibition-pages/`: the saved pages of the 2019 online edition and of the current nga.gov exhibition pages, gzipped. These were saved once (from the Internet Archive and nga.gov in November 2026) and are kept so the data can be rebuilt; they are not re-downloaded.
- `nga-opendata/`: the rows of [NGA's open data](https://github.com/NationalGalleryOfArt/opendata) that the site uses (Key Set objects, their image records and keywords, and the NGA objects the essays link to). `SOURCE.md` records the commit they came from.
- `local-figures.csv`: which essay figures use an image from `assets/figures/`, matched by the start of the caption.

The exhibition data set (`data/source/stieglitz-lifetime-exhibitions.json`) is both an input and an output: its list of exhibitions and the matching of Key Set lines to exhibitions (including the rules for ambiguous cases) were compiled when the site was first built and are recorded in the file. The build re-reads every saved exhibition page and re-links the Key Set prints, and reproduces the file exactly.

**After changing `assets/app.js` or `index.html`'s menu,** run `python3 tools/build.py --only photos --only static` so the static pages pick up the change.

**To correct text or data,** change the source (or, for exhibition records, the data set), run `python3 tools/build.py`, check the result in a browser, and commit the source and generated files together. Editing a generated file directly works until the next rebuild, which will undo it; `build.py --check` and the CI check will flag the difference.

**To refresh NGA's open data** (new keywords, image records or corrections), run `python3 tools/fetch_nga_opendata.py`, then `python3 tools/build.py`, and review the changes (`git diff --stat`) before committing. Subjects, people and images can all change.

## Tests and checks

```
python3 -m pytest tests                    # all tests (browser tests need: python3 -m playwright install chromium)
python3 -m pytest tests/test_data.py       # data and static-page checks only (no browser, under a second)
python3 tools/check_links.py               # NGA images and nga.gov pages are still there (needs internet)
```

- `tests/test_data.py` checks the data for consistency: every photograph has an image ID; links between photographs, exhibitions, people and figures point at things that exist; every static page exists and every relative link on them resolves.
- `tests/test_site.py` opens the site in Chromium (with NGA's images replaced by a placeholder) and checks the homepage, browsing and filtering, the "Show more" count, search, address filters, essay search, that old `#` links redirect to the right page, the static pages and their filters, jumping to figures on phone and desktop widths, and that the pages work with JavaScript turned off.
- `tests/test_data.py` also follows every link and `#anchor` on every generated page.
- `tests/test_accessibility.py` runs axe-core (WCAG 2.2 A and AA rules) on 15 kinds of page in light and dark mode, and checks reflow at 320 px, visible and unobscured keyboard focus, and announced result counts. See [ACCESSIBILITY.md](ACCESSIBILITY.md) for the full review and what still needs checking by hand.

On GitHub, `.github/workflows/ci.yml` runs `build.py --check` and all tests on every push and pull request, and `.github/workflows/links.yml` runs `check_links.py` on the 1st of every month (all images, every exhibition page, and a sample of 40 photograph pages on nga.gov). In practice nga.gov refuses requests from GitHub's servers (HTTP 403), so on GitHub only the image check is meaningful; run it from your own computer to check the nga.gov links. A failed run shows in the repository's Actions tab.

## Search engines

While the edition is experimental, every page carries `<meta name="robots" content="noindex, nofollow">`, no
`sitemap.xml` is published, and `vercel.json` also sends an `X-Robots-Tag: noindex` header (which covers the PDF).
To open the site to search engines once it is approved: set `INDEXABLE = True` in `tools/shell.py`, remove the robots
tag from `index.html` and the header from `vercel.json`, then run `python3 tools/build.py`.

## Deploy elsewhere

The site is plain static files and needs no build on the server; deploy the repository root as-is.
`vercel.json` tells Vercel exactly that (framework preset "Other", no install or build command, serve the root folder),
because Vercel otherwise sees the Python build tools and tries to run the site as a Python app.
`.vercelignore` leaves the build tools, sources and tests out of the upload.
Canonical links (and `sitemap.xml`, when published) use `https://mcfnga.github.io/stieglitz/`; to make another address the main one,
rebuild with `KEYSET_SITE_URL=https://your.domain/ python3 tools/build.py`.

## Run locally

Serve the folder with `python3 -m http.server`, then visit http://localhost:8000. (Opening `index.html` straight from your disk works for the photograph browser, but links to folders such as `essays/` then show a file listing instead of the page.)

## Publish with GitHub Pages

1. Push this folder to a GitHub repository (see below).
2. In the repository, go to **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**, then branch `main` and folder `/ (root)`.
4. The site appears at `https://<user>.github.io/<repository>/` after a minute or two.

## Sources and caveats

- **Catalogue text:** extracted from the PDF of the 2019 Key Set online edition. NGA may have revised entries since.
- **Exhibition records:** transcribed from the exhibition pages on nga.gov as saved in November 2026. The list of exhibitions comes from the index page as captured by the Internet Archive on September 29, 2024.
- **Links between exhibitions and Key Set prints:** rebuilt from the “Lifetime exhibitions” lines in the Key Set entries, because the current nga.gov exhibition pages no longer list the prints.
  - Lines are matched by year and city. Where several exhibitions share a year and city, they are matched by catalogue number.
  - 1,000 of 1,002 lines are linked. 45 of those links rest on stated rules (for example, “R.P.S.” is taken to mean the Royal Photographic Society’s annual exhibition). Each rule is recorded in `data/source/stieglitz-lifetime-exhibitions.json`.
- **Other pages:** transcribed from the online edition’s pages as captured by the Internet Archive in 2024–2025. Four process pages listed on NGA’s Practices and Processes menu are not yet included: Gum Bichromate Prints, Mounting, Photogravures, and Treated by Steichen. Technical images on the process pages (details and spectra) are NGA’s own and are stored in `assets/figures/`. Author biographies are as published in 2019.
- **Essays:** transcribed from the essay pages of the online edition as captured by the Internet Archive in 2024. Figures of works in NGA’s collection are shown from its image service.
- **Images:** every image that does not come from the NGA IIIF image service is stored in this repository, in `assets/figures/`: figures of works in other collections, book and journal illustrations, and NGA technical images, all taken from the image files of the 2019 online edition. Their credit and copyright lines are in each caption.
- **Images:** served by the NGA IIIF image service and matched by accession number using [NGA open data](https://github.com/NationalGalleryOfArt/opendata). In that data set these images are **not** flagged as open access, so check NGA’s terms before any public or commercial use.
- **Subjects:** the twelve subjects of the 2019 online edition’s “Browse by subject” page, assigned from the keywords (and, for Europe, the place executed) in NGA’s open data. Animals combines the keywords Horses, Goat, Dog, Birds, Cattle, Sheep and Horse races. Where a Key Set print is part of a multi-part NGA record (for example 1949.3.148.a), the parent record’s keywords are used.

Text © National Gallery of Art, Washington.
