"""Collaudo di /auguri/2027/: python prova.py [t]. Scatta prova_*.jpg (verticale e orizzontale) e verifica regia, tocchi e fluidità."""
import functools, http.server, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright
QUI = Path(__file__).parent


class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Muto, directory=str(QUI.parent)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
errori = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])

    def apri(w, h, dpr=1):
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dpr)
        pg.on("pageerror", lambda e: errori.append(str(e))); pg.on("console", lambda m: errori.append(m.text) if m.type == "error" else None)
        pg.goto(f"http://127.0.0.1:{srv.server_port}/2027/")
        for _ in range(150):
            if errori: sys.exit(f"ERRORI: {errori}")
            if pg.evaluate("!!window.prova"): return pg
            pg.wait_for_timeout(100)
        sys.exit("pagina mai pronta")

    def avanti(pg, s): pg.evaluate("s=>{for(let i=0;i<Math.round(s*30);i++)prova.passo(1/30)}", s)

    def scatta(pg, nome, attesa=0):
        if attesa: pg.wait_for_timeout(attesa)
        pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>{prova.passo(.001);r()}))"); pg.screenshot(path=str(QUI / f"prova_{nome}.jpg"), type="jpeg", quality=90)

    tempi = [3, 7.5, 10.5, 12.9, 16.5, 20, 23.5, 27, 32]
    for nome, w, h in (("V", 412, 892), ("O", 1200, 630)):
        pg = apri(w, h); avanti(pg, 1); scatta(pg, f"{nome}0", 1400); pg.click("#avvia"); ora = 0
        for i, t in enumerate(tempi, 1):
            avanti(pg, t - ora); ora = t; scatta(pg, f"{nome}{i}", 2000 if i == len(tempi) else 250)
        s = pg.evaluate("prova.stato()"); print(nome, s, pg.evaluate("prova.info.memory"))
        for k, assi, m in (("tr", (0, 1), 1.3), ("nr", (0, 2), 6.3)):  # ogni rotore gira attorno al proprio mozzo
            r = pg.evaluate("([k,[a,b]])=>{const p=prova[k].children[0].geometry.attributes.position.array;let r=0;for(let i=0;i<p.length;i+=3)r=Math.max(r,Math.hypot(p[i+a],p[i+b]));return r}", [k, assi]); assert .8 * m < r < m, (k, r)
        avanti(pg, 4); assert pg.evaluate("prova.stato().flares") == 0
        pg.click("#flare"); avanti(pg, .7); assert pg.evaluate("prova.stato().flares") > 4, "il pulsante Flare non lancia"
        n = pg.evaluate("prova.stato().salve"); pg.evaluate("prova.tocca(innerWidth*.2,innerHeight*.2)"); assert pg.evaluate("prova.stato().salve") == n + 1, "il tocco sul cielo non spara"
        avanti(pg, .5); pg.evaluate("prova.gira(1.2,.25,.8)"); scatta(pg, f"{nome}G")
        t = time.time(); avanti(pg, 2); pg.evaluate("document.getElementById('c').toDataURL().length"); print("ms/fotogramma", round((time.time() - t) / 60 * 1000, 1))
        pg.click("#rivedi"); avanti(pg, 1); assert 0 < pg.evaluate("prova.stato().tau") < 2; pg.close()
    b.close()
assert not errori, errori
print("OK")
