"""Modello dalla stessa angolazione della foto di riferimento: prova_f0..2.jpg."""
import functools, http.server, threading, sys, io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
class M(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(M, directory=str(Path(__file__).parent.parent))); threading.Thread(target=srv.serve_forever, daemon=True).start()
V = [tuple(map(float, a.split(","))) for a in sys.argv[1:]] or [(-.75, -.14, .8), (-.35, -.05, .5), (-1.3, -.1, .6), (-2.3, .1, .8)]
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]); pg = b.new_page(viewport={"width": 1300, "height": 700}, device_scale_factor=2)
    pg.goto(f"http://127.0.0.1:{srv.server_port}/2027/"); pg.wait_for_function("!!window.prova"); pg.add_style_tag(content="body>:not(canvas){display:none!important}"); pg.wait_for_timeout(1300)
    for i, v in enumerate(V):
        pg.evaluate("([y,q,z])=>new Promise(r=>requestAnimationFrame(()=>{prova.nr.rotation.y=.75;prova.gira(y,q,z);prova.passo(.001);r()}))", list(v)); Image.open(io.BytesIO(pg.screenshot())).convert("RGB").save(f"prova_f{i}.jpg", quality=88)
    b.close()
