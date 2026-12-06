"""Refreshes assets/practice-{dark,light}.svg with live LeetCode totals.

Standard library only, so it runs in GitHub Actions without fonts or packages.
Glyph outlines come from scripts/glyphs.json (generated from Fraunces and IBM Plex Mono).
If LeetCode cannot be reached, the last known numbers in scripts/leetcode.json are kept.
"""
import json, os, sys, datetime, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
USER = 'harivignesh2k3'
GL = json.load(open(os.path.join(HERE, 'glyphs.json')))
STATE = os.path.join(HERE, 'leetcode.json')


def fetch():
    q = {'query': 'query($u:String!){matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}}',
         'variables': {'u': USER}}
    req = urllib.request.Request('https://leetcode.com/graphql', data=json.dumps(q).encode(),
                                 headers={'Content-Type': 'application/json', 'Referer': 'https://leetcode.com',
                                          'User-Agent': 'Mozilla/5.0 (profile-readme-updater)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    n = {x['difficulty']: x['count'] for x in d['data']['matchedUser']['submitStatsGlobal']['acSubmissionNum']}
    return {'all': n['All'], 'easy': n['Easy'], 'medium': n['Medium'], 'hard': n['Hard']}


def text(font, s, size, x, y, fill, anchor='start', track=0.0):
    f = GL[font]; sc = size / f['upem']
    w = sum(f['glyphs'][ch][0] * sc for ch in s) + track * (len(s) - 1)
    if anchor == 'end':
        x -= w
    out, cx = [], 0.0
    for ch in s:
        adv, d = f['glyphs'][ch]
        if d:
            out.append(f'<path transform="translate({cx / sc:.0f} 0)" d="{d}"/>')
        cx += adv * sc + track
    return f'<g fill="{fill}" transform="translate({x:.1f} {y}) scale({sc:.5f} {-sc:.5f})">{"".join(out)}</g>'


def render(theme, s, date):
    c = json.load(open(os.path.join(HERE, f'theme-{theme}.json')))
    t = open(os.path.join(HERE, f'practice-{theme}.template.svg')).read()
    total = f"{s['all']:,}"
    bar, x, W = [], 42.0, 440.0
    for key, col in [('hard', 'ver'), ('medium', 'saf'), ('easy', 'teal')]:
        w = max(W * s[key] / max(s['all'], 1), 6 if s[key] else 0)
        bar.append(f'<rect x="{x:.1f}" y="214" width="{w:.1f}" height="14" fill="{c[col]}"/>')
        x += w
    bar = f'<g class="bar"><clipPath id="bc"><rect x="42" y="214" width="{W}" height="14" rx="7"/></clipPath><g clip-path="url(#bc)">{"".join(bar)}</g></g>'
    counts = ''.join(text('monoM', str(s[k]), 20, 42 + i * 150, 292, c['text']) for i, k in enumerate(['hard', 'medium', 'easy']))
    label = (f"LeetCode {USER}: {s['all']} problems solved ({s['hard']} hard, {s['medium']} medium, {s['easy']} easy). "
             f"Teaching: 50+ sessions delivered to 3,000+ students and faculty.")
    return (t.replace('{{TOTAL}}', text('disp', total, 92, 38, 152, c['text'], track=-1))
             .replace('{{BAR}}', bar).replace('{{COUNTS}}', counts)
             .replace('{{DATE}}', text('mono', f'updated {date}', 12, 958, 300, c['dim'], 'end', 1.2))
             .replace('LEETCODE_LABEL', label))


def main():
    try:
        s = fetch()
        old = json.load(open(STATE)) if os.path.exists(STATE) else {}
        if all(old.get(k) == s[k] for k in ('all', 'easy', 'medium', 'hard')):
            s['date'] = old['date']  # unchanged: keep the date of the last real change
        else:
            s['date'] = datetime.date.today().isoformat()
        json.dump(s, open(STATE, 'w'), indent=1)
    except Exception as e:  # keep the last known numbers
        print('LeetCode fetch failed, keeping last values:', e, file=sys.stderr)
        s = json.load(open(STATE))
    for th in ('dark', 'light'):
        open(os.path.join(ROOT, 'assets', f'practice-{th}.svg'), 'w').write(render(th, s, s['date']))
    print('practice card:', s)


if __name__ == '__main__':
    main()
