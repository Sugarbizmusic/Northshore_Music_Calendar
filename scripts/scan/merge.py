#!/usr/bin/env python3
# Step 3: merge the new rows into data/raw/. Run on a clean data/ folder (git checkout data).
import json,os,re,glob,collections,datetime as dt
from common import REPO,WORK,NOW,TODAY as T
R=REPO+'/data/raw/';new=json.load(open(WORK+'/new.json'))
# Rows read by hand in a browser: WORK/manual.json = {venue_key: [[date,time,title,price,url], ...]}
if os.path.exists(WORK+'/manual.json'):
    for k,v in json.load(open(WORK+'/manual.json')).items(): new.setdefault(k,[]).extend(r for r in v if r[0]>=T)
BAD=re.compile(r"karaoke|trivia|comedy|comedian|\bdrag\b|burlesque|open[ -]?mic|open jam|\bjams?\b.*\b(session|night|monday|tuesday|wednesday|thursday|sunday)|(bluegrass|blues|jazz|r&b|irish|old[- ]time|acoustic|backyard) (jam|session)|sessions? hosted|bingo|line danc|locals night|\bdj\b|dance party|disco night|audition|^closed|closed (for|to)|christmas eve$|merry christmas|happy new year'?s eve$|story ?(hour|time)|private (event|function|party)|hoedown|emo night|irish (matinee|session)|sunday sessions|old timey|songwriter|dance ?hall|slow cooker|paint night|hypnotist|\bfilm\b|screening|kids' show|bash$^",re.I)
KEEPJAZZ={'lilypad'}
new={k:[r for r in v if not BAD.search(r[2]) or (k in KEEPJAZZ and 'jazz' in r[2].lower() and 'jam' not in r[2].lower())] for k,v in new.items()}
ADD={'beehive','capones','sally','wallysnh','haze','grog','narrows','musichallnh','plough','chianti','blueocean','casino','circus','obriens'}|{k for k in new if k.startswith('pm_')}
def norm(s): return set(re.sub(r'[^a-z0-9 ]',' ',s.lower().replace("'",'')).split())-{'the','a','and','w','with','band','of','at','in','presents','trio','live'}
def same(a,b):
    x,y=norm(a),norm(b)
    return a.lower()==b.lower() or (x and y and len(x&y)/min(len(x),len(y))>=.6)
stats={};added=[];removed=[]
for f in sorted(glob.glob(R+'raw*.txt')):
    if f.endswith('raw9.txt'): continue
    secs=[];
    for line in open(f).read().split('\n'):
        if line.startswith('#'): secs.append([line,[]])
        elif line.strip(): secs[-1][1].append(line.split('|'))
    for s in secs:
        k=s[0][1:].split('|')[0];rows=s[1]
        if not new.get(k): continue
        nr=sorted({tuple(r) for r in new[k]},key=lambda r:(r[0],r[1],r[2]))
        past=[r for r in rows if r[0]<T];old=[r for r in rows if r[0]>=T]
        maxd=max(r[0] for r in nr)
        used=set();res=[]
        for r in nr:
            r=list(r)
            m=next((i for i,o in enumerate(old) if i not in used and o[0]==r[0] and (same(o[2],r[2]) or (r[4] and o[4]==r[4] and o[1]==r[1]))),None)
            if m is None:
                if any(x[0]==r[0] and same(x[2],r[2]) and x[1]==r[1] for x in res): continue
                added.append((k,r[0],r[2]));res.append(r)
            else:
                used.add(m);o=old[m]
                merged=[r[0],r[1] or o[1],o[2] if k in ADD or same(o[2],r[2]) and len(o[2])>=len(r[2]) else r[2],r[3] or o[3],o[4] if k in ADD and o[4] else (r[4] or o[4])]
                res.append(merged)
        for i,o in enumerate(old):
            if i in used: continue
            if k in ADD or o[0]>maxd or (k=='rhumbline' and o[0]>(NOW+dt.timedelta(66)).isoformat()): res.append(o)
            else: removed.append((k,o[0],o[2]))
        res.sort(key=lambda r:(r[0],r[1]))
        s[1]=past+res;stats[k]=(len(old),len(res))
    open(f,'w').write('\n'.join(s[0]+''.join('\n'+'|'.join(r) for r in s[1]) for s in secs)+'\n')
json.dump(dict(stats=stats,added=added,removed=removed),open(WORK+'/diff.json','w'))
print('added',len(added),'removed',len(removed))
print(' '.join(f'{k}:{a}>{b}' for k,(a,b) in stats.items()))
print('nodata',[l for l in ('backbeat','minglewood','roadrunner','mgm','brighton','tupelo','palladium','offtherails','sixstring','vinegarhill','bullrun','decklyns','longboards','jungle') if not new.get(l)])

X=re.compile(r"atsuko|zarna garg|soresi|eric andre|maria bamford|jeff arcuri|bianca del rio|jimmy carr|henry cho|brad williams|gabriel iglesias|aura nye|gimme gimme|magic show|theater presents|jugg?ler|artful advent|old time players|song party|around the table session|jamm?bands? .*jam|^jazz night$|(gypsy jazz|bluegrass) brunch|no mu[is]{2}c|taproom open|terminator 2|herb greene|rave project",re.I)
adds={(k,d,t) for k,d,t in added};key=None;n=0
for f in sorted(glob.glob(R+'raw*.txt')):
    if f.endswith('raw9.txt'): continue
    res=[]
    for line in open(f).read().split('\n'):
        if line.startswith('#'): key=line[1:].split('|')[0]
        elif line:
            r=line.split('|')
            if r[0]>str(NOW.year+2) or ((key,r[0],r[2]) in adds and X.search(r[2])): n+=1;continue
        res.append(line)
    open(f,'w').write('\n'.join(res))
print('extra skipped',n,'net added',len(added)-n)
