"""Streaming-style navigation, preserving the existing hash router and mobile menu IDs."""
import re

HEADER = '''<header id="bfh-header" class="bfh-header">
<div class="bfh-inner">
<a class="bfh-brand" href="#home" aria-label="Bütyökfalva főoldal"><img src="/assets/butyok-icon.webp?v=2" alt="" width="44" height="44"><span class="bfh-brand-copy"><span class="bfh-name">BÜTYÖK<span>FALVA</span></span></span></a>
<nav class="navlinks bfr-nav bfh-nav" aria-label="Fő navigáció"><a href="#home">Főoldal</a><a href="#epizodok">Epizódok</a><a href="#butyoklive"><i class="bfh-live-dot" aria-hidden="true"></i>LIVE</a><a href="#butyoktv">BütyökTV</a><a href="#felfedezes">Világ</a><a href="#informacio">Infó</a></nav>
<div class="bfh-actions"><a class="bfh-watch" href="#elozetes" aria-label="Hivatalos előzetes megnyitása"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg><span>Előzetes</span></a><button type="button" class="menu-btn bfh-menu-button" id="menu-toggle" aria-label="Menü" aria-controls="mobile-menu" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg></button></div>
</div>
<nav class="mobile-menu bfr-nav bfh-mobile" id="mobile-menu" aria-label="Mobil navigáció" hidden><a href="#home">Főoldal</a><a href="#epizodok">Epizódok</a><a href="#butyoklive"><i class="bfh-live-dot" aria-hidden="true"></i> LIVE</a><a href="#butyoktv">BütyökTV</a><a href="#felfedezes">Világ</a><a href="#informacio">Infó</a><a href="#elozetes">Hivatalos előzetes</a></nav>
</header>'''

