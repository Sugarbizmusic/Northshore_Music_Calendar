"""Build Route 1 Live's static, search-friendly pages and calendar feeds from shows.json and promos.json.

Run from anywhere: python3 scripts/pages.py  (scripts/build.py runs it after every scan).
Writes, and fully replaces on each run:
  regions/<slug>/  towns/<slug>/  venues/<slug>/  bands/<slug>/   one page each
  regions/ towns/ venues/ bands/ calendars/                         directory pages
  cal/all.ics, cal/regions/<slug>.ics, cal/venues/<slug>.ics, cal/bands/<slug>.ics
  sitemap.xml
Adds to data/pages.json, the list of pages ever published; pages with no upcoming shows are kept.
Nothing here reads the network, and it never edits shows.json or promos.json.
"""
import json, os, re, html, shutil, hashlib, datetime, zoneinfo, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://route1live.sugarbizmusic.com'
TZ = zoneinfo.ZoneInfo('America/New_York')
NOW = datetime.datetime.now(datetime.timezone.utc)
TODAY = NOW.astimezone(TZ).date()
STAMP = None  # set from the scan date below, so feeds only change when the shows do

REGIONS = [  # data label, page slug, label shown, state, css class, longer name for titles
    ('Metro North', 'metro-north', 'Metro North', 'MA', 'mn', 'Metro North and the North Shore'),
    ('Boston', 'boston', 'Boston', 'MA', 'bos', 'Boston, Cambridge and Somerville'),
    ('Metro South', 'metro-south', 'Metro South', 'MA', 'ms', 'Metro South and the South Shore'),
    ('MetroWest', 'metro-west', 'Metro West', 'MA', 'mw', 'Metro West and Worcester'),
    ('NH', 'south-nh', 'South NH', 'NH', 'nh', 'southern New Hampshire'),
    ('Maine', 'south-me', 'South ME', 'ME', 'me', 'southern Maine'),
]
RG = {r[0]: r for r in REGIONS}
GENERATED = ['regions', 'towns', 'venues', 'bands', 'calendars', 'cal']
STATIC_PAGES = [('privacy.html', 'yearly', '0.2'), ('submit.html', 'monthly', '0.4'), ('promote.html', 'monthly', '0.4')]

esc = lambda s: html.escape(str(s or ''), quote=True)
def slug(s):
    s = re.sub(r'[^a-z0-9]+', '-', str(s).lower().replace('&', ' and ')).strip('-')
    return s or 'x'
def calslug(s):  # the calendar page's own hash slug (index.html: slug())
    return re.sub(r'[^a-z0-9]+', '-', str(s).lower())
def tkey(t):
    m = re.match(r'(\d+):(\d+)\s*(AM|PM)', t or '', re.I)
    return (int(m.group(1)) % 12 + (12 if m.group(3).upper() == 'PM' else 0)) * 60 + int(m.group(2)) if m else 9999
def end_key(t):
    m = re.search(r'[–-]\s*(\d+:\d+\s*(?:AM|PM))', t or '', re.I)
    return tkey(m.group(1)) if m else None
def pdate(d): return datetime.date.fromisoformat(d)
def dlabel(d): x = pdate(d); return f"{x:%A}, {x:%B} {x.day}"
def short(d): x = pdate(d); return f"{x:%a} {x:%b} {x.day}"

# ---------- data ----------
D = json.load(open(os.path.join(ROOT, 'shows.json')))
UPDATED = D.get('updated') or TODAY.isoformat()
STAMP = UPDATED.replace('-', '') + 'T000000Z'
rows = [r for r in D['rows'] if r[0] >= TODAY.isoformat()]
try:
    PROMOS = [p for p in json.load(open(os.path.join(ROOT, 'promos.json'))) if isinstance(p, dict) and p.get('id') and p.get('date', '') >= TODAY.isoformat() and p.get('title') and p.get('venue')]
except Exception:
    PROMOS = []

VSTOP = set('the brewing brewery company co bar lounge restaurant pub tavern music hall club and grill taproom cafe'.split())
VNICK = {'nbpt': 'newburyport'}
norm = lambda s: re.sub(r'[^a-z0-9]+', ' ', str(s or '').lower().replace('&', ' and ')).strip()
vkey = lambda s: ' '.join(VNICK.get(w, w) for w in norm(s).split() if VNICK.get(w, w) not in VSTOP)
def vsame(a, b):
    a, b = vkey(a), vkey(b)
    return bool(a and b and (a == b or a in b or b in a))

def price_txt(p):
    pr = str(p.get('price') or '').strip(); t = p.get('tixtype') or ('free' if re.search('free', pr, re.I) else 'online' if p.get('tix') else 'door' if pr else 'none')
    if t == 'free': return 'Free'
    if t == 'door': return f'{pr} at the door' if pr else 'Tickets at the door'
    return pr

