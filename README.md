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
- **A page for each photograph:** catalogue data, related prints, remarks, collections, linked lifetime exhibitions, provenance and bibliography, and a link to `nga.gov/accession/<accession number>`; each also has a static page that works without JavaScript (see below)
- **Exhibitions:** a decade and year index with search and filters
- **A page for each exhibition:** venue, organizer, dates, works exhibited (with matching Key Set prints), installation-photograph notes and reviews
- **Biography and About pages**
- Keyboard shortcuts: `/` to search, ← → for the previous or next item

## Structure

```
index.html                 the interactive site (one page; JavaScript, no build step, no dependencies)
assets/app.js              the interactive site's code
assets/styles.css          styles for every page (light and dark mode)
assets/figures/            all images not served by the NGA IIIF service (figures and technical images)
assets/nga-logo-white.svg  NGA logo used in the ribbon on the static pages
photographs/<n>/           a static page for each photograph (generated; works without JavaScript)
photographs/index.html     a static list of all 1,642 photographs (generated)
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

The data is loaded with `<script>` tags rather than `fetch()`, so the interactive site also works when you open `index.html` straight from your disk.

## Static pages

Every photograph has its own page at `photographs/<Key Set number>/`, for example
[photographs/264/](https://mcfnga.github.io/stieglitz/photographs/264/). These pages are plain HTML: they show the full
catalogue entry without JavaScript, can be indexed by search engines, give link previews when shared, and carry
structured data (schema.org `Photograph`). They share the interactive site's header, styles and footer and link into it
for searching and filtering. The interactive site accepts the same filters in its address, for example
`index.html?subject=Clouds`, `?medium=Autochrome`, `?person=Bly, George` or `?q=steerage`.

## Rebuilding the data

All generated files can be rebuilt from the sources in this repository:

```
pip install -r tools/requirements.txt
python3 tools/build.py            # rebuild everything (about 10 seconds)
python3 tools/build.py --check    # rebuild into a temporary folder and compare with the committed files
```

| Step | Reads | Writes |
|---|---|---|
| catalogue | `downloads/alfred-stieglitz-key-set-2019.pdf` | `.build/catalogue.json` (not committed) |
| exhibitions | `sources/exhibition-pages/`, `data/source/stieglitz-lifetime-exhibitions.json` | the same data set, `data/exhibitions.js` |
| keyset | catalogue, `sources/nga-opendata/`, exhibition links | `data/keyset.js` |
| essays | `sources/edition/essays/`, `sources/local-figures.csv` | `data/essays.js` |
| pages | `sources/edition/more*/`, `sources/local-figures.csv` | `data/pages.js` |
| photos | the data files, `index.html` | `photographs/`, `sitemap.xml` |

What is in `sources/`:

- `edition/` and `exhibition-pages/`: the saved pages of the 2019 online edition and of the current nga.gov exhibition pages, gzipped. These were saved once (from the Internet Archive and nga.gov in November 2026) and are kept so the data can be rebuilt; they are not re-downloaded.
- `nga-opendata/`: the rows of [NGA's open data](https://github.com/NationalGalleryOfArt/opendata) that the site uses (Key Set objects, their image records and keywords, and the NGA objects the essays link to). `SOURCE.md` records the commit they came from.
- `local-figures.csv`: which essay figures use an image from `assets/figures/`, matched by the start of the caption.

The exhibition data set (`data/source/stieglitz-lifetime-exhibitions.json`) is both an input and an output: its list of exhibitions and the matching of Key Set lines to exhibitions (including the rules for ambiguous cases) were compiled when the site was first built and are recorded in the file. The build re-reads every saved exhibition page and re-links the Key Set prints, and reproduces the file exactly.

**To correct text or data,** change the source (or, for exhibition records, the data set), run `python3 tools/build.py`, check the result in a browser, and commit the source and generated files together. Editing a generated file directly works until the next rebuild, which will undo it; `build.py --check` and the CI check will flag the difference.

**To refresh NGA's open data** (new keywords, image records or corrections), run `python3 tools/fetch_nga_opendata.py`, then `python3 tools/build.py`, and review the changes (`git diff --stat`) before committing. Subjects, people and images can all change.

## Tests and checks

```
python3 -m pytest tests                    # all tests (browser tests need: python3 -m playwright install chromium)
python3 -m pytest tests/test_data.py       # data and static-page checks only (no browser, under a second)
python3 tools/check_links.py               # NGA images and nga.gov pages are still there (needs internet)
```

- `tests/test_data.py` checks the data for consistency: every photograph has an image ID; links between photographs, exhibitions, people and figures point at things that exist; every static page exists and every relative link on them resolves.
- `tests/test_site.py` opens the site in Chromium (with NGA's images replaced by a placeholder) and checks the homepage, browsing and filtering, the "Show more" count, search, address filters, photograph pages, jumping to figures on phone and desktop widths, that every essay and page renders, and that the static pages work with JavaScript turned off.

On GitHub, `.github/workflows/ci.yml` runs `build.py --check` and all tests on every push and pull request, and `.github/workflows/links.yml` runs `check_links.py` on the 1st of every month (all images, every exhibition page, and a sample of 40 photograph pages on nga.gov). In practice nga.gov refuses requests from GitHub's servers (HTTP 403), so on GitHub only the image check is meaningful; run it from your own computer to check the nga.gov links. A failed run shows in the repository's Actions tab.

## Run locally

Open `index.html` in a browser. Or serve the folder with `python3 -m http.server`, then visit http://localhost:8000.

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
