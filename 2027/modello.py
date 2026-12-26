"""UH-169D modellato da zero per la pagina: fusoliera dalla 3-vista pubblica dell'AW169, livrea verde oliva dalla foto di caae/imgs/luh169d_caae.jpg.
Scrive uh169d.bin (gzip: intestazione JSON + matrici), pelle.jpg (colore), maschera.png (R rilievo, G vetro, B luce di cabina).
Uso: python modello.py    Assi: muso -x, alto +y, lato destro -z."""
import gzip, json, re, struct
from scipy.interpolate import LinearNDInterpolator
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
# muso: largo e basso, dorso quasi dritto; quote dal trittico, fianchi dalle foto. Interpolato in radice della distanza, così la punta è tonda
d_ = xs - XA; k = np.clip((d_ - .8) / .35, 0, 1); k = k * k * (3 - 2 * k); s_ = np.sqrt(np.clip(d_, 0, 1.3)); mu = lambda *q: pch(s_, [(np.sqrt(a), b) for a, b in q])
top = top * k + (1 - k) * mu((0, .87), (.02, .955), (.06, 1.005), (.15, 1.06), (.34, 1.14), (.765, 1.27), (1.18, 1.40)); bot = bot * k + (1 - k) * mu((0, .87), (.02, .79), (.06, .735), (.15, .675), (.34, .61), (.765, .54), (1.18, .505))
lar = lar * k + (1 - k) * mu((0, 0), (.02, .19), (.06, .315), (.17, .47), (.357, .60), (.545, .675), (.73, .73), (1.0, .785), (1.3, .84))
coda = np.sqrt(np.clip((XB - xs) / .1, 0, 1)); m = (top + bot) / 2; top = m + (top - m) * coda; bot = m + (bot - m) * coda; lar = lar * coda
kq = pch(xs, [(-4.3, .5), (-3.85, .47), (-3.1, .5), (-2.6, .42), (-2.2, .36), (-1.2, .33), (1.6, .33), (3.2, .47), (5, .5), (7.7, .5)])
nu = pch(xs, [(-4.3, 2.15), (-3.95, 2.4), (-3.2, 2.5), (-2.4, 2.75), (-1.2, 2.8), (1.8, 2.75), (3.2, 2.35), (7.7, 2.2)])
nd = pch(xs, [(-4.3, 2.15), (-3.95, 2.45), (-3.3, 2.6), (-2.8, 2.9), (-2.2, 4.2), (1.0, 4.4), (2.4, 3.2), (3.3, 2.5), (7.7, 2.2)])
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
    giunti = [bordo([(637, 790), (716, 600), (808, 598), (788, 818), (655, 809)], .08), bordo([(853, 598), (1130, 598), (1112, 826), (832, 826)], .03), bordo([(1390, 622), (1531, 622), (1531, 746), (1392, 758)], .05),
      linea([(805, 540), (807, 564), (1163, 564), (1245, 587), (1378, 587), (1384, 478)]), linea([(1168, 470), (1163, 564)]), linea([(1600, 530), (1600, 750)], .009), linea([(1988, 540), (1988, 690)]), linea([(1603, 590), (1990, 593)], .005), linea([(500, 690), (478, 845)], .007), linea([(1010, 470), (1006, 564)], .005), linea([(1130, 640), (1128, 830)], .005), linea([(1112, 826), (1390, 826), (1600, 752)], .005), linea([(1460, 590), (1385, 640), (1385, 800)], .004)]
    for q in giunti: tinta(q, (46, 44, 35), .7); ril -= q * .35
    for q in (linea([(1128, 603), (1405, 603)], .035), linea([(840, 822), (1240, 814)], .028)): tinta(q, (56, 57, 50), .9); ril -= q * .25
    riv = Image.new("L", (W, H)); d = ImageDraw.Draw(riv)
    for A, B_ in (((1606, 548), (1606, 742)), ((1594, 545), (1594, 745)), ((1982, 556), (1982, 688)), ((1996, 556), (1996, 686)), ((1610, 584), (1980, 587)), ((484, 716), (466, 835)), ((812, 570), (1160, 570)), ((1240, 594), (1380, 594)), ((840, 835), (1370, 835))):
        A, B_ = np.array([px(X(A[0])), py(Y(A[1]))]), np.array([px(X(B_[0])), py(Y(B_[1]))]); n = int(np.hypot(*(B_ - A)) / (.045 * S))
        for t in np.linspace(0, 1, n): x_, y_ = A + (B_ - A) * t; d.ellipse((x_ - 1.6, y_ - 1.6, x_ + 1.6, y_ + 1.6), fill=255)
    riv = np.asarray(riv).astype(np.float32) / 255; tinta(riv, (116, 110, 88), .45); ril += riv * .12
    # sfiati del cofano, tappo dell'antincendio, luce
    for i in range(2): q = poli([(858 + i * 15, 556), (866 + i * 15, 522), (872 + i * 15, 522), (864 + i * 15, 556)], .016); tinta(q, (26, 27, 30)); ril -= q * .4
    q = poli([(1283, 640), (1291, 640), (1289, 728), (1281, 728)], .02); tinta(q, (14, 14, 14)); ril -= q * .4; tinta(poli([(1272, 728), (1291, 728), (1291, 734), (1272, 734)], .01), (176, 176, 166)); q = poli([(1338, 770), (1343, 758), (1350, 758), (1355, 770)], .02); tinta(q, (14, 14, 14)); ril -= q * .4
    yy, xx = np.mgrid[0:H, 0:W]; rr = np.hypot(xx - px(X(1278)), yy - py(Y(648))) / S; anel = lambda a, b: np.clip((rr - a) * S, 0, 1) * np.clip((b - rr) * S, 0, 1); tinta(anel(-1, .085), (60, 62, 66)); tinta(anel(-1, .075), (190, 190, 182)); tinta(anel(-1, .045), (178, 34, 34))
    # antiriflesso e contorni neri
    tinta(poli(NERO, .06), (50, 49, 40)); tinta(gaussian_filter(np.clip((X(560) - (np.mgrid[0:H, 0:W][1] / S - 4.35)) * 40, 0, 1).astype(np.float32), 5), (50, 49, 40), .85); tinta(poli(MENTO, .06, .045), (40, 41, 37))
    tinta(poli(SOPRA, .05, .028), (22, 23, 25))
    vetr = [(PARA, .05), (SOPRA, .06), (MENTO, .07), (PORTA1, .08), (BASSO, .05), (CABINA, .09), (DIETRO, .08)]
    for p_, r in vetr:
        f, q = poli(p_, r, .03), poli(p_, r); 
        if p_ is DIETRO: f = q
        elif p_ is PARA: tinta(poli(p_, r, .055), (60, 57, 45)); tinta(np.clip(poli(p_, r, .012), 0, 1), (15, 15, 16)); f = poli(p_, r, .05)
        else: tinta(f, (17, 18, 20))
        ril += (f - q) * .3
        vet = np.maximum(vet, q); ril -= q * .25
    alto = np.clip((yy - py(Y(600))) / (py(Y(760)) - py(Y(600))), 0, 1); luce = vet * (.25 + .75 * alto) * np.where(xx < px(X(830)), 1, .55)
    # montanti dentro la cabina e sagome dei sedili: il vetro non è una macchia piatta
    dentro = np.zeros((H, W), np.float32)
    for p_ in ([(700, 745), (706, 690), (716, 668), (735, 664), (748, 676), (752, 745)], [(722, 664), (720, 645), (729, 634), (741, 637), (745, 650), (740, 664)], *[[(a, 745), (a + 3, 678), (a + 14, 668), (a + 34, 668), (a + 42, 680), (a + 42, 745)] for a in (890, 958, 1030)]): dentro = np.maximum(dentro, poli(p_, .03))
    luce *= 1 - .75 * dentro
    # telaio bianco che divide in due il finestrino scorrevole
    q = linea([(985, 630), (981, 736)], .03); tinta(q, (190, 192, 188)); vet *= 1 - q; luce *= 1 - q
    # EAPS: rete dorata a nido d'ape, dietro il vano nero che si vede dalle aperture del guscio
    tinta(poli([(1294, 470), (1382, 470), (1382, 576), (1294, 576)], .01), (9, 9, 9)); q = poli([(1226, 470), (1294, 470), (1294, 578), (1226, 578)], .005); passo_ = .021; aa, bb = xx / S / passo_, yy / S / passo_ * 1.155; esa = np.minimum(np.hypot((aa + .5 * (np.floor(bb) % 2)) % 1 - .5, (bb % 1 - .5) * .87), 1)
    buco = np.clip((.40 - esa) * 7, 0, 1); tinta(q, (142, 108, 52)); tinta(q * buco, (34, 25, 13)); ril -= q * (.1 + .4 * buco)
    # finestrini: filo chiaro della cornice; porta pilota: sportellino e presa d'aria nel vetro
    for p_, r in ((CABINA, .09), (DIETRO, .08), (PORTA1, .08)): tinta(np.clip(poli(p_, r, .047) - poli(p_, r, .036), 0, 1), (150, 147, 128), .55)
    el_ = lambda x, y, a, b, e=1: [(x + a * np.sign(np.cos(t)) * abs(np.cos(t)) ** e, y + b * np.sign(np.sin(t)) * abs(np.sin(t)) ** e) for t in np.linspace(0, 2 * np.pi, 28, endpoint=False)]
    for q in (linea(el_(757, 672, 15, 13, .5), .011, True), linea(el_(716, 714, 8, 8), .012, True)): tinta(q, (150, 151, 145)); vet *= 1 - q
    lati[v] = [col, ril, vet, luce]