shows = []  # dicts
for r in rows:
    shows.append(dict(date=r[0], time=r[1], venue=r[2], town=r[3], region=r[4], title=r[5], price=r[6], url=r[7] or r[9], venue_url=r[9], band=r[10], band_url=r[11] if len(r) > 12 and r[12] != 'search' else '', promo=None))
for p in PROMOS:
    town = p.get('town', '')
    canon = next((s['venue'] for s in shows if (not town or norm(s['town']) == norm(town)) and vsame(s['venue'], p['venue'])), p['venue'])
    reg = p.get('region', '')
    reg = {'Metro West': 'MetroWest', 'South NH': 'NH', 'South ME': 'Maine'}.get(reg, reg)
    b = norm(p.get('band') or '')
    shows = [s for s in shows if not (s['date'] == p['date'] and s['venue'] == canon and ((len(b) >= 4 and b in norm(s['title'] + ' ' + s['band'])) or (tkey(s['time']) != 9999 and tkey(s['time']) == tkey(p.get('time')))))]
    tm = p.get('time', '') + (f"–{p['end']}" if p.get('end') else '')
    vurl = next((s['venue_url'] for s in shows if s['venue'] == canon), p.get('vsite') or '')
    shows.append(dict(date=p['date'], time=tm, venue=canon, town=town, region=reg, title=p['title'], price=price_txt(p), url=f"/#promo-{p['id']}", venue_url=vurl, band=p.get('band') or p['title'], band_url=p.get('social') or '', promo=p))
shows = [s for s in shows if s['region'] in RG]
shows.sort(key=lambda s: (s['date'], tkey(s['time']), s['venue']))

# acts: split multi-band bills; skip generic event names
GENERIC = re.compile(r'\b(night|series|open mic|jam|session|sessions|showcase|singalong|sing-along|party|brunch|residency|trivia|karaoke|tribute night|presents|festival|fest|christmas|holiday|new year|nye|eve|benefit|celebration|anniversary|tour|live music|guests?|tba|tbd|various artists|dj|mondays|tuesdays|wednesdays|thursdays|fridays|saturdays|sundays|late show|early show|free show|matinee|sold out)\b', re.I)
def acts(s):
    names = [s['band']] if s['promo'] else [a.strip(' "“”') for a in re.split(r'\s+/\s+|\s*\|\s*', s['band'])]
    out = []
    for a in names:
        if 2 <= len(a) <= 40 and not GENERIC.search(a) and not a.isdigit() and '"' not in a:
            out.append(a)
    return out

def uniq_slugs(names):
    m, used = {}, set()
    for n in sorted(names, key=lambda x: (x.lower(), x)):
        b = slug(n); s = b; i = 2
        while s in used: s = f'{b}-{i}'; i += 1
        used.add(s); m[n] = s
    return m

VEN = collections.OrderedDict()
for s in shows: VEN.setdefault(s['venue'], s)
VSL = uniq_slugs(VEN)
TOWNS = {}
for s in shows: TOWNS.setdefault(s['town'], s['region'])
TSL = uniq_slugs(TOWNS)
ACT = collections.defaultdict(list)
for s in shows:
    s['acts'] = acts(s)
    for a in s['acts']: ACT[a].append(s)
# one page per act name, case-insensitive
ACTK = {}
for a in sorted(ACT, key=lambda x: (-len(ACT[x]), x)):
    ACTK.setdefault(a.lower(), a)
BANDS = {ACTK[k]: [] for k in ACTK}
for a, ss in ACT.items():
    BANDS[ACTK[a.lower()]].extend(ss)
for b in BANDS: BANDS[b].sort(key=lambda s: (s['date'], tkey(s['time'])))
BSL = uniq_slugs(BANDS)
band_of = lambda a: ACTK.get(a.lower())

state = lambda reg: RG[reg][3]
place = lambda s: f"{s['town']}, {state(s['region'])}" if s['town'] else state(s['region'])

# ---------- weekend ----------
wd = TODAY.weekday()
FRI = TODAY + datetime.timedelta(days=(4 - wd) % 7) if wd < 4 else TODAY - datetime.timedelta(days=wd - 4)
SUN = FRI + datetime.timedelta(days=2)
WK_LABEL = f"{FRI:%a} {FRI:%b} {FRI.day} to {SUN:%a} {SUN:%b} {SUN.day}"
in_weekend = lambda s: max(FRI, TODAY).isoformat() <= s['date'] <= SUN.isoformat()

