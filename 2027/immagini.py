"""Rigenera busta.jpg (anteprima WhatsApp, 1200x630, da busta.html: non deve svelare la sorpresa) e cartolina.jpg (ripiego senza WebGL)."""
import functools, http.server, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
QUI = Path(__file__).parent
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(QUI.parent)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
    for nome, w, h, s, t in (("cartolina", 540, 1080, 2, 32),):
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=s); pg.goto(f"http://127.0.0.1:{srv.server_port}/2027/"); pg.wait_for_function("!!window.prova")
        pg.add_style_tag(content="button{display:none!important}")
        if t: pg.evaluate("prova.parti()")
        pg.evaluate("t=>{for(let i=0;i<(t||1)*30;i++)prova.passo(1/30)}", t); pg.wait_for_timeout(2500)
        pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>{prova.passo(.001);r()}))"); pg.screenshot(path=str(QUI / f"{nome}.jpg"), type="jpeg", quality=82)
    pg = b.new_page(viewport={"width": 1200, "height": 630}); pg.goto(f"http://127.0.0.1:{srv.server_port}/2027/busta.html"); pg.evaluate("document.fonts.ready"); pg.screenshot(path=str(QUI / "busta.jpg"), type="jpeg", quality=88)
    b.close()
