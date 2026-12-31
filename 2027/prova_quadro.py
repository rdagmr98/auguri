"""Uso: prova_quadro.py ["#Nome"]. Quadro finale senza toccare nulla, su vari telefoni: «Buon» e 2027 tutti dentro lo schermo e non coperti dall'elicottero o dal testo, anche dopo «ricomincia»."""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
QUI = Path(__file__).parent
class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Muto, directory=str(QUI.parent))); threading.Thread(target=srv.serve_forever, daemon=True).start()
guai = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])
    for n, (w, h) in enumerate(((412, 904), (344, 882), (390, 664), (360, 640), (412, 780), (690, 829), (844, 390), (1200, 630))):
        pg = b.new_page(viewport={"width": w, "height": h}); pg.goto(f"http://127.0.0.1:{srv.server_port}/2027/{sys.argv[1] if sys.argv[1:] else str()}"); pg.wait_for_function("!!window.prova")
        for giro in ("prima", "ricomincia"):
            pg.evaluate("g=>{g=='prima'?prova.parti():prova.daCapo();document.getAnimations().forEach(a=>{try{a.finish()}catch{}})}", giro); peggio = {}
            for i in range(9):  # da 31 a 62 secondi, senza tocchi
                pg.evaluate("s=>{for(let i=0;i<s*12;i++)prova.passo(1/12)}", 31 if i == 0 else 4)
                for k, r in pg.evaluate("prova.riquadri()").items(): q = peggio.setdefault(k, r); peggio[k] = [min(q[0], r[0]), min(q[1], r[1]), max(q[2], r[2]), max(q[3], r[3])]
            pg.wait_for_timeout(1600); t = pg.evaluate("()=>{const r=[...document.querySelectorAll('#auguri > *')].map(e=>e.getBoundingClientRect());return [Math.min(...r.map(q=>q.left))/innerWidth,Math.min(...r.map(q=>q.top))/innerHeight]}")
            B, C, E = peggio["buon"], peggio["cifre"], peggio["eli"]; print(w, h, giro, *(f"{k} {[round(x, 2) for x in r]}" for k, r in peggio.items()), "testo", [round(x, 2) for x in t])
            if min(*B[:2], *C[:2]) < .012 or max(B[2], C[2]) > .985: guai.append((w, h, giro, "scritta tagliata"))
            if w < h and (E[1] < C[3] - .012 or E[3] > t[1] + .03 or E[0] < 0 or E[2] > 1): guai.append((w, h, giro, "elicottero sopra cifre o testo"))
            pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>{prova.passo(.001);r()}))"); pg.screenshot(path=str(QUI / f"prova_q{n}.jpg"), type="jpeg", quality=88)
        pg.close()
    b.close()
assert not guai, guai
print("OK")
