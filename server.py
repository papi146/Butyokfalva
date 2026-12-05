import os, io, zipfile, pathlib, tempfile, shutil, hmac, re, threading, base64, hashlib, time, json
LOCK=threading.Lock()
from urllib.parse import urlsplit, parse_qs
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from bf_world_patch import enrich, serve_video
from bf_counts import handle_count, decorate, PATHS
from bf_winter import decorate_winter
from bf_navigation import decorate_navigation
from bf_header import decorate_header
ROOT=pathlib.Path('/data/butyokfalva')
ROOT.mkdir(parents=True,exist_ok=True)
SITE_BG=base64.b64decode(pathlib.Path(__file__).with_name('site-background.webp.b64').read_text(),validate=True)
if hashlib.sha256(SITE_BG).hexdigest()!='f6e795abc84b6327e4ad1ffc0cf495a636f6f6f3dd91614e28e3339096073b6d':raise RuntimeError('Site background checksum mismatch')
SITE_BG_URL='/assets/site-background.webp'
SITE_BG_STYLE="<style id=\"bf-global-background\">\nhtml{background:#251c29}\nhtml body,html.bfw-on body{background:#251c29 url('/assets/site-background.webp?v=f6e795ab') center center/cover no-repeat fixed!important}\nhtml body #site,html body #site main,html body #site .shell.main,html body #site .bf-world,html body #site .bfm,html body #site .bfi-page{background:transparent!important}\nhtml body #site .bfi-page::before{display:none!important}\nhtml body #site .bfi-page{isolation:auto}\nhtml body #site main{min-height:calc(100vh - 180px)}\nhtml body #site .bfr-directory,html body #site .bfr-home{background:#f8efdf!important;border:2px solid #342a32;border-radius:12px;padding:clamp(18px,3vw,34px)!important;width:min(1180px,calc(100% - 32px));margin:28px auto!important;box-shadow:4px 5px 0 #241a2c88}\nhtml body #site .bfr-directory h1,html body #site .bfr-home h2{color:#302638!important;text-shadow:none!important;transform:none!important;line-height:1.13!important}\nhtml body #site .bfr-directory h1::before,html body #site .bfr-directory h1::after{display:none!important}\nhtml body #site .bfi-signoff{color:#fff3dc!important;background:#30252ce8;border:1px solid #c5a57a55;border-radius:5px;padding:10px 14px}\nhtml body #site .bfi-signoff a{color:#fff3dc!important}\nhtml body #site .bfi-reader>.bfr-back{background:#f8f2e2;padding:10px 14px;border:1px solid #73664e;border-radius:5px}\nhtml body #site .bfr-page:not(.bfi-page):not(.bfr-home):not(.bfr-directory)>.section-head{background:#f8efdf;color:#302638;border:1.5px solid #443640;border-radius:9px;padding:16px 20px}\nhtml body #site #epizodok:not([hidden]),html body #site #elozetes:not([hidden]){background:#f8efdf;border:2px solid #443640;border-radius:12px;padding:clamp(16px,3vw,28px)!important;margin:24px auto!important;box-shadow:4px 5px 0 #241a2c88}\nhtml body #site .hero{background:transparent!important}\nhtml body #site .hero-copy.shell{background:#263e34!important;color:#fff3dc!important}\nhtml body #site .hero-copy .tagline,html body #site .hero-copy .summary,html body #site .hero-copy .hero-meta{color:#fff3dc!important}\nhtml body #site .hero-copy .hero-meta span:first-child{color:#fff3dc!important}\nhtml body #site .hero-copy h1{color:#fff5df!important}\nhtml body .age-screen,html.bfw-on body .age-screen{background:#251c29 url('/assets/site-background.webp?v=f6e795ab') center/cover no-repeat!important}\nhtml body .age-screen .age-art{visibility:hidden!important}\nhtml body .age-screen:before{background:#251c2933!important}\nhtml body #site footer{background:#25202bf5!important;color:#fff4df!important}\nhtml body #site footer .foottext,html body #site footer .footlinks a{color:#e9d8bd!important}\n@media(max-width:720px){html body,html.bfw-on body{background:#251c29!important;isolation:isolate}html body:before{content:\"\";position:fixed;inset:0;z-index:-1;background:url('/assets/site-background.webp?v=f6e795ab') 50% center/cover no-repeat;pointer-events:none}html body #site .bfi-page{padding-inline:15px!important}html body #site .bfr-directory,html body #site .bfr-home{width:calc(100% - 24px)}}\n</style>".encode('utf-8')
def with_site_background(data):
 return data.replace(b'</head>',SITE_BG_STYLE+b'</head>',1)

