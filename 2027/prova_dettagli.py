"""Ingrandimenti di muso, vetri, EAPS e scarichi: prova_d0..5.jpg (da guardare accanto alle foto)."""
import functools, http.server, threading, io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
class M(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(M, directory=str(Path(__file__).parent.parent))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1300, "height": 700}, device_scale_factor=2)
    pg.goto(f"http://127.0.0.1:{srv.server_port}/2027/"); pg.wait_for_function("!!window.prova"); pg.add_style_tag(content="body>:not(canvas){display:none!important}"); pg.wait_for_timeout(1300)
    for i, (y, q, z) in enumerate(((-1.35, .02, .8), (-.75, .05, .8), (.2, .08, .8), (.6, .1, .55), (1.3, .15, .55), (1.9, .3, .55))):
        pg.evaluate("([y,q,z])=>new Promise(r=>requestAnimationFrame(()=>{prova.nr.rotation.y=.35;prova.gira(y,q,z);prova.passo(.001);r()}))", [y, q, z]); Image.open(io.BytesIO(pg.screenshot())).convert("RGB").save(f"prova_d{i}.jpg", quality=88)
    b.close()
