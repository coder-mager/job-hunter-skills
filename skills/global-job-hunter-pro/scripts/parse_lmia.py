import re, glob, json, os

# Parse LMIA.ca (and similar token-sequential) job detail pages saved as j_*.html
# Usage: curl each posting to j_<slug>.html in one dir, then run this script.
# Output: lmia_final.json — one record per job.

os.chdir(os.environ.get('TMPDIR', '.'))
out = []

def toks(path):
    h = open(path, encoding='utf-8', errors='ignore').read()
    h = re.sub(r'<script.*?</script>', '', h, flags=re.S)
    h = re.sub(r'<style.*?</style>', '', h, flags=re.S)
    t = re.sub(r'<[^>]+>', '\n', h)
    t = t.replace('&amp;', '&').replace('&#39;', "'").replace('&nbsp;', ' ')
    return [x.strip() for x in t.split('\n') if x.strip()]

def after(tk, key, n=1):
    for i, x in enumerate(tk):
        if x == key:
            return [y for y in tk[i + 1:i + 1 + n]]
    return []

PAY = re.compile(r'^\$[\d,\.]+')

for f in sorted(glob.glob('j_*.html')):
    raw = open(f, encoding='utf-8', errors='ignore').read()
    tk = toks(f)
    rec = {'file': f, 'title': '', 'company': '', 'pay': '', 'mode': '', 'loc': '',
           'pub': '', 'ends': '', 'edu': '', 'exp': '', 'lang': '', 'jobbank': '', 'lmia': '',
           'who': ''}
    for i, x in enumerate(tk):
        if x == 'hiring' and i > 0:
            rec['company'] = tk[i - 1]
            rec['title'] = tk[i + 1].replace(' with LMIA', '')
            for y in tk[i + 1:i + 12]:
                if PAY.match(y):
                    rec['pay'] = y
                if y in ('Hybrid', 'Remote', 'On site', 'Field-based') and not rec['mode']:
                    rec['mode'] = y
            break
    # hero copy is often absent from the token stream -> fall back to the title tag
    if not rec['company'] or not rec['title']:
        m = re.search(r'<title>(.*?)</title>', raw, flags=re.S)
        if m:
            mt = re.match(r'(.*?) at (.*?) \(LMIA Job\)', m.group(1).strip())
            if mt:
                rec['title'] = rec['title'] or mt.group(1).strip()
                rec['company'] = rec['company'] or mt.group(2).strip()
    # eligibility block decides whether overseas applicants may apply at all
    for i, x in enumerate(tk):
        if x.startswith('The employer accepts applications from'):
            rec['who'] = ' | '.join(tk[i:i + 8])
            break
    rec['loc'] = ', '.join(after(tk, 'Location', 2)).replace(' ,', ',')
    rec['pub'] = ' '.join(after(tk, 'Published on', 3))
    rec['ends'] = ' '.join(after(tk, 'Applications ends', 3))
    rec['edu'] = ' '.join(after(tk, 'Education', 1))
    rec['exp'] = ' '.join(after(tk, 'Experience', 1))
    rec['lang'] = ' '.join(after(tk, 'Languages', 1))
    rec['lmia'] = ' '.join(after(tk, 'LMIA Status:', 1))
    m = re.search(r'https://www\.jobbank\.gc\.ca/jobsearch/jobposting/\d+', ' '.join(tk))
    rec['jobbank'] = m.group(0) if m else ''
    out.append(rec)

json.dump(out, open('lmia_final.json', 'w'), indent=1, ensure_ascii=False)
for r in out:
    abroad = 'without a valid Canadian work permit' in r['who']
    closed = 'closed' in r['ends'].lower()
    print(('OPEN-ABROAD' if abroad and not closed else ('closed' if closed else 'CA-only')),
          '|', r['ends'], '|', r['title'], '|', r['company'], '|', r['loc'], '|', r['pay'], '|', r['lmia'])
