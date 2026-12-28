"""Fuentes ESTEREO para escuchar los presets Mid/Side (tests/signals/f_*.wav). Uso: python tests/make_fuentes_ms.py [carpeta]
f_master: 18 s del premaster de Nube baja | f_synth: el pad de la tanda 4 de Nube Verb | f_bateria: beat trap de Nube
Sampler con hats, rim y clap doblado repartidos a los lados | f_voces: la voz de prueba al centro y dos dobles (L y R)
hechos con retraso y desafinacion que se mueven (coro, no una toma real)."""
import pathlib, sys
import numpy as np, soundfile as sf
SR = 48000; M = pathlib.Path.home() / "Music"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent / "signals"
def rd(p): x, sr = sf.read(M / p, always_2d=True); assert sr == SR; return x
def wr(n, x): x = x * 10 ** (-6 / 20) / np.abs(x).max(); sf.write(OUT / f"{n}.wav", x, SR, subtype="PCM_24")
def pan(x, p):                                   # p de -1 (L) a 1 (R), potencia constante
    a = (p + 1) * np.pi / 4; return x.mean(1)[:, None] * np.array([np.cos(a), np.sin(a)]) * np.sqrt(2)
x = rd("ClaudeBeats/Mezcla/nube_baja_mezcla_premaster_X20.wav")
n = 18 * SR; e = np.convolve((x ** 2).mean(1)[::480], np.ones(1800), "valid"); i = int(e.argmax()) * 480   # la parte mas llena
wr("f_master", x[i:i + n])
wr("f_synth", rd("NubeVerb/demos/tanda4_ambientes_pads/01 - seca.wav"))
smp = lambda k: rd(f"NubeSampler/samples/Nube/{k}.wav")
kick, snare, clap, hat, rim, b8 = (smp(k) for k in ("Bateria - Kick", "Bateria - Snare", "Bateria - Clap", "Bateria - Hat cerrado", "Bateria - Rim", "Bajo - 808 C2"))
st = 60 / 140 / 4; b = np.zeros((int((5 * 16 * st + 1) * SR), 2))
def put(s, step, g, p=0, ms=0):
    j = int((step * st + ms / 1000) * SR); y = pan(s, p); k = min(len(y), len(b) - j); b[j:j + k] += g * y[:k]
for bar in range(4):
    o = 16 * bar
    for k in [0, 3, 10] + ([14] if bar % 2 else []): put(kick, o + k, 1)
    put(snare, o + 8, 1); put(clap, o + 8, 0.55, -0.9); put(clap, o + 8, 0.55, 0.9, 13)
    for s in range(16):
        if s % 2 == 0: put(hat, o + s, 0.55 if s % 4 else 0.75, -0.7 if s % 4 else 0.7)
        elif bar % 2 and s > 12: put(hat, o + s, 0.45, 0.9)
    put(rim, o + 6, 0.5, -0.9); put(rim, o + 13, 0.45, 0.9)
put(kick, 64, 1); put(clap, 64, 0.6, -0.9); put(clap, 64, 0.6, 0.9, 13)
wr("f_bateria", b)
v = rd("NubeVerb/tests/signals/vocal.wav").mean(1); t = np.arange(len(v))
def doble(ms, prof, hz, f): return np.interp(t - SR * (ms + prof * np.sin(2 * np.pi * hz * t / SR + f)) / 1000, t, v)
L = doble(17, 3.0, 0.31, 0) + 0.7 * doble(29, 2.5, 0.23, 2); R = doble(23, 3.0, 0.27, 1) + 0.7 * doble(35, 2.5, 0.19, 4)
wr("f_voces", np.stack([v + 0.6 * L, v + 0.6 * R], 1))
