"""Monti veri attorno alla piazzola: Cervino e Grandes Murailles visti dalla Valtournenche. 1 unità = 10 m.
Quote: Terrain Tiles (AWS Open Data, formato terrarium, fonti SRTM e altre), mosaico in C:/Users/Gianmarco/Auguri/rif169/dem/h.npy (scarica.py).
Scrive monti.bin (gzip, 512x512 uint16 a differenze) e monti.jpg (R,G pendenza x,z; B luce di luna con ombre portate)."""
import gzip
from pathlib import Path
import cv2, numpy as np
QUI = Path(__file__).parent; H = np.load(r"C:\Users\Gianmarco\Auguri\rif169\dem\h.npy")
MPX, CX, CY, LATO = 13.2876, 1345, 1296, 2500   # metri per pixel, centro della valle, lato in unità
LUNA = np.array([-46, 34, 14.])                  # stessa direzione della luce in main.js
def griglia(n):
    a = (np.arange(n) + .5) / n * LATO - LATO / 2; u, v = np.meshgrid(a * 10 / MPX + CX, a * 10 / MPX + CY)
    return (cv2.remap(H, u.astype("f4"), v.astype("f4"), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) - 1900) / 10 * .92
h = cv2.GaussianBlur(griglia(512), (0, 0), .6); q = np.round((h + 100) * 100).clip(0, 65535).astype("i4")
(QUI / "monti.bin").write_bytes(gzip.compress(np.diff(q.ravel(), prepend=0).astype("<i2").tobytes(), 9, mtime=0))
N = 1536; h = griglia(N); p = LATO / N; gz, gx = np.gradient(h, p); n = np.stack([-gx, np.ones_like(h), -gz], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
o = np.hypot(LUNA[0], LUNA[2]); d = LUNA[[0, 2]] / o; tan = LUNA[1] / o; om = np.ones_like(h)
for r in np.geomspace(3, 420, 90):               # ombre portate con penombra
    s = cv2.warpAffine(h, np.float32([[1, 0, -d[0] * r / p], [0, 1, -d[1] * r / p]]), (N, N), borderMode=cv2.BORDER_REPLICATE); om = np.minimum(om, np.clip(.5 - (s - h - r * tan) / (r * .05 + 1.2), 0, 1))
cavo = np.clip(1 + (h - cv2.GaussianBlur(h, (0, 0), 14)) / 34, .45, 1.15) * np.clip(1 + (h - cv2.GaussianBlur(h, (0, 0), 3)) / 9, .6, 1.2)
im = np.stack([(.18 + .82 * om) * cavo / 1.3, n[..., 2] * .5 + .5, n[..., 0] * .5 + .5], -1)
cv2.imwrite(str(QUI / "monti.jpg"), (im * 255).clip(0, 255).astype("u1"), [cv2.IMWRITE_JPEG_QUALITY, 82, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
print(h.min(), h.max(), np.unravel_index(h.argmax(), h.shape), [f"{f}:{(QUI / f).stat().st_size // 1024}k" for f in ("monti.bin", "monti.jpg")])