TW, TH = 4096, 2048; SC = (2.76, 2.25, .63)   # centro della bocca di scarico, dalla 3-vista
iu, iv = np.meshgrid(np.linspace(0, NU - 1, TW), np.linspace(0, NV, TH)); pr = lambda k: map_coordinates(G[..., k], [iu, iv], order=1); gx, gy, gz = pr(0), pr(1), pr(2); ny = map_coordinates(GN[..., 1], [iu, iv], order=1)
cc = [(3.2 - gy) * S, (gx + 4.35) * S]; prendi = lambda a: np.where(gz >= 0, map_coordinates(lati[1][a] if a else 0, cc, order=1), map_coordinates(lati[-1][a], cc, order=1))
col = np.stack([np.where(gz >= 0, map_coordinates(lati[1][0][..., j], cc, order=1), map_coordinates(lati[-1][0][..., j], cc, order=1)) for j in range(3)], -1); ril, vet, luce = prendi(1), prendi(2), prendi(3)
dol = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1); az = np.abs(gz)
# ciò che in vista di lato non si distingue: montante centrale, limiti interni dei vetri alti e bassi, ventre
para = map_coordinates(poli(PARA, .05), cc, order=1); sopra = map_coordinates(poli(SOPRA, .06, .035), cc, order=1); mento = map_coordinates(poli(MENTO, .07, .06), cc, order=1)
taglio = (1 - dol(.034, .04, az)) * para; lim = .30 + .18 * dol(-2.2, -1.6, gx); fs = (1 - dol(lim, lim + .008, az)) * sopra; fm = (1 - dol(.30, .308, az)) * mento
bian = np.array([92, 86, 66.]); col = col * (1 - (fs + fm)[..., None].clip(0, 1)) + bian * (fs + fm)[..., None].clip(0, 1); togli = np.maximum.reduce([taglio, fs, fm]); vet *= 1 - togli; luce *= 1 - togli; ril = ril * (1 - togli) + .6 * togli
col = np.where((vet > .02)[..., None], col * (1 - vet[..., None]) + np.array([9, 11, 14]) * vet[..., None], col)
# spigoli tondi dei due vetri accanto al montante, rivetti del telaio e del montante, foro degli scarichi
sp_ = np.hypot(np.maximum(np.maximum(-2.955 - gx, gx + 2.375), 0), np.maximum(.115 - az, 0)); ang = np.clip((sp_ - .08) * 300, 0, 1) * (az < .3) * (np.maximum(-2.955 - gx, gx + 2.375) > 0) * vet * (gx < -2.2); vet *= 1 - ang; luce *= 1 - ang; col = col * (1 - ang[..., None]) + np.array([15, 15, 16]) * ang[..., None]
mont = (gx > -3.06) & (gx < -2.25); d_ = np.hypot((gx % .055) - .0275, az - .017); r_ = np.clip((.0065 - d_) * 500, 0, 1) * mont; pst = (1 - dol(.026, .030, az)) * mont; col = col * (1 - pst[..., None]) + np.array([58, 55, 44]) * pst[..., None]; col = col * (1 - r_[..., None]) + np.array([112, 108, 92]) * r_[..., None]; ril += .1 * r_
rt = Image.new("L", (W, H)); d = ImageDraw.Draw(rt); cn = max(cv2.findContours((poli(PARA, .05, .034) > .5).astype("u1"), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0]
for x_, y_ in cn[::int(.055 * S)]: d.ellipse((x_ - 2, y_ - 2, x_ + 2, y_ + 2), fill=255)
r_ = map_coordinates(np.asarray(rt).astype(np.float32) / 255, cc, order=1) * (az > .05); col = col * (1 - r_[..., None]) + np.array([112, 108, 92]) * r_[..., None]
sotto = dol(.55, .95, -ny); col *= (1 - .06 * sotto * (1 - vet))[..., None]; foro = np.clip((.95 - np.hypot((gx - SC[0]) / .28, (gy - SC[1] + .32 * (gx - SC[0])) / .165)) * 20, 0, 1) * (az > .2); col *= 1 - foro[..., None] * .95
ril = gaussian_filter(ril, 1.6); Image.fromarray((np.stack([ril, vet, luce], -1) * 255).clip(0, 255).astype("u1")).resize((2048, 1024), Image.LANCZOS).save(QUI / "maschera.png", optimize=True)

# ---------- pezzi ----------
pezzi = {"corpo": [], "nr": [], "tr": []}
OLIVA, NERO_, GRIGIO, FERRO, PALA = (92, 86, 66), (24, 25, 24), (92, 93, 88), (56, 57, 54), (50, 49, 42)
def griglia(k, G, colore, chiudi_v=True, verso=None, via=None):
    """Superficie da una griglia (righe, colonne, 3) con normali lisce."""
    G = np.asarray(G, float); du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1)
    if chiudi_v: dv[:, 0] = dv[:, -1] = (G[:, 1] - G[:, -2]) / 2
    n = np.cross(du, dv); l = np.linalg.norm(n, axis=-1, keepdims=True); 
    for i, j in ((0, 1), (-1, -2)):
        if (l[i] < 1e-7).any(): n[i] = n[j]
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    if isinstance(verso, np.ndarray): verso = (n * verso).sum()
    if (verso if verso is not None else ((G - G.mean(1, keepdims=True)) * n).sum()) < 0: n = -n
    r, c_ = G.shape[:2]; q = (np.arange(r - 1)[:, None] * c_ + np.arange(c_ - 1)).reshape(-1, 1); idx = np.hstack([q, q + 1, q + c_, q + 1, q + c_ + 1, q + c_])
    if via is not None: idx = idx[~via.reshape(-1)]
    idx = idx.reshape(-1, 3); aggiungi(k, G.reshape(-1, 3), n.reshape(-1, 3), colore, idx)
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