DARK_SITE_STYLE="<style id=\"bf-dark-site\">\n/* Site-wide dark surfaces, independent of seasonal decoration. */\nhtml,html.bfw-on{color-scheme:dark;--bg:#141414!important;--panel:#202020!important;--ink:#f3f1ed!important;--text:#f3f1ed!important;--muted:#c5c2c0!important;--line:#ffffff26!important;--teal:#303030!important;--pink:#e28589!important;--accent:#e28589!important;--orange:#d9b685!important;--yellow:#d9b685!important}\nhtml body #site{color:#f3f1ed}\nhtml body #site :is(.bf-world,.bfm){--ink:#f3f1ed!important;--cream:#f3f1ed!important;--paper:#202020!important;--gold:#d9b685!important;--pink:#e28589!important;--teal:#303030!important;color:#f3f1ed!important}\nhtml body #site :is(.bf-panel,.bfm-panel,.bfr-home,.bfr-directory,.bfi-page,#epizodok:not([hidden]),#elozetes:not([hidden]),#mikulas-focim){background:transparent!important;border:0!important;box-shadow:none!important;color:#f3f1ed!important}\nhtml body #site :is(.bf-panel,.bfm-panel,.bfi-page)::before,html body #site :is(.bf-panel,.bfm-panel,.bfi-page)::after{content:none!important;display:none!important}\nhtml body #site :is(.bf-panel,.bfm-panel,#epizodok,#elozetes,#mikulas-focim):not(#milan-telefonja){padding:clamp(12px,2vw,24px)!important}\nhtml body #site :is(.bfr-home,.bfr-directory){border-radius:0!important}\nhtml body #site :is(.section-head,.bfr-home>h2,.bfr-directory>h1,.bfr-directory>.bfr-lead,.bfr-directory>.bfr-eyebrow,.bfr-home>.bfr-lead,.bfr-home>.bfr-eyebrow,.bfm-panel:not(#milan-telefonja)>h2,.bfm-panel:not(#milan-telefonja)>.bfm-kicker,.bfm-panel:not(#milan-telefonja)>.bfm-sub,#mikulas-focim>h2,#mikulas-focim>p,#mikulas-focim>div:first-child){background:transparent!important;border:0!important;box-shadow:none!important;color:#fff!important;text-shadow:0 2px 3px #000,0 0 12px #000!important}\nhtml body #site .bfr-page:not(.bfi-page):not(.bfr-home):not(.bfr-directory)>.section-head{background:transparent!important;border:0!important;padding:0!important}\nhtml body #site :is(.section-head h2,.bfm-panel h2,.bfr-heading,#mikulas-focim h2){color:#fff!important;transform:none!important;letter-spacing:-.035em;text-shadow:0 2px 3px #000,0 0 12px #000!important;-webkit-text-stroke:0!important}\nhtml body #site :is(.section-head p,.section-head .kicker,.bfl-kicker,.bfm-sub,.bfm-kicker,.bfr-lead,.bfr-eyebrow,.select-wrap label){color:#e2dedd!important;text-shadow:0 1px 3px #000,0 0 10px #000!important}\nhtml body #site :is(.bf-note,.bfm-note):not(dialog *){color:#e1ddda!important}\nhtml body #site :is(.bf-panel,.bfm-panel)>.bf-note,html body #site .bfm-panel>.bfm-note{display:block;width:fit-content;max-width:100%;background:#171717ef!important;padding:7px 10px;border-radius:4px;text-shadow:none!important}\nhtml body #site :is(.bfl-shell,.bfl-card,.bfw-live-action,.bfm-tv,.bfm-program,.bfm-article,.bfm-card,.bf-char,.bf-map-info,.bf-bts article,.bfr-card,.bfi-folder,.bfi-notice,.bfi-reader article,.bfi-signoff,.trailer-card,.trailer-copy,.episode,.ep-body,.cast,.cast-copy,.strip,.strip>div,.empty){background:#202020f5!important;color:#f3f1ed!important;border-color:#ffffff26!important;box-shadow:none!important}\nhtml body #site :is(.bfl-shell,.bfm-tv,.trailer-card,.cast){overflow:hidden}\nhtml body #site :is(.bfl-top,.bfl-caption,.bfm-tv-top,.bfm-tv-bottom){background:#191919!important;color:#f3f1ed!important;border-color:#ffffff20!important}\nhtml body #site :is(.bfl-top small,.bfl-caption p,.bfl-card p,.bfl-feed span,.bfw-live-action small,.bfm-program p,.bfm-program li,.bfm-article p,.bfm-tv-bottom small,.bf-char small,.bf-map-info p,.bf-bts p,.bfr-card small,.ep-body p,.cast-copy p,.trailer-copy p,.strip small){color:#c5c2c0!important;text-shadow:none!important}\nhtml body #site :is(.bfl-card h3,.bfm-program h3,.bfm-article h3,.bf-char strong,.bf-map-info h3,.bf-bts h3,.bfr-card strong,.ep-body h3,.cast h2,.trailer-copy h2,.trailer-copy h3){color:#f3f1ed!important;text-shadow:none!important}\nhtml body #site :is(.bfl-caption strong,.bfl-feed time,.bfm-program time,.bfm-news-time,.ep-meta,.bf-bts summary,.bfr-card .bfr-icon){color:#e2b9a2!important}\nhtml body #site :is(.bfl-feed div,.bfm-program li,.bfi-file-head,.bfi-list a){border-color:#ffffff26!important}\nhtml body #site :is(.bfl-control button,.bfl-people button,.bf-tabs button,.bf-map-button,.bf-chip,.bf-quick a,.bfm button,.bfm a.bfm-button,.bfw-controls button,.bfw-live-action button,.ep-btn,.btn.ghost,.filter-row button,.filters button,button[data-filter],select,input[type=search],#search){background:#303030!important;color:#f4f4f4!important;border-color:#ffffff30!important;box-shadow:none!important}\nhtml body #site :is(.bfl-control button,.bfl-people button,.bf-tabs button,.bf-map-button,.bfm button,.bfw-controls button,button[data-filter])[aria-pressed=true],html body #site :is(.bfm button.bfm-primary,.ep-btn:not(:disabled):not(.details)){background:#895050!important;color:#fff!important;border-color:#b57373!important}\nhtml body #site :is(.bf-map-pin){background:#303030!important;color:#fff!important;border-color:#d9b685!important}\nhtml body #site .bf-map-pin[aria-pressed=true]{background:#895050!important;color:#fff!important}\nhtml body #site :is(.bf-char img,.bf-bts img,.bf-map-wrap){background-color:#242424!important}\nhtml body #site :is(.bfr-card:hover,.bfi-list a:hover,.bf-char:hover){background:#2c2c2c!important}\nhtml body #site :is(.bfi-folder,.bfi-notice,.bfi-reader article){--bfi-ink:#f3f1ed;--bfi-paper:#202020}\nhtml body #site .bfi-folder::before{background:#202020!important;color:#d4d0ca!important;border-color:#ffffff26!important}\nhtml body #site :is(.bfi-kicker,.bfi-lead,.bfi-file-head>span,.bfi-list small,.bfi-notice p,.bfi-fiction,.bfi-reader .legal-content,.bfi-reader .legal-content p,.bfi-signoff){color:#c5c2c0!important}\nhtml body #site :is(.bfi-page h1.bfr-heading,.bfi-file-head h2,.bfi-list a,.bfi-notice h2,.bfi-reader .legal-content h3,.bfi-reader>.bfr-back,.bfi-signoff a){color:#f3f1ed!important;text-shadow:none!important}\nhtml body #site :is(.bfi-num,.bfi-arrow,.bfi-notice-label,.bfi-speech cite,.bfi-reader .legal-content a,.bfi-stamp){color:#e7a5a5!important}\nhtml body #site :is(.bfi-speech,.bfi-speech::before,.bfi-reader>.bfr-back){background:#303030!important;color:#f3f1ed!important;border-color:#ffffff26!important}\nhtml body #site .bfi-stamp{background:#202020ed!important;border-color:#e7a5a5!important}\nhtml body #site .hero-copy.shell{background:#181818f5!important;color:#f3f1ed!important}\nhtml body #site .hero{border-color:#ffffff20!important;box-shadow:none!important}\nhtml body #site :is(.hero .kicker,.hero .bfw-ribbon,.trailer-badge,.legal-badge,.rating-mark,.nav-status){background:#303030!important;color:#f3f1ed!important;border-color:#ffffff30!important;box-shadow:none!important}\nhtml body #site .hero .btn:not(.ghost){background:#895050!important;color:#fff!important;border-color:#b57373!important}\nhtml body #site :is(.bfw-ribbon strong,.bfw-ribbon small,.bfw-controls small,.bfw-postmark){color:#e3ddda!important}\nhtml body #site #mikulas-focim>div:first-child>span:last-child{color:#f3f1ed!important;text-shadow:0 1px 3px #000}\nhtml body #site #mikulas-focim video{border-color:#ffffff30!important;background:#141414!important}\nhtml body #site #bfh-header .bfh-watch{background:#303030!important;color:#fff!important;border:1px solid #ffffff30!important}\nhtml body #site #bfh-header .bfh-watch:hover{background:#414141!important}\nhtml body :is(.age-card,dialog,.legal-fallback article){background:#1b1b1bf7!important;color:#f3f1ed!important;border-color:#ffffff30!important;box-shadow:none!important}\nhtml body .age-card :is(.wordmark,.wordmark span,.rating-mark,h2,p,.age-note,.age-legal a){color:#f3f1ed!important}\nhtml body .age-card :is(.rating-mark,.bfw-ribbon,.btn.ghost){background:#303030!important;border-color:#ffffff30!important;box-shadow:none!important}\nhtml body .age-card :is(.bfw-ribbon strong,.bfw-ribbon small,.bfw-controls small){color:#d6d3d0!important}\nhtml body .age-card .btn:not(.ghost){background:#895050!important;color:#fff!important;border-color:#b57373!important}\nhtml body :is(dialog,.legal-fallback article) :is(h2,h3,p,.legal-content,.bf-note){color:#eee!important}\nhtml body :is(dialog,.legal-fallback article) a:not(.btn){color:#e6b4a1!important}\nhtml body :is(dialog,.legal-fallback article) :is(.close,.bf-close,.btn.ghost){background:#303030!important;color:#fff!important;border-color:#ffffff30!important}\nhtml body #site #milan-telefonja .bfm-phone-quick button[aria-pressed=true]{background:#373737!important;color:#fff!important}\nhtml body #site #milan-telefonja .bfm-contacts button{background:transparent!important}\nhtml body #site #milan-telefonja .bfm-gallery button{background:#303236!important;color:#eee!important}\nhtml body #site #milan-telefonja .bfm-phone-head{background:#292b2e!important}\nhtml body #site #milan-telefonja .bfm-phone-screen{background:#202124!important}\nhtml body #site #milan-telefonja .bfm-bubble.mine{background:#34584b!important}\nhtml body #site #milan-telefonja .bfm-phone-quick button,html body #site #milan-telefonja .bfm-phone-quick a{border:0!important}\n@media(max-width:600px){html body #site :is(.bf-panel,.bfm-panel,#epizodok,#elozetes,#mikulas-focim):not(#milan-telefonja){padding:8px 0!important}html body #site :is(.bfr-home,.bfr-directory){padding:14px 0!important}}\n</style>".encode('utf-8')
def with_dark_site(data):
 return data.replace(b'</body>',DARK_SITE_STYLE+b'</body>',1)

