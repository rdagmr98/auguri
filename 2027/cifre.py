"""Cifre di «2027» dal Playfair Display corsivo (licenza OFL): cifre.png = sopra forma e avanzamento della penna, sotto rilievo; cifre.json = tracciati per l'elicottero."""
import json
from pathlib import Path
import cv2, numpy as np
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.basePen import BasePen
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize
QUI = Path(__file__).parent; f = instantiateVariableFont(TTFont(r"C:\Users\Gianmarco\Auguri\rif169\font\playfair-i.ttf"), {"wght": 640}); gs = f.getGlyphSet(); nomi = [n for n in f.getGlyphOrder() if n.startswith("seven")]; print(nomi)
class Penna(BasePen):
    def __init__(s, g): super().__init__(g); s.c = []
    def _moveTo(s, p): s.c.append([p])
    def _lineTo(s, p): s.c[-1].append(p)
    def _curveToOne(s, a, b, c): p = s.c[-1][-1]; s.c[-1] += [tuple((1 - t) ** 3 * p[i] + 3 * (1 - t) ** 2 * t * a[i] + 3 * (1 - t) * t * t * b[i] + t ** 3 * c[i] for i in (0, 1)) for t in np.linspace(0, 1, 25)[1:]]
CW, CH, MARG = 512, 512, 56; sopra, sotto, out = [], [], {}
for c, base in (("2", "two"), ("0", "zero"), ("7", "seven")):
    nome = next((base + s for s in (".lf", ".lnum", ".lining") if base + s in f.getGlyphOrder()), base); p = Penna(gs); gs[nome].draw(p); cont = [np.array(q, float) for q in p.c]; A = np.vstack(cont); lo, hi = A.min(0), A.max(0)
    k = (CH - 2 * MARG) / (hi - lo)[1]; m = np.zeros((CH * 4, CW * 4), "u1"); x0 = (CW - (hi - lo)[0] * k) / 2
    cv2.fillPoly(m, [np.round(np.c_[(q[:, 0] - lo[0]) * k + x0, CH - MARG - (q[:, 1] - lo[1]) * k] * 4).astype("i4") for q in cont], 255, cv2.LINE_AA); pieno = m > 127
    D = (distance_transform_edt(pieno) - distance_transform_edt(~pieno)) / 4; m1 = cv2.resize(m, (CW, CH), interpolation=cv2.INTER_AREA) > 127; sk = skeletonize(m1); P = np.argwhere(sk)[:, ::-1]
    t = cKDTree(P); co = t.query_pairs(1.5, output_type="ndarray"); w = np.linalg.norm(P[co[:, 0]] - P[co[:, 1]], axis=1); M = csr_matrix((w, (co[:, 0], co[:, 1])), (len(P),) * 2)
    if c == "0":
        cen = P.mean(0); a = np.arctan2(-(P[:, 1] - cen[1]), P[:, 0] - cen[0]); L = P[np.argsort((a - np.pi * .5) % (2 * np.pi))].astype(float); L = np.vstack([L, L[:1]])
    else:
        d = dijkstra(M, directed=False, indices=0); i = int(np.where(np.isfinite(d), d, -1).argmax()); d, pre = dijkstra(M, directed=False, indices=i, return_predecessors=True); j = int(np.where(np.isfinite(d), d, -1).argmax()); L = [j]
        while L[-1] != i: L.append(pre[L[-1]])
        L = P[L].astype(float); L = L if L[0, 1] < L[-1, 1] else L[::-1]
    L = gaussian_filter1d(L, 4, axis=0, mode="wrap" if c == "0" else "nearest"); s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; yy, xx = np.mgrid[0:CH, 0:CW]
    av = gaussian_filter((s[cKDTree(L).query(np.c_[xx.ravel(), yy.ravel()])[1]] / s[-1]).reshape(CH, CW), .8)
    d1 = cv2.resize(D.astype("f4"), (CW, CH), interpolation=cv2.INTER_AREA); alt = gaussian_filter(np.sqrt(np.clip(d1, 0, 26) / 26) * 17, 2.2); ny, nx = np.gradient(alt)
    sopra.append(np.stack([np.clip(.5 + d1 / 32, 0, 1), av, m1 * 0.], -1)); sotto.append(np.stack([.5 - nx * .5, .5 + ny * .5, np.clip(alt / 17, 0, 1)], -1))
    n = 72; u = np.linspace(0, s[-1], n); L = np.c_[np.interp(u, s, L[:, 0]), np.interp(u, s, L[:, 1])]; H = CH - 2 * MARG
    out[c] = {"l": round((hi - lo)[0] * k / H, 4), "p": [[round((x - x0) / H, 4), round((CH - MARG - y) / H, 4)] for x, y in L]}; print(c, nome, out[c]["l"], out[c]["p"][0], out[c]["p"][-1])
im = np.vstack([np.hstack(sopra), np.hstack(sotto)]); cv2.imwrite(str(QUI / "cifre.png"), (im[..., ::-1] * 255).round().clip(0, 255).astype("u1"), [cv2.IMWRITE_PNG_COMPRESSION, 9]); (QUI / "cifre.json").write_text(json.dumps(out, separators=(",", ":"))); print((QUI / "cifre.png").stat().st_size // 1024, "k")