# ---------- schema.org ----------
def ld_start(d, t):
    k = tkey(t)
    if k == 9999: return d
    dt = datetime.datetime.combine(pdate(d), datetime.time(k // 60, k % 60), TZ)
    return dt.isoformat()
def event_ld(s):
    e = {"@type": "MusicEvent", "name": s['title'], "startDate": ld_start(s['date'], s['time']),
         "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
         "location": {"@type": "Place", "name": s['venue'], "url": f"{SITE}/venues/{VSL[s['venue']]}/",
                      "address": {"@type": "PostalAddress", "addressLocality": s['town'], "addressRegion": state(s['region']), "addressCountry": "US"}},
         "performer": [{"@type": "MusicGroup", "name": a, "url": f"{SITE}/bands/{BSL[band_of(a)]}/"} for a in s['acts']] or {"@type": "PerformingGroup", "name": s['band']},
         "url": SITE + s['url'] if s['url'].startswith('/') else s['url'] or f"{SITE}/venues/{VSL[s['venue']]}/"}
    ek = end_key(s['time'])
    if ek is not None and tkey(s['time']) != 9999:
        e['endDate'] = datetime.datetime.combine(pdate(s['date']), datetime.time(ek // 60, ek % 60), TZ).isoformat()
    m = re.search(r'\$\s?(\d+(?:\.\d{2})?)', s['price'] or '')
    if re.search(r'\bfree\b', s['price'] or '', re.I) or m:
        e['offers'] = {"@type": "Offer", "price": m.group(1) if m else "0", "priceCurrency": "USD", "availability": "https://schema.org/InStock", "url": e['url']}
    e['organizer'] = {"@type": "Organization", "name": s['venue'], "url": s['venue_url'] or e['location']['url']}
    e['description'] = f"{s['title']} at {s['venue']} in {place(s)}, {dlabel(s['date'])}."
    e['image'] = f"{SITE}/og-image.png"
    if s['promo']:
        if s['promo'].get('details'): e['description'] = str(s['promo']['details'])[:500]
        th = s['promo'].get('thumb') or ''
        if th: e['image'] = th if th.startswith('https://') else f"{SITE}/{th.lstrip('/')}"
    return e
def ld_block(objs):
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objs}, separators=(',', ':')).replace('</', '<\\/') + '</script>'
def crumbs(items):
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}
def itemlist(name, ss, cap=100):
    return {"@type": "ItemList", "name": name, "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": event_ld(s)} for i, s in enumerate(ss[:cap])]}

# ---------- html ----------
CSS = '/pages.css?v=2'
HIDE_PAST = "<script>{const t=new Date(),d=t.getFullYear()+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getDate()).padStart(2,'0');document.querySelectorAll('[data-d]').forEach(e=>{if(e.dataset.d<d)e.remove()});document.querySelectorAll('.day').forEach(g=>{if(!g.querySelector('.sh'))g.remove()})}</script>"