SPECIALS_STYLE="<style id=\"bf-specials-style\">\nhtml body #site #epizodok .bfs-specials{margin:0 0 34px;padding:0;display:block;color:#f5f5f5}\nhtml body #site #epizodok .bfs-head{display:flex;align-items:end;justify-content:space-between;gap:12px;margin:0 0 14px}\nhtml body #site #epizodok .bfs-head h2{font:750 clamp(23px,3vw,34px)/1.15 Arial,sans-serif!important;letter-spacing:-.7px!important;color:#fff!important;margin:0!important;transform:none!important;text-shadow:0 2px 6px #000!important}\nhtml body #site #epizodok .bfs-head p{font:400 13px/1.5 Arial,sans-serif;color:#eee!important;text-shadow:0 1px 5px #000;margin:5px 0 0}\nhtml body #site #epizodok .bfs-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}\nhtml body #site #epizodok .bfs-item{display:grid;grid-template-columns:90px minmax(0,1fr);align-items:stretch;min-width:0;background:#191919f5!important;border:1px solid #ffffff26;border-radius:6px;overflow:hidden;color:#f3f3f3!important}\nhtml body #site #epizodok .bfs-date{display:flex;flex-direction:column;justify-content:center;align-items:center;gap:4px;padding:15px 7px;background:#623635;border-right:1px solid #ffffff15;text-align:center;color:#fff}\nhtml body #site #epizodok .bfs-item:nth-child(2) .bfs-date{background:#30483e}\nhtml body #site #epizodok .bfs-date strong{font:750 36px/1 Arial,sans-serif}\nhtml body #site #epizodok .bfs-date span{font:650 11px/1.2 Arial,sans-serif;letter-spacing:1px}\nhtml body #site #epizodok .bfs-body{padding:16px;min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:7px}\nhtml body #site #epizodok .bfs-status{font:600 10px/1.2 Arial,sans-serif;letter-spacing:.7px;color:#d9b685}\nhtml body #site #epizodok .bfs-body h3{margin:0!important;font:750 19px/1.2 Arial,sans-serif!important;color:#fff!important;text-shadow:none!important}\nhtml body #site #epizodok .bfs-body p{margin:0;font:400 13px/1.5 Arial,sans-serif;color:#bdbdbd!important}\nhtml body #site #epizodok .bfs-link{display:inline-flex;align-items:center;gap:7px;margin-top:5px;padding:8px 11px;background:#303030!important;border:1px solid #ffffff26;border-radius:4px;color:#fff!important;font:650 12px/1.3 Arial,sans-serif;text-decoration:none}\nhtml body #site #epizodok .bfs-link:hover{background:#434343!important}\nhtml body #site #epizodok .bfs-divider{border:0;border-bottom:1px solid #ffffff32;margin:24px 0 0}\n@media(max-width:680px){html body #site #epizodok .bfs-grid{grid-template-columns:1fr;gap:10px}html body #site #epizodok .bfs-item{grid-template-columns:76px minmax(0,1fr)}html body #site #epizodok .bfs-body{padding:12px}html body #site #epizodok .bfs-specials{margin-bottom:24px}}\n</style>".encode('utf-8')
SPECIALS_SECTION="<section class=\"bfs-specials\" id=\"bf-specials\" aria-labelledby=\"bfs-title\"><div class=\"bfs-head\"><div><h2 id=\"bfs-title\">Különkiadások</h2><p>Ünnepi és egyéb extra részek, az évadoktól függetlenül.</p></div></div><div class=\"bfs-grid\"><article class=\"bfs-item\"><div class=\"bfs-date\"><span>DECEMBER</span><strong>06</strong><span>2026</span></div><div class=\"bfs-body\"><span class=\"bfs-status\" id=\"bf-premiere-state\">PREMIER · DECEMBER 6. 00:00 · 16+</span><h3>A Mikulás nem jön</h3><p>Mikulás-különkiadás · 13 perc 8 mp</p><p id=\"bf-premiere-clock\" role=\"status\">Premier: 2026. december 6., 00:00 (magyar idő)</p><button class=\"bfs-link\" id=\"bf-premiere-watch\" type=\"button\" disabled hidden>▶ Teljes rész lejátszása</button><a class=\"bfs-link\" href=\"#mikulas-focim\">▶ Főcím · 0:08</a></div></article><article class=\"bfs-item\"><div class=\"bfs-date\"><span>DECEMBER</span><strong>–</strong><span>2026</span></div><div class=\"bfs-body\"><span class=\"bfs-status\">TERVEZETT · 16+</span><h3>Karácsonyi különkiadás</h3><p>Ünnepi különrész. A pontos premierdátum később érkezik.</p></div></article></div><div id=\"bf-premiere-player\" hidden><h3>A Mikulás nem jön</h3><video id=\"bf-premiere-video\" controls playsinline preload=\"none\" aria-label=\"A Mikulás nem jön – teljes epizód\"></video><p id=\"bf-premiere-error\" role=\"status\"></p></div><hr class=\"bfs-divider\"></section>".encode('utf-8')
PREMIERE_STYLE_SCRIPT="<style id=\"bf-premiere-style\">#bf-premiere-player[hidden],#bf-premiere-watch[hidden]{display:none!important}#bf-premiere-player{background:#191919;color:#fff;padding:16px;margin:16px 0;border:1px solid #ffffff26;border-radius:6px}#bf-premiere-player video{width:100%;aspect-ratio:16/9;background:#000;display:block;margin:12px 0 0}#bf-premiere-clock{font-variant-numeric:tabular-nums}#bf-premiere-watch:not(:disabled){background:#895050!important;border-color:#b57373!important;cursor:pointer}</style><script id=\"bf-premiere-script\">(()=>{'use strict';const by=id=>document.getElementById(id),state=by('bf-premiere-state'),clock=by('bf-premiere-clock'),watch=by('bf-premiere-watch'),panel=by('bf-premiere-player'),video=by('bf-premiere-video');if(!watch||!video)return;let snapshot=null,received=0,busy=false;const fmt=n=>String(n).padStart(2,'0');function tick(){if(!snapshot)return;const left=Math.max(0,Math.ceil(snapshot.opens_at-snapshot.now-(performance.now()-received)/1000));if(left>0){clock.textContent='Premierig: '+fmt(Math.floor(left/3600))+':'+fmt(Math.floor(left/60)%60)+':'+fmt(left%60);state.textContent='PREMIER · DEC. 6. 00:00 · 16+';watch.hidden=true;watch.disabled=true;}else if(snapshot.available){clock.textContent='A teljes epizód elérhető.';state.textContent='MEGNÉZHETŐ · 16+';watch.hidden=false;watch.disabled=false;}else{clock.textContent=snapshot.ready?'A premier megnyitása…':'A videó feltöltése még nem fejeződött be.';watch.hidden=true;watch.disabled=true;}}async function sync(){if(busy)return;busy=true;try{const r=await fetch('/api/mikulas-premiere',{cache:'no-store',credentials:'omit'});if(!r.ok)throw Error('status');snapshot=await r.json();received=performance.now();tick()}catch(e){if(!snapshot)clock.textContent='Premier: december 6. 00:00. Az állapot még nem ellenőrizhető.'}finally{busy=false}}watch.addEventListener('click',async()=>{if(!by('gate-accepted')?.checked)return;await sync();if(!snapshot?.available)return;panel.hidden=false;if(!video.getAttribute('src'))video.src='/assets/mikulas-2026.mp4';video.play().catch(()=>{});panel.scrollIntoView({block:'nearest',behavior:'smooth'})});video.addEventListener('error',()=>{by('bf-premiere-error').textContent='A videó jelenleg nem tölthető be. Próbáld újra.'});sync();setInterval(()=>{tick();if(snapshot&& !snapshot.available && snapshot.opens_at-snapshot.now-(performance.now()-received)/1000<=0)sync()},1000);setInterval(sync,10000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync()})})();</script>".encode('utf-8')
PREMIERE_AT=1796511600
PREMIERE_ROOT=ROOT/'premieres'
PREMIERE_NAME='premiere/mikulas-2026.mp4'
PREMIERE_URL='/assets/mikulas-2026.mp4'
PREMIERE_PATH=PREMIERE_ROOT/'site'/'assets'/'mikulas-2026.mp4'
PREMIERE_SHA='597b6ea74f12d3226b386cb63b2742560607e99558c714b4791da7ac8a32487f'
PREMIERE_SIZE=27567146
def premiere_state():
 now=time.time()
 ready=PREMIERE_PATH.is_file() and PREMIERE_PATH.stat().st_size==PREMIERE_SIZE
 return {'now':now,'opens_at':PREMIERE_AT,'ready':ready,'available':ready and now>=PREMIERE_AT}
