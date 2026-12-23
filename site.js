/* Shared top bar and footer for Route 1 Live's standalone pages. Change links here and they change on every page that loads this file. */
{
const EMAIL='sugarbizmusic@gmail.com',VERSION='v1.00',YEAR='2026';
const MENU=[['All shows','/'],['Promoted events','/#promoted'],['Saved shows','/#saved'],['My bands','/#my-bands'],['How this calendar works','/#how-to-use'],null,['Submit a show','/submit.html'],['Promote your show','/promote.html'],null,['Calendar feeds','/calendars/'],['Browse towns and venues','/towns/'],['Browse bands','/bands/']];
const bar=document.createElement('header');bar.className='sbar';
bar.innerHTML=`<div class="swrap"><button type="button" class="sback">← Back</button><a href="/" class="mhome" aria-label="Route 1 Live home"><img src="/logo-small-v1.png" alt="" width="44" height="44"><span>Route 1 <b>Live</b></span></a><button type="button" class="menubtn" aria-label="Menu" aria-expanded="false" aria-controls="smenu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button><nav class="menu" id="smenu" hidden aria-label="Menu">${MENU.map(m=>m?`<a href="${m[1]}">${m[0]}</a>`:'<hr>').join('')}</nav></div>`;
document.body.prepend(bar);
const foot=document.createElement('footer');foot.className='sfoot';
foot.innerHTML=`<div class="fwrap"><div class="fbar"><a class="flogo" href="/" aria-label="Route 1 Live home"><img src="/logo-small-v1.png" alt="" width="40" height="40"></a><nav class="flinks" aria-label="Footer"><a href="/privacy.html">Privacy</a><a href="/#how-to-use">How to use</a><a href="/submit.html">Submit a show</a><a href="/promote.html">Promote your show</a><a href="mailto:${EMAIL}">Contact: ${EMAIL}</a></nav><nav class="flinks fbrowse" aria-label="Browse"><a href="/regions/">Regions</a><a href="/towns/">Towns</a><a href="/venues/">Venues</a><a href="/bands/">Bands</a><a href="/calendars/">Calendar feeds</a></nav><span class="ver">${VERSION}</span></div><div class="fnote"><p>Listings come from venue and band websites and are checked twice a week. Times and prices can change, so check with the venue before you go.</p><p>© ${YEAR} Route 1 Live</p></div></div>`;
document.body.append(foot);
/* Back: return to the page they came from on this site, otherwise the calendar. Needed when the site is saved to a phone's home screen, which has no browser back button. */
bar.querySelector('.sback').addEventListener('click',()=>{let same=false;try{same=!!document.referrer&&new URL(document.referrer).origin===location.origin}catch(e){}if(same&&history.length>1)history.back();else location.href='/'});
const btn=bar.querySelector('.menubtn'),menu=bar.querySelector('.menu');
const set=o=>{menu.hidden=!o;btn.setAttribute('aria-expanded',o)};
btn.addEventListener('click',e=>{e.stopPropagation();set(menu.hidden)});
document.addEventListener('click',e=>{if(!menu.hidden&&!menu.contains(e.target))set(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){set(false);btn.focus()}});
}
