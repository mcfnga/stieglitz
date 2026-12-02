# Accessibility review (WCAG 2.2, levels A and AA)

Reviewed 2 December 2026, against the site as built at that date. This is a review by automated tools and scripted
browser checks, not a formal audit: it has not been tested with real screen readers, voice control or by disabled users.

## How it was checked

- **axe-core 4.14** (Deque) on 21 kinds of page (homepage, photograph browser, essay search, photograph pages and list,
  essays, practices and process pages, People, Chronology, Authors, Forewords, Portfolios, exhibitions list and pages,
  Biography, About), in light and dark mode, at desktop (1280 px) and phone (390 px) widths, with the WCAG 2.0, 2.1 and
  2.2 A and AA rules.
- **Scripted checks** for criteria axe cannot test: keyboard focus visibility and whether the sticky header covers
  focused items (2.4.7, 2.4.11), reflow at 320 px (1.4.10), text spacing (1.4.12), contrast of field and button
  boundaries and of the focus ring (1.4.11), page titles (2.4.2), toggle-button states (4.1.2), status messages (4.1.3),
  form labels, dragging controls (2.5.7), and the skip link (2.4.1).

These checks now run on every push (`tests/test_accessibility.py`).

## Found and fixed

| Criterion | Problem | Fix |
|---|---|---|
| 1.4.1 Use of Color (A) | Links in running text were told apart from the text by colour alone (blue, no underline); in grey text the colour difference was only 1.03:1 | Links in paragraphs, lists, captions, notes and the footer are underlined |
| 2.4.7 Focus Visible (AA) | The search fields showed no focus indicator (the outline was removed from the field) | The field's box shows a 2 px focus ring |
| 1.4.11 Non-text Contrast (AA) | The borders of the search fields and drop-down lists were 1.3:1 against the page | Darker borders: 3.6:1 (light mode) and 4.3:1 (dark mode) |
| 2.5.8 Target Size (Minimum) (AA) | The 59 bars of the homepage exhibitions chart were separate links about 18 px wide | The chart is one link to the exhibitions list, which has its own year-by-year navigation |
| 4.1.2 Name, Role, Value (A) | Grid/List and the exhibition filters (All, With a checklist …) did not expose which was selected | `aria-pressed` on these toggle buttons |
| 4.1.3 Status Messages (AA) | Result counts changed silently when searching or filtering | Counts are announced through a polite live region (photographs, exhibitions, essay search, People finder) |
| 2.4.2 Page Titled (A) | Two exhibition pages had the same title (two 1893 lantern-slide exhibitions in New York) | Exhibitions that share a title add their distinguishing description |
| Best practice (landmarks) | The NGA ribbon sat outside any landmark; the essays page had two unnamed search landmarks | The ribbon is a named navigation landmark; each search form has a name |
| 2.4.1 / 2.4.11 | The skip link could appear off-screen when reached from further down a page | It is fixed to the top of the window when focused |

After the fixes axe reports **no violations** on any page in any of the four modes.

## Passed (selected)

- 1.4.3 Contrast (Minimum): all text, light and dark mode.
- 1.4.10 Reflow: no horizontal scrolling at 320 px on any page checked.
- 1.4.12 Text Spacing: no text is cut off with increased line, letter, word and paragraph spacing (photograph titles in
  the browser grid are shortened to two lines by design; the full title is on each photograph's page).
- 2.1.1 Keyboard: every control is a native link, button, field, list or disclosure (`<details>`); menus close with Escape.
- 2.4.11 Focus Not Obscured (Minimum): no focused item is hidden under the sticky header, tabbing forwards or backwards,
  on phone or desktop widths.
- 2.5.7 Dragging Movements: no dragging is required anywhere.
- 3.1.1 Language of Page, 1.3.1 headings and landmarks, form labels, image alternatives present on every image.
- 2.3 / 2.2: no flashing or auto-playing motion; the brief highlight when jumping to a note is turned off for people who
  ask their system for reduced motion.
- 3.2.6 Consistent Help, 3.3.7 Redundant Entry, 3.3.8 Accessible Authentication: not applicable (no help mechanism,
  multi-step forms or sign-in).

## Needs human review

- **Screen readers and voice control.** Test the photograph browser, menus and essay notes with VoiceOver (macOS, iOS)
  and NVDA or JAWS (Windows), and with voice control.
- **Text alternatives (1.1.1).** Photographs use NGA's image descriptions. The 34 figures from other collections and
  the 5 technical images use their caption as the alternative text, which a screen reader then hears twice (image and
  caption). Short descriptions written for these images would be better.
- **The downloadable PDF is not tagged** for accessibility. The website is the accessible version of the same content;
  say so next to the download link, or provide a tagged PDF.
- **Images of works on NGA's servers** depend on NGA's service; if it is unavailable, the alternative text is shown instead.
- **Button borders** are light (1.3:1), but every button is identified by its text, which 1.4.11 accepts.