def with_specials(data):
 if b'id="bf-specials"' in data:return data
 target=re.search(rb'<section\b[^>]*\bid="epizodok"[^>]*>',data)
 if not target:return data
 data=data[:target.end()]+SPECIALS_SECTION+data[target.end():]
 return data.replace(b'</body>',SPECIALS_STYLE+PREMIERE_STYLE_SCRIPT+b'</body>',1)


ART=base64.b64decode(pathlib.Path(__file__).with_name('artwork.webp.b64').read_text(),validate=True)
if hashlib.sha256(ART).hexdigest()!='988b539d8e456f89ee5502620d12b17f0bffc603e4aa97b44b125b1f35979fbf':raise RuntimeError('Artwork checksum mismatch')
ART_URL='assets/867404911cd1.webp'
ART_VERSION='paper-v4-988b539d'

LOGO=base64.b64decode(pathlib.Path(__file__).with_name('icon.webp.b64').read_text(),validate=True)
if hashlib.sha256(LOGO).hexdigest()!='64de79eec6de4b8bef66d2099e6a492c7c63bed99880e916128812f540dc9b97':raise RuntimeError('Icon checksum mismatch')
LOGO_HEAD="<link rel=\"icon\" type=\"image/webp\" href=\"/assets/butyok-icon.webp?v=2\"><link rel=\"apple-touch-icon\" href=\"/assets/butyok-icon.webp?v=2\"><style>.wordmark.bf-branded{display:inline-grid!important;grid-template-columns:auto auto;align-items:center;gap:8px;white-space:nowrap;line-height:1}.wordmark.bf-branded .bf-logo{display:block;width:1.75em;height:1.75em;max-width:none;object-fit:contain;filter:drop-shadow(1px 2px 0 #291b3b33)}.wordmark.bf-branded .bf-word{color:inherit;display:block}.age-card .wordmark.bf-branded{justify-content:center}.wordmark.bf-branded .bf-word small{white-space:normal}@media(max-width:540px){.wordmark.bf-branded{gap:5px}.wordmark.bf-branded .bf-logo{width:1.45em;height:1.45em}}</style>".encode('utf-8')
SEASONAL_ROOT=ROOT/'seasonal_media'
MIKULAS_BYTES=base64.b64decode(pathlib.Path(__file__).with_name('mikulas.mp4.b64').read_text(),validate=True)
if hashlib.sha256(MIKULAS_BYTES).hexdigest()!='92764b9d9b266eba81a97d90f3ebd9a534015ac25e5e447735a5e042ac9c58c9':raise RuntimeError('Mikulas media checksum mismatch')
MIKULAS_PATH=SEASONAL_ROOT/'site'/'assets'/'mikulas-focim.mp4'
MIKULAS_PATH.parent.mkdir(parents=True,exist_ok=True)
if not MIKULAS_PATH.is_file() or hashlib.sha256(MIKULAS_PATH.read_bytes()).digest()!=hashlib.sha256(MIKULAS_BYTES).digest():
 temp=MIKULAS_PATH.with_suffix('.tmp')
 temp.write_bytes(MIKULAS_BYTES)
 os.replace(temp,MIKULAS_PATH)
