import json, re, pathlib, shutil, html
from urllib.parse import urlsplit, unquote

FRAGMENT = pathlib.Path(__file__).with_name('world.html').read_text(encoding='utf-8')
LIVE = pathlib.Path(__file__).with_name('live.html').read_text(encoding='utf-8')
MEDIA = pathlib.Path(__file__).with_name('media.html').read_text(encoding='utf-8')
LIVE_MARKER = '<section class="section bf-panel" id="kulisszak">'
CATALOG = [
 {'season':1,'number':1,'title':'A 8.B nem létezik','description':'Tanévnyitó Bütyökfalván. Milán a régi osztálytermükben Mari nénit találja a padjában, a táblán pedig az áll: ÜGYFÉLFOGADÁS. A premier még nincs bejelentve.','poster':'/assets/7d62de38e9df.webp','video':'','duration':''},
 {'season':1,'number':2,'title':'2. epizód','description':'A folytatás címe és története még nincs bejelentve.','poster':'/assets/591dc4e868d6.webp','video':'','duration':''},
 {'season':1,'number':3,'title':'3. epizód','description':'További részletek később.','poster':'/assets/867404911cd1.webp?v=paper-v4-988b539d','video':'','duration':''},
]

def catalog(root):
    out=[dict(e) for e in CATALOG]
    # Optional catalog file lives in the code repository; only approved local videos are listed as watchable.
    catalog_file=pathlib.Path(__file__).with_name('episodes.json')
    if catalog_file.is_file():
        data=json.loads(catalog_file.read_text(encoding='utf-8'))
        if isinstance(data,list): out=data
    for e in out:
        name=f"s{int(e['season']):02d}e{int(e['number']):02d}.mp4"
        path=root/'site'/'assets'/name
        e['video']='/assets/'+name if path.is_file() else ''
    return out