def page(path, title, desc, body, ld=None, crumbs_html='', hc=None):
    canon = f"{SITE}/{path}"
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Route 1 Live"><meta property="og:url" content="{canon}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/og-image.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32-v3.png">
<link rel="apple-touch-icon" href="/apple-touch-icon-v3.png">
<meta name="theme-color" content="#0b0b0c">
<script data-goatcounter="https://route1live.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Archivo:wght@400;600;700&family=Oswald:wght@500;600&family=Barlow:wght@300;400;500;600;700&display=swap">
<link rel="stylesheet" href="/site.css">
<link rel="stylesheet" href="{CSS}">
<script src="/site.js" defer></script>
{ld or ''}
</head>
<body>
<main class="pg"{f' style="--hc:var(--{hc})"' if hc else ''}>
{crumbs_html}
{body}
</main>
{HIDE_PAST}
</body>
</html>
'''

def crumb_html(items):
    parts = [f'<a href="{u}">{esc(n)}</a>' for n, u in items[:-1]] + [f'<span aria-current="page">{esc(items[-1][0])}</span>']
    return '<nav class="crumbs" aria-label="Breadcrumb">' + ' <span aria-hidden="true">›</span> '.join(parts) + '</nav>'

def row_html(s, show_venue=True, show_town=True, skip=None):
    cls = RG[s['region']][4]
    ext = not s['url'].startswith('/')
    link = f'<a href="{esc(s["url"])}"' + (' rel="noopener nofollow" target="_blank"' if ext else '') + f'>{esc(s["title"])}</a>' if s['url'] else esc(s['title'])
    meta = []
    if show_venue: meta.append(f'<a href="/venues/{VSL[s["venue"]]}/">{esc(s["venue"])}</a>' + (f', <a href="/towns/{TSL[s["town"]]}/">{esc(s["town"])}</a>' if show_town and s['town'] else ''))
    elif show_town and s['town']: meta.append(f'<a href="/towns/{TSL[s["town"]]}/">{esc(s["town"])}</a>')
    if s['price']: meta.append(esc(s['price']))
    sa = [a for a in s['acts'] if band_of(a) != skip]
    bl = [f'<a href="/bands/{BSL[band_of(a)]}/">{esc(a)}</a>' for a in sa]
    if skip and bl:
        meta.append('With ' + ', '.join(bl))
    elif bl and not (len(bl) == 1 and norm(s['acts'][0]) == norm(s['title'])):
        meta.append('Band page' + ('s' if len(bl) > 1 else '') + ': ' + ', '.join(bl))
    elif bl and not skip:
        meta.append(f'<a href="/bands/{BSL[band_of(sa[0])]}/">Band page</a>')
    tag = '<span class="tag">Sponsored</span> ' if s['promo'] else ''
    tm = f'<span class="tm">{esc(s["time"])}</span>' if s['time'] else ''
    return f'<li class="sh r-{cls}{" promo" if s["promo"] else ""}" data-d="{s["date"]}">{tm}<span class="ti">{tag}{link}</span><span class="mt">{" · ".join(meta)}</span></li>'

def list_html(ss, cap=400, **kw):
    out, cur = [], None
    for s in ss[:cap]:
        if s['date'] != cur:
            if cur: out.append('</ul></section>')
            cur = s['date']; out.append(f'<section class="day" data-d="{cur}"><h3>{dlabel(cur)}</h3><ul class="shows">')
        out.append(row_html(s, **kw))
    if cur: out.append('</ul></section>')
    more = f'<p class="more">Showing the next {cap} shows. <a href="/">See them all on the calendar</a>.</p>' if len(ss) > cap else ''
    return ''.join(out) + more if out else '<p class="none">No upcoming shows are listed right now. Check back after the next update.</p>'

def feed_box(kind, sl, name):
    u = f'{SITE}/cal/{kind}/{sl}.ics' if kind else f'{SITE}/cal/all.ics'
    wc = u.replace('https://', 'webcal://')
    g = 'https://calendar.google.com/calendar/r?cid=' + wc
    return f'''<div class="feed"><b>Add {esc(name)} to your calendar</b><p>New shows appear on their own after each update.</p><p><a class="btn" href="{wc}">Subscribe on iPhone or Mac</a> <a class="btn" href="{esc(g)}" target="_blank" rel="noopener">Add to Google Calendar</a></p><p class="url">Or copy this link into any calendar app: <code>{u}</code></p></div>'''

def one_region(ss):
    rs = {s['region'] for s in ss}
    return RG[rs.pop()][4] if len(rs) == 1 else None

def names_list(xs, n=3):
    xs = list(dict.fromkeys(xs))[:n]
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1] if xs else ''

def cal_link(kind, name):
    return f'<a class="cal" href="/#{kind}-{calslug(name)}">Open in the calendar</a>'

def write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w') as f: f.write(text)

# ---------- ics ----------
def ics_esc(s): return str(s or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')
def fold(line):
    b = line.encode('utf-8'); out = []
    while len(b) > 75:
        cut = 75 if not out else 74
        while cut > 0 and (b[cut] & 0xC0) == 0x80: cut -= 1
        out.append(b[:cut].decode('utf-8')); b = b[cut:]
    out.append(b.decode('utf-8'))
    return '\r\n '.join(out)
VTZ = ['BEGIN:VTIMEZONE', 'TZID:America/New_York', 'BEGIN:DAYLIGHT', 'TZOFFSETFROM:-0500', 'TZOFFSETTO:-0400', 'TZNAME:EDT', 'DTSTART:19700308T020000', 'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU', 'END:DAYLIGHT',
       'BEGIN:STANDARD', 'TZOFFSETFROM:-0400', 'TZOFFSETTO:-0500', 'TZNAME:EST', 'DTSTART:19701101T020000', 'RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU', 'END:STANDARD', 'END:VTIMEZONE']
def ics(name, desc, ss, page_url):
    L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Route 1 Live//Calendar//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
         f'X-WR-CALNAME:{ics_esc(name)}', f'X-WR-CALDESC:{ics_esc(desc)}', 'X-WR-TIMEZONE:America/New_York', 'REFRESH-INTERVAL;VALUE=DURATION:PT12H', 'X-PUBLISHED-TTL:PT12H', *VTZ]
    for s in ss:
        uid = hashlib.sha1(f"{s['date']}|{s['venue']}|{s['title']}|{tkey(s['time'])}".encode()).hexdigest()[:20] + '@route1live.sugarbizmusic.com'
        d = pdate(s['date']); k = tkey(s['time'])
        L += ['BEGIN:VEVENT', f'UID:{uid}', f'DTSTAMP:{STAMP}']
        if k == 9999:
            L += [f'DTSTART;VALUE=DATE:{d:%Y%m%d}', f'DTEND;VALUE=DATE:{d + datetime.timedelta(days=1):%Y%m%d}']
        else:
            st = datetime.datetime.combine(d, datetime.time(k // 60, k % 60))
            ek = end_key(s['time'])
            en = datetime.datetime.combine(d, datetime.time(ek // 60, ek % 60)) if ek is not None else st + datetime.timedelta(hours=3)
            if en <= st: en += datetime.timedelta(days=1)
            L += [f'DTSTART;TZID=America/New_York:{st:%Y%m%dT%H%M%S}', f'DTEND;TZID=America/New_York:{en:%Y%m%dT%H%M%S}']
        url = SITE + s['url'] if s['url'].startswith('/') else s['url']
        info = [x for x in [s['price'], f"Venue: {s['venue']}, {place(s)}", f"Details: {url}" if url else '', f"More shows: {SITE}/venues/{VSL[s['venue']]}/", 'Listed on Route 1 Live. Times and prices can change, so check with the venue before you go.'] if x]
        L += [f"SUMMARY:{ics_esc(s['title'])}", f"LOCATION:{ics_esc(s['venue'] + ', ' + place(s))}", f"DESCRIPTION:{ics_esc(chr(10).join(info))}"]
        if url: L.append(f'URL:{url}')
        L.append('END:VEVENT')
    L.append('END:VCALENDAR')
    return '\r\n'.join(fold(x) for x in L) + '\r\n'

# ---------- build ----------
for d in GENERATED:
    p = os.path.join(ROOT, d)
    if os.path.isdir(p): shutil.rmtree(p)

SM = []  # (path, changefreq, priority)
REG_SHOWS = {r[0]: [s for s in shows if s['region'] == r[0]] for r in REGIONS}
upd_line = f'<p class="upd">Updated {pdate(UPDATED):%B} {pdate(UPDATED).day}, {pdate(UPDATED).year}. Listings come from venue and band websites, checked weekly.</p>'

# regions
for reg, sl, lab, st, cls, longname in REGIONS:
    ss = REG_SHOWS[reg]
    towns = collections.Counter(s['town'] for s in ss)
    venues = collections.Counter(s['venue'] for s in ss)
    wk = [s for s in ss if in_weekend(s)]
    title = f'Live music in {lab} this week · Route 1 Live'
    desc = f'Live music in {longname} tonight, this weekend and beyond: {len(ss)} upcoming shows in {names_list([t for t, _ in towns.most_common()], 4)}. Updated weekly.'
    cr = [('Route 1 Live', '/'), ('Regions', '/regions/'), (lab, f'/regions/{sl}/')]
    body = f'''<h1 class="r-{cls}">Live music in {esc(lab)}</h1>
