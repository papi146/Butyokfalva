import os, io, zipfile, pathlib, tempfile, shutil, hmac
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
ROOT=pathlib.Path('/data/butyokfalva')
ROOT.mkdir(parents=True,exist_ok=True)
TOKEN=os.environ.get('SITE_UPLOAD_TOKEN','')
FORM=b'''<!doctype html><meta charset=utf-8><title>Butyokfalva telepites</title><h1>Butyokfalva ZIP feltoltes</h1><input type=password id=p placeholder="Telepitesi kod"><input type=file id=f accept=".zip"><button id=b>Telepites</button><pre id=s></pre><script>b.onclick=async()=>{if(!f.files[0])return;s.textContent="Feltoltes...";try{let r=await fetch('/install',{method:'POST',headers:{Authorization:'Bearer '+p.value},body:f.files[0]});s.textContent=await r.text();if(r.ok)location.href='/';}catch(e){s.textContent=e.message}}</script>'''
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'site'),**kw)
 def reply(self,status,body,typ='text/plain; charset=utf-8'):
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def do_GET(self):
  if self.path.split('?')[0]=='/health':return self.reply(200,b'OK')
  if self.path.split('?')[0]=='/install':return self.reply(200,FORM,'text/html; charset=utf-8')
  if not (ROOT/'site'/'index.html').is_file():return self.reply(200,FORM,'text/html; charset=utf-8')
  return super().do_GET()
 def do_POST(self):
  if self.path.split('?')[0]!='/install' or not TOKEN or not hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+TOKEN):return self.reply(403,b'Forbidden')
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=50*1024*1024:return self.reply(413,b'Invalid size')
   with zipfile.ZipFile(io.BytesIO(self.rfile.read(n))) as z:
    names=z.namelist()
    if 'index.html' not in names or 'assets/elozetes.mp4' not in names or sum(i.file_size for i in z.infolist())>100*1024*1024:raise ValueError('Invalid ZIP')
    for name in names:
     p=pathlib.PurePosixPath(name)
     if p.is_absolute() or '..' in p.parts or '\\' in name or (name not in ('index.html','OLVASD_EL.txt') and not (len(p.parts)==2 and p.parts[0]=='assets' and p.suffix.lower() in ('.webp','.mp4','.png','.jpg','.css','.js'))):raise ValueError('Invalid path')
    with tempfile.TemporaryDirectory(dir=ROOT) as d:
     z.extractall(d)
     target=ROOT/'site'
     if target.exists():shutil.rmtree(target)
     shutil.move(d,target)
   return self.reply(200,b'Installed')
  except Exception as e:return self.reply(400,str(e).encode())
ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),Handler).serve_forever()