MIKULAS_SECTION="<section id=\"mikulas-focim\" class=\"section bf-panel\" style=\"margin:22px auto 28px;max-width:1180px;padding:clamp(14px,3vw,26px);border:2px solid #264c40;border-radius:16px;background:#fff9e9;color:#253b34;scroll-margin-top:100px\"><div style=\"display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:12px\"><span style=\"font-size:11px;letter-spacing:.13em;background:#a6313b;color:white;padding:6px 10px;border-radius:4px;font-weight:900\">MIKULÁS KÜLÖNKIADÁS · 2026</span><span style=\"font-size:12px;font-weight:800;color:#52675a\">0:08 · FŐCÍM</span></div><h2 style=\"font-size:clamp(25px,4vw,43px);line-height:1.1;margin:0 0 8px;color:#253b34\">Bütyökfalva – Mikulás-főcím</h2><p style=\"font-size:14px;color:#52675a;margin:0 0 16px\">A Mikulás-különkiadás hivatalos nyitóanimációja.</p><video controls playsinline preload=\"metadata\" aria-label=\"Bütyökfalva Mikulás-főcím\" style=\"display:block;width:100%;max-width:800px;margin:auto;aspect-ratio:910/512;background:#171d1b;border:2px solid #264c40;border-radius:10px\" poster=\"/assets/867404911cd1.webp?v=paper-v4-988b539d\"><source src=\"/assets/mikulas-focim.mp4\" type=\"video/mp4\">A böngésződ nem támogatja a videólejátszást.</video></section>".encode('utf-8')
def with_mikulas(data):
 if b'id="mikulas-focim"' in data:return data
 target=re.search(rb'<section\b[^>]*\bid="butyoklive"[^>]*>',data)
 if not target:target=re.search(rb'<section\b[^>]*\bid="elozetes"[^>]*>',data)
 if target:return data[:target.start()]+MIKULAS_SECTION+data[target.start():]
 return data.replace(b'</main>',MIKULAS_SECTION+b'</main>',1)
