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
html body #site>#bfh-header{position:sticky!important;top:0;left:auto;right:auto;z-index:60!important;isolation:isolate;background:#151419f5!important;color:#f5f0e9!important;border:0!important;border-bottom:1px solid #ffffff17!important;box-shadow:0 6px 24px #0005!important;backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);padding:0!important;margin:0!important;width:100%;font-family:system-ui,-apple-system,'Segoe UI',sans-serif}
html body #site>#bfh-header:before,html body #site>#bfh-header:after{content:none!important;display:none!important}
#bfh-header .bfh-inner{max-width:1600px;margin:auto;min-height:76px;padding:0 clamp(16px,3.8vw,58px);display:flex;align-items:center;gap:clamp(22px,3vw,46px);box-sizing:border-box}
#bfh-header .bfh-brand{display:flex;align-items:center;gap:11px;text-decoration:none!important;color:#faf3e6!important;flex:0 0 auto;min-width:0}
#bfh-header .bfh-brand img{display:block;width:44px;height:44px;object-fit:cover;border-radius:10px;border:1px solid #ffffff26;box-shadow:0 2px 6px #0005}
#bfh-header .bfh-brand-copy{display:grid;gap:5px;line-height:1;white-space:nowrap}
#bfh-header .bfh-name{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;font-size:clamp(19px,1.8vw,25px);letter-spacing:-.07em;font-weight:950;color:#fff4e6!important;text-shadow:none!important;transform:none!important}
#bfh-header .bfh-name span{color:#e8bc83!important}
#bfh-header .bfh-original{font:700 8px/1.1 system-ui,sans-serif;letter-spacing:.23em;color:#9e9ba3!important}
html.bfr-on body #site #bfh-header .bfh-nav{display:flex!important;align-items:stretch;gap:clamp(10px,1.45vw,22px)!important;margin:0 auto 0 0;flex:1;min-width:0;white-space:nowrap}
html body #site #bfh-header .bfh-nav a{position:relative;display:flex!important;align-items:center;justify-content:center;gap:6px;min-height:76px;padding:0 2px!important;margin:0!important;background:transparent!important;color:#b9b6bd!important;font:600 13px/1.2 system-ui,sans-serif!important;letter-spacing:0;border:0;border-radius:0;text-decoration:none!important;transition:color .18s ease}
html body #site #bfh-header .bfh-nav a:hover,html body #site #bfh-header .bfh-nav a[aria-current=page]{color:#fff7eb!important}
#bfh-header .bfh-nav a[aria-current=page]:after{content:"";position:absolute;bottom:0;left:2px;right:2px;height:3px;border-radius:3px 3px 0 0;background:#e8bc83}
#bfh-header .bfh-live-dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#df5260;flex:0 0 7px;box-shadow:0 0 0 3px #df526018}
#bfh-header .bfh-actions{display:flex;align-items:center;gap:9px;flex-shrink:0;margin-left:auto}
html body #site #bfh-header .bfh-watch{display:inline-flex!important;align-items:center;justify-content:center;gap:7px;min-height:40px;padding:0 15px!important;border-radius:7px;border:1px solid #ffffff1a;background:#f4ede3!important;color:#211e23!important;text-decoration:none!important;font:800 13px/1 system-ui,sans-serif!important;white-space:nowrap;box-shadow:none!important;transition:background .15s,transform .15s}
#bfh-header .bfh-watch svg{width:20px;height:20px;flex:0 0 20px}
html body #site #bfh-header .bfh-watch:hover{background:#e8bc83!important;transform:translateY(-1px)}
html body #site #bfh-header #menu-toggle{display:none!important;align-items:center;justify-content:center;width:40px;height:40px;margin:0;padding:0!important;background:#ffffff0b!important;border:1px solid #ffffff22!important;border-radius:7px;color:#fff4e6!important;box-shadow:none!important;cursor:pointer}
#bfh-header #menu-toggle svg{width:22px;height:22px}
#bfh-header a:focus-visible,#bfh-header button:focus-visible{outline:2px solid #e8bc83!important;outline-offset:3px}
html body #site #bfh-header .bfh-mobile[hidden]{display:none!important}
html body #site #bfh-header .bfh-mobile{display:none!important}
html body #site #bfh-header>.bfw-lights,html body #site>.bfw-season-banner{display:none!important}
/* Preserve the festive artwork on the home view, without a second header. */
html body #site .hero>.bfw-lights{opacity:.58}
@media(max-width:1100px){html.bfr-on body #site #bfh-header .bfh-nav{display:none!important}html body #site #bfh-header #menu-toggle{display:inline-flex!important}#bfh-header .bfh-inner{min-height:68px;gap:14px}html body #site #bfh-header .bfh-mobile:not([hidden]){display:grid!important;position:absolute!important;top:100%!important;left:auto!important;right:clamp(12px,3vw,28px)!important;width:min(330px,calc(100vw - 24px));max-height:70vh;overflow:auto;background:#201e25!important;color:#fff4e6!important;border:1px solid #ffffff24!important;border-radius:0 0 12px 12px!important;padding:9px!important;box-shadow:0 15px 32px #0009!important;z-index:61!important;box-sizing:border-box}html body #site #bfh-header .bfh-mobile a{display:flex!important;gap:9px;align-items:center;color:#ddd9df!important;background:transparent!important;padding:13px 15px!important;border-radius:6px;font:650 15px/1.3 system-ui,sans-serif!important;text-decoration:none!important}html body #site #bfh-header .bfh-mobile a[aria-current=page]{color:#fff6e8!important;background:#ffffff13!important;border-left:3px solid #e8bc83}}
@media(max-width:520px){#bfh-header .bfh-inner{min-height:64px;padding:0 12px;gap:8px}#bfh-header .bfh-brand{gap:7px}#bfh-header .bfh-brand img{width:35px;height:35px;border-radius:8px}#bfh-header .bfh-name{font-size:20px}#bfh-header .bfh-original{font-size:7px;letter-spacing:.17em}#bfh-header .bfh-actions{gap:7px}html body #site #bfh-header .bfh-watch{width:38px;min-height:38px;padding:0!important}#bfh-header .bfh-watch span{display:none}html body #site #bfh-header #menu-toggle{width:38px;height:38px}}
@media(max-width:340px){#bfh-header .bfh-name{font-size:17px}#bfh-header .bfh-brand img{width:32px;height:32px}}
@media(prefers-reduced-motion:reduce){#bfh-header a{transition:none!important}}

/* Refined, balanced streaming header: one-line identity, centered navigation. */
html body #site>#bfh-header{background:linear-gradient(180deg,#121115fa,#18151beF)!important;box-shadow:0 6px 26px #0006!important;border-bottom:1px solid #ffffff14!important}
#bfh-header .bfh-inner{max-width:1800px;min-height:72px;display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);gap:24px;padding:0 clamp(20px,3vw,54px)}
#bfh-header .bfh-brand{justify-self:start;gap:11px;width:max-content;max-width:100%}
#bfh-header .bfh-brand img{width:42px;height:42px;border-radius:9px;box-shadow:none;border:1px solid #ffffff20}
#bfh-header .bfh-brand-copy{display:block;line-height:1}
#bfh-header .bfh-name{font-size:clamp(19px,1.65vw,25px);font-weight:850;letter-spacing:-.055em;color:#fff4e6!important}
#bfh-header .bfh-name span{color:inherit!important}
html.bfr-on body #site #bfh-header .bfh-nav{justify-self:center;align-items:center;justify-content:center;gap:5px!important;margin:0!important;padding:5px;background:#ffffff05;border:1px solid #ffffff10;border-radius:12px;flex:none}
html body #site #bfh-header .bfh-nav a{min-height:39px;padding:0 15px!important;border-radius:7px!important;font:600 14px/1.2 system-ui,sans-serif!important;color:#aaa6af!important;transition:background .16s ease,color .16s ease}
html body #site #bfh-header .bfh-nav a:hover{background:#ffffff0b!important;color:#fff4e6!important}
html body #site #bfh-header .bfh-nav a[aria-current=page]{background:#e8bc831c!important;color:#f5d6a5!important;font-weight:700!important}
#bfh-header .bfh-nav a[aria-current=page]:after{content:none!important;display:none!important}
#bfh-header .bfh-live-dot{width:7px;height:7px;flex-basis:7px;background:#fa5262;box-shadow:0 0 8px #fa526244}
#bfh-header .bfh-actions{justify-self:end;margin:0}
html body #site #bfh-header .bfh-watch{min-height:41px;padding:0 16px!important;background:#f1e7d8!important;color:#1c171a!important;border-radius:7px;font:750 13px/1 system-ui,sans-serif!important}
html body #site #bfh-header .bfh-watch[aria-current=page]{background:#e8bc83!important}
@media(min-width:1101px) and (max-width:1280px){#bfh-header .bfh-inner{gap:15px;padding-inline:22px}html body #site #bfh-header .bfh-nav a{padding-inline:10px!important;font-size:13px!important}#bfh-header .bfh-name{font-size:19px}#bfh-header .bfh-brand img{width:36px;height:36px}}
@media(max-width:1100px){#bfh-header .bfh-inner{grid-template-columns:minmax(0,1fr) auto;min-height:66px;gap:12px}#bfh-header .bfh-actions{grid-column:2}html.bfr-on body #site #bfh-header .bfh-nav{display:none!important}html body #site #bfh-header .bfh-mobile:not([hidden]){background:#19171d!important;border-radius:0 0 12px 12px!important}html body #site #bfh-header .bfh-mobile a[aria-current=page]{background:#e8bc831c!important;color:#f5d6a5!important}}
@media(max-width:520px){#bfh-header .bfh-inner{padding:0 12px;gap:8px;min-height:60px}#bfh-header .bfh-brand{gap:8px}#bfh-header .bfh-brand img{width:34px;height:34px}#bfh-header .bfh-name{font-size:19px}html body #site #bfh-header .bfh-watch{width:38px;min-height:38px;padding:0!important}}
@media(max-width:340px){#bfh-header .bfh-name{font-size:16px}#bfh-header .bfh-brand img{width:30px;height:30px}}
@media(prefers-reduced-motion:reduce){#bfh-header a{transition:none!important}}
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