STYLE = '''<style id="bfh-style">
html body #site>#bfh-header{position:sticky!important;top:0;z-index:60!important;background:#141414!important;color:#fff!important;border:0!important;border-bottom:1px solid #303030!important;box-shadow:none!important;padding:0!important;margin:0!important;width:100%;font-family:Arial,Helvetica,sans-serif}
html body #site>#bfh-header:before,html body #site>#bfh-header:after{content:none!important;display:none!important}
#bfh-header .bfh-inner{display:flex;align-items:center;gap:40px;min-height:64px;max-width:1800px;margin:0 auto;padding:0 clamp(20px,4vw,64px);box-sizing:border-box}
#bfh-header .bfh-brand{display:flex;align-items:center;gap:10px;flex-shrink:0;text-decoration:none!important;color:#fff!important}
#bfh-header .bfh-brand img{display:block;width:36px;height:36px;object-fit:contain;border-radius:4px;border:0;box-shadow:none}
#bfh-header .bfh-brand-copy{display:block;white-space:nowrap;line-height:1}
#bfh-header .bfh-name,#bfh-header .bfh-name span{font:800 21px/1 Arial,Helvetica,sans-serif!important;letter-spacing:-.7px;color:#fff!important;transform:none!important;text-shadow:none!important}
html.bfr-on body #site #bfh-header .bfh-nav{display:flex!important;align-items:center;gap:25px!important;flex:0 1 auto;margin:0!important;padding:0!important;border:0!important;background:none!important;white-space:nowrap}
html body #site #bfh-header .bfh-nav a{display:flex!important;align-items:center;gap:6px;min-height:64px;position:relative;margin:0!important;padding:0!important;border:0!important;border-radius:0!important;background:transparent!important;color:#b9b9b9!important;text-decoration:none!important;font:400 14px/1.3 Arial,Helvetica,sans-serif!important;letter-spacing:0;text-shadow:none!important}
html body #site #bfh-header .bfh-nav a:hover,html body #site #bfh-header .bfh-nav a[aria-current=page]{color:#fff!important}
html body #site #bfh-header .bfh-nav a[aria-current=page]{font-weight:700!important}
#bfh-header .bfh-nav a[aria-current=page]:after{content:"";position:absolute;bottom:0;left:0;right:0;height:2px;background:#d74742}
#bfh-header .bfh-live-dot{display:inline-block;width:6px;height:6px;border-radius:50%;background:#df4646;flex:0 0 6px}
#bfh-header .bfh-actions{display:flex;align-items:center;gap:14px;margin-left:auto;flex-shrink:0}
html body #site #bfh-header .bfh-watch{display:inline-flex!important;align-items:center;justify-content:center;gap:7px;min-height:35px;padding:0 12px!important;background:#fff!important;color:#141414!important;border:0!important;border-radius:3px!important;font:600 13px/1 Arial,Helvetica,sans-serif!important;text-decoration:none!important;white-space:nowrap;box-shadow:none!important}
#bfh-header .bfh-watch svg{width:17px;height:17px;flex-shrink:0}
html body #site #bfh-header .bfh-watch:hover{background:#ddd!important}
html body #site #bfh-header #menu-toggle{display:none!important;align-items:center;justify-content:center;width:40px;height:40px;padding:0!important;margin:0!important;border:0!important;background:transparent!important;color:#fff!important;cursor:pointer;box-shadow:none!important}
#bfh-header #menu-toggle svg{width:24px;height:24px}
#bfh-header a:focus-visible,#bfh-header button:focus-visible{outline:2px solid #fff!important;outline-offset:4px}
html body #site #bfh-header .bfh-mobile,html body #site #bfh-header .bfh-mobile[hidden]{display:none!important}
html body #site #bfh-header>.bfw-lights,html body #site>.bfw-season-banner{display:none!important}
html body #site .hero>.bfw-lights{opacity:.45}
@media(min-width:1051px) and (max-width:1220px){#bfh-header .bfh-inner{gap:26px;padding-inline:24px}html.bfr-on body #site #bfh-header .bfh-nav{gap:16px!important}#bfh-header .bfh-name,#bfh-header .bfh-name span{font-size:19px!important}}
@media(max-width:1050px){html.bfr-on body #site #bfh-header .bfh-nav{display:none!important}html body #site #bfh-header #menu-toggle{display:inline-flex!important}#bfh-header .bfh-inner{min-height:60px;gap:12px;padding-inline:20px}html body #site #bfh-header .bfh-mobile:not([hidden]){display:grid!important;position:absolute!important;top:100%!important;left:0!important;right:0!important;width:100%;padding:8px 20px 14px!important;max-height:70vh;overflow:auto;background:#141414!important;color:#fff!important;border:0!important;border-bottom:1px solid #333!important;border-radius:0!important;box-shadow:0 10px 20px #0004!important;z-index:61!important;box-sizing:border-box}html body #site #bfh-header .bfh-mobile a{display:flex!important;align-items:center;gap:9px;padding:14px 0!important;margin:0!important;border-radius:0!important;border-bottom:1px solid #292929;color:#ccc!important;background:transparent!important;text-decoration:none!important;font:400 15px/1.3 Arial,Helvetica,sans-serif!important}html body #site #bfh-header .bfh-mobile a[aria-current=page]{color:#fff!important;font-weight:700!important}}
@media(max-width:520px){#bfh-header .bfh-inner{min-height:58px;padding-inline:12px;gap:8px}#bfh-header .bfh-brand{gap:7px}#bfh-header .bfh-brand img{width:30px;height:30px}#bfh-header .bfh-name,#bfh-header .bfh-name span{font-size:18px!important}#bfh-header .bfh-actions{gap:6px}html body #site #bfh-header .bfh-watch{min-height:32px;width:32px;padding:0!important}#bfh-header .bfh-watch span{display:none}html body #site #bfh-header #menu-toggle{width:34px}}
@media(max-width:340px){#bfh-header .bfh-name,#bfh-header .bfh-name span{font-size:16px!important}#bfh-header .bfh-brand img{width:26px;height:26px}}
</style>'''

def decorate_header(data):
    s=data.decode('utf-8')
    if 'id="bfh-header"' in s:return data
    start=s.find('<div id="site">')
    if start<0:return data
    head=re.search(r'<header\b[^>]*>.*?</header>',s[start:],flags=re.S)
    if not head:return data
    s=s[:start+head.start()]+HEADER+s[start+head.end():]
    return s.replace('</head>',STYLE+'</head>',1).encode('utf-8')
