#!/usr/bin/env python3
# Step 1: download every venue page a script can reach.
import os,re,glob,shutil,subprocess,urllib.parse as up,concurrent.futures as cf
from common import REPO as R,PAGES
shutil.rmtree(PAGES,ignore_errors=True);os.makedirs(PAGES)
src=dict(l[1:].strip().split('|',1) for f in glob.glob(R+'/data/raw/*.txt') for l in open(f) if l.startswith('#'))
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36'
jobs={k:u.split(' (')[0] for k,u in src.items() if not k.startswith('pm_')}
jobs.pop('nbpt_extra',None)
jobs.update({'aeronaut':'https://bostonshows.org/venues/aeronaut-brewing.html','nbpt':'https://www.nbptbrewing.com/events-list','sinclair':'https://www.sinclaircambridge.com/events/all','pm1':'https://www.songkick.com/metro-areas/24590-us-portland'})
for i in (2,3,4): jobs[f'pm{i}']=jobs['pm1']+f'?page={i}'
jobs.update({'narrows2':'https://songkick.com/venues/2832-narrows-center-for-the-arts/calendar','rhumbpage':'https://www.therhumbline.com/calendar'})
def get(kv):
    k,u=kv
    r=subprocess.run(['curl','-sSL','-m','60','--compressed','-A',UA,'-o',PAGES+k,'-w','%{http_code} %{size_download}',u],capture_output=True,text=True)
    return k,r.stdout,u
for r in sorted(cf.ThreadPoolExecutor(6).map(get,jobs.items())): print(*r[:2], r[2] if not r[1].startswith('200') else '')
# The Rhumb Line's page embeds its public Google Calendar; read the address from there.
m=re.search(r'calendar/embed\?src=([^&"\']+)',open(PAGES+'rhumbpage',errors='ignore').read()) if os.path.exists(PAGES+'rhumbpage') else None
if m: print(*get(('rl.ics',f'https://calendar.google.com/calendar/ical/{up.quote(up.unquote(m[1]),safe="")}/public/basic.ics'))[:2])
else: print('rhumbline: calendar link not found')