TOKEN=os.environ.get('SITE_UPLOAD_TOKEN','')
FORM=b'''<!doctype html><meta charset=utf-8><title>Butyokfalva telepito V3</title><style>body{font:18px system-ui;max-width:680px;margin:60px auto;padding:20px}input,button{padding:10px;margin:8px}progress{width:100%}pre{white-space:pre-wrap}</style><h1>Butyokfalva telepito V3</h1><p>Teljes oldal vagy kepcsere ZIP (512 KB / keres).</p><input type=password id=p placeholder="Telepitesi kod"><input type=file id=f accept=".zip"><button id=b>Telepites</button><progress id=g value=0 max=100></progress><pre id=s></pre><script>b.onclick=async()=>{if(!f.files[0])return;b.disabled=true;const file=f.files[0],id=crypto.randomUUID(),step=524288;try{for(let i=0;i<file.size;i+=step){let end=Math.min(i+step,file.size);let r=await fetch('/install?session='+id+'&offset='+i+'&total='+file.size,{method:'POST',headers:{Authorization:'Bearer '+p.value,'Content-Type':'application/octet-stream'},body:file.slice(i,end)});if(!r.ok)throw Error('HTTP '+r.status+' - '+(await r.text()).slice(0,200));g.value=100*end/file.size;s.textContent='Feltoltve: '+Math.round(g.value)+'%';}s.textContent='Sikeres telepites!';location.href='/';}catch(e){s.textContent=e.message;b.disabled=false}}</script>'''
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'site'),**kw)
 def reply(self,status,body,typ='text/plain; charset=utf-8'):
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def log_request(self,code='-',size='-'):
  if urlsplit(self.path).path not in PATHS:super().log_request(code,size)
 def end_headers(self):
  if urlsplit(self.path).path in (PREMIERE_URL,'/api/mikulas-premiere'):self.send_header('Cache-Control','private, no-store, max-age=0')
  if urlsplit(self.path).path in PATHS or urlsplit(self.path).path in ('/','/index.html','/install','/assets/867404911cd1.webp','/assets/butyok-icon.webp','/favicon.ico'):self.send_header('Cache-Control','no-store')
  super().end_headers()
 def do_GET(self):
  path=urlsplit(self.path).path
  if path=='/api/mikulas-premiere':return self.reply(200,json.dumps(premiere_state()).encode(),'application/json; charset=utf-8')
  if path==PREMIERE_URL:
   if not premiere_state()['available']:return self.reply(404,b'Premiere not available')
   if serve_video(self,PREMIERE_ROOT):return
   return self.reply(404,b'Video unavailable')
  if urlsplit(self.path).path==SITE_BG_URL:return self.reply(200,SITE_BG,'image/webp')
  if handle_count(self,ROOT):return
  if urlsplit(self.path).path in ('/assets/butyok-icon.webp','/favicon.ico'):return self.reply(200,LOGO,'image/webp')
  if self.path.split('?')[0]=='/health':return self.reply(200,b'OK')
  if self.path.split('?')[0]=='/install':return self.reply(200,FORM,'text/html; charset=utf-8')
  if not (ROOT/'site'/'index.html').is_file():return self.reply(200,FORM,'text/html; charset=utf-8')
  path=urlsplit(self.path).path
  if path=='/assets/mikulas-focim.mp4' and serve_video(self,SEASONAL_ROOT):return
  if path=='/'+ART_URL:return self.reply(200,ART,'image/webp')
  if path in ('/','/index.html'):
   html=(ROOT/'site'/'index.html').read_bytes().replace(('src="'+ART_URL+'"').encode(),('src="/'+ART_URL+'?v='+ART_VERSION+'"').encode())
   html=html.replace(b'</head>',LOGO_HEAD+b'</head>',1)
   html=re.sub(rb'(<(?:a|div)[^>]*class=")wordmark("[^>]*>)(.*?)(</(?:a|div)>)',lambda m:m.group(1)+b'wordmark bf-branded'+m.group(2)+b'<img class="bf-logo" alt="" src="/assets/butyok-icon.webp?v=2"><span class="bf-word">'+m.group(3)+b'</span>'+m.group(4),html,flags=re.S)
   return self.reply(200,with_specials(with_dark_site(decorate_header(with_site_background(decorate_navigation(with_mikulas(decorate_winter(decorate(enrich(html,ROOT))))))))),'text/html; charset=utf-8')
  if serve_video(self,ROOT):return
  return super().do_GET()
 def do_HEAD(self):
  if urlsplit(self.path).path==PREMIERE_URL:
   if premiere_state()['available'] and serve_video(self,PREMIERE_ROOT):return
   self.send_response(404);self.send_header('Content-Length','0');self.end_headers();return
  if urlsplit(self.path).path==SITE_BG_URL:
   self.send_response(200);self.send_header('Content-Type','image/webp');self.send_header('Content-Length',str(len(SITE_BG)));self.end_headers();return
  if urlsplit(self.path).path=='/assets/mikulas-focim.mp4' and serve_video(self,SEASONAL_ROOT):return
  if serve_video(self,ROOT):return
  return super().do_HEAD()
 def do_POST(self):
  if handle_count(self,ROOT):return
  if self.path.split('?')[0]!='/install' or not TOKEN or not hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+TOKEN):return self.reply(403,b'Forbidden')
  try:
   n=int(self.headers.get('Content-Length','0'))
   q=parse_qs(urlsplit(self.path).query)
   sid=q.get('session',[''])[0]
   if not re.fullmatch(r'[0-9a-f-]{36}',sid):return self.reply(400,b'Invalid session')
   off=int(q['offset'][0]); total=int(q['total'][0])
   if not 0<n<=524288 or not 0<total<=50*1024*1024 or off<0 or off+n>total:return self.reply(413,b'Invalid size')
   chunk=self.rfile.read(n)
   if len(chunk)!=n:return self.reply(400,b'Incomplete chunk')
   part=ROOT/(sid+'.part')
   with LOCK:
    if off==0:
     with part.open('wb') as out:out.write(chunk)
    else:
     if not part.exists() or part.stat().st_size!=off:return self.reply(409,b'Invalid offset')
     with part.open('ab') as out:out.write(chunk)
   if off+n<total:return self.reply(200,b'Chunk OK')
   with zipfile.ZipFile(part) as z:
    names=z.namelist()
    if names==[PREMIERE_NAME]:
     if z.getinfo(PREMIERE_NAME).file_size!=PREMIERE_SIZE:raise ValueError('Invalid premiere video size')
     video=z.read(PREMIERE_NAME)
     if hashlib.sha256(video).hexdigest()!=PREMIERE_SHA:raise ValueError('Invalid premiere video checksum')
     with LOCK:
      PREMIERE_PATH.parent.mkdir(parents=True,exist_ok=True)
      tmp=PREMIERE_PATH.with_suffix('.tmp')
      tmp.write_bytes(video)
      os.replace(tmp,PREMIERE_PATH)
     part.unlink(missing_ok=True)
     return self.reply(200,b'Premiere video installed')
    if names==['assets/867404911cd1.webp']:
     target=ROOT/'site'/'assets'/'867404911cd1.webp'
     if not target.is_file():raise ValueError('Install the full site first')
     if z.getinfo(names[0]).file_size>5*1024*1024:raise ValueError('Image too large')
     picture=z.read(names[0])
     if picture[:4]!=b'RIFF' or picture[8:12]!=b'WEBP':raise ValueError('Invalid WebP')
     with LOCK:
      tmp=target.with_suffix('.tmp')
      tmp.write_bytes(picture)
      os.replace(tmp,target)
     part.unlink(missing_ok=True)
     return self.reply(200,b'Image updated')
    if 'index.html' not in names or 'assets/elozetes.mp4' not in names or sum(i.file_size for i in z.infolist())>100*1024*1024:raise ValueError('Invalid ZIP')
    for name in names:
     p=pathlib.PurePosixPath(name)
     if p.is_absolute() or '..' in p.parts or '\\' in name or (name not in ('index.html','OLVASD_EL.txt') and not (len(p.parts)==2 and p.parts[0]=='assets' and p.suffix.lower() in ('.webp','.mp4','.png','.jpg','.css','.js'))):raise ValueError('Invalid path')
    with tempfile.TemporaryDirectory(dir=ROOT) as d:
     z.extractall(d)
     target=ROOT/'site'
     if target.exists():shutil.rmtree(target)
     shutil.move(d,target)
   part.unlink(missing_ok=True)
   return self.reply(200,b'Installed')
  except Exception as e:return self.reply(400,str(e).encode())
ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),Handler).serve_forever()