def enrich(data,root):
    s=data.decode('utf-8')
    # One main navigation shortcut on desktop; explicit entries in mobile navigation.
    s=re.sub(r'(<nav\b[^>]*class="navlinks"[^>]*>)(.*?)(</nav>)',lambda m:m[1]+m[2]+'<a class="bf-extra-nav" href="#bf-vilag">Felfedezés</a>'+m[3],s,count=1,flags=re.S)
    s=re.sub(r'(<nav\b[^>]*id="mobile-menu"[^>]*>)(.*?)(</nav>)',lambda m:m[1]+m[2]+'<a href="#karakterek">Karakterlexikon</a><a href="#faluterkep">Falutérkép</a><a href="#kulisszak">Kulisszák mögött</a>'+m[3],s,count=1,flags=re.S)
    # Ensure no duplicate integration even when an updated full ZIP is later uploaded.
    if 'id="bf-world-style"' not in s:
        s=s.replace('</main>',FRAGMENT+'</main>',1)
    if 'id="butyoklive"' not in s and LIVE_MARKER in s:
        # Place LIVE directly below the hero/announcement strip, before the trailer.
        top=re.search(r'<section\b[^>]*\bid="elozetes"[^>]*>',s)
        if top:
            s=s[:top.start()]+'<div class="bf-world bf-live-top" style="padding-bottom:0">'+LIVE+'</div>'+s[top.start():]
        else:
            s=s.replace(LIVE_MARKER,LIVE+LIVE_MARKER,1)
        s=s.replace('<a href="#kulisszak">Kulisszák mögött</a>','<a href="#butyoklive">● LIVE</a><a href="#kulisszak">Kulisszák mögött</a>')
    records=json.dumps(catalog(root),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    if 'id="bf-media"' not in s:
        media=MEDIA.replace('<script type="application/json" id="bfm-catalog">[]</script>', '<script type="application/json" id="bfm-catalog">'+records+'</script>',1)
        target=re.search(r'<section\b[^>]*\bid="epizodok"[^>]*>',s)
        if target:
            s=s[:target.start()]+media+s[target.start():]
        else:
            s=s.replace('</main>',media+'</main>',1)
        s=s.replace('<a class="bf-extra-nav" href="#bf-vilag">Felfedezés</a>','<a class="bf-extra-nav" href="#butyoktv">BütyökTV</a><a class="bf-extra-nav" href="#bf-vilag">Felfedezés</a>',1)
        s=re.sub(r'(<nav\b[^>]*id="mobile-menu"[^>]*>)',lambda m:m[1]+'<a href="#butyoktv">BütyökTV</a><a href="#milan-telefonja">Milán telefonja</a><a href="#falusi-hirek">Falusi hírek</a>',s,count=1)
    s=re.sub(r'const episodes=\[.*?\];','const episodes='+records+';',s,count=1,flags=re.S)
    # Existing episode search/filter/player stays in place. Enrich metadata and add a real next-episode control.
    s=s.replace('Az első évad készül. A részek itt jelennek meg.','Az első évad készül. Itt találod a részeket és a megjelenési állapotukat.')
    s=s.replace('<p class="count" id="episode-count"','<a class="btn ghost bf-trailer-link" href="#elozetes">▶ Nézd meg az előzetest · 0:57</a><p class="count" id="episode-count"',1)
    s=s.replace("let body=node('div','ep-body'),button=", "let body=node('div','ep-body'),button=")
    s=s.replace('body.append(node(\'div\',\'ep-meta\',e.season+\'. ÉVAD · \'+e.number+\'. RÉSZ · 16+\'),node(\'h3\',\'\',e.title),node(\'p\',\'\',e.description),button);',"body.append(node('div','ep-meta',e.season+'. ÉVAD · '+e.number+'. RÉSZ · 16+'),node('h3','',e.title),node('p','',e.description),node('span','bf-ep-duration',e.duration|| (e.video?'Játékidő a lejátszóban':'Játékidő: később')),button);")
    s=s.replace("(e.video?'Megnézhető':'Premier időpontja még nincs bejelentve');$('detail-description')", "(e.video?'Megnézhető':'Premier időpontja még nincs bejelentve')+(e.duration?' · '+e.duration:'');$('detail-description')")
    s=s.replace('<p id="video-status" role="status"></p>','<p id="video-status" role="status"></p><p id="bf-playing-time" class="bf-ep-duration"></p><button id="bf-fullscreen" type="button" class="btn ghost">Teljes képernyő</button> <button id="bf-next" type="button" class="btn bf-next" hidden>Következő rész →</button>',1)
    s=s.replace("function play(e){if(!agePassed||!e.video)return;let v=$('video');", "function play(e){if(!agePassed||!e.video)return;currentEpisode=e;let v=$('video');$('bf-playing-time').textContent='';let nxt=episodes.find(x=>x.season===e.season&&x.number===e.number+1&&x.video);$('bf-next').hidden=!nxt;$('bf-next').onclick=()=>{if(nxt){$('player').close();play(nxt)}};")
    # Close and immediately reopen would fire a queued close event against the new video; defer next playback to that event.
    s=s.replace("$('player').close();play(nxt)","$('player').addEventListener('close',()=>play(nxt),{once:true});$('player').close()")
    s=s.replace("render();syncGate();document.documentElement.classList.add(\"js-ready\");", "$('video').addEventListener('loadedmetadata',()=>{let t=$('video').duration;if(Number.isFinite(t))$('bf-playing-time').textContent='Játékidő: '+Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')});$('bf-fullscreen').addEventListener('click',()=>{const v=$('video');if(v.requestFullscreen)v.requestFullscreen().catch(()=>{});else if(v.webkitEnterFullscreen)v.webkitEnterFullscreen()});render();syncGate();document.documentElement.classList.add(\"js-ready\");")
    # All dialogs in old JS assume a .close element; the world dialog includes one.
    s=s.replace('</head>','<style>.bf-world .bf-close{position:static!important;margin:0!important}.bf-world{margin-top:24px}.bf-world .bf-panel{padding-top:clamp(16px,3vw,34px)}.bf-world dialog h2{color:#30243c}.bf-world dialog .bf-close{float:right}.bf-world .bf-char img{object-position:center}</style></head>',1)
    return s.encode('utf-8')

def serve_video(handler,root):
    path=unquote(urlsplit(handler.path).path)
    if not re.fullmatch(r'/assets/[A-Za-z0-9_-]+\.mp4',path): return False
    f=root/'site'/path.lstrip('/')
    if not f.is_file(): return False
    size=f.stat().st_size
    if not size: return False
    start,end=0,size-1
    header=handler.headers.get('Range')
    if header:
        m=re.fullmatch(r'bytes=(\d*)-(\d*)',header.strip())
        if not m or (not m[1] and not m[2]):
            handler.send_response(416);handler.send_header('Content-Range',f'bytes */{size}');handler.send_header('Content-Length','0');handler.end_headers();return True
        if m[1]:
            start=int(m[1]);end=min(int(m[2]),size-1) if m[2] else size-1
        else:
            start=max(0,size-int(m[2]));end=size-1
        if start>end or start>=size:
            handler.send_response(416);handler.send_header('Content-Range',f'bytes */{size}');handler.send_header('Content-Length','0');handler.end_headers();return True
    handler.send_response(206 if header else 200)
    handler.send_header('Content-Type','video/mp4');handler.send_header('Accept-Ranges','bytes');handler.send_header('Content-Length',str(end-start+1))
    if header: handler.send_header('Content-Range',f'bytes {start}-{end}/{size}')
    handler.end_headers()
    if handler.command!='HEAD':
        try:
            with f.open('rb') as src:
                src.seek(start);remaining=end-start+1
                while remaining:
                    b=src.read(min(remaining,256*1024))
                    if not b:break
                    handler.wfile.write(b);remaining-=len(b)
        except (BrokenPipeError,ConnectionResetError):pass
    return True
