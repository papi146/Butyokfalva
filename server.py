import os, io, zipfile, pathlib, tempfile, shutil, hmac, re, threading, base64, hashlib
LOCK=threading.Lock()
from urllib.parse import urlsplit, parse_qs
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from bf_world_patch import enrich, serve_video
from bf_counts import handle_count, decorate, PATHS
from bf_winter import decorate_winter
ROOT=pathlib.Path('/data/butyokfalva')
ROOT.mkdir(parents=True,exist_ok=True)
ART=base64.b64decode(pathlib.Path(__file__).with_name('artwork.webp.b64').read_text(),validate=True)
if hashlib.sha256(ART).hexdigest()!='988b539d8e456f89ee5502620d12b17f0bffc603e4aa97b44b125b1f35979fbf':raise RuntimeError('Artwork checksum mismatch')
ART_URL='assets/867404911cd1.webp'
ART_VERSION='paper-v4-988b539d'

LOGO=base64.b64decode(pathlib.Path(__file__).with_name('icon.webp.b64').read_text(),validate=True)
if hashlib.sha256(LOGO).hexdigest()!='64de79eec6de4b8bef66d2099e6a492c7c63bed99880e916128812f540dc9b97':raise RuntimeError('Icon checksum mismatch')
LOGO_HEAD="<link rel=\"icon\" type=\"image/webp\" href=\"/assets/butyok-icon.webp?v=2\"><link rel=\"apple-touch-icon\" href=\"/assets/butyok-icon.webp?v=2\"><style>.wordmark.bf-branded{display:inline-grid!important;grid-template-columns:auto auto;align-items:center;gap:8px;white-space:nowrap;line-height:1}.wordmark.bf-branded .bf-logo{display:block;width:1.75em;height:1.75em;max-width:none;object-fit:contain;filter:drop-shadow(1px 2px 0 #291b3b33)}.wordmark.bf-branded .bf-word{color:inherit;display:block}.age-card .wordmark.bf-branded{justify-content:center}.wordmark.bf-branded .bf-word small{white-space:normal}@media(max-width:540px){.wordmark.bf-branded{gap:5px}.wordmark.bf-branded .bf-logo{width:1.45em;height:1.45em}}</style>".encode('utf-8')
TOKEN=os.environ.get('SITE_UPLOAD_TOKEN','')
FORM=b'''<!doctype html><meta charset=utf-8><title>Butyokfalva telepito V3</title><style>body{font:18px system-ui;max-width:680px;margin:60px auto;padding:20px}input,button{padding:10px;margin:8px}progress{width:100%}pre{white-space:pre-wrap}</style><h1>Butyokfalva telepito V3</h1><p>Teljes oldal vagy kepcsere ZIP (512 KB / keres).</p><input type=password id=p placeholder="Telepitesi kod"><input type=file id=f accept=".zip"><button id=b>Telepites</button><progress id=g value=0 max=100></progress><pre id=s></pre><script>b.onclick=async()=>{if(!f.files[0])return;b.disabled=true;const file=f.files[0],id=crypto.randomUUID(),step=524288;try{for(let i=0;i<file.size;i+=step){let end=Math.min(i+step,file.size);let r=await fetch('/install?session='+id+'&offset='+i+'&total='+file.size,{method:'POST',headers:{Authorization:'Bearer '+p.value,'Content-Type':'application/octet-stream'},body:file.slice(i,end)});if(!r.ok)throw Error('HTTP '+r.status+' - '+(await r.text()).slice(0,200));g.value=100*end/file.size;s.textContent='Feltoltve: '+Math.round(g.value)+'%';}s.textContent='Sikeres telepites!';location.href='/';}catch(e){s.textContent=e.message;b.disabled=false}}</script>'''
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'site'),**kw)
 def reply(self,status,body,typ='text/plain; charset=utf-8'):
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def log_request(self,code='-',size='-'):
  if urlsplit(self.path).path not in PATHS:super().log_request(code,size)
 def end_headers(self):
  if urlsplit(self.path).path in PATHS or urlsplit(self.path).path in ('/','/index.html','/install','/assets/867404911cd1.webp','/assets/butyok-icon.webp','/favicon.ico'):self.send_header('Cache-Control','no-store')
  super().end_headers()
 def do_GET(self):
  if handle_count(self,ROOT):return
  if urlsplit(self.path).path in ('/assets/butyok-icon.webp','/favicon.ico'):return self.reply(200,LOGO,'image/webp')
  if self.path.split('?')[0]=='/health':return self.reply(200,b'OK')
  if self.path.split('?')[0]=='/install':return self.reply(200,FORM,'text/html; charset=utf-8')
  if not (ROOT/'site'/'index.html').is_file():return self.reply(200,FORM,'text/html; charset=utf-8')
  path=urlsplit(self.path).path
  if path=='/'+ART_URL:return self.reply(200,ART,'image/webp')
  if path in ('/','/index.html'):
   html=(ROOT/'site'/'index.html').read_bytes().replace(('src="'+ART_URL+'"').encode(),('src="/'+ART_URL+'?v='+ART_VERSION+'"').encode())
   html=html.replace(b'</head>',LOGO_HEAD+b'</head>',1)
   html=re.sub(rb'(<(?:a|div)[^>]*class=")wordmark("[^>]*>)(.*?)(</(?:a|div)>)',lambda m:m.group(1)+b'wordmark bf-branded'+m.group(2)+b'<img class="bf-logo" alt="" src="/assets/butyok-icon.webp?v=2"><span class="bf-word">'+m.group(3)+b'</span>'+m.group(4),html,flags=re.S)
   return self.reply(200,decorate_winter(decorate(enrich(html,ROOT))),'text/html; charset=utf-8')
  if serve_video(self,ROOT):return
  return super().do_GET()
 def do_HEAD(self):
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
