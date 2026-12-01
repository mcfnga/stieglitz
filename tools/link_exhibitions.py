"""Link the "Lifetime exhibitions" lines of Key Set entries to exhibition records.

Resolves ambiguous year-and-city references by catalogue number, re-checks rule-based matches,
then attaches Key Set numbers to the works in each checklist and builds key_set_photographs.
Re-running it on the published data set reproduces it exactly."""
import json, re, collections


def nums_of(work):
    if work['catalogue_number_range']:
        a, b = work['catalogue_number_range']; return {str(n) for n in range(a, b + 1)}
    return {work['catalogue_number']} if work['catalogue_number'] else set()

def cat_index(ex):
    idx = {}
    for w in ex['works_exhibited']:
        for n in nums_of(w): idx.setdefault(n, w)
    return idx

def expand(nums):
    out = []
    for n in nums:
        m = re.fullmatch(r'(\d+)\s*[–-]\s*(\d+)', n)
        out += [str(i) for i in range(int(m.group(1)), int(m.group(2)) + 1)] if m else [n]
    return out

def norm(t): return re.sub(r'[^a-z0-9]', '', re.sub(r'<[^>]+>', '', t or '').lower())


def link(D, items):
    """D: exhibition data set (dict); items: Key Set items by number. Modifies D in place and returns it."""
    global E
    E = {e['id']: e for e in D['exhibitions']}
    refs = D['key_set_references']
    for e in D['exhibitions']:          # start from clean links so the step can be re-run
        for w in e['works_exhibited']: w['key_set_numbers'] = []
    # 1) resolve ambiguous refs by catalogue number (+ title check)
    by_city = collections.defaultdict(list)
    for e in D['exhibitions']: by_city[(e['year'], e['place'].lower())].append(e)
    res = collections.Counter()
    for r in refs:
        if r['match_method'] != 'unresolved': continue
        cands = by_city.get((int(r['year']), r['place_text'].split(',')[0].strip().lower()), [])
        if not r['catalogue_numbers']: res['no_catno'] += 1; continue
        hits = []
        for c in cands:
            ci = cat_index(c)
            ws = [ci.get(n) for n in expand(r['catalogue_numbers'])]
            if all(ws):
                t_ok = (not r['title_as_listed']) or any(norm(r['title_as_listed'].split(',')[0])[:12] in norm(w['raw_html']) for w in ws)
                hits.append((c['id'], t_ok))
        good = [h for h, ok in hits if ok]
        pick = good if len(good) == 1 else ([h for h, _ in hits] if len(hits) == 1 else [])
        if len(pick) == 1:
            r['exhibition_id'] = pick[0]; r['match_method'] = 'label_and_catalogue_number'; res['resolved'] += 1
        else: res[f'still_ambiguous_{len(hits)}'] += 1

    # 1b) verify qualifier/rule matches by catalogue number; reassign if another same-city exhibition fits
    for r in refs:
        if r['match_method'] not in ('label_and_qualifier', 'manual_rule') or not r['catalogue_numbers']: continue
        ns = expand(r['catalogue_numbers'])
        cur = cat_index(E[r['exhibition_id']])
        if cur and all(n in cur for n in ns): continue
        cands = by_city.get((int(r['year']), r['place_text'].split(',')[0].strip().lower()), [])
        fits = [c['id'] for c in cands if c['works_exhibited'] and all(n in cat_index(c) for n in ns)]
        if len(fits) == 1 and fits[0] != r['exhibition_id']:
            r['match_note'] = f"Reassigned from {r['exhibition_id']}: catalogue number(s) {', '.join(r['catalogue_numbers'])} found only in {fits[0]}"
            r['exhibition_id'] = fits[0]; r['match_method'] = 'label_and_catalogue_number'; res['reassigned'] += 1
        elif cur: res['qualifier_unverified'] += 1

    # 2) check every resolved ref's catalogue numbers exist in its exhibition
    chk = collections.Counter()
    for r in refs:
        if not r['exhibition_id'] or not r['catalogue_numbers']: continue
        ci = cat_index(E[r['exhibition_id']])
        chk['found' if all(n in ci for n in expand(r['catalogue_numbers'])) else ('no_checklist' if not ci else 'missing')] += 1

    # 3) attach key set numbers to works, build key_set_photographs
    for e in D['exhibitions']:
        ci = cat_index(e); ks = collections.OrderedDict()
        for r in sorted((r for r in refs if r['exhibition_id'] == e['id']), key=lambda r: r['key_set_number']):
            k = r['key_set_number']; matched = []
            for n in expand(r['catalogue_numbers']):
                w = ci.get(n)
                if w is not None:
                    if k not in w['key_set_numbers']: w['key_set_numbers'].append(k)
                    matched.append(w['catalogue_number'])
            ent = ks.setdefault(k, {'key_set_number': k, 'makers': [m[0] for m in items[k]['mk']], 'title': items[k]['t'],
                  'date': items[k]['d'], 'medium': items[k]['m'], 'matches_work_numbers': [], 'certainty': r['certainty'],
                  'source': 'key_set_entry'})
            for m in matched:
                if m not in ent['matches_work_numbers']: ent['matches_work_numbers'].append(m)
        e['key_set_photographs'] = list(ks.values())
    print('resolution:', dict(res)); print('catalogue check:', dict(chk))
    print(collections.Counter(r['match_method'] for r in refs))
    OLD = {'1909-dresden': [82,118,208,212,224,225,266,269,273,277,284,291,296],
           '1904-washington': [224,257,266,269,273,277,287], '1897-toronto': [114,201]}
    for k, v in OLD.items():
        got = [p['key_set_number'] for p in E[k]['key_set_photographs']]
        print(k, 'old site:', v, '| rebuilt:', got, '| same' if got == v else '| DIFF')
    print('exhibitions with >=1 KS photo:', sum(1 for e in D['exhibitions'] if e['key_set_photographs']))

    return D