# carenatura del rotore: fianchi concavi, in cima un labbro sottile che sporge tutt'intorno e finisce a becco dietro
cimap = lambda x: pch(x, [(-1.4, 2.97), (-.65, 3.01), (0, 3.03), (.66, 3.03), (1.3, 2.98), (2.1, 2.88)])
def pinna(h, f, giu=0):
    fl = .17 * max(0, 1 - h / .6) ** 2.4; xf = -1.30 + .62 * h ** .8 - fl * .9 - f; xr = 1.93 - .05 * h + f * 1.6; wm = .44 - .085 * h + fl + f
    th = np.linspace(0, 2 * np.pi, 121); u = (1 - np.cos(th)) / 2; x = xf + (xr - xf) * u; w = wm * pch(u, [(0, 0), (.02, .27), (.08, .56), (.2, .87), (.36, 1), (.6, .88), (.85, .62), (.97, .54), (1, 0)])
    return np.stack([x, 2.2 + (cimap(x) - 2.2) * h - giu, w * np.sign(np.sin(th))], -1)
griglia("corpo", np.array([pinna(h, 0) for h in np.linspace(0, .93, 18)] + [pinna(.965, .018), pinna(.985, .05), pinna(.995, .085)]), OLIVA)
griglia("corpo", np.array([pinna(.995, .085), pinna(1, .095), pinna(1.008, .092), pinna(1.012, .07)]), OLIVA, verso=1.); griglia("corpo", np.array([pinna(1.012, .07), pinna(1.0, .02), pinna(1.0, -.12)]), (62, 59, 47), verso=np.array([0, 1., 0])); disco("corpo", pinna(1.0, -.12), (0, 1, 0), NERO_)
scatola("corpo", (1.90, 2.76, 0), (.03, .24, .34), NERO_); [scatola("corpo", (1.918, 2.67 + i * .045, 0), (.02, .014, .32), OLIVA) for i in range(5)]
# EAPS: labbro tondo davanti, rete (sulla pelle) in mezzo, dietro il guscio con il vano di scarico delle polveri e le due feritoie
YB = float(Y(580)); uu = np.unique(np.r_[np.linspace(0, 1, 45), .10, .46, .08, .40, .50, .84])
def pelle(x, u, fuori, v):
    f_ = (x - XA) / (XB - XA) * (NU - 1); i = int(f_); f_ -= i; r = G[i, :NV // 2 + 1] * (1 - f_) + G[i + 1, :NV // 2 + 1] * f_; m = GN[i, :NV // 2 + 1]; jb = np.interp(-YB, -r[:, 1], np.arange(len(r))); jm = int(r[:, 2].argmax()) + 1; jt = np.interp(.27, r[:jm, 2], np.arange(jm)); j = jb + (jt - jb) * np.asarray(u); w = np.array([1, 1, v])
    pr_ = lambda A: np.stack([np.interp(j, np.arange(len(r)), A[:, k_]) for k_ in range(3)], -1); return (pr_(r) + pr_(m) * np.asarray(fuori)[..., None]) * w, pr_(m) * w
def guscio(v, prof, buchi=()):
    xx_ = [float(X(a)) for a, _ in prof]; bassa = lambda u: np.clip(u / .05, .0, 1) ** .5; q = [pelle(x, uu, o * bassa(uu), v) for x, (_, o) in zip(xx_, prof)]; xm = np.array([(prof[i][0] + prof[i + 1][0]) / 2 for i in range(len(prof) - 1)])[:, None]; um = ((uu[1:] + uu[:-1]) / 2)[None]
    via = np.zeros((len(prof) - 1, len(uu) - 1), bool)
    for a, b_, c_, d_ in buchi: via |= (xm > a) & (xm < b_) & (um > c_) & (um < d_)
    griglia("corpo", np.array([a for a, _ in q]), OLIVA, False, np.array([b_ for _, b_ in q]), via)
for v in (1, -1):
    guscio(v, [(1160, -.004), (1168, .001), (1178, .008), (1188, .020), (1198, .036), (1207, .053), (1215, .066), (1222, .074), (1227, .075), (1231, .070), (1234, .058), (1235, .04), (1235.5, .01), (1235.6, -.02)], [(1200, 1208, .16, .34)])
    guscio(v, [(1288, -.02), (1288.2, .02), (1289, .045), (1291, .055), (1296, .058), (1303, .058), (1304, .058), (1320, .058), (1337, .058), (1338, .058), (1345, .057), (1348, .050), (1350, .036), (1352, .052), (1354, .064), (1357, .068), (1358, .068), (1370, .066), (1371, .066), (1376, .056), (1382, .036), (1388, .012), (1394, -.006)], [(1304, 1337, .10, .46), (1358, 1370, .08, .40), (1358, 1370, .50, .84)])
    for a, b_, c_, d_ in ((1302.5, 1338.5, .09, .47), (1306, 1334, .60, .84)): q = [(a, c_), (a, d_), (b_, d_), (b_, c_), (a, c_)]; tubo("corpo", np.vstack([pelle(float(X(a0 + (a1 - a0) * t)), u0 + (u1 - u0) * t, .060, v)[0] for (a0, u0), (a1, u1) in zip(q, q[1:]) for t in np.linspace(0, .92, 7)]), .0065, (70, 66, 52), 6)
    x_ = np.linspace(X(1212), X(1352), 26); t = np.linspace(0, 1, 26); lg = .125 * np.clip(np.sin(np.pi * t ** .8), 0, 1) ** .6; b0, b1 = (np.array([(x, YB + y_ + .045 * (1 - t_) ** 6, (sul(x, YB, 1) + l_ - .02) * v) for x, l_, t_ in zip(x_, o, t)]) for y_, o in ((-.05, lg * 0), (0, lg)))
    griglia("corpo", np.array([b0, b1]), OLIVA, False, np.tile([0, -1., .3 * v], (2, 26, 1))); tubo("corpo", b1, .017, OLIVA, 10); griglia("corpo", np.array([b0 + (0, .035, 0), b1]), NERO_, False, np.tile([0, 1., 0], (2, 26, 1)))
    for a in (905, 985, 1065, 1140): p_ = pelle(float(X(a)), .16, .006, v)[0]; tubo("corpo", [p_, pelle(float(X(a)), .24, .006, v)[0]], .007, (150, 146, 128), 6); scatola("corpo", pelle(float(X(a)), .25, .006, v)[0], (.045, .014, .014), (150, 146, 128))
# scarichi: bocca ovale tagliata di sbieco verso l'alto e l'esterno, raccordata al cofano; condotto d'acciaio
for v in (1, -1):
    w = np.array([1, 1, v]); c0_ = np.array(SC); a = np.array([.27, -.085, -.03]); b = np.array([0, .16, -.115]); b -= a * (a @ b) / (a @ a); a_sc, b_sc = a / (a @ a), b / (b @ b); asse = np.cross(b, a); asse *= np.sign(asse[2]) / np.linalg.norm(asse); th = np.linspace(0, 2 * np.pi, 65)[:, None]; o = lambda s, q, dx=0: (c0_ + asse * s + (dx, 0, 0) + q * (np.cos(th) * a + np.sin(th) * b)) * w
    # raccordo: parte tangente alla pelle (altezza interpolata lungo l'asse del condotto) e sale al labbro
    m_ = (np.linalg.norm(G[:, :NV // 2 + 1] - c0_, axis=-1) < .95) & (GN[:, :NV // 2 + 1] @ asse > .05); q_ = G[:, :NV // 2 + 1][m_][::3] - c0_; alt_ = LinearNDInterpolator(np.c_[q_ @ a_sc, q_ @ b_sc], q_ @ asse); t_ = np.linspace(0, 1, 22)[:, None]; rr_ = 1.85 - .83 * t_ ** .8; cu, su_ = np.cos(th.T), np.sin(th.T); h_ = alt_(rr_ * cu, rr_ * su_); assert np.isfinite(h_).all(); k_ = t_ ** 3 * (10 - 15 * t_ + 6 * t_ ** 2); h_ = (h_ + .003) * (1 - k_) + .05 * k_
    griglia("corpo", (c0_ + asse * h_[..., None] + a * (rr_ * cu)[..., None] + b * (rr_ * su_)[..., None]) * w, OLIVA, verso=np.array(asse * w)); griglia("corpo", np.array([o(.05, 1.02), o(.062, 1.012), o(.066, 1.0), o(.058, .985)]), (112, 104, 92), verso=np.array(asse * w))
    G_ = np.array([o(s, q) for s, q in ((.058, .985), (.0, .97), (-.07, .95), (-.15, .92), (-.24, .88), (-.34, .84))]); giu_ = np.clip(-np.sin(th.T) * .8 + .35, 0, 1)[..., None]; tn = np.array([1, .9, .7, .45, .22, .08])[:, None, None]; griglia("corpo", G_, tn * (np.array([50, 44, 38.]) * (1 - giu_) + np.array([128, 82, 44.]) * giu_), verso=(c0_ * w - G_)); disco("corpo", o(-.33, .85), asse * w, (5, 5, 5))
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
    q_ = sul(3.5, 1.42, v); scatola("corpo", (3.5, 1.42, q_ + .06 * v), (.36, .23, .20), (52, 54, 50)); [scatola("corpo", (3.5 + dx, 1.42, q_ + .163 * v), (.045, .07, .012), NERO_) for dx in (-.07, 0, .07)]
    # tergicristalli: spazzola accostata al montante, braccio, perno carenato alla base del vetro
    def su(x, q, d): i = int(round((x - XA) / (XB - XA) * (NU - 1))); r = G[i, :NV // 2 + 1]; m = GN[i, :NV // 2 + 1]; j = np.interp(q, r[:140, 2], np.arange(140)); return np.array([np.interp(j, np.arange(140), r[:140, k_]) + d * np.interp(j, np.arange(140), m[:140, k_]) for k_ in range(3)]) * (1, 1, v)
    tubo("corpo", [su(x, .065, .022) for x in np.linspace(-2.95, -2.46, 14)], .011, NERO_, 6); tubo("corpo", np.array([su(-3.11, .48, .045), su(-2.98, .42, .075), su(-2.90, .30, .07), su(-2.80, .17, .065), su(-2.71, .075, .06), su(-2.70, .065, .025)]), [.017, .015, .013, .011, .010, .009], NERO_, 8); tubo("corpo", np.array([su(-3.10, .50, .045), su(-2.93, .40, .05), su(-2.76, .15, .045)]), .006, NERO_, 6); scatola("corpo", su(-2.70, .066, .04), (.07, .03, .035), NERO_)
    p_ = su(-3.13, .48, -.02); ovoide("corpo", p_, (.17, .07, .08), (62, 59, 46), 16); q_ = sul(-2.86, .97, v); ala("corpo", [((-2.95, .97, q_ - .03 * v), (.20, 0, 0), (0, 1, 0)), ((-2.95, .98, q_ + .11 * v), (.13, 0, 0), (0, 1, 0))], OLIVA, .3); tubo("corpo", [(-2.84, .98, q_ + .12 * v), (-3.0, .98, q_ + .12 * v), (-3.16, .98, q_ + .12 * v)], [.022, .019, .011], (120, 120, 112), 10)
# torretta sotto il muso, tranciacavi, antenne
BIANCO = (196, 198, 194)
def arco(x, giu, r, col_, fuori=.012):
    i = int(round((x - XA) / (XB - XA) * (NU - 1))); q = (G[i] + GN[i] * fuori)[:, :]; q = q[:-1]; su_ = np.nonzero(q[:, 1] > giu)[0]; meta = su_[su_ <= NV // 2]
    for m_ in (1, -1): tubo("corpo", q[meta[::4]] * (1, 1, m_), r, col_, 8)
arco(X(808), Y(598), .012, NERO_, .004)
for v in (1, -1):
    tubo("corpo", [(x, float(Y(603)), sul(x, float(Y(603)), v) + .012 * v) for x in np.linspace(X(1000), X(1400), 14)], .016, NERO_, 6)
    for x, y in ((-1.17, 1.0), (-1.72, .93), (-2.3, .93)): ovoide("corpo", (x, y, sul(x, y, v) + .012 * v), (.115, .03, .035), (104, 98, 78), 12)
    q_ = sul(-1.45, 1.97, v); e_ = lambda d: (-1.45 - d * .25, 1.97 - d * .05, q_ + d * v); tubo("corpo", [e_(-.06), e_(.20)], .062, NERO_, 20); tubo("corpo", [e_(.19), e_(.212)], .06, (222, 224, 220), 20); tubo("corpo", [e_(.205), e_(.217)], .032, NERO_, 16)
    ovoide("corpo", (-1.42, 1.80, sul(-1.42, 1.80, v) + .01 * v), (.05, .025, .03), (190, 34, 28) if v > 0 else (40, 160, 70), 10)
    for x, c_ in ((3.45, BIANCO), (3.85, NERO_), (4.65, BIANCO), (5.0, NERO_)): scatola("corpo", (x, cima(4.2) + .014, .2 * v), (.15, .026, .085), c_)
lama = lambda p0, c0__, p1, c1__, col_, sp=.12: ala("corpo", [(p0, c0__, (0, 0, 1)), (p1, c1__, (0, 0, 1))], col_, sp, 9)
incl = lambda x: np.arctan2(cima(x + .1) - cima(x - .1), .2)
def su_tetto(x, z, h=0.): i = int(round((x - XA) / (XB - XA) * (NU - 1))); r = G[i, :NV // 2 + 1]; return np.array([x, float(np.interp(abs(z), r[:120, 2], r[:120, 1])) + h, z])
Rz = lambda a: np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.]])
# GPS bianco, tranciacavi superiore piegato in avanti sulla sua staffa, antenna a T, sondine
scatola("corpo", su_tetto(-2.0, .13, .022), (.24, .055, .17), BIANCO, Rz(incl(-2.0)), .4)
scatola("corpo", su_tetto(-1.52, 0, .012), (.34, .03, .11), OLIVA, Rz(incl(-1.52))); scatola("corpo", su_tetto(-1.50, 0, .05), (.16, .07, .035), (70, 68, 54), Rz(incl(-1.5))); lama(su_tetto(-1.60, 0, .04), (.17, .05, 0), su_tetto(-1.80, 0, .36), (.045, .03, 0), OLIVA, .16)
for d in (-.03, .03): tubo("corpo", [su_tetto(-1.72, d, .02), su_tetto(-1.92, d * .4, .01)], .01, FERRO, 8)
p_ = su_tetto(-1.38, .44); scatola("corpo", p_ + (0, .012, 0), (.24, .025, .09), (66, 64, 52), Rz(incl(-1.38))); lama(p_ + (-.07, 0, 0), (.14, .02, 0), p_ + (-.05, .25, 0), (.11, .02, 0), NERO_, .14); tubo("corpo", [p_ + (-.17, .225, 0), p_ + (.17, .29, 0)], .014, (112, 108, 88), 10)
p_ = su_tetto(-2.2, -.42); tubo("corpo", [p_ - (0, .02, 0), p_ + (-.02, .08, 0), p_ + (-.09, .12, 0)], .008, NERO_, 6)
p_ = su_tetto(-3.55, -.34); tubo("corpo", [p_ - (0, .02, 0), p_ + (0, .05, -.02), p_ + (-.13, .055, -.02)], .009, FERRO, 8)
# dorso della trave: frusta, pinna tonda, antenna ad anelli
yt = cima(4.2); tubo("corpo", [(2.95, cima(2.95) - .02, .18), (2.97, cima(2.95) + .05, .18)], .022, BIANCO, 10); tubo("corpo", [(2.97, cima(2.95) + .04, .18), (3.36, cima(2.95) + .60, .18)], .006, (90, 90, 84), 6)
ala("corpo", [((4.0 + a, yt - .02 + h, 0), (c_, 0, 0), (0, 0, 1)) for h, a, c_ in ((0, 0, .46), (.12, .03, .42), (.24, .06, .37), (.32, .08, .33), (.36, .11, .27), (.38, .16, .16), (.385, .21, .05))], OLIVA, .16, 13)
scatola("corpo", (5.32, yt + .02, 0), (.24, .04, .12), NERO_); tubo("corpo", [(5.32, yt, 0), (5.32, yt + .33, 0)], .026, NERO_, 12); tubo("corpo", [(5.10, yt + .20, 0), (5.54, yt + .20, 0)], .012, NERO_, 8); scatola("corpo", (5.32, yt + .33, 0), (.12, .035, .05), NERO_)
for m_ in (1, -1): tubo("corpo", curva([(5.32 + .04 * m_, yt + .32, 0), (5.32 + .15 * m_, yt + .31, 0), (5.32 + .215 * m_, yt + .26, 0), (5.32 + .22 * m_, yt + .19, 0), (5.32 + .2 * m_, yt + .12, 0)], 14), .011, NERO_, 6)
# ventre: tranciacavi, lamelle, cilindro, lama sotto la trave
fondo = lambda x: float(np.interp(x, xs, bot))
scatola("corpo", (-3.62, fondo(-3.62) - .005, 0), (.24, .03, .07), NERO_); lama((-3.72, fondo(-3.7) + .01, 0), (.19, -.02, 0), (-4.10, fondo(-3.7) - .27, 0), (.03, 0, 0), NERO_, .16)
lama((-2.5, fondo(-2.5) + .01, 0), (.10, 0, 0), (-2.47, fondo(-2.5) - .11, 0), (.05, 0, 0), (150, 134, 70), .2); tubo("corpo", [(-.5, fondo(-.5) + .01, .12), (-.48, fondo(-.5) - .17, .12)], .075, (96, 92, 70), 18); lama((.3, fondo(.3) + .01, 0), (.15, 0, 0), (.36, fondo(.3) - .18, 0), (.10, 0, 0), OLIVA, .16)
ovoide("corpo", (1.55, fondo(1.55) - .02, 0), (.07, .06, .07), (196, 36, 30), 12); scatola("corpo", (5.35, fondo(5.35) - .01, 0), (.22, .05, .08), NERO_); lama((5.30, fondo(5.35), 0), (.12, 0, 0), (5.34, fondo(5.35) - .26, 0), (.11, 0, 0), NERO_, .2)
# mensola sopra la trave e antenna filare sul lato sinistro
ala("corpo", [((3.15, cima(4.2) - .015, z_), (2.75, 0, 0), (0, 1, 0)) for z_ in (-.27, .27)], OLIVA, .014)
yf = lambda x: 1.86 - .035 * (x - 3.6); fuo = lambda x, d: np.array([x, yf(x), sul(x, yf(x), 1) + d])
tubo("corpo", [fuo(3.62, .20), fuo(4.3, .20), fuo(5.0, .20), fuo(5.7, .20), fuo(6.28, .20)], .015, (186, 186, 174), 8); tubo("corpo", [fuo(6.28, .20), (6.42, 1.86, .30), (6.86, 2.44, .075)], .014, (186, 186, 174), 8)
for x, r_ in ((3.62, .045), (4.25, .026), (4.92, .026), (5.6, .026), (6.26, .026)): tubo("corpo", [fuo(x, -.03), fuo(x, .03), fuo(x, .215)], [r_ * 1.7, r_, r_], NERO_, 12)
for x in (4.25, 4.75): q_ = fuo(x, 0) - (0, .30, 0); q_[2] = sul(x, q_[1], 1); tubo("corpo", [q_, q_ + (0, 0, .09)], .012, (170, 168, 156), 8); tubo("corpo", [q_ + (-.10, -.01, .09), q_ + (.10, .02, .09)], .011, (170, 168, 156), 8); ovoide("corpo", q_, (.035, .035, .012), BIANCO, 10)
# verricello sul lato destro
z = -.98; vx = -1.12; a, b = np.meshgrid(np.linspace(0, np.pi, 22), np.linspace(0, 2 * np.pi, 33), indexing="ij"); R_ = np.sin(a) ** .38
griglia("corpo", np.stack([vx - .44 * np.cos(a), 2.80 + .17 * R_ * np.sin(b), z + .17 * R_ * np.cos(b)], -1), OLIVA); ovoide("corpo", (vx - .40, 2.80, z), (.09, .10, .10), (120, 116, 98), 14)
ala("corpo", [((vx + .02, 2.22, -.62), (.40, 0, 0), (0, .7, -.7)), ((vx + .06, 2.45, -.90), (.32, 0, 0), (0, .9, -.4)), ((vx + .08, 2.70, z), (.28, 0, 0), (0, 0, 1))], (62, 60, 48), .3); scatola("corpo", (vx + .02, 2.60, z), (.34, .10, .16), NERO_); tubo("corpo", [(vx - .16, 2.66, z), (vx - .16, 2.44, z)], .05, GRIGIO, 14); tubo("corpo", [(vx - .16, 2.44, z), (vx - .16, 2.36, z)], .022, (170, 40, 36), 8)
tubo("corpo", curva([(vx + .40, 2.42, -.80), (vx + .40, 2.66, -.86), (vx + .36, 2.74, -.88), (vx + .24, 2.74, -.90)], 16), .014, NERO_, 8)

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
ombra = lambda ao: .42 + .58 * np.clip(ao, 0, 1) ** 1.3
l = pezzi["corpo"]; om = np.split(ombra(cielo(np.vstack([q[0] for q in l]), np.vstack([q[1] for q in l]))), np.cumsum([len(q[0]) for q in l])[:-1]); pezzi["corpo"] = [(p, n, cl_ * o_[:, None], i) for (p, n, cl_, i), o_ in zip(l, om)]  # un solo passaggio per tutti i pezzi
sg, sn = G[::4, ::4], GN[::4, ::4]; ao = gaussian_filter(cielo(sg.reshape(-1, 3), sn.reshape(-1, 3)).reshape(sg.shape[:2]), 1.1); ao = ombra(map_coordinates(ao, [iu / 4, iv / 4], order=1, mode="nearest"))
col = col * (ao * (1 - vet) + vet)[..., None]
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
uv = np.stack(np.meshgrid(iu / (NU - 1), iv / NV, indexing="ij"), -1).reshape(-1, 2); nc = len(iv); q = (np.arange(len(iu) - 1)[:, None] * nc + np.arange(nc - 1)).reshape(-1, 1); idx = np.hstack([q, q + 1, q + nc, q + 1, q + nc + 1, q + nc]).reshape(-1, 3); d_ = p * (1, 1, 0) + (0, 0, 1) * abs(p) - c0_; dentro = (np.hypot(d_ @ a_sc, d_ @ b_sc) < 1.5) & (d_ @ asse > -.6); idx = idx[~dentro[idx].any(1)]
f = np.cross(p[idx[:, 1]] - p[idx[:, 0]], p[idx[:, 2]] - p[idx[:, 0]]); idx[(f * n[idx].sum(1)).sum(1) < 0] = idx[(f * n[idx].sum(1)).sum(1) < 0][:, ::-1]
gruppo("pelle", p, n, np.round(uv * 65535).astype("<u2"), idx)
h = json.dumps(testa).encode(); h += b" " * (-len(h) % 4); (QUI / "uh169d.bin").write_bytes(gzip.compress(struct.pack("<I", len(h)) + h + b"".join(dati), 9, mtime=0)); print({f: (QUI / f).stat().st_size // 1024 for f in ("uh169d.bin", "pelle.jpg", "maschera.png")}, "kB")
