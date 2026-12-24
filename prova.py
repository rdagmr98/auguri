"""Collaudo della pagina: python prova.py [url]. Scatta prova_*.jpg e verifica tocchi e avvio."""
import functools, http.server, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright

QUI = Path(__file__).parent


class Muto(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Muto, directory=str(QUI)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = sys.argv[1] if len(sys.argv) > 1 else f"http://127.0.0.1:{srv.server_port}/"
errori = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"])

    def apri(w, h, dpr):
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dpr)
        pg.on("pageerror", lambda e: errori.append(str(e)))
        pg.on("console", lambda m: errori.append(m.text) if m.type == "error" else None)
        pg.goto(URL)
        for _ in range(200):
            if errori: sys.exit(f"ERRORI: {errori}")
            if pg.evaluate("!!window.prova"): break
            pg.wait_for_timeout(100)
        return pg

    def avanti(pg, s): pg.evaluate("s=>{for(let i=0;i<s*30;i++)prova.passo(1/30)}", s)

    def scatta(pg, nome):
        # il disegno va fatto nello stesso task della cattura
        pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>{prova.passo(.001);r()}))")
        pg.screenshot(path=str(QUI / f"prova_{nome}.jpg"), type="jpeg", quality=92)

    pg = apri(412, 892, 2)
    print(pg.evaluate("(()=>{const g=document.createElement('canvas').getContext('webgl2');return g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)})()"))
    avanti(pg, 1); pg.wait_for_timeout(1300); scatta(pg, "1_buio")
    pg.mouse.click(206, 450)
    for n, dt in enumerate((.35, .45, .3, .2, .2, .9)):
        avanti(pg, dt); scatta(pg, f"R{n}")
    avanti(pg, 6); scatta(pg, "2_sale")
    avanti(pg, 4.4); scatta(pg, "3_cima")
    avanti(pg, 6); pg.evaluate("prova.vista(0,.17,1)"); pg.wait_for_timeout(2300); scatta(pg, "4_fine")
    pg.evaluate("prova.vista(.5,.3,.5)"); scatta(pg, "5_vicino")
    pg.evaluate("prova.vista(0,.17,1)"); avanti(pg, .1)
    t0 = pg.evaluate("prova.stato()"); pg.mouse.click(206, 440); t1 = pg.evaluate("prova.stato()")
    assert t1["tav"] != t0["tav"], "il tocco sull'albero non cambia le luci"
    print(t1, pg.evaluate("({tri:prova.info.render.triangles,geo:prova.info.memory.geometries})"))
    n = 40; t = time.time(); avanti(pg, n / 30); pg.evaluate("document.getElementById('c').toDataURL().length"); print("ms/fotogramma", round((time.time() - t) / n * 1000, 1))
    avanti(pg, 9); calma = pg.evaluate("prova.inVolo()"); scatta(pg, "7_calma")
    pg.click("#scuoti"); avanti(pg, .4); mossa = pg.evaluate("prova.inVolo()"); scatta(pg, "8_scossa")
    avanti(pg, 1); scatta(pg, "9_dopo1s"); avanti(pg, 6); posata = pg.evaluate("prova.inVolo()")
    print("in volo: calma %.2f, scossa %.2f, dopo 7 s %.2f" % (calma, mossa, posata))
    assert calma < .15 and mossa > .8 and posata < .2
    pg.close()

    pg = apri(1200, 630, 1)
    pg.wait_for_timeout(1300); pg.add_style_tag(content="#invito{visibility:hidden}"); pg.evaluate("prova.vista(-.45,.24,.9)"); scatta(pg, "OG"); pg.evaluate("prova.apri()"); avanti(pg, 20); pg.evaluate("prova.vista(-.1,.15,1)"); pg.wait_for_timeout(2300)
    pg.add_style_tag(content="#invito,button{display:none!important}"); scatta(pg, "6_largo")
    URL += "beatrice/"
    pg.close(); pg = apri(1200, 630, 1)
    pg.wait_for_timeout(1300); pg.add_style_tag(content="#invito{visibility:hidden}"); pg.evaluate("prova.vista(-.45,.24,.9)"); scatta(pg, "OG"); pg.evaluate("prova.apri()"); avanti(pg, 20); pg.evaluate("prova.vista(-.1,.15,1)"); pg.wait_for_timeout(2300)
    pg.add_style_tag(content="#invito,button{display:none!important}"); scatta(pg, "B_largo")
    b.close()
print("ERRORI:", errori or "nessuno")
sys.exit(bool(errori))
