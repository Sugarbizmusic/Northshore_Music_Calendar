#!/usr/bin/env python3
# Step 2: turn the downloaded pages into rows (WORK/new.json).
import re,json,html,datetime as dt,urllib.parse as up,subprocess
from bs4 import BeautifulSoup
from common import PAGES as F,WORK,NOW,TODAY,year_for,months
out={};err={}
MO={m:i+1 for i,m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
def rd(k): return open(F+k,errors='ignore').read()
def soup(k): return BeautifulSoup(rd(k),'lxml')
def cl(s): return re.sub(r'\s+',' ',html.unescape(s or '')).replace('|','/').strip()
def date(s,yr=None):
    m=re.search(r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*(\d{1,2})(?:\s*(?:st|nd|rd|th))?(?:,?\s*(20\d\d))?',s,re.I)
    if not m: return None
    mo=MO[m[1].lower()];y=int(m[3] or yr or year_for(mo,int(m[2])))
    try: return dt.date(y,mo,int(m[2])).isoformat()
    except ValueError: return None
def tm(s):
    m=re.search(r'(\d{1,2})(?::(\d\d))?\s*([ap])\.?m',s or '',re.I)
    return f'{int(m[1])}:{m[2] or "00"} {m[3].upper()}M' if m else ''
def h24(h,m): return f'{h%12 or 12}:{m:02d} {"PM" if h>=12 else "AM"}'
def add(k,d,t,title,price='',url=''):
    title=cl(title)
    if d and title and d>=TODAY: out.setdefault(k,[]).append([d,t,title,cl(price),(url or '').strip()])
def run(k,fn):
    try: fn(k)
    except Exception as e: err[k]=repr(e)
def bs(k):
    for tr in soup(k).select('tr.event'):
        st=tr.select_one('.event-start').get_text(' ');a=tr.select_one('.event-title a') or tr.select_one('.event-title')
        inf=tr.select_one('.event-info');p=re.search(r'(Free|\$[\d.]+(?:\s*-\s*\$?[\d.]+)?)',inf.get_text() if inf else '',re.I)
        add(k,date(st),tm(st),a.get_text(),p[1] if p else '',a.get('href'))
for k in 'deepcuts faces aeronaut jungle regattabar scullers burren lizard cantab citywinery lilypad bebop paradise squareroot wallyscafe'.split(): run(k,bs)
def sanc(k):
    for a in soup(k).select('article.evcard'):
        h=a.select_one('.evcard-title a');meta=[cl(x.get_text()) for x in a.select('.evcard-meta-row')]
        pr=a.select_one('.evcard-meta-row--price')
        add(k,date(meta[0]),tm(next((x for x in meta[1:] if 'start' in x or 'm' in x),'')),h.get_text(),'Free' if pr and 'Free' in pr.get_text() else (pr.get_text() if pr else ''),up.urljoin('https://www.sanctuarymaynard.com/',h['href']))
run('sanctuary',sanc)
def press(k):
    for it in soup(k).select('.summary-item'):
        a=it.select_one('a.summary-title-link');t=it.select_one('time')
        if a and t: add(k,date(t.get_text()),'',a.get_text(),'',up.urljoin('https://www.pressroomnh.com/',a['href']))
run('pressroom',press)
def wf(base):
    def f(k):
        for it in soup(k).select('.ec-col-item'):
            t=it.select_one('.title');d=it.select_one('.start-date');a=it.select_one('a.webflow-link')
            if t and d: add(k,date(d.get_text()),'',t.get_text(),'',base+a['href'] if a else '')
    return f
run('soundcheck',wf('https://www.soundcheck-studios.com'));run('taffeta',wf('https://www.taffetamusic.com'))
def stone(k):
    for c in soup(k).select('.event-calendar-card'):
        h=c.select_one('h2');start=c.get('data-event-start-date','')[:10];end=c.get('data-event-end-date','')[:10]
        hh=c.get('data-event-start-time','');t=h24(int(hh[:2]),int(hh[3:5])) if re.match(r'\d\d:\d\d',hh) else ''
        b=c.select_one('a[href*="checkout"]');bu=c.select_one('[data-buy-tickets-url]')
        url=(b['href'] if b else (bu['data-buy-tickets-url'] if bu else ''))
        txt=c.get_text(' ');p=re.search(r'\$\d+(?:\s*(?:adv|advance)[^$]{0,8}\$\d+\s*(?:door|dos))?',txt,re.I)
        rt=c.get('data-event-recurrence-type','');ds=[start]
        if rt!='Does not Repeat' and start:
            d=dt.date.fromisoformat(start);e=dt.date.fromisoformat(end) if end else d
            cap=NOW+dt.timedelta(220 if rt.startswith('Monthly') else 31)
            ds=[]
            while d<=min(e,cap):
                ds.append(d.isoformat())
                if rt.startswith('Monthly'):
                    n=(d.day-1)//7;y,m=(d.year+(d.month==12),d.month%12+1);f=dt.date(y,m,1)
                    d2=f+dt.timedelta((d.weekday()-f.weekday())%7+7*n)
                    if d2.month!=m: d2-=dt.timedelta(7)
                    d=d2
                else: d+=dt.timedelta(1 if rt=='Daily' else 7)
            err.setdefault('stone_recurring',[]).append((h.get_text().strip(),rt,start,end,len(ds)))
        for x in ds: add(k,x,t,h.get_text(),p[0] if p else '',url)
run('stonechurch',stone)
def jim(k):
    url='https://jimmysoncongress.com/wp-json/tribe/events/v1/events?per_page=50&start_date='+TODAY+'&page=';n=1;tot=1
    while n<=tot:
        j=json.loads(subprocess.run(['curl','-s','-A','Mozilla/5.0',url+str(n)],capture_output=True,text=True).stdout);tot=j['total_pages'];n+=1
        for e in j['events']:
            d,t=e['start_date'].split(' ');add(k,d,h24(int(t[:2]),int(t[3:5])),BeautifulSoup(e['title'],'lxml').get_text(),'',e['url'])
run('jimmys',jim)
def sqs(base):
    def f(k):
        for a in soup(k).select('article.eventlist-event--upcoming'):
            h=a.select_one('.eventlist-title a');d=a.select_one('time.event-date');t=a.select_one('.event-time-localized-start, .event-time-12hr, time.event-time-localized')
            add(k,d['datetime'],tm(t.get_text()) if t else '',h.get_text(),'',up.urljoin(base,h['href']))
    return f
run('nbpt',sqs('https://www.nbptbrewing.com/'))
def grog(k):
    days='monday tuesday wednesday thursday friday saturday sunday'.split()
    for c in soup(k).select('.discover-vertical-event-card'):
        h=c.select_one('h3');a=c.select_one('a[href*="/e/"]')
        if not h or not a: continue
        ps=[x.get_text() for x in c.select('p') if '•' in x.get_text()]
        if not ps: continue
        w=ps[0];d=date(w);base=NOW
        if not d:
            lw=w.lower()
            if 'today' in lw: d=TODAY
            elif 'tomorrow' in lw: d=(NOW+dt.timedelta(1)).isoformat()
            else:
                for i,n in enumerate(days):
                    if n in lw: d=(base+dt.timedelta((i-base.weekday())%7 or 7)).isoformat()
        u=a['href'].split('?')[0]
        add(k,d,tm(w),h.get_text(),'',u if u.startswith('http') else 'https://www.eventbrite.com'+u)
run('grog',grog)
def cut(k):
    j=json.loads(re.findall(r'ld\+json[^>]*>(.*?)</script>',rd(k),re.S)[0],strict=False)
    for e in j['itemListElement']:
        e=e.get('item',e);st=e['startDate'];t=h24(int(st[11:13]),int(st[14:16])) if st[11:16]!='00:00' else ''
        if not t:
            for a in soup(k).select('article.event-card'):
                if cl(a.select_one('.event-card__title').get_text())==cl(e['name']):
                    m=re.search(r'20\d\d\s+at\s+([\d:]+\s*[AP]M)',a.get_text(' '))
                    if m: t=tm(m[1])
        o=e.get('offers') or {};o=o[0] if isinstance(o,list) and o else o
        p=o.get('price') or o.get('lowPrice') if o else None
        add(k,st[:10],t,e['name'],f'${float(p):g}' if p else '',e.get('url',''))
run('thecut',cut)
def get(u):
    return subprocess.run(['curl','-sL','--compressed','-A','Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0',u],capture_output=True,text=True).stdout
def mid(k):
    pages=[rd(k)];n=2
    last=max([int(x) for x in re.findall(r'mideastclub\.com/page/(\d+)',pages[0])] or [1])
    while n<=last: pages.append(get(f'https://mideastclub.com/page/{n}/'));n+=1
    for p in pages:
        for c in BeautifulSoup(p,'lxml').select('.tw-section'):
            a=c.select_one('.tw-name a');d=c.select_one('.tw-event-date')
            if not a or not d: continue
            mo,day=map(int,d.get_text().strip().split('.')[:2]);y=year_for(mo,day)
            t=c.select_one('.tw-event-time');v=c.select_one('.tw-venue-name')
            add(k,dt.date(y,mo,day).isoformat(),tm(t.get_text()) if t else '',a.get_text(),'',a['href'])
run('mideast',mid)
def obr(k):
    for c in soup(k).select('.t-entry'):
        a=c.select_one('h3 a');e=c.select_one('.t-entry-excerpt')
        if a and e and '/show/' in a['href']: add(k,date(e.get_text()),tm(e.get_text()),a.get_text(),'',a['href'])
run('obriens',obr)
def sinc(k):
    for e in soup(k).select('.entry'):
        a=e.select_one('h3 a');d=e.select_one('.date');t=e.select_one('.time')
        if not a or not d: continue
        s=e.select_one('h4.supporting');title=cl(a.get_text())+(' w/ '+cl(s.get_text()) if s and cl(s.get_text()) else '')
        add(k,date(d.get_text()),tm(t.get_text()) if t else '',title,'',a['href'])
run('sinclair',sinc)
def rhp(k):
    for w in soup(k).select('.rhpSingleEvent, .eventWrapper'):
        t=w.select_one('#eventTitle, a.url[title]') ;d=w.select_one('#eventDate')
        h=w.select_one('h2') or w.select_one('[class*="title"] a') or t
        links=[a['href'] for a in w.select('a[href*="/event/"]')]
        if not d or not links: continue
        if k=='circus' and 'south-shore-music-circus' not in links[0]: continue
        title=h.get_text() if h and cl(h.get_text()) else (t.get('title') if t else '')
        txt=w.get_text(' ');tt=re.search(r'Show:?\s*([\d:]+\s*[ap]m)',txt,re.I);p=re.search(r'\$[\d.]+(?:\s*(?:-|to)\s*\$[\d.]+)?',txt)
        ds=d.get_text();y=None
        if k=='circus': y=NOW.year+(NOW.month>=10)
        add(k,date(ds,y),tm(tt[1]) if tt else '',title,p[0] if p else '',links[0])
run('spire',rhp);run('circus',rhp)
def mh(k):
    pages=[rd(k)]
    for m in (f'{y}-{mo:02d}' for y,mo in months(7)[1:]):
        pages.append(get(f'https://www.themusichall.org/calendar/?month={m}'))
    for p in pages:
        for day in BeautifulSoup(p,'lxml').select('div[id^="day-"]'):
            d=dt.datetime.fromtimestamp(int(day['id'][4:]),dt.timezone(dt.timedelta(hours=-5))).date().isoformat()
            for e in day.select('li.event'):
                c=' '.join(e['class'])
                if 'xdgp_genre-music' not in c: continue
                a=e.select_one('a');ts=[tm(x.get_text()) for x in e.select('.action__time')]
                add(k,d,ts[0] if ts else '',e.select_one('.event__title').get_text(),'',a['href'])
run('musichallnh',mh)
def wb(k):
    for it in soup(k).select('.summary-item'):
        a=it.select_one('a.summary-title-link');m=it.select_one('.summary-thumbnail-event-date-month');d=it.select_one('.summary-thumbnail-event-date-day')
        if a and m and d: add(k,date(m.get_text()+' '+d.get_text()),'',a.get_text(),'',up.urljoin('https://www.thewordbarn.com/',a['href']))
run('wordbarn',wb)
def cas(k):
    for c in soup(k).select('.event-card-mobile'):
        d=c.select_one('.event-day-mobile');t=c.select_one('.card-title');s=c.select_one('h4');a=c.select_one('a[href^="events/"]')
        
        if not t or not d: continue
        title=cl(t.get_text())+(': '+cl(s.get_text()) if s and cl(s.get_text()) else '')
        add(k,date(d.get_text()),'',title,'','https://www.casinoballroom.com/'+a['href'] if a else '')
run('casino',cas)
def dan(k):
    s=soup(k);els=s.select('h5,h3')
    for i,e in enumerate(els):
        x=cl(e.get_text())
        if e.name=='h5' and date(x):
            n=next((y for y in els[i+1:i+3] if y.name=='h3'),None)
            if n is None: continue
            times=re.search(r'(\d{1,2}(?::\d\d)?)\s*(?:[ap]m)?\s*-\s*[\d:]+\s*([ap]m)',x,re.I)
            c=re.search(r'\((.*?)\)',x);pr=''
            if c: pr='Free' if 'no cover' in c[1].lower() else (re.search(r'\$\d+',c[1]) or [''])[0]
            add(k,date(x),tm(times[1]+times[2]) if times else tm(x),n.get_text(),pr,'')
run('dantes',dan)
def plough(k):
    for m in (f'{mo}&year={y}' for y,mo in months(4)):
        p=subprocess.run(['curl','-s',f'https://calendar.ploughandstars.com/events/calendar?month={m}'],capture_output=True).stdout.decode('cp1252','replace')
        for day in BeautifulSoup(p,'lxml').select('div.day[id]'):
            i=day['id']
            for r in day.select('.flex_container'):
                t=r.select_one('.flex_item_left');e=r.select_one('.event')
                x=re.match(r'(\d+)(?::(\d\d))?\s*([ap])',t.get_text().strip()) if t else None
                if e: add(k,f'{i[:4]}-{i[4:6]}-{i[6:]}',f'{x[1]}:{x[2] or "00"} {x[3].upper()}M' if x else '',e.get_text(' '),'','')
run('plough',plough)
def blue(k):
    pages=[rd(k)]+[get(f'https://www.blueoceanhall.com/calendar/page/{n}/') for n in (2,3,4,5)]
    for p in pages:
        for c in BeautifulSoup(p,'lxml').select('.list_view'):
            a=c.select_one('a[title]');d=c.select_one('.dateblk span');t=c.select_one('.title')
            if not (a and d and t): continue
            x=d.get_text().split('|');ds=x[0]
            tt=re.search(r'(\d{1,2}):(\d\d)',x[-1]);tim=h24(int(tt[1]),int(tt[2])) if tt else ''
            pr=re.search(r'\$\d+(?:\.\d\d)?',c.select_one('.desblk').get_text() if c.select_one('.desblk') else '')
            add(k,date(ds),tim,t.get_text(),pr[0] if pr else '',a['href'])
run('blueocean',blue)
def sk(key,files):
    for f in files:
        for x in re.findall(r'ld\+json[^>]*>(.*?)</script>',rd(f),re.S):
            j=json.loads(x,strict=False)
            for e in (j if isinstance(j,list) else [j]):
                if e.get('@type') in ('MusicEvent','Event','Festival'): yield e
def narrows(k):
    for e in sk(k,['narrows','narrows2']):
        st=e['startDate'];nm=e['name'].split(' @ ')[0]
        add(k,st[:10],h24(int(st[11:13]),int(st[14:16])) if len(st)>15 else '',nm,'',e.get('url','').split('?')[0])
run('narrows',narrows)
def maine(k):
    ven={"state theatre":'pm_state',"portland house of music":'pm_home',"aura":'pm_aura',"space":'pm_space',"one longfellow":'pm_olsq',"blue":'pm_blue',"geno":'pm_genos',"oxbow blending":'pm_oxbow',"oxbow live":'pm_oxbowlive',"bayside":'pm_bayside',"madrid":'pm_madrids',"merrill":'pm_merrill',"cross insurance":'pm_cia',"flask":'pm_flask',"zero":'pm_zero',"first congregational":'pm_sopofcc',"sanford":'pm_sanford'}
    other=[]
    for e in sk(k,['pm1','pm2','pm3','pm4']):
        loc=e.get('location',{});v=cl(loc.get('name',''));city=loc.get('address',{}).get('addressLocality','')
        st=e['startDate'];title=e['name'].split(' @ ')[0]
        key=next((kk for n,kk in ven.items() if v.lower().startswith(n) or (len(n)>5 and n in v.lower())),None)
        if key: add(key,st[:10],'',title,'',e.get('url','').split('?')[0])
        else: other.append((v,city))
    import collections;err['maine_unmapped']=collections.Counter(other).most_common(30)
run('pm',maine)
import icalendar,recurring_ical_events
def rl(k):
    cal=icalendar.Calendar.from_ical(open(F+'rl.ics','rb').read())
    for e in recurring_ical_events.of(cal,skip_bad_series=True).between(NOW,NOW+dt.timedelta(68)):
        st=e['DTSTART'].dt
        if isinstance(st,dt.datetime):
            st=st.astimezone(__import__('zoneinfo').ZoneInfo('America/New_York'));add(k,st.date().isoformat(),h24(st.hour,st.minute),str(e.get('SUMMARY','')),'','')
        else: add(k,st.isoformat(),'',str(e.get('SUMMARY','')),'','')
run('rhumbline',rl)
def cap(k):
    for w in soup(k).select('.textwidget'):
        h=w.select_one('h3')
        if h: add(k,date(w.get_text(' ')),'',h.get_text(),'','')
run('capones',cap)
def bee(k):
    for li in soup(k).select('li.qElViY'):
        a=[x for x in li.select('a[href*="event-details"]') if x.get_text().strip() not in ('','More Info')]
        if a: add(k,date(li.get_text(' ').replace(a[0].get_text(),'')),'',a[0].get_text(),'',a[0]['href'])
run('beehive',bee)
def sally(k):
    for sec in soup(k).select('section.c-one-col--text'):
        ps=[cl(x.get_text()) for x in sec.select('p') if cl(x.get_text())]
        if len(ps)<2 or not date(ps[0]): continue
        t=re.search(r'(\d{1,2}?)[:]?(\d\d)\s*pm',ps[0],re.I);pr=re.search(r'\$\d+',ps[1])
        add(k,date(ps[0]),f'{int(t[1])}:{t[2]} PM' if t else '',re.sub(r'\s*\$\d+.*','',ps[1]),pr[0] if pr else '','')
run('sally',sally)
json.dump(out,open(WORK+'/new.json','w'))
for k,v in out.items(): print(k,len(v),min(x[0] for x in v),max(x[0] for x in v),end='; ')
print('\nERR',err)
