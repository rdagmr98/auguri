"""UH-169D modellato da zero per la pagina: fusoliera dalla 3-vista pubblica dell'AW169, livrea verde oliva dalla foto di caae/imgs/luh169d_caae.jpg.
Scrive uh169d.bin (gzip: intestazione JSON + matrici), pelle.jpg (colore), maschera.png (R rilievo, G vetro, B luce di cabina).
Uso: python modello.py    Assi: muso -x, alto +y, lato destro -z."""
import gzip, json, re, struct
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
QUI = Path(__file__).parent
PROF = np.array(json.loads(re.search(r"PROF = (\[.*\]);", Path(r"C:\Users\Gianmarco\Projects\uh169-lab\web\profili.js").read_text(encoding="utf-8"), re.S)[1]))
X = lambda px: (np.asarray(px, float) - 1058) / 167   # dai pixel della vista di lato ai metri
Y = lambda py: (925.5 - np.asarray(py, float)) / 167
def pch(x, pts):
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float); return PchipInterpolator(p[:, 0], p[:, 1])(np.clip(x, p[0, 0], p[-1, 0]))

# ---------- fusoliera ----------
XA, XB = -4.275, 7.72
xs = np.linspace(XA, XB, 2400); P = PROF[:, 0]
top = np.interp(xs, P, PROF[:, 1]); bot = np.interp(xs, P, PROF[:, 2]); lar = np.interp(xs, P, PROF[:, 3])
dorso = pch(xs, [(-1.95, 2.213), (-1.60, 2.32), (-1.245, 2.42), (-.65, 2.53), (-.05, 2.60), (.66, 2.645), (1.39, 2.665), (2.05, 2.625), (2.65, 2.476), (3.25, 2.29), (5.4, 2.22), (6.3, 2.17), (7.0, 2.08), (7.5, 2.0), (7.72, 1.95)])
top = np.where(xs > -1.95, dorso, top); g = lambda v, s: gaussian_filter1d(v, s / (xs[1] - xs[0]), mode="nearest")
k = np.clip((xs + 3.5) / .3, 0, 1); top = top * (1 - k) + g(top, .035) * k
bot = g(np.where(xs > 6.9, np.interp(xs, [6.9, 7.72], [np.interp(6.9, P, PROF[:, 2]), 1.80]), bot), .05); bot[xs < -3.9] = np.interp(xs[xs < -3.9], P, PROF[:, 2])
lar = np.where(xs > 6.2, pch(xs, [(6.2, np.interp(6.2, P, PROF[:, 3])), (7.0, .15), (7.72, .07)]), lar); lar = np.where(xs < -3.7, lar, g(lar, .12))
LM, c0 = .62, .885; ell = lambda x: np.sqrt(np.clip(1 - (1 - np.clip((x - XA) / LM, 0, 1)) ** 2, 0, 1))   # muso tondo: quarto d'ellisse fino a XA + LM
fine_ = lambda v: np.interp(XA + LM, xs, v); muso = xs < XA + LM
top, bot, lar = (np.where(muso, b + (np.maximum if s_ > 0 else np.minimum)(v - b, (fine_(v) - b) * ell(xs) * .97), v) if s_ else v for v, b, s_ in ((top, c0, 1), (bot, c0, -1), (lar, 0, 1)))
top, bot, lar = (np.where(muso, b + (v - b) * np.minimum(1, ell(XA + (xs - XA) * 4)), v) for v, b in ((top, c0), (bot, c0), (lar, 0))); km = np.exp(-((xs - XA - LM) / .1) ** 2); top, bot, lar = (v * (1 - km) + g(v, .06) * km for v in (top, bot, lar))
coda = np.sqrt(np.clip((XB - xs) / .1, 0, 1)); m = (top + bot) / 2; top = m + (top - m) * coda; bot = m + (bot - m) * coda; lar = lar * coda
kq = pch(xs, [(-4.3, .5), (-3.2, .46), (-2.2, .36), (-1.2, .33), (1.6, .33), (3.2, .47), (5, .5), (7.7, .5)])
nu = pch(xs, [(-4.3, 2.05), (-3.2, 2.25), (-2.4, 2.75), (-1.2, 2.8), (1.8, 2.75), (3.2, 2.35), (7.7, 2.2)])
nd = pch(xs, [(-4.3, 2.05), (-3.3, 2.7), (-2.2, 4.2), (1.0, 4.4), (2.4, 3.2), (3.3, 2.5), (7.7, 2.2)])
NV = 512
def sezioni(sx):
    """Per ogni stazione metà sezione (z>=0) da cima a ventre, a passi uguali di arco."""
    f = lambda v: np.interp(sx, xs, v)[:, None]; T, B, L, K, U, D = map(f, (top, bot, lar, kq, nu, nd)); ym = B + (T - B) * K
    a = np.linspace(0, np.pi / 2, 700)[None]; pot = lambda v, n: np.abs(v) ** (2 / n)
    ys = np.hstack([ym + (T - ym) * pot(np.cos(a), U), (ym - (ym - B) * pot(np.sin(a), D))[:, 1:]]); zs = np.hstack([L * pot(np.sin(a), U), (L * pot(np.cos(a), D))[:, 1:]])
    s = np.hstack([np.zeros((len(sx), 1)), np.cumsum(np.hypot(np.diff(ys), np.diff(zs)), 1)]); s /= np.maximum(s[:, -1:], 1e-9)
    u = np.linspace(0, 1, NV // 2 + 1); return np.array([np.interp(u, s[i], ys[i]) for i in range(len(sx))]), np.array([np.interp(u, s[i], zs[i]) for i in range(len(sx))])
def anello(sx):
    y, z = sezioni(sx); y = np.hstack([y, y[:, -2::-1]]); z = np.hstack([z, -z[:, -2::-1]]); return np.stack([np.repeat(sx[:, None], y.shape[1], 1), y, z], -1)
NU = 1200; ux = np.linspace(XA, XB, NU); G = anello(ux)                       # griglia fitta: posizioni per la pittura
def normali(G):
    du = np.gradient(G, axis=0); dv = np.empty_like(G); dv[:, 1:-1] = G[:, 2:] - G[:, :-2]; dv[:, 0] = dv[:, -1] = G[:, 1] - G[:, -2]
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return n
GN = normali(G); c = G.mean(1, keepdims=True)
if ((G - c) * GN).sum() < 0: GN = -GN
sul = lambda x, y, v: (lambda i: (lambda r, z: float(np.interp(y, r[::-1], z[::-1])) * v)(G[i, 0:NV // 2 + 1, 1], G[i, 0:NV // 2 + 1, 2]))(int(round((x - XA) / (XB - XA) * (NU - 1))))
cima = lambda x: float(np.interp(x, xs, top))

# ---------- pittura in vista di lato, poi proiettata sulla superficie ----------
S = 400; W, H = int(12.2 * S), int(3.4 * S); px = lambda x: (np.asarray(x) + 4.35) * S; py = lambda y: (3.2 - np.asarray(y)) * S
def poli(pts, r=.05, cresci=0): return _poli(tuple(pts), r, cresci)
@lru_cache(None)
def _poli(pts, r, cresci):
    im = Image.new("L", (W, H)); ImageDraw.Draw(im).polygon([(float(px(X(a))), float(py(Y(b)))) for a, b in pts], fill=255); a = np.asarray(im).astype(np.float32) / 255
    if cresci: n = int(abs(cresci) * S) * 2 + 1; a = (cv2.dilate if cresci > 0 else cv2.erode)(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))
    o = np.zeros_like(a); y, x = np.nonzero(a); b = int(r * S * 3) + 4; q = np.s_[max(0, y.min() - b):y.max() + b, max(0, x.min() - b):x.max() + b]  # sfuma solo il riquadro interessato
    o[q] = np.clip((gaussian_filter(a[q], r * S * .55) - .5) * r * S * .9 + .5, 0, 1); return o
def linea(pts, w=.007, chiusa=False):
    im = Image.new("L", (W * 2, H * 2)); q = [(float(px(X(a))) * 2, float(py(Y(b))) * 2) for a, b in pts]; ImageDraw.Draw(im).line(q + q[:1] * chiusa, fill=255, width=max(1, round(w * S * 2)), joint="curve"); return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
bordo = lambda pts, r=.05, w=.007: np.clip(poli(pts, r, w / 2) - poli(pts, r, -w / 2), 0, 1)
PARA = [(536, 700), (560, 716), (592, 740), (625, 751), (645, 740), (704, 622), (700, 596), (684, 586), (684, 480), (536, 480)]
SOPRA = [(692, 584), (740, 560), (796, 541), (801, 572), (793, 589), (740, 592)]
MENTO = [(492, 832), (516, 803), (560, 778), (598, 771), (613, 790), (594, 846), (520, 846)]
PORTA1 = [(676, 744), (728, 613), (790, 622), (779, 744)]; BASSO = [(650, 795), (661, 770), (724, 767), (714, 797)]
CABINA = [(866, 742), (877, 624), (1100, 624), (1092, 739)]; DIETRO = [(1166, 701), (1172, 626), (1243, 626), (1238, 691)]
NERO = [(395, 640), (392, 731), (440, 727), (500, 733), (560, 752), (610, 772), (652, 768), (672, 735), (720, 612), (700, 560), (536, 480)]
PRESA = [(1228, 476), (1287, 476), (1284, 573), (1226, 571)]
lati = {}
fnt = lambda h, f="bahnschrift.ttf", v="Bold Condensed": (lambda t: (t.set_variation_by_name(v), t)[1])(ImageFont.truetype(rf"C:\Windows\Fonts\{f}", int(h * S * 1.39)))
for v in (1, -1):
    col = np.empty((H, W, 3), np.float32); col[:] = (92, 86, 66); ril = np.full((H, W), .6, np.float32); vet = np.zeros((H, W), np.float32); luce = np.zeros((H, W), np.float32)
    def tinta(m, c, k=1.): col[:] = col * (1 - m[..., None] * k) + np.array(c, np.float32) * m[..., None] * k
    # scritte: su ciascun lato si leggono da sinistra a destra
    im = Image.new("L", (W, H)); d = ImageDraw.Draw(im)
    def testo(t, x, y, h, passo=.0):
        q = Image.new("L", (int(3 * S), int(h * S * 2))); e = ImageDraw.Draw(q); f = fnt(h); cx = 10
        for ch in t: e.text((cx, q.height / 2), ch, fill=255, font=f, anchor="lm"); cx += e.textlength(ch, font=f) + passo * S
        q = q.crop((0, 0, int(cx), q.height)); q = q if v > 0 else q.transpose(Image.FLIP_LEFT_RIGHT); im.paste(q, (int(px(x) - q.width / 2), int(py(y) - q.height / 2)), q)
    testo("ESERCITO", X(983), Y(778), .19, .025); a, b = (3.95, 5.0) if v > 0 else (5.0, 3.95); testo("E.I.", a - .06 * v, 1.79, .25, .015); testo("2027", b + .12 * v, 1.79, .25, .015); testo("MM 2027", 5.9, 1.73, .07, .008)
    tinta(np.asarray(im).astype(np.float32) / 255, (36, 37, 35))
    im = Image.new("RGB", (W * 2, H * 2)); al = Image.new("L", im.size); cx, cy = float(px(4.42)) * 2, float(py(1.79)) * 2
    for r, c_ in ((.165, (150, 28, 32)), (.11, (158, 158, 152)), (.055, (14, 104, 62))): r *= S * 2; ImageDraw.Draw(im).ellipse((cx - r, cy - r, cx + r, cy + r), fill=c_)
    r = .165 * S * 2; ImageDraw.Draw(al).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255); m = np.asarray(al.resize((W, H), Image.LANCZOS)).astype(np.float32)[..., None] / 255; col[:] = col * (1 - m) + np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) * m
    # giunti, sportelli, guide, rivetti
    giunti = [bordo([(637, 790), (716, 600), (808, 598), (788, 818), (655, 809)], .08), bordo([(853, 598), (1130, 598), (1112, 826), (832, 826)], .03), bordo([(1390, 622), (1531, 622), (1531, 746), (1392, 758)], .05), bordo([(1226, 476), (1290, 476), (1287, 576), (1224, 573)], .02, .01),
      linea([(805, 540), (807, 564), (1163, 564), (1245, 587), (1378, 587), (1384, 478)]), linea([(1168, 470), (1163, 564)]), linea([(1600, 530), (1600, 750)], .009), linea([(1988, 540), (1988, 690)]), linea([(1603, 590), (1990, 593)], .005), linea([(500, 690), (478, 845)], .007), linea([(1010, 470), (1006, 564)], .005), linea([(1130, 640), (1128, 830)], .005), linea([(1112, 826), (1390, 826), (1600, 752)], .005), linea([(1460, 590), (1385, 640), (1385, 800)], .004)]
    for q in giunti: tinta(q, (42, 42, 36), .8); ril -= q * .35
    for q in (linea([(1128, 603), (1405, 603)], .035), linea([(840, 822), (1240, 814)], .028)): tinta(q, (56, 57, 50), .9); ril -= q * .25
    riv = Image.new("L", (W, H)); d = ImageDraw.Draw(riv)
    for A, B_ in (((1606, 548), (1606, 742)), ((1594, 545), (1594, 745)), ((1982, 556), (1982, 688)), ((1996, 556), (1996, 686)), ((1610, 584), (1980, 587)), ((484, 716), (466, 835)), ((812, 570), (1160, 570)), ((1240, 594), (1380, 594)), ((840, 835), (1370, 835))):
        A, B_ = np.array([px(X(A[0])), py(Y(A[1]))]), np.array([px(X(B_[0])), py(Y(B_[1]))]); n = int(np.hypot(*(B_ - A)) / (.045 * S))
        for t in np.linspace(0, 1, n): x_, y_ = A + (B_ - A) * t; d.ellipse((x_ - 1.6, y_ - 1.6, x_ + 1.6, y_ + 1.6), fill=255)
    riv = np.asarray(riv).astype(np.float32) / 255; tinta(riv, (134, 132, 114), .5); ril += riv * .12
    # sfiati del cofano, tappo dell'antincendio, luce
    for i in range(3): q = poli([(846 + i * 17, 552), (858 + i * 17, 524), (866 + i * 17, 524), (854 + i * 17, 552)], .012); tinta(q, (26, 27, 30)); ril -= q * .4
    for i in range(4): q = poli([(1310, 500 + i * 17), (1362, 500 + i * 17), (1362, 509 + i * 17), (1310, 509 + i * 17)], .01); tinta(q, (40, 42, 46)); ril -= q * .35
    yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - px(X(1278)), yy - py(Y(648))) / S; anel = lambda a, b: np.clip((rr - a) * S, 0, 1) * np.clip((b - rr) * S, 0, 1); tinta(anel(-1, .085), (60, 62, 66)); tinta(anel(-1, .075), (190, 190, 182)); tinta(anel(-1, .045), (178, 34, 34))
    # antiriflesso e contorni neri
    tinta(poli(NERO, .06), (44, 42, 34)); tinta(gaussian_filter(np.clip((X(560) - (np.mgrid[0:H, 0:W][1] / S - 4.35)) * 40, 0, 1).astype(np.float32), 5), (34, 34, 31), .93); tinta(poli(MENTO, .06, .045), (40, 41, 37))
    tinta(poli(SOPRA, .05, .028), (22, 23, 25))
    vetr = [(PARA, .05), (SOPRA, .06), (MENTO, .07), (PORTA1, .08), (BASSO, .05), (CABINA, .09), (DIETRO, .08)]
    for p_, r in vetr:
        f, q = poli(p_, r, .03), poli(p_, r); 
        if p_ is not PARA: tinta(f, (17, 18, 20)); ril += (f - q) * .3
        vet = np.maximum(vet, q); ril -= q * .25
    alto = np.clip((yy - py(Y(600))) / (py(Y(760)) - py(Y(600))), 0, 1); luce = vet * (.25 + .75 * alto) * np.where(xx < px(X(830)), 1, .55)
    # montanti dentro la cabina e sagome dei sedili: il vetro non è una macchia piatta
    dentro = np.zeros((H, W), np.float32)
    for p_ in ([(700, 745), (706, 690), (716, 668), (735, 664), (748, 676), (752, 745)], [(722, 664), (720, 645), (729, 634), (741, 637), (745, 650), (740, 664)], *[[(a, 745), (a + 3, 678), (a + 14, 668), (a + 34, 668), (a + 42, 680), (a + 42, 745)] for a in (890, 958, 1030)]): dentro = np.maximum(dentro, poli(p_, .03))
    luce *= 1 - .75 * dentro
    # telaio bianco che divide in due il finestrino scorrevole
    q = linea([(985, 630), (981, 736)], .03); tinta(q, (190, 192, 188)); vet *= 1 - q; luce *= 1 - q
    q = poli(PRESA, .02); lam = .5 + .5 * np.sin((yy + xx * .0) / S * 2 * np.pi / .045); tinta(q, (13, 13, 13)); rete = q * np.clip((px(X(1266)) - xx) / 4, 0, 1); tr_ = np.clip(np.sin(xx / S * 2 * np.pi / .022) * np.sin(yy / S * 2 * np.pi / .022) * 2 + .5, 0, 1); tinta(rete, (104, 80, 42)); tinta(rete * tr_, (52, 40, 24)); col += (q * (1 - rete) * lam * 22)[..., None]; ril -= q * (.55 - .3 * lam)
    rc = np.random.default_rng(11 + v); cola = cv2.resize(gaussian_filter(rc.normal(size=(H // 4, W // 4)), (26, .8)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); mac = cv2.resize(gaussian_filter(rc.normal(size=(H // 8, W // 8)), (9, 16)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); cola = np.clip(cola / cola.std() - .9, 0, 1) * np.clip(mac / mac.std() + .35, 0, 1) * (1 - np.clip(vet * 3, 0, 1))
    tinta(cola, (40, 37, 27), .62); ril -= cola * .04
    # finestrini: filo chiaro della cornice; porta pilota: sportellino e presa d'aria nel vetro
    for p_, r in ((CABINA, .09), (DIETRO, .08), (PORTA1, .08)): tinta(np.clip(poli(p_, r, .047) - poli(p_, r, .036), 0, 1), (150, 147, 128), .55)
    el_ = lambda x, y, a, b: [(x + a * np.cos(t), y + b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 28, endpoint=False)]
    for q in (linea(el_(757, 672, 15, 11), .012, True), linea(el_(716, 714, 8, 8), .012, True)): tinta(q, (165, 166, 160)); vet *= 1 - q
    # fuliggine leggera dietro lo scarico e sporco verso il ventre
    fu = np.exp(-((xx - px(3.35)) / (.75 * S)) ** 2 - ((yy - py(2.2)) / (.17 * S)) ** 2) * (xx > px(2.6)); tinta(gaussian_filter(fu.astype(np.float32), 9), (40, 38, 34), .5)
    lati[v] = [col, ril, vet, luce]
TW, TH = 4096, 2048
iu, iv = np.meshgrid(np.linspace(0, NU - 1, TW), np.linspace(0, NV, TH)); pr = lambda k: map_coordinates(G[..., k], [iu, iv], order=1); gx, gy, gz = pr(0), pr(1), pr(2); ny = map_coordinates(GN[..., 1], [iu, iv], order=1)
cc = [(3.2 - gy) * S, (gx + 4.35) * S]; prendi = lambda a: np.where(gz >= 0, map_coordinates(lati[1][a] if a else 0, cc, order=1), map_coordinates(lati[-1][a], cc, order=1))
col = np.stack([np.where(gz >= 0, map_coordinates(lati[1][0][..., j], cc, order=1), map_coordinates(lati[-1][0][..., j], cc, order=1)) for j in range(3)], -1); ril, vet, luce = prendi(1), prendi(2), prendi(3)
dol = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1); az = np.abs(gz)
# ciò che in vista di lato non si distingue: montante centrale, limiti interni dei vetri alti e bassi, ventre
para = map_coordinates(poli(PARA, .05), cc, order=1); sopra = map_coordinates(poli(SOPRA, .06, .035), cc, order=1); mento = map_coordinates(poli(MENTO, .07, .06), cc, order=1)
taglio = (1 - dol(.034, .04, az)) * para; lim = .30 + .18 * dol(-2.2, -1.6, gx); fs = (1 - dol(lim, lim + .008, az)) * sopra; fm = (1 - dol(.30, .308, az)) * mento
bian = np.array([92, 86, 66.]); col = col * (1 - (fs + fm)[..., None].clip(0, 1)) + bian * (fs + fm)[..., None].clip(0, 1); togli = np.maximum.reduce([taglio, fs, fm]); vet *= 1 - togli; luce *= 1 - togli; ril = ril * (1 - togli) + .6 * togli
col = np.where((vet > .02)[..., None], col * (1 - vet[..., None]) + np.array([9, 11, 14]) * vet[..., None], col)
sotto = dol(.55, .95, -ny); rng = np.random.default_rng(7); sporco = gaussian_filter(rng.normal(size=(TH // 4, TW // 4)), (3, 26)); sporco = cv2.resize((sporco / sporco.std()).astype(np.float32), (TW, TH)); col *= (1 - .10 * sotto - .024 * sporco * (1 - vet))[..., None]
ril = gaussian_filter(ril, 1.6); Image.fromarray((np.stack([ril, vet, luce], -1) * 255).clip(0, 255).astype("u1")).resize((2048, 1024), Image.LANCZOS).save(QUI / "maschera.png", optimize=True)

# ---------- pezzi ----------
pezzi = {"corpo": [], "nr": [], "tr": []}
OLIVA, NERO_, GRIGIO, FERRO, PALA = (92, 86, 66), (24, 25, 24), (92, 93, 88), (56, 57, 54), (50, 49, 42)
def griglia(k, G, colore, chiudi_v=True, verso=None):
    """Superficie da una griglia (righe, colonne, 3) con normali lisce."""
    G = np.asarray(G, float); du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1)
    if chiudi_v: dv[:, 0] = dv[:, -1] = (G[:, 1] - G[:, -2]) / 2
    n = np.cross(du, dv); l = np.linalg.norm(n, axis=-1, keepdims=True); 
    for i, j in ((0, 1), (-1, -2)):
        if (l[i] < 1e-7).any(): n[i] = n[j]
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    if (verso if verso is not None else ((G - G.mean(1, keepdims=True)) * n).sum()) < 0: n = -n
    r, c_ = G.shape[:2]; q = (np.arange(r - 1)[:, None] * c_ + np.arange(c_ - 1)).reshape(-1, 1); idx = np.hstack([q, q + 1, q + c_, q + 1, q + c_ + 1, q + c_]).reshape(-1, 3)
    aggiungi(k, G.reshape(-1, 3), n.reshape(-1, 3), colore, idx)
def aggiungi(k, p, n, colore, idx):
    f = np.cross(p[idx[:, 1]] - p[idx[:, 0]], p[idx[:, 2]] - p[idx[:, 0]]); giro = (f * n[idx].sum(1)).sum(1) < 0; idx = idx.copy(); idx[giro] = idx[giro][:, ::-1]; buoni = np.linalg.norm(f, axis=1) > 1e-10
    colore = np.asarray(colore, float); pezzi[k].append((p, n, np.broadcast_to(colore, (len(p), 3)) if colore.ndim == 1 else colore.reshape(-1, 3), idx[buoni]))
def tubo(k, path, r, colore, n=10, tappi=True):
    p = np.asarray(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); a0 = np.array([0, 1, 0.]) if abs(t[0][1]) < .8 else np.array([1., 0, 0]); r = np.broadcast_to(np.asarray(r, float), (len(p),)); G = []; a = a0
    for i in range(len(p)): a = a - t[i] * (a @ t[i]); a /= np.linalg.norm(a); b = np.cross(t[i], a); th = np.linspace(0, 2 * np.pi, n + 1)[:, None]; G.append(p[i] + r[i] * (np.cos(th) * a + np.sin(th) * b))
    G = np.array(G); griglia(k, G, colore)
    if tappi:
        for i, s in ((0, -1), (-1, 1)): disco(k, G[i], t[i] * s, colore)
def disco(k, anello, n, colore): p = np.vstack([anello, anello.mean(0)]); m = len(anello); aggiungi(k, p, np.broadcast_to(np.asarray(n, float), p.shape), colore, np.array([[i, i + 1, m] for i in range(m - 1)]))
def curva(pts, n=24):
    from scipy.interpolate import PchipInterpolator, CubicSpline
    p = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return PchipInterpolator(s, p)(np.linspace(0, s[-1], n))
def ovoide(k, c, r, colore, n=20):
    a, b = np.meshgrid(np.linspace(0, np.pi, n), np.linspace(0, 2 * np.pi, 2 * n + 1), indexing="ij"); griglia(k, np.stack([c[0] + r[0] * np.sin(a) * np.cos(b), c[1] + r[1] * np.cos(a), c[2] + r[2] * np.sin(a) * np.sin(b)], -1), colore)
def scatola(k, c, d, colore, R=None, sm=.12):
    """Parallelepipedo con spigoli smussati."""
    d = np.asarray(d, float) / 2; b = min(d) * sm * 2; R = np.eye(3) if R is None else R; c = np.asarray(c, float)
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            p = np.zeros((4, 3)); p[:, ax] = s * d[ax]; p[:, u] = np.array([-1, 1, 1, -1]) * (d[u] - b); p[:, w] = np.array([-1, -1, 1, 1]) * (d[w] - b); n = np.zeros(3); n[ax] = s; aggiungi(k, c + p @ R.T, np.tile(R @ n, (4, 1)), colore, np.array([[0, 1, 2], [0, 2, 3]]))
        for s in (-1, 1):
            for t in (-1, 1):
                p = np.zeros((4, 3)); n = np.zeros(3); n[u] = s; n[w] = t; n /= 2 ** .5; p[:, ax] = np.array([-1, 1, 1, -1]) * (d[ax] - b); p[0:2, u] = s * d[u]; p[0:2, w] = t * (d[w] - b); p[2:4, u] = s * (d[u] - b); p[2:4, w] = t * d[w]; aggiungi(k, c + p @ R.T, np.tile(R @ n, (4, 1)), colore, np.array([[0, 1, 2], [0, 2, 3]]))
def profilo(n=15, sp=.12, curv=.02):
    t = (1 - np.cos(np.linspace(0, np.pi, n))) / 2; y = 5 * sp * (.2969 * np.sqrt(t) - .126 * t - .3516 * t ** 2 + .2843 * t ** 3 - .1036 * t ** 4); c_ = 4 * curv * t * (1 - t); return np.r_[t[::-1], t[1:]], np.r_[(c_ + y)[::-1], (c_ - y)[1:]]
def ala(k, stazioni, colore, sp=.12, n=15):
    """stazioni: (punto del bordo d'attacco, vettore corda, vettore spessore)."""
    t, y = profilo(n, sp, 0); G = np.array([np.asarray(a) + t[:, None] * np.asarray(c_) + y[:, None] * np.asarray(s) * np.linalg.norm(c_) for a, c_, s in stazioni]); griglia(k, G, colore); 
    for i, s in ((0, -1), (-1, 1)): disco(k, G[i], s * (np.asarray(stazioni[-1][0], float) - stazioni[0][0]) / np.linalg.norm(np.asarray(stazioni[-1][0], float) - stazioni[0][0]), colore)

# carenatura del rotore: pinna stretta, fianchi quasi verticali, cima arrotondata
cimap = lambda x: pch(x, [(-1.4, 2.93), (-.65, 3.0), (0, 3.03), (.66, 3.03), (1.3, 2.97), (1.95, 2.86)]); GP = []
for h in np.r_[np.linspace(0, .9, 16), .9 + .1 * np.sin(np.linspace(.15, np.pi / 2, 9))]:
    ro = max(0, (h - .9) / .1); s = 1 - .13 * (1 - np.sqrt(max(0, 1 - ro ** 2))); fl = .16 * max(0, 1 - h / .55) ** 2.5; xf = -1.32 + .72 * h - fl * .9 + (1 - s) * .8; xr = 1.93 - .05 * h - (1 - s) * .5; wm = (.455 - .10 * h + fl) * s
    th = np.linspace(0, 2 * np.pi, 97); cx_ = np.cos(th); u = (1 - cx_) / 2; x = xf + (xr - xf) * u; w = wm * pch(u, [(0, 0), (.02, .27), (.08, .56), (.2, .87), (.36, 1), (.6, .86), (.85, .56), (.97, .46), (1, 0)]); y = 2.25 + (cimap(x) - 2.25) * h
    GP.append(np.stack([x, y, w * np.sign(np.sin(th))], -1))
GP = np.array(GP); griglia("corpo", GP, OLIVA); disco("corpo", GP[-1], (0, 1, 0), OLIVA)
th = np.linspace(0, 2 * np.pi, 73)[:, None]; coll = lambda r, y: np.hstack([-.02 + 1.35 * r * np.cos(th), np.full_like(th, y), r * np.sin(th)])   # collare attorno all'albero
griglia("corpo", np.array([coll(.33, 2.86), coll(.35, 2.98), coll(.42, 3.05), coll(.44, 3.065), coll(.43, 3.08), coll(.30, 3.075)]), OLIVA, verso=1); disco("corpo", coll(.30, 3.075), (0, 1, 0), NERO_)
# scarichi: bocche ovali rivolte in fuori e indietro
for v in (1, -1):
    asse = np.array([.46, .24, .86 * v]); asse /= np.linalg.norm(asse); a = np.array([1, .0, -.86 * v]); a -= asse * (a @ asse); a /= np.linalg.norm(a); b = np.cross(asse, a); c0_ = np.array([2.50, 2.12, .56 * v]); th = np.linspace(0, 2 * np.pi, 49)[:, None]; o = lambda s, q: c0_ + asse * s + q * (.30 * np.cos(th) * a + .215 * np.sin(th) * b)
    griglia("corpo", np.array([o(s, q) for s, q in ((-.30, 1.30), (-.05, 1.16), (.10, 1.06), (.2, 1.02), (.36, 1.0))]), OLIVA); griglia("corpo", np.array([o(.34, .96), o(.50, .99), o(.515, .975), o(.51, .945)]), (96, 72, 50)); G_ = np.array([o(s, q) for s, q in ((.51, .945), (.44, .93), (.34, .91), (.2, .88), (.02, .84))]); griglia("corpo", G_, np.repeat(np.array([(120, 76, 44), (104, 62, 36), (74, 44, 28), (36, 24, 18), (12, 10, 9)], float)[:, None], G_.shape[1], 1), verso=-1 if ((G_ - G_.mean(1, keepdims=True)) * 1).sum() >= 0 else 1); disco("corpo", o(.03, .85), asse, (7, 6, 6))
# deriva, carenatura della scatola di coda, stabilizzatore con alette
der = []
for t in np.linspace(0, 1, 22):
    y = 1.98 + 1.36 * t; le = pch(y, [(1.98, 5.75), (2.12, 6.15), (2.24, 6.42), (2.5, 6.70), (2.9, 6.98), (3.34, 7.22)]); te = pch(y, [(1.98, 7.55), (2.1, 7.40), (2.3, 7.28), (2.6, 7.42), (3.0, 7.66), (3.34, 7.84)]); der.append(((float(le), y, .0), (float(te - le), 0, 0), (0, 0, 1)))
ala("corpo", der, OLIVA, .17, 21); a, b = np.meshgrid(np.linspace(0, np.pi, 24), np.linspace(0, 2 * np.pi, 41), indexing="ij"); R_ = np.sin(a) ** .8
griglia("corpo", np.stack([7.54 - .44 * np.cos(a), 3.40 + .215 * R_ * np.sin(b) - .02, .02 + .20 * R_ * np.cos(b)], -1), OLIVA); tubo("corpo", [(7.49, 3.44, -.05), (7.49, 3.44, -.24)], [.15, .11], OLIVA, 20); tubo("corpo", [(7.49, 3.44, -.2), (7.49, 3.44, -.36)], .055, GRIGIO, 14)
for v in (1, -1):
    ala("corpo", [((6.50, 1.93, 0), (.60, 0, 0), (0, 1, 0)), ((6.50, 1.93, 1.50 * v), (.60, 0, 0), (0, 1, 0))], OLIVA, .13)
    ala("corpo", [((6.62 - .0 * h_, 1.93 + h_, z_ * v), (c_, 0, 0), (0, sy, -v * sz)) for h_, z_, c_, sy, sz in ((-.13, 1.50, .34, 0, 1), (-.05, 1.53, .50, 0, 1), (.10, 1.57, .56, 0, 1), (.26, 1.595, .54, .1, 1), (.36, 1.58, .50, .5, .86), (.42, 1.52, .47, .86, .5), (.445, 1.42, .44, 1, .15), (.47, 1.15, .38, 1, .1), (.50, .84, .30, 1, .1))], OLIVA, .09)
tubo("corpo", [(7.70, 1.90, 0), (7.80, 1.90, 0)], [.05, .035], (215, 220, 225), 14)
# pattini: due traverse ad arco, tubi con punta all'insù, predellini
for v in (1, -1):
    tubo("corpo", curva([(-2.62, .30, 1.10 * v), (-2.45, .15, 1.12 * v), (-2.2, .072, 1.14 * v), (-1.8, .06, 1.15 * v), (0, .06, 1.15 * v), (1.95, .06, 1.15 * v)], 34), .052, OLIVA, 14); tubo("corpo", [(-2.05, .035, 1.15 * v), (1.8, .035, 1.15 * v)], .043, NERO_, 10)
    for x in (-1.5, 1.42): tubo("corpo", curva([(x, .60, .35 * v), (x, .55, .62 * v), (x + .0, .43, .86 * v), (x, .24, 1.03 * v), (x, .08, 1.145 * v)], 18), np.linspace(.062, .05, 18), OLIVA, 14); tubo("corpo", [(x - .11, .062, 1.15 * v), (x + .11, .062, 1.15 * v)], .066, GRIGIO, 14)
    tubo("corpo", curva([(-2.2, .52, 1.0 * v), (-2.0, .38, 1.17 * v), (-1.75, .36, 1.2 * v), (.35, .36, 1.2 * v), (.52, .4, 1.15 * v), (.6, .52, 1.0 * v)], 30), .024, OLIVA, 10); tubo("corpo", [(-1.8, .385, 1.2 * v), (.3, .385, 1.2 * v)], .017, NERO_, 8)
    for x in (-1.4, -.55, .15): [tubo("corpo", [(x + dx, .36, 1.2 * v), (x + dx * .45, .56, .98 * v)], .016, OLIVA, 8) for dx in (-.13, .13)]; tubo("corpo", [(x - .09, .45, 1.1 * v), (x + .09, .45, 1.1 * v)], .012, OLIVA, 8)
    # maniglie, sensori sulla trave, luce di posizione
    tubo("corpo", curva([(-2.02, 1.27, sul(-2.02, 1.27, v)), (-2.0, 1.29, sul(-2.0, 1.29, v) + .035 * v), (-1.88, 1.29, sul(-1.88, 1.29, v) + .035 * v), (-1.86, 1.27, sul(-1.86, 1.27, v))], 10), .011, NERO_, 6)
    scatola("corpo", (3.56, 1.40, sul(3.56, 1.40, v) + .05 * v), (.24, .20, .16), (66, 67, 60)); ovoide("corpo", (3.46, 1.40, sul(3.56, 1.40, v) + .13 * v), (.06, .06, .03), NERO_, 10)
    # tergicristalli lungo il montante
    for (x0, q0), (x1, q1) in (((-3.05, .10), (-2.72, .07)),): 
        pp = []
        for t in np.linspace(0, 1, 8): x = x0 + (x1 - x0) * t; i = int(round((x - XA) / (XB - XA) * (NU - 1))); q = q0 + (q1 - q0) * t; pp.append((x - .015, float(np.interp(q, G[i, :NV // 2 + 1, 2][:120], G[i, :NV // 2 + 1, 1][:120])) + .03, q * v))
        tubo("corpo", pp, .009, NERO_, 6)
# torretta sotto il muso, tranciacavi, antenne
BIANCO = (196, 198, 194)
def arco(x, giu, r, col_, fuori=.012):
    i = int(round((x - XA) / (XB - XA) * (NU - 1))); q = (G[i] + GN[i] * fuori)[:, :]; q = q[:-1]; su_ = np.nonzero(q[:, 1] > giu)[0]; meta = su_[su_ <= NV // 2]
    for m_ in (1, -1): tubo("corpo", q[meta[::4]] * (1, 1, m_), r, col_, 8)
for x_, r_ in ((X(1224), .034), (X(1291), .026)): arco(x_, Y(575), r_, OLIVA)
arco(X(1267), Y(573), .012, FERRO); arco(X(808), Y(598), .012, NERO_, .004)
for v in (1, -1):
    x_, y_ = np.linspace(X(1222), X(1293), 8), float(Y(576)); tubo("corpo", [(x, y_, sul(x, y_, v) + .02 * v) for x in x_], .036, OLIVA, 10)
    tubo("corpo", [(x, float(Y(603)), sul(x, float(Y(603)), v) + .012 * v) for x in np.linspace(X(1000), X(1400), 14)], .016, NERO_, 6)
    for x, y in ((-1.02, 1.0), (-1.72, .93), (-2.3, .93)): scatola("corpo", (x, y, sul(x, y, v) + .012 * v), (.17, .035, .035), NERO_)
    ovoide("corpo", (-1.18, 1.98, sul(-1.18, 1.98, v)), (.045, .045, .03), (150, 150, 142), 12); ovoide("corpo", (-1.18, 1.98, sul(-1.18, 1.98, v) + .016 * v), (.032, .032, .02), NERO_, 10)
    for x in (3.4, 4.05, 4.4, 5.05): scatola("corpo", (x, cima(4.2) + .012, .2 * v), (.12, .02, .05), BIANCO)
    tubo("corpo", [(-3.62, .98, sul(-3.62, .98, v) - .02 * v), (-3.74, 1.0, sul(-3.62, .98, v) + .10 * v), (-3.9, 1.0, sul(-3.62, .98, v) + .10 * v)], .011, FERRO, 8)
ovoide("corpo", (-1.75, cima(-1.75) + .02, .22), (.15, .05, .09), BIANCO, 14); ovoide("corpo", (-1.35, cima(-1.35) + .01, -.2), (.09, .04, .09), OLIVA, 12)
for z_ in (-.09, .09): tubo("corpo", curva([(5.05, cima(5.05), z_), (5.05, cima(5.05) + .17, z_), (5.12, cima(5.05) + .2, z_), (5.3, cima(5.05) + .2, z_), (5.37, cima(5.05) + .17, z_), (5.37, cima(5.3), z_)], 20), .012, NERO_, 6)
tubo("corpo", [(3.05, cima(3.05), .12), (3.35, cima(3.05) + .5, .12)], .007, NERO_, 6)
lama = lambda p0, c0__, p1, c1__, col_: ala("corpo", [(p0, c0__, (0, 0, 1)), (p1, c1__, (0, 0, 1))], col_, .12, 9)
lama((-3.62, .60, 0), (.22, 0, 0), (-3.92, .33, 0), (.07, 0, 0), NERO_); lama((-2.05, cima(-2.05) - .03, 0), (.26, 0, 0), (-2.26, cima(-2.05) + .24, 0), (.08, 0, 0), OLIVA); lama((-1.62, cima(-1.62) - .02, .32), (.16, 0, 0), (-1.5, cima(-1.62) + .2, .33), (.09, 0, 0), NERO_)
lama((4.15, cima(4.15) - .02, 0), (.34, 0, 0), (4.27, cima(4.15) + .30, 0), (.17, 0, 0), OLIVA)
lama((.3, .52, 0), (.18, 0, 0), (.42, .34, 0), (.1, 0, 0), OLIVA); lama((2.4, .62, 0), (.18, 0, 0), (2.52, .45, 0), (.1, 0, 0), OLIVA); tubo("corpo", [(5.6, cima(5.6) - .01, 0), (5.6, cima(5.6) + .05, 0)], .05, (190, 40, 36), 14)
# mensola sopra la trave e antenna filare sul lato sinistro
ala("corpo", [((3.15, cima(4.2) - .015, z_), (2.75, 0, 0), (0, 1, 0)) for z_ in (-.27, .27)], OLIVA, .014)
yf = lambda x: 1.86 - .035 * (x - 3.6); tubo("corpo", curva([(3.55, yf(3.55), sul(3.55, yf(3.55), 1) + .02), (3.7, yf(3.7), sul(3.7, yf(3.7), 1) + .15), (6.3, yf(6.3), sul(6.3, yf(6.3), 1) + .15), (6.62, 2.05, .24), (6.9, 2.45, .12)], 40), .013, (120, 120, 108), 6)
for x in (4.2, 4.85, 5.5, 6.15): tubo("corpo", [(x - .1, yf(x) - .06, sul(x - .1, yf(x) - .06, 1) - .02), (x, yf(x), sul(x, yf(x), 1) + .15)], .012, NERO_, 6)
# verricello sul lato destro
z = -1.02; a, b = np.meshgrid(np.linspace(0, np.pi, 22), np.linspace(0, 2 * np.pi, 33), indexing="ij"); R_ = np.sin(a) ** .55
griglia("corpo", np.stack([-.62 - .52 * np.cos(a), 2.60 + .15 * R_ * np.sin(b), z + .15 * R_ * np.cos(b)], -1), OLIVA); ala("corpo", [((-.95, 2.36, -.62), (.55, 0, 0), (0, 1, 0)), ((-.86, 2.58, z), (.44, 0, 0), (0, 1, 0))], OLIVA, .25); tubo("corpo", [(-.98, 2.5, z), (-.98, 2.34, z)], .045, GRIGIO, 12); tubo("corpo", [(-.98, 2.34, z), (-.98, 2.26, z)], .02, (170, 40, 36), 8)

# rotore principale: 5 pale, antiorario visto dall'alto (bordo d'attacco verso -z per la pala lungo +x)
YR = 3.30
def ruota(a): c_, s_ = np.cos(a), np.sin(a); return np.array([[c_, 0, s_], [0, 1, 0], [-s_, 0, c_]])
def giro(k, base, n, asse="y"):
    nuovi = pezzi[k][base:]; del pezzi[k][base:]
    for i in range(n):
        a = i * 2 * np.pi / n; R = ruota(a) if asse == "y" else np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        for p, m_, c_, ix in nuovi: pezzi[k].append((p @ R.T, m_ @ R.T, c_, ix))
t, y = profilo(17, .11, .012); G_, C_ = [], []
for r in np.r_[np.linspace(.98, 1.55, 7), np.linspace(1.8, 5.2, 14), np.linspace(5.35, 6.06, 12)]:
    cor = pch(r, [(.98, .17), (1.2, .22), (1.55, .37), (1.9, .40), (5.3, .40), (5.7, .37), (5.95, .27), (6.06, .12)]); fr = pch(r, [(.98, 0), (5.3, 0), (5.7, .03), (5.95, .11), (6.06, .22)]); giu = -.10 * max(0, (r - 5.4) / .66) ** 1.7; tw = np.radians(8 - 9 * (r - 1) / 5); sp = pch(r, [(.98, 2.2), (1.55, 1.15), (2, 1), (6.06, .9)])
    q = (t - .25) * cor; yy_ = y * cor * sp; G_.append(np.stack([np.full_like(q, r), YR + giu + yy_ * np.cos(tw) - q * np.sin(tw), q * np.cos(tw) + yy_ * np.sin(tw) + fr], -1)); C_.append(np.where((t < .07)[:, None], (72, 76, 82), PALA) if r < 5.75 else np.tile((62, 65, 70), (len(t), 1)))
for i_, r in enumerate(np.r_[np.linspace(.98, 1.55, 7), np.linspace(1.8, 5.2, 14)]):
    if r < 2.1: C_[i_] = np.tile((34, 35, 33), (len(t), 1))
G_ = np.array(G_); griglia("nr", G_, np.array(C_, float)); disco("nr", G_[0], (-1, 0, 0), PALA); disco("nr", G_[-1], (1, 0, 0), PALA)
scatola("nr", (.60, YR + .055, 0), (.62, .035, .19), GRIGIO); scatola("nr", (.60, YR - .055, 0), (.62, .035, .19), GRIGIO); ovoide("nr", (.42, YR, 0), (.10, .06, .10), FERRO, 12); tubo("nr", [(.62, YR, 0), (1.08, YR, 0)], [.062, .07], FERRO, 14)
for z in (-.055, .055): tubo("nr", [(.86, YR - .1, z), (.86, YR + .1, z)], .026, (150, 154, 160), 10)
tubo("nr", [(.55, YR - .03, -.10), (.42, YR - .03, -.25), ], .02, GRIGIO, 8); tubo("nr", [(.40, YR - .05, -.25), (.26, YR - .19, -.16)], .015, (165, 168, 172), 8); a1 = 2 * np.pi / 5; tubo("nr", [(.70, YR + .0, .10), (.52 * np.cos(-a1) + .06, YR + .0, -.52 * np.sin(-a1) - .1)], [.034, .026], FERRO, 10); scatola("nr", (.23, YR, 0), (.34, .10, .16), FERRO)
tubo("nr", [(.36, YR + .09, .13), (.62, YR + .09, .17)], .042, NERO_, 12); tubo("nr", [(.62, YR + .09, .17), (.86, YR + .07, .10)], .018, (165, 168, 172), 8); tubo("nr", [(.40, YR - .04, -.25), (.33, YR - .20, -.22)], .024, FERRO, 8)
for x in (.44, .76, .98): tubo("nr", [(x, YR + .05, 0), (x, YR + .095, 0)], .024, (150, 154, 160), 8)
giro("nr", 0, 5); tubo("nr", [(0, 2.80, 0), (0, YR + .09, 0)], .105, GRIGIO, 24); tubo("nr", [(0, YR - .22, 0), (0, YR - .15, 0)], .27, FERRO, 28); tubo("nr", [(0, YR - .075, 0), (0, YR + .075, 0)], .19, FERRO, 28)
a = np.linspace(0, np.pi / 2, 12)[:, None]; b = np.linspace(0, 2 * np.pi, 41)[None]; griglia("nr", np.stack([.31 * np.sin(a) * np.cos(b), YR + .10 + .17 * np.cos(a) + 0 * b, .31 * np.sin(a) * np.sin(b)], -1), (50, 48, 39), verso=1); tubo("nr", [(0, YR + .085, 0), (0, YR + .1, 0)], .31, FERRO, 40)
# rotore di coda: 3 pale nel piano xy, a destra della deriva, coordinate rispetto al suo asse
G_, C_ = [], []
for r in np.linspace(.24, 1.2, 18):
    cor = pch(r, [(.24, .10), (.36, .20), (1.1, .20), (1.2, .13)]); q = (t - .3) * cor; tw = np.radians(12 - 8 * r); yy_ = y * cor; G_.append(np.stack([np.full_like(q, r), q * np.cos(tw), -.40 + yy_ + q * np.sin(tw)], -1)); C_.append(np.tile((96, 34, 34) if 1.1 < r else PALA, (len(t), 1)))
G_ = np.array(G_); griglia("tr", G_, np.array(C_, float)); disco("tr", G_[-1], (1, 0, 0), PALA); scatola("tr", (.2, 0, -.40), (.24, .09, .07), GRIGIO); tubo("tr", [(.16, .07, -.40), (.1, .07, -.28)], .012, (165, 168, 172), 6); giro("tr", 0, 3, "z"); tubo("tr", [(0, 0, -.28), (0, 0, -.47)], [.075, .06], FERRO, 20)

# ---------- ombre di contatto: quanta parte di cielo vede ogni punto (senza rotori) ----------
rng = np.random.default_rng(3); C_ = [G[::2, ::2].reshape(-1, 3)]
for p, n, _, idx in pezzi["corpo"]:
    A, B, C = p[idx[:, 0]], p[idx[:, 1]], p[idx[:, 2]]; k = np.ceil(np.linalg.norm(np.cross(B - A, C - A), axis=1) / 2 / .018 ** 2).astype(int).clip(1, 4000); i = np.repeat(np.arange(len(k)), k); u, v = rng.random((2, len(i), 1)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; C_.append(A[i] + (B - A)[i] * u + (C - A)[i] * v)
C_ = np.vstack(C_); ND = 110; k = np.arange(ND) + .5; fi, th = np.arccos(1 - 2 * k / ND), np.pi * (1 + 5 ** .5) * k; DIR = np.stack([np.cos(th) * np.sin(fi), np.cos(fi), np.sin(th) * np.sin(fi)], 1)
def cielo(punti, nor):
    num = np.zeros(len(punti)); den = num + 1e-6
    for d in DIR:
        a = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a); ij = lambda p: ((p @ a + 10) / .045).astype(int) * 450 + ((p @ b + 10) / .045).astype(int)
        z = np.full(450 * 450, -99.); np.maximum.at(z, ij(C_), C_ @ d); q = punti + nor * .05; w = np.maximum(0, nor @ d); num += w * (z[ij(q)] < q @ d + .06); den += w
    return num / den
ombra = lambda ao: .30 + .70 * np.clip(ao, 0, 1) ** 1.3
l = pezzi["corpo"]; om = np.split(ombra(cielo(np.vstack([q[0] for q in l]), np.vstack([q[1] for q in l]))), np.cumsum([len(q[0]) for q in l])[:-1]); pezzi["corpo"] = [(p, n, cl_ * o_[:, None], i) for (p, n, cl_, i), o_ in zip(l, om)]  # un solo passaggio per tutti i pezzi
sg, sn = G[::4, ::4], GN[::4, ::4]; ao = gaussian_filter(cielo(sg.reshape(-1, 3), sn.reshape(-1, 3)).reshape(sg.shape[:2]), 1.1); ao = ombra(map_coordinates(ao, [iu / 4, iv / 4], order=1, mode="nearest"))
col = col * (ao * (1 - vet) + vet)[..., None] * (1 + .05 * cv2.resize(rng.normal(size=(6, 22)).astype("f4"), (TW, TH), interpolation=cv2.INTER_CUBIC) * (1 - vet))[..., None]
Image.fromarray(col.clip(0, 255).astype("u1")).save(QUI / "pelle.jpg", quality=86, subsampling=0)

# ---------- scrittura ----------
testa, dati, Q = {}, [], 32767 / 10
def metti(nome, a): testa[nome] = [sum(map(len, dati)), int(a.size)]; r = a.tobytes(); dati.append(r + b"\0" * (-len(r) % 4))
def gruppo(k, p, n, e, idx):
    assert np.isfinite(p).all() and np.isfinite(n).all() and np.abs(p).max() < 10 and len(p) < 65536, k
    metti(k + "P", np.round(p * Q).astype("<i2")); metti(k + "N", np.round(n * 127).astype("i1")); metti(k + "E", e); metti(k + "I", idx.reshape(-1).astype("<u2")); print(k, len(p), "vertici", len(idx), "triangoli", p.min(0).round(2), p.max(0).round(2))
for k, l in pezzi.items():
    base = np.cumsum([0] + [len(a[0]) for a in l]); gruppo(k, np.vstack([a[0] for a in l]), np.vstack([a[1] for a in l]), np.vstack([a[2] for a in l]).round().clip(0, 255).astype("u1"), np.vstack([a[3] + b for a, b in zip(l, base)]))
iu = np.unique(np.round(np.r_[np.linspace(0, 40, 21), np.linspace(40, 330, 100), np.linspace(330, NU - 1, 110)]).astype(int)); iv = np.arange(0, NV + 1, 4); p, n = G[np.ix_(iu, iv)].reshape(-1, 3), GN[np.ix_(iu, iv)].reshape(-1, 3); n[:len(iv)] = (-1, 0, 0); n[-len(iv):] = (1, 0, 0)
uv = np.stack(np.meshgrid(iu / (NU - 1), iv / NV, indexing="ij"), -1).reshape(-1, 2); nc = len(iv); q = (np.arange(len(iu) - 1)[:, None] * nc + np.arange(nc - 1)).reshape(-1, 1); idx = np.hstack([q, q + 1, q + nc, q + 1, q + nc + 1, q + nc]).reshape(-1, 3)
f = np.cross(p[idx[:, 1]] - p[idx[:, 0]], p[idx[:, 2]] - p[idx[:, 0]]); idx[(f * n[idx].sum(1)).sum(1) < 0] = idx[(f * n[idx].sum(1)).sum(1) < 0][:, ::-1]
gruppo("pelle", p, n, np.round(uv * 65535).astype("<u2"), idx)
h = json.dumps(testa).encode(); h += b" " * (-len(h) % 4); (QUI / "uh169d.bin").write_bytes(gzip.compress(struct.pack("<I", len(h)) + h + b"".join(dati), 9, mtime=0)); print({f: (QUI / f).stat().st_size // 1024 for f in ("uh169d.bin", "pelle.jpg", "maschera.png")}, "kB")
