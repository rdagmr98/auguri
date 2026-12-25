"""«Auld Lang Syne» (tradizionale scozzese, pubblico dominio) sintetizzata: python musica.py -> musica.mp3, in ciclo."""
import subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve
SR, Q = 44100, .6  # durata di un quarto
C, D, F, G, A, C2, D2, F2 = 72, 74, 77, 79, 81, 84, 86, 89
strofa = [(F, 1.5), (F, .5), (F, 1), (A, 1), (G, 1.5), (F, .5), (G, 1), (A, 1), (F, 1.5), (F, .5), (A, 1), (C2, 1), (D2, 3), (D2, 1),
          (C2, 1.5), (A, .5), (A, 1), (F, 1), (G, 1.5), (F, .5), (G, 1), (A, 1), (F, 1.5), (D, .5), (D, 1), (C, 1), (F, 3), (D2, 1)]
ritor = [(C2, 1.5), (A, .5), (A, 1), (F, 1), (G, 1.5), (F, .5), (G, 1), (D2, 1), (C2, 1.5), (A, .5), (A, 1), (C2, 1), (D2, 3), (F2, 1),
         (C2, 1.5), (A, .5), (A, 1), (F, 1), (G, 1.5), (F, .5), (G, 1), (A, 1), (F, 1.5), (D, .5), (D, 1), (C, 1), (F, 3), (C, 1)]
mel = [(C, 1)] + strofa + ritor
assert sum(d for _, d in mel) == 65
FA, DO, SIb, RE = (53, 60, 65, 69), (48, 60, 64, 67), (46, 58, 65, 70), (50, 57, 65, 69)
acc = [[FA], [DO], [FA], [SIb], [FA], [DO], [RE, DO], [FA]] * 2
N = int(65 * Q * SR); mix = np.zeros((N, 2))  # la battuta in levare iniziale chiude il ciclo

def metti(s, t, pan):
    i = (int(t * SR) + np.arange(len(s))) % N
    np.add.at(mix, i, np.outer(s, [1 - pan, pan]))
f0 = lambda m: 440 * 2 ** ((m - 69) / 12)
def campana(m, t, v, pan=.5, dec=1.4):
    x = np.arange(int(3.5 * SR)) / SR; s = sum(a * np.sin(2 * np.pi * f0(m) * k * x) * np.exp(-x * dec * k ** .7) for k, a in ((1, 1), (2, .4), (3, .14), (5.4, .07)))
    metti(s * np.minimum(1, x / .004) * v, t, pan)
def archi(m, t, d, v, pan=.5):
    x = np.arange(int((d + .5) * SR)) / SR; vib = .0025 * np.sin(2 * np.pi * 5.2 * x) * np.minimum(1, x)
    s = sum(np.sin(2 * np.pi * f0(m) * k * dt * (x + np.cumsum(vib) / SR)) / k ** 1.7 for k in range(1, 8) for dt in (.9975, 1.0025))
    metti(s * np.minimum(1, x / .16) * np.clip((d + .5 - x) / .5, 0, 1) * v, t, pan)
t = 0
for i, (n, d) in enumerate(mel):
    pieno = t > 32 * Q
    campana(n, t, .2, .55); campana(n + 12, t, .045, .4, 2); archi(n - 12, t, d * Q, .05 if pieno else .03, .4)
    if pieno: archi(n, t, d * Q, .035, .62); archi(n - 5 if (n - 5) % 12 in (0, 2, 5, 7, 9, 10) else n - 4, t, d * Q, .014, .3)
    t += d * Q
for b, ac in enumerate(acc):
    for j, a in enumerate(ac):
        L = 4 / len(ac); t = (1 + b * 4 + j * L) * Q
        archi(a[0] - 12, t, L * Q, .075); [archi(m, t, L * Q, .022, .25 + .16 * k) for k, m in enumerate(a)]
        for k in range(int(L * 2)): campana(a[(0, 2, 1, 3)[k % 4]] + 12, t + k * Q / 2, .045 if b < 8 else .065, .25 + .12 * (k % 5), 2.2)
rng = np.random.default_rng(3); x = np.arange(int(2.4 * SR)) / SR; ir = rng.normal(size=(len(x), 2)) * np.exp(-x * 2.6)[:, None]; ir /= np.sqrt((ir ** 2).sum(0))
um = np.stack([fftconvolve(np.concatenate([mix[-len(x):, c], mix[:, c]]), ir[:, c])[len(x):len(x) + N] for c in (0, 1)], 1)
y = mix + .3 * um; y = np.tanh(y / np.abs(y).max() * 1.25) * .82
wavfile.write("m.wav", SR, (y * 32767).astype("<i2")); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "m.wav", "-b:a", "112k", "musica.mp3"], check=True)
__import__("os").remove("m.wav"); print(N / SR, "s")