<p class="lede">Upcoming shows at clubs, breweries and bars across {esc(longname)}.</p>{upd_line}
<p class="acts"><a class="cal" href="/">Open the full calendar</a> · <a href="#feed">Add to your calendar</a></p>
{f'<h2>This weekend: {WK_LABEL}</h2>' + list_html(wk, cap=120) if wk else ''}
<h2>All upcoming shows</h2>{list_html(ss, cap=300)}
<h2>Towns</h2><ul class="chips">{''.join(f'<li><a href="/towns/{TSL[t]}/">{esc(t)} <small>{n}</small></a></li>' for t, n in sorted(towns.items()))}</ul>
<h2>Venues</h2><ul class="chips">{''.join(f'<li><a href="/venues/{VSL[v]}/">{esc(v)} <small>{n}</small></a></li>' for v, n in sorted(venues.items()))}</ul>
<div id="feed">{feed_box('regions', sl, lab + ' shows')}</div>'''
    ld = ld_block([crumbs(cr), itemlist(f'Live music in {lab}', ss)])
    write(f'regions/{sl}/index.html', page(f'regions/{sl}/', title, desc, body, ld, crumb_html(cr), hc=cls))
    write(f'cal/regions/{sl}.ics', ics(f'Route 1 Live: {lab}', f'Live music in {longname}, from Route 1 Live', ss, f'{SITE}/regions/{sl}/'))
    SM.append((f'regions/{sl}/', 'daily', '0.8'))

# towns
for t, reg in TOWNS.items():
    ss = [s for s in shows if s['town'] == t]
    lab, rsl, st = RG[reg][2], RG[reg][1], RG[reg][3]
    venues = collections.Counter(s['venue'] for s in ss)
    wk = [s for s in ss if in_weekend(s)]
    title = f'Live music in {t}, {st} this week · Route 1 Live'
    desc = f'Live music in {t}, {st} tonight, this weekend and beyond: {len(ss)} upcoming show{"s" if len(ss) != 1 else ""} at {names_list([v for v, _ in venues.most_common()], 3)}. Updated weekly.'
    cr = [('Route 1 Live', '/'), (lab, f'/regions/{rsl}/'), (t, f'/towns/{TSL[t]}/')]
    body = f'''<h1 class="r-{RG[reg][4]}">Live music in {esc(t)}, {st}</h1>
