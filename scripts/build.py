import json, re, hashlib, glob, urllib.parse, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA=os.path.join(ROOT,'data')
# key: name, town, region, schedule page
V = {
 'backbeat':('Backbeat Brewing','Beverly','Metro North','https://backbeatbrewing.com/events/'),
 'chianti':('Chianti Bar & Lounge','Beverly','Metro North','https://www.chiantibeverlyma.com/our-calendar'),
 'longboards':('Longboards','Salem','Metro North','https://www.longboardsbar.com/'),
 'thecut':('The Cut','Gloucester','Metro North','https://thecutlive.com/'),
 'nbpt':('NBPT Brewing','Newburyport','Metro North','https://www.nbptbrewing.com/events-list'),
 'grog':('The Grog','Newburyport','Metro North','https://www.eventbrite.com/o/the-grog-restaurant-120196358831'),
 'rhumbline':('The Rhumb Line','Gloucester','Metro North','https://www.therhumbline.com/calendar'),
 'minglewood':('Minglewood Harborside','Gloucester','Metro North','https://www.minglewoodharborside.com/events'),
 'taffeta':('Taffeta','Lowell','Metro North','https://www.taffetamusic.com/shows'),
 'mideast':('The Middle East','Cambridge','Boston','https://mideastclub.com/'),
 'obriens':("O'Brien's Pub",'Allston','Boston','https://obrienspubboston.com/'),
 'plough':('Plough & Stars','Cambridge','Boston','https://calendar.ploughandstars.com/events/calendar'),
 'sally':("Sally O'Brien's",'Somerville','Boston','https://www.sallyobriensbar.com/music/'),
 'pressroom':('The Press Room','Portsmouth','NH','https://www.pressroomnh.com/calendar'),
 'stonechurch':('The Stone Church','Newmarket','NH','https://stonechurchrocks.com/newmarket-the-stone-church-music-club-events'),
 'jimmys':("Jimmy's Jazz & Blues Club",'Portsmouth','NH','https://jimmysoncongress.com/tickets/'),
 'soundcheck':('Soundcheck Studios','Pembroke','Metro South','https://www.soundcheck-studios.com/shows'),
 'sanctuary':('Sanctuary','Maynard','MetroWest','https://www.sanctuarymaynard.com/concerts/'),
 'haze':('Electric Haze','Worcester','MetroWest','https://www.thehaze.com/calendar/'),
 'beehive':('The Beehive','Boston','Boston','https://www.beehiveboston.com/musiccalendar'),
 'mgm':('MGM Music Hall at Fenway','Boston','Boston','https://www.ticketmaster.com/mgm-music-hall-at-fenway-boletos-boston/venue/9407'),
 'roadrunner':('Roadrunner','Boston','Boston','https://www.roadrunnerboston.com/calendar'),
 'brighton':('Brighton Music Hall','Allston','Boston','https://ticketmaster.com/brighton-music-hall-presented-by-citizens-tickets-boston/venue/9089'),
 'sinclair':('The Sinclair','Cambridge','Boston','https://www.sinclaircambridge.com/events'),
 'wallysnh':("Wally's",'Hampton','NH','https://wallysnh.com/calendar/'),
 'blueocean':('Blue Ocean Music Hall','Salisbury','Metro North','https://www.blueoceanhall.com/calendar/'),
 'capones':("Capone's",'Peabody','Metro North','https://caponesdining.com/events/calendar/'),
 'wallyscafe':("Wally's Cafe",'Boston','Boston','https://bostonshows.org/venues/wallys-cafe.html'),
 'deepcuts':('Deep Cuts','Medford','Metro North','https://bostonshows.org/venues/deep-cuts.html'),
 'burren':('The Burren','Somerville','Boston','https://bostonshows.org/venues/the-burren.html'),
 'aeronaut':('Aeronaut Brewing','Somerville','Boston','https://www.aeronautbrewing.com/visit/somerville/#events'),
 'citywinery':('City Winery Boston','Boston','Boston','https://bostonshows.org/venues/city-winery.html'),
 'lizard':('Lizard Lounge','Cambridge','Boston','https://bostonshows.org/venues/lizard-lounge.html'),
 'cantab':('The Cantab Lounge','Cambridge','Boston','https://bostonshows.org/venues/the-cantab-lounge.html'),
 'jungle':('The Jungle','Somerville','Boston','https://bostonshows.org/venues/the-jungle.html'),
 'lilypad':('The Lilypad','Cambridge','Boston','https://bostonshows.org/venues/the-lilypad.html'),
 'bebop':('The Bebop','Boston','Boston','https://bostonshows.org/venues/the-bebop.html'),
 'paradise':('Paradise Rock Club','Allston','Boston','https://bostonshows.org/venues/paradise-rock-club.html'),
 'regattabar':('Regattabar','Cambridge','Boston','https://bostonshows.org/venues/regattabar.html'),
 'scullers':('Scullers Jazz Club','Allston','Boston','https://bostonshows.org/venues/scullers-jazz-club.html'),
 'squareroot':('The Square Root','Roslindale','Metro South','https://bostonshows.org/venues/square-root.html'),
 'faces':('Faces Brewing','Malden','Metro North','https://bostonshows.org/venues/faces-brewing.html'),
 'decklyns':("Decklyn's",'Gloucester','Metro North','https://www.decklyns.com/music'),
 'drift':('Drift','Gloucester','Metro North','https://discovergloucester.com/directory/drift/'),
 'tupelo':('Tupelo Music Hall', 'Derry', 'NH', 'https://www.axs.com/venues/134090/tupelo-music-hall-derry-tickets'),
 'musichallnh':('The Music Hall', 'Portsmouth', 'NH', 'https://www.themusichall.org/calendar/'),
 'wordbarn':('The Word Barn', 'Exeter', 'NH', 'https://www.thewordbarn.com/music'),
 'casino':('Hampton Beach Casino Ballroom', 'Hampton', 'NH', 'https://www.casinoballroom.com/tickets-events.php'),
 'vinegarhill':('Vinegar Hill Music Theatre', 'Arundel', 'Maine', 'https://vinegarhillmusictheatre1.thundertix.com/events'),
 'pm_state':('State Theatre', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_home':('Portland House of Music', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_aura':('Aura', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_space':('SPACE', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_olsq':('One Longfellow Square', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_blue':('Blue', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_genos':("Geno's Rock Club", 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_oxbow':('Oxbow Blending & Bottling', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_oxbowlive':('Oxbow Live', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_bayside':('Bayside Bowl', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_madrids':("Live at Madrid's", 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_merrill':('Merrill Auditorium', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_cia':('Cross Insurance Arena', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_flask':('Flask Lounge', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_zero':('Zero Bar & Grille', 'Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_sopofcc':('First Congregational Church', 'South Portland', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'pm_sanford':('Sanford Performing Arts Center', 'Sanford', 'Maine', 'https://www.songkick.com/metro-areas/24590-us-portland'),
 'dantes':("Dante's at Firefly's", 'Marlborough', 'MetroWest', 'https://www.fireflysbbq.com/dantes'),
 'bullrun':('The Bull Run', 'Shirley', 'MetroWest', 'https://tickets.bullrunrestaurant.com/'),
 'palladium':('The Palladium', 'Worcester', 'MetroWest', 'https://www.axs.com/venues/101528/palladium-worcester-worcester-tickets'),
 'offtherails':('Off the Rails', 'Worcester', 'MetroWest', 'https://www.axs.com/venues/130912/off-the-rails-worcester-tickets'),
 'narrows':('Narrows Center for the Arts', 'Fall River', 'Metro South', 'https://songkick.com/venues/2832-narrows-center-for-the-arts'),
 'fallout':('The Fallout Shelter', 'Norwood', 'Metro South', 'https://www.songkick.com/venues/3138599-fallout-shelter'),
 'sixstring':('Six String Grill & Stage', 'Foxborough', 'Metro South', 'https://www.ticketmaster.com/six-string-grill-and-stage-tickets-foxborough/venue/339021'),
 'spire':('Spire Center', 'Plymouth', 'Metro South', 'https://spirecenter.org/events/'),
 'circus':('South Shore Music Circus', 'Cohasset', 'Metro South', 'https://themusiccircus.org/events/'),
}
TRACKS={'Sugar Business':['sugar business'],'Walk That Walk':['walk that walk'],'Skunk Sessions':['skunk sessions'],
 'Sans Souci':['sans souci','san souci'],'Funk Jerry':['funk jerry'],'Liz Frame and the Kickers':['liz frame'],
 'Krewe de Groove':['krewe de groove'],'Henley Douglas Jr (HD RnB)':['henley douglas','henly douglas','hd rnb','hdrnb'],
 'Space Moose':['space moose'],'Funbucket':['funbucket','fun bucket'],'Dwayne Haggins':['dwayne haggins','dwayne haskins']}
TRACK=list(TRACKS)
def tracked_band(t):
    tl=t.lower()
    for b,ms in TRACKS.items():
        if any(m in tl for m in ms): return b
    return None
BL=json.load(open(os.path.join(DATA,'band_links.json')))
import datetime, zoneinfo
NOW=datetime.datetime.now(datetime.timezone.utc)
SCAN=NOW.strftime('%Y-%m-%dT%H:%M:%SZ')
TODAY=NOW.astimezone(zoneinfo.ZoneInfo('America/New_York')).strftime('%Y-%m-%d')  # drop shows before today
def head(t):
    b=tracked_band(t)
    if b: return b
    h=re.split(r' w/ | with | \+ |, | – | - | \| |: | feat\.? | ft\.? | \(',t,maxsplit=1)[0].strip()
    return h or t
def blink(h):
    for k,v in BL.items():
        if k.lower()==h.lower(): return v['url'],v['kind']
    return 'https://www.google.com/search?q='+urllib.parse.quote(h+' band instagram'),'search'
def tkey(t):
    m=re.match(r'(\d+):(\d+)\s*(AM|PM)',t or '',re.I)
    if not m: return 9999
    return (int(m.group(1))%12+(12 if m.group(3).upper()=='PM' else 0))*60+int(m.group(2))
shows=[];seen=set()
for f in sorted(glob.glob(os.path.join(DATA,'raw','raw*.txt'))):
    key=src=None
    for line in open(f):
        line=line.rstrip('\n')
        if not line.strip(): continue
        if line.startswith('#'):
            key,src=line[1:].split('|',1); continue
        d,t,title,price,url=line.split('|')
        if d<TODAY: continue
        name,town,reg,sched=V[key]
        sid=hashlib.sha1(f'{key}|{d}|{t}|{title}'.encode()).hexdigest()[:12]
        if sid in seen: continue
        seen.add(sid)
        h=head(title); bu,bk=blink(h)
        ev=url if url and url.rstrip('/')!=sched.rstrip('/') else ''
        shows.append(dict(id=sid,date=d,time=t,venue=name,venue_key=key,town=town,region=reg,title=title,band=h,band_url=bu,band_link_kind=bk,price=price,event_url=ev,venue_url=sched,source_url=src,scanned_at=SCAN,tracked=bool(tracked_band(title))))
shows.sort(key=lambda s:(s['date'],tkey(s['time']),s['venue']))
json.dump(dict(scanned_at=SCAN,count=len(shows),shows=shows),open(os.path.join(DATA,'shows-full.json'),'w'),indent=1)
rows=[[s['date'],s['time'],s['venue'],s['town'],s['region'],s['title'],s['price'],s['event_url'],int(s['tracked']),s['venue_url'],s['band'],s['band_url'],s['band_link_kind']] for s in shows]
json.dump({'updated':SCAN[:10],'rows':rows},open(os.path.join(ROOT,'shows.json'),'w'),separators=(',',':'))
print(len(shows), sum(s['tracked'] for s in shows), sum(1 for s in shows if s['event_url']))
# Keep the sitemap's last-modified date in step with the scan.
open(os.path.join(ROOT,'sitemap.xml'),'w').write(
 '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
 f'<url><loc>https://route1live.sugarbizmusic.com/</loc><lastmod>{SCAN[:10]}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>\n</urlset>\n')
