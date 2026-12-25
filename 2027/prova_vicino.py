import functools, http.server, threading, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
class M(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(M,directory=str(Path(__file__).parent.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(channel="msedge",args=["--use-angle=d3d11","--enable-gpu","--ignore-gpu-blocklist"]); pg=b.new_page(viewport={"width":1300,"height":700})
    pg.goto(f"http://127.0.0.1:{srv.server_port}/2027/"); pg.wait_for_function("!!window.prova"); pg.add_style_tag(content="body>:not(canvas){display:none!important}"); pg.wait_for_timeout(1300)
    for i,(y,q) in enumerate(((0,.05),(-.28,.0),(1.0,.1),(2.9,.1),(-1.2,.15),(.55,.35))):
        pg.evaluate("([y,q])=>new Promise(r=>requestAnimationFrame(()=>{prova.gira(y,q,.55);prova.passo(.001);r()}))",[y,q]); pg.screenshot(path=f"prova_z{i}.jpg",type="jpeg",quality=90)
    b.close()