<p class="lede">Upcoming shows in {esc(t)} at {esc(names_list(list(venues), 6))}.</p>{upd_line}
<p class="acts">{cal_link('town', t)} · <a href="/regions/{rsl}/">More in {esc(lab)}</a></p>
{f'<h2>This weekend: {WK_LABEL}</h2>' + list_html(wk, cap=80, show_town=False) if wk else ''}
<h2>All upcoming shows in {esc(t)}</h2>{list_html(ss, cap=250, show_town=False)}
<h2>Venues in {esc(t)}</h2><ul class="chips">{''.join(f'<li><a href="/venues/{VSL[v]}/">{esc(v)} <small>{n}</small></a></li>' for v, n in sorted(venues.items()))}</ul>
{feed_box('regions', rsl, lab + ' shows')}'''
    ld = ld_block([crumbs(cr), itemlist(f'Live music in {t}, {st}', ss)])
    write(f'towns/{TSL[t]}/index.html', page(f'towns/{TSL[t]}/', title, desc, body, ld, crumb_html(cr), hc=RG[reg][4]))
    SM.append((f'towns/{TSL[t]}/', 'daily', '0.7'))

# venues
for v, first in VEN.items():
    ss = [s for s in shows if s['venue'] == v]
    reg = first['region']; lab, rsl, st, cls = RG[reg][2], RG[reg][1], RG[reg][3], RG[reg][4]
    t = first['town']; vurl = first['venue_url']
    acts_named = [s['acts'][0] for s in ss if s['acts']]
    title = f'{v}, {t} live music schedule · Route 1 Live'
    desc = f'Upcoming live music at {v} in {t}, {st}: {len(ss)} show{"s" if len(ss) != 1 else ""}' + (f' including {names_list(acts_named, 3)}' if acts_named else '') + '. Dates, times and prices, updated weekly.'
    cr = [('Route 1 Live', '/'), (lab, f'/regions/{rsl}/'), (t, f'/towns/{TSL[t]}/'), (v, f'/venues/{VSL[v]}/')]
    others = sorted({s['venue'] for s in shows if s['town'] == t and s['venue'] != v})
    body = f'''<h1 class="r-{cls}">{esc(v)}</h1>
<p class="lede">Live music at {esc(v)} in <a href="/towns/{TSL[t]}/">{esc(t)}, {st}</a>.</p>{upd_line}
<p class="acts">{cal_link('venue', v)}{f' · <a href="{esc(vurl)}" target="_blank" rel="noopener">Venue website</a>' if vurl else ''} · <a href="#feed">Add to your calendar</a></p>
<h2>Upcoming shows</h2>{list_html(ss, cap=250, show_venue=False, show_town=False)}
{f'<h2>Other venues in {esc(t)}</h2><ul class="chips">' + ''.join(f'<li><a href="/venues/{VSL[o]}/">{esc(o)}</a></li>' for o in others) + '</ul>' if others else ''}
<div id="feed">{feed_box('venues', VSL[v], v + ' shows')}</div>'''
    place_ld = {"@type": "MusicVenue", "name": v, "url": f"{SITE}/venues/{VSL[v]}/", "address": {"@type": "PostalAddress", "addressLocality": t, "addressRegion": st, "addressCountry": "US"}}
    if vurl: place_ld['sameAs'] = vurl
    ld = ld_block([crumbs(cr), place_ld, itemlist(f'Upcoming shows at {v}', ss)])
    write(f'venues/{VSL[v]}/index.html', page(f'venues/{VSL[v]}/', title, desc, body, ld, crumb_html(cr), hc=cls))
    write(f'cal/venues/{VSL[v]}.ics', ics(f'{v} on Route 1 Live', f'Upcoming live music at {v}, {t}', ss, f'{SITE}/venues/{VSL[v]}/'))
    SM.append((f'venues/{VSL[v]}/', 'daily', '0.7'))

# bands
for b, ss in BANDS.items():
    sl = BSL[b]
    burl = next((s['band_url'] for s in ss if s['band_url']), '')
    towns = list(dict.fromkeys(s['town'] for s in ss))
    nxt = ss[0]
    title = f'{b} tour dates and upcoming shows · Route 1 Live'
    desc = f'{b} live: {len(ss)} upcoming show{"s" if len(ss) != 1 else ""} in {names_list(towns, 3)}. Next: {short(nxt["date"])} at {nxt["venue"]}, {nxt["town"]}.'
    cr = [('Route 1 Live', '/'), ('Bands', '/bands/'), (b, f'/bands/{sl}/')]
    body = f'''<h1 class="r-{RG[nxt['region']][4]}">{esc(b)}</h1>
