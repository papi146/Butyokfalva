import json
import sqlite3
from contextlib import closing
from urllib.parse import urlsplit

PATHS={'/api/bf-count','/api/bf-count/page','/api/bf-count/trailer'}
def counts(root,kind=None):
    with closing(sqlite3.connect(root/'view-counts.sqlite3',timeout=10)) as db:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS totals (kind TEXT PRIMARY KEY, n INTEGER NOT NULL)")
            if kind in ('page','trailer'):
                db.execute("INSERT INTO totals(kind,n) VALUES (?,1) ON CONFLICT(kind) DO UPDATE SET n=n+1",(kind,))
            data={'page':0,'trailer':0}
            data.update(dict(db.execute("SELECT kind,n FROM totals")))
        return data

def handle_count(handler,root):
    path=urlsplit(handler.path).path
    if path not in PATHS:return False
    if not (root/'site'/'index.html').is_file():
        handler.reply(503,b'Unavailable');return True
    kind=None
    if handler.command=='POST' and path!='/api/bf-count':
        if handler.headers.get('X-BF-Count')!='1' or handler.headers.get('Sec-Fetch-Site') not in (None,'same-origin'):
            handler.reply(403,b'Forbidden');return True
        if handler.headers.get('Content-Length','0')!='0' or handler.headers.get('Transfer-Encoding'):
            handler.reply(400,b'No body accepted');return True
        kind=path.rsplit('/',1)[1]
        if kind=='trailer' and not (root/'site'/'assets'/'elozetes.mp4').is_file():
            handler.reply(404,b'Unavailable');return True
    elif handler.command!='GET' or path!='/api/bf-count':
        handler.reply(405,b'Method not allowed');return True
    try:
        handler.reply(200,json.dumps(counts(root,kind)).encode(),'application/json; charset=utf-8')
    except sqlite3.Error:
        handler.reply(503,b'Counter unavailable')
    return True

PAGE='<span class="bf-count-pill" title="Összesített oldalmegnyitások, nem egyedi látogatók"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg><strong data-bf-count="page">—</strong> oldalmegnyitás</span>'
TRAILER='<div class="bf-trailer-count"><span class="bf-count-pill" title="Legalább 3 másodperc lejátszás, oldalmegnyitásonként egyszer"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 4l12 8-12 8Z"/></svg><strong data-bf-count="trailer">—</strong> előzetes-megtekintés</span></div>'
STYLE="""<style>.bf-count-pill{display:inline-flex!important;align-items:center;gap:7px;white-space:nowrap;font-size:12px;font-weight:700;font-variant-numeric:tabular-nums}.bf-count-pill svg{width:17px;height:17px;flex-shrink:0}.bf-count-pill strong{font-weight:900;color:inherit}.bf-trailer-count{margin:12px 0 0;color:inherit}.bf-trailer-count .bf-count-pill{padding:7px 11px;background:#ffedc8;color:#352645;border:1px solid #352645;border-radius:8px}.hero-meta .bf-count-pill{white-space:normal}</style>"""
SCRIPT="""<script>(()=>{'use strict';const fmt=new Intl.NumberFormat('hu-HU');let sent=false;function display(d){for(const k of ['page','trailer'])if(Number.isSafeInteger(d[k])&&d[k]>=0)document.querySelectorAll('[data-bf-count="'+k+'"]').forEach(x=>x.textContent=fmt.format(d[k]))}async function request(kind){const url='/api/bf-count'+(kind?'/'+kind:'');try{const r=await fetch(url,{method:kind?'POST':'GET',headers:kind?{'X-BF-Count':'1'}:{},credentials:'omit',cache:'no-store',keepalive:!!kind});if(r.ok)display(await r.json())}catch(e){}}function init(){request('page');for(const id of ['trailer-video','bfm-tv-video']){const v=document.getElementById(id);if(!v)continue;let last=null,elapsed=0;const isTrailer=()=>{try{return new URL(v.currentSrc||v.src,location.href).pathname==='/assets/elozetes.mp4'}catch(e){return false}};v.addEventListener('playing',()=>{last=isTrailer()?v.currentTime:null});for(const ev of ['pause','seeking','seeked','waiting','ended','emptied'])v.addEventListener(ev,()=>{last=null;if(ev==='emptied')elapsed=0});v.addEventListener('timeupdate',()=>{if(sent||v.paused||v.seeking||!isTrailer()){last=null;return}const now=v.currentTime;if(last!==null){const delta=now-last;if(delta>0&&delta<=1.5*Math.max(1,v.playbackRate))elapsed+=delta/Math.max(.25,v.playbackRate)}last=now;if(elapsed>=3){sent=true;request('trailer')}})}setInterval(()=>{if(!document.hidden)request()},30000)}if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init()})();</script>"""
PRIVACY="""<p><strong>Összesített nézettség:</strong> Az oldal saját számlálója egy összesített oldalmegnyitási értéket növel a weboldal betöltésekor, és külön egy összesített előzetes-megtekintési értéket legalább három másodpercnyi lejátszás után (a főoldali előzetesben vagy a BütyökTV-ben), oldalmegnyitásonként legfeljebb egyszer. Nem mér egyedi látogatókat. A számláló adatbázisa kizárólag két összesített számot tárol, személyhez vagy eszközhöz rendelt azonosító, IP-cím, eseményidőpont, süti, helyi böngészőtárhely vagy külső analitikai szolgáltatás nélkül. A kérések továbbításakor a tárhelyi és hálózati szolgáltatók a 3. pontban ismertetett technikai adatokat kezelhetik. A cél a projekt összesített nézettségének megismerése; a szükséges technikai adatkezelés jogalapja az üzemeltető jogos érdeke, amennyiben annak feltételei teljesülnek. A névtelen összesítések a projekt fennállásáig tárolhatók.</p>"""
def decorate(data):
    s=data.decode('utf-8')
    s=s.replace('<div class="hero-meta">','<div class="hero-meta">'+PAGE,1)
    s=s.replace('<div class="trailer-credits">',TRAILER+'<div class="trailer-credits">',1)
    s=s.replace('reklám vagy látogatói analitika.','reklám vagy személyhez köthető látogatói analitika.',1)
    s=s.replace('A beépített videólejátszó nem küld külön nézettségi statisztikát az üzemeltetőnek.', 'A beépített videólejátszó csak összesített nézettségi jelzést küld.'+PRIVACY,1)
    # Close the original paragraph before inserting the additional privacy paragraph.
    s=s.replace('jelzést küld.<p><strong>Összesített','jelzést küld.</p><p><strong>Összesített',1)
    s=s.replace('a projekt fennállásáig tárolhatók.</p></p>','a projekt fennállásáig tárolhatók.</p>',1)
    s=s.replace('Verzió: 1.0 · Készült: 2026. december 3.','Verzió: 1.1 · Frissítve: 2026. december 4.',1)
    s=s.replace('</head>',STYLE+'</head>',1).replace('</body>',SCRIPT+'</body>',1)
    return s.encode('utf-8')