<p class="lede">Upcoming {esc(b)} shows in eastern Massachusetts, southern New Hampshire and southern Maine.</p>{upd_line}
<p class="acts">{cal_link('band', b)}{f' · <a href="{esc(burl)}" target="_blank" rel="noopener">Band social page</a>' if burl else ''} · <a href="#feed">Add to your calendar</a></p>
<h2>Upcoming shows</h2>{list_html(ss, cap=200, skip=b)}
<p class="note">Playing a show that isn't here? <a href="/submit.html">Send us your schedule</a>.</p>
<div id="feed">{feed_box('bands', sl, b + ' shows')}</div>'''
    ld_objs = [crumbs(cr), {"@type": "MusicGroup", "name": b, "url": f"{SITE}/bands/{sl}/", **({"sameAs": burl} if burl else {})}, itemlist(f'{b} upcoming shows', ss)]
    write(f'bands/{sl}/index.html', page(f'bands/{sl}/', title, desc, body, ld_block(ld_objs), crumb_html(cr), hc=one_region(ss)))
    write(f'cal/bands/{sl}.ics', ics(f'{b} on Route 1 Live', f'Upcoming {b} shows', ss, f'{SITE}/bands/{sl}/'))
    SM.append((f'bands/{sl}/', 'weekly', '0.5'))

write('cal/all.ics', ics('Route 1 Live: all shows', 'Live music across eastern Massachusetts, southern New Hampshire and southern Maine', shows, SITE + '/'))

# directories
def dir_page(path, title, desc, h1, lede, inner, cr):
    write(path + 'index.html', page(path, title, desc, f'<h1>{esc(h1)}</h1><p class="lede">{lede}</p>{upd_line}{inner}', ld_block([crumbs(cr)]), crumb_html(cr)))
    SM.append((path, 'weekly', '0.6'))

reg_html = ''.join(f'<li><a class="r-{c}" href="/regions/{sl}/">{esc(lab)} <small>{len(REG_SHOWS[reg])} shows</small></a></li>' for reg, sl, lab, st, c, _ in REGIONS)
dir_page('regions/', 'Live music by region · Route 1 Live', 'Live music calendars for Boston, Metro North, Metro South, Metro West, southern New Hampshire and southern Maine.',
         'Live music by region', 'Pick a region to see every upcoming show there.', f'<ul class="chips big">{reg_html}</ul>', [('Route 1 Live', '/'), ('Regions', '/regions/')])

tw = ''
for reg, sl, lab, st, c, _ in REGIONS:
    ts = sorted({s['town'] for s in REG_SHOWS[reg]})
    if ts: tw += f'<h2><a class="r-{c}" href="/regions/{sl}/">{esc(lab)}</a></h2><ul class="chips">' + ''.join(f'<li><a href="/towns/{TSL[t]}/">{esc(t)}, {st}</a></li>' for t in ts) + '</ul>'
dir_page('towns/', 'Live music by town · Route 1 Live', f'Find live music by town: {len(TOWNS)} towns across eastern Massachusetts, southern New Hampshire and southern Maine.',
         'Live music by town', 'Every town with upcoming shows on Route 1 Live.', tw, [('Route 1 Live', '/'), ('Towns', '/towns/')])

vw = ''
for reg, sl, lab, st, c, _ in REGIONS:
    vs = sorted({s['venue'] for s in REG_SHOWS[reg]})
    if vs: vw += f'<h2><a class="r-{c}" href="/regions/{sl}/">{esc(lab)}</a></h2><ul class="chips">' + ''.join(f'<li><a href="/venues/{VSL[v]}/">{esc(v)} <small>{esc(VEN[v]["town"])}</small></a></li>' for v in vs) + '</ul>'
dir_page('venues/', 'Live music venues · Route 1 Live', f'{len(VEN)} live music venues across eastern Massachusetts, southern New Hampshire and southern Maine, with their upcoming shows.',
         'Venues', 'Clubs, breweries, bars and music halls with upcoming shows.', vw, [('Route 1 Live', '/'), ('Venues', '/venues/')])

groups = collections.defaultdict(list)
for b in sorted(BANDS, key=lambda x: re.sub(r'^the\s+', '', x.lower())):
    k = re.sub(r'^the\s+', '', b.lower())[:1].upper()
    groups[k if k.isalpha() else '#'].append(b)
bw = '<p class="az">' + ' '.join(f'<a href="#l-{k}">{k}</a>' for k in sorted(groups)) + '</p>' + ''.join(
    f'<h2 id="l-{k}">{k}</h2><ul class="blist">' + ''.join(f'<li><a href="/bands/{BSL[b]}/">{esc(b)}</a> <small>{len(BANDS[b])}</small></li>' for b in groups[k]) + '</ul>' for k in sorted(groups))
dir_page('bands/', 'Bands playing live · Route 1 Live', f'{len(BANDS)} bands and artists with upcoming shows across eastern Massachusetts, southern New Hampshire and southern Maine.',
         'Bands', 'Every band and artist with an upcoming show on Route 1 Live. The number is how many shows are coming up.', bw, [('Route 1 Live', '/'), ('Bands', '/bands/')])

feeds = f'''<h2>All shows</h2>{feed_box('', '', 'every Route 1 Live show')}
<h2>By region</h2>''' + ''.join(f'<h3 class="r-{c}">{esc(lab)}</h3>' + feed_box('regions', sl, lab + ' shows') for reg, sl, lab, st, c, _ in REGIONS) + '''
<h2>By venue or band</h2><p>Every <a href="/venues/">venue page</a> and <a href="/bands/">band page</a> has its own calendar link at the bottom.</p>
<h2>How it works</h2><ul class="howto"><li><b>iPhone or Mac:</b> tap Subscribe, then Subscribe again in the Calendar app.</li><li><b>Google Calendar:</b> tap Add to Google Calendar on a computer, then Add. It shows on your phone too.</li><li><b>Outlook and others:</b> copy the link and use Add calendar, From internet (or Subscribe from web).</li><li>Calendars refresh on their own, usually every few hours. Google can take up to a day.</li></ul>'''
dir_page('calendars/', 'Live music calendar feeds · Route 1 Live', 'Subscribe to Route 1 Live in Apple, Google or Outlook Calendar: every show, or just one region, venue or band. New shows appear on their own.',
         'Calendar feeds', 'Put upcoming shows straight into your phone’s calendar. Pick a region, or open any venue or band page for its own feed.', feeds, [('Route 1 Live', '/'), ('Calendar feeds', '/calendars/')])

# ---------- pages with no upcoming shows ----------
# data/pages.json remembers every venue, town and band page ever published, so old links keep working.
# These stay out of the sitemap and the directory pages.
KNOWN_PATH = os.path.join(ROOT, 'data', 'pages.json')
known = {'venues': {}, 'towns': {}, 'bands': {}}
if os.path.exists(KNOWN_PATH):
    with open(KNOWN_PATH) as f: known.update(json.load(f))
live = {'venues': {VSL[v]: v for v in VEN}, 'towns': {TSL[t]: t for t in TOWNS}, 'bands': {BSL[b]: b for b in BANDS}}
INDEX = {'venues': 'All venues', 'towns': 'All towns', 'bands': 'All bands'}
for kind, pages in known.items():
    for sl, name in pages.items():
        if sl in live[kind]: continue
        path = f'{kind}/{sl}/'
        cr = [('Route 1 Live', '/'), (kind.title(), f'/{kind}/'), (name, f'/{path}')]
        body = f'''<h1>{esc(name)}</h1>
<p class="none">No upcoming shows are listed right now. Check back after the next update.</p>
<p class="acts"><a class="cal" href="/">Open the full calendar</a> · <a href="/{kind}/">{INDEX[kind]}</a></p>'''
        write(path + 'index.html', page(path, f'{name} · Route 1 Live', f'No upcoming shows are listed for {name} right now.', body, ld_block([crumbs(cr)]), crumb_html(cr)))
        if kind != 'towns':
            write(f'cal/{kind}/{sl}.ics', ics(f'{name} on Route 1 Live', f'Upcoming shows: {name}', [], f'{SITE}/{path}'))
    pages.update(live[kind])
write('data/pages.json', json.dumps(known, indent=1, sort_keys=True, ensure_ascii=False) + '\n')

# sitemap
lm = UPDATED
urls = [('', 'daily', '1.0')] + [(p, f, pr) for p, f, pr in STATIC_PAGES if os.path.exists(os.path.join(ROOT, p))] + SM
with open(os.path.join(ROOT, 'sitemap.xml'), 'w') as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for p, fq, pr in urls:
        f.write(f'<url><loc>{SITE}/{p}</loc><lastmod>{lm}</lastmod><changefreq>{fq}</changefreq><priority>{pr}</priority></url>\n')
    f.write('</urlset>\n')

print(f'pages: {len(REGIONS)} regions, {len(TOWNS)} towns, {len(VEN)} venues, {len(BANDS)} bands; {len(shows)} shows; sitemap {len(urls)} urls')
