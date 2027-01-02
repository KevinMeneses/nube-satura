"""Modelo en numpy de Nube Satura 2 (mismo algoritmo que el JSFX) y presets.
model(x, p) recibe la entrada (n x 2) y los sliders que cambian ({numero: valor}); devuelve la salida ya realineada
(como la deja REAPER al compensar la latencia).

Sliders: 1 bandas, 2-4 cruces, 5 oversampling, 6 escuchar cambios, 7 salida, 8 compensar volumen, 9 preset,
10 banda en pantalla; banda b (0..3) desde 11 + 13 b: +0 empuje, +1 tipo, +2 asimetria, +3 etapas, +4 foco (Hz),
+5 foco (dB), +6 mezcla, +7 volumen, +8 solo armonicos, +9 pasa-altos de los armonicos, +10 armonicos (dB), +11 solo,
+12 bypass. 63 estereo (0 L/R, 1 Mid/Side), 64 canal en pantalla; side de la banda b desde 65 + 13 b, mismos campos.
117 + b: modo de la banda b (0 como el general, 1 L/R, 2 Mid/Side).
121: 0 Bandas, 1 Parametrico; punto p desde 122 + 4 p: +0 activo, +1 frecuencia, +2 ancho (octavas), +3 forma.
Sus 13 ajustes desde 138 + 13 p (L/R o mid) y 190 + 13 p (side); 242 + p: 0 L/R, 1 Mid/Side."""
import numpy as np
from scipy.signal import lfilter

SR = 48000
NB = 4; BS = 11; BW = 13
BDEF = [6, 0, 0, 1, 1000, 0, 100, 0, 0, 90, 0, 0, 0]
DEF = {1: 1, 2: 150, 3: 1500, 4: 6000, 5: 1, 6: 0, 7: 0, 8: 1, 9: 0, 10: 0}
for _b in range(NB):
    for _k, _v in enumerate(BDEF): DEF[BS + BW * _b + _k] = _v
def S(b, k): return BS + BW * b + k
def SS(b, k): return 65 + BW * b + k      # los mismos 13 ajustes, del side
DEF.update({63: 0, 64: 0, 117: 0, 118: 0, 119: 0, 120: 0, 121: 0})
for _b in range(NB): DEF.update({122 + 4 * _b: 0, 123 + 4 * _b: (100, 500, 2000, 8000)[_b], 124 + 4 * _b: 1.5, 125 + 4 * _b: 0, 242 + _b: 0})
for _b in range(NB):
    for _k, _v in enumerate(BDEF): DEF[SS(_b, _k)] = 1 if _k == 12 else _v
for _k in range(52): DEF[138 + _k] = DEF[11 + _k]; DEF[190 + _k] = DEF[65 + _k]      # los puntos tienen sus propios ajustes
VC = 0.35; VA = VC / np.sqrt(1 + VC * VC); VG = (1 + VC * VC) ** 1.5
TYPES = ["Suave", "Cinta", "Valvula", "Duro", "Overdrive", "Fuzz", "Foldback"]


def shp(x, ty):
    x = np.asarray(x, float)
    if ty == 0: return np.tanh(np.clip(x, -20, 20))
    if ty == 1: return x / np.sqrt(1 + x * x)
    if ty == 2: a = x + VC; return (a / np.sqrt(1 + a * a) - VA) * VG
    if ty == 3: a = x * x; return x / (1 + a * a * a) ** (1 / 6)
    if ty == 4: return np.where(x >= 0, x / np.sqrt(np.sqrt(1 + (x * x) ** 2)), 0.6 * np.tanh(np.clip(x / 0.6, -20, 20)))
    if ty == 5:
        a = x * x; a = x / np.sqrt(np.sqrt(np.sqrt(1 + (a * a) ** 2))); return a + 0.35 * (np.sqrt(a * a + 0.09) - 0.3)
    return np.sin(x)


def chain(u, ty, bias, stg):
    fb = shp(bias, ty)
    for _ in range(int(stg)): u = shp(u + bias, ty) - fb
    return u


# ------------------------------------------------------------------ oversampling (igual que os_design del JSFX)
def i0(x):
    s = 1.0; t = 1.0; k = 1
    while t > 1e-12 * s:
        t *= (x / (2 * k)) ** 2; s += t; k += 1
    return s


def os_design(L, beta=6.2):
    C = 12 * L; n = np.arange(2 * C + 1) - C
    w = np.array([i0(beta * np.sqrt(max(0.0, 1 - (k / C) ** 2))) for k in n]) / i0(beta)
    h = np.where(n == 0, 1 / L, np.sin(np.pi * n / L) / (np.pi * np.where(n == 0, 1, n))) * w
    h[(n % L == 0) & (n != 0)] = 0; h /= h.sum()
    up = np.zeros((L, 24))
    for p in range(1, L):
        taps = h[L * np.arange(24) + p]; up[p] = taps / taps.sum()
    return h, up


# Oversampling del plugin (2.0): etapas de 2x con filtros de medio-banda de fase lineal (Kaiser), los mismos que
# tests/gen_os.py escribe en el JSFX. Etapa 1 (96 kHz) N=51: plano hasta 20 kHz, -64 dB desde 28 kHz; etapas 2 y 3
# (192 / 384 kHz) N=23 / N=15: quitan las imagenes de 0-28 kHz. Latencia 33 muestras con 4x y con 8x: los filtros
# suman 30.5 (4x) / 32.25 (8x) y el residuo se retrasa 10 muestras a 192 kHz / 6 a 384 kHz para llegar a 33.
OSLAT = 33
HB = [(51, 6.3), (23, 5.7), (15, 5.9)]
PAD = {4: 10, 8: 6}


def hb(N, beta):
    """medio-banda de largo N = 4k + 3: centro 0.5, coeficientes a distancia par del centro = 0"""
    n = np.arange(N) - (N - 1) // 2
    h = np.sinc(n / 2) / 2 * np.kaiser(N, beta)
    h[(n % 2 == 0) & (n != 0)] = 0; h[n == 0] = 0.5
    return h


def hb_stages(L): return [hb(N, b) for N, b in HB[:int(np.log2(L))]]


def saturate(v, f, L):
    """f(v); con L = 4 u 8 por oversampling en etapas (residuo filtrado), con OSLAT muestras de retraso"""
    if not L: return f(v)
    if L not in PAD: return saturate_kaiser(v, f, L)
    st = hb_stages(L); U = v
    for h in st:
        Z = np.zeros((len(U) * 2,) + U.shape[1:]); Z[::2] = U; U = lfilter(2 * h, [1.0], Z, axis=0)
    r = delay(U - f(U), PAD[L])
    for h in reversed(st): r = lfilter(h, [1.0], r, axis=0)[::2]
    return delay(v, OSLAT) - r


def saturate_kaiser(v, f, L):
    """el oversampling de la 1.0 (un solo filtro Kaiser de 24 L + 1, 24 muestras de retraso); se usa a 32x como
    referencia sin aliasing"""
    if not L: return f(v)
    h, up = os_design(L); n = len(v)
    U = np.zeros((n, L) + v.shape[1:])
    U[12:, 0] = v[:-12]
    for p in range(1, L): U[:, p] = lfilter(up[p], [1.0], v, axis=0)
    U = U.reshape((n * L,) + v.shape[1:])
    d = lfilter(h, [1.0], U - f(U), axis=0)[::L]
    return delay(v, 24) - d


def delay(x, k):
    if not k: return x
    y = np.zeros_like(x); y[k:] = x[:-k]; return y


# ------------------------------------------------------------------ filtros
K2 = np.sqrt(2)
def svf_ba(f, kind):
    """SVF trapezoidal (Simper) de Butterworth como biquad: lo, bp, hi o pasa-todo (x - 2k bp)"""
    g = np.tan(np.pi * f / SR); a = [1 + K2 * g + g * g, -2 + 2 * g * g, 1 - K2 * g + g * g]
    b = {"lo": [g * g, 2 * g * g, g * g], "hi": [1, -2, 1], "bp": [g, 0, -g], "ap": [a[2], a[1], a[0]]}[kind]
    return np.array(b) / a[0], np.array(a) / a[0]
def lr4(x, f):
    lo = filt(svf_ba(f, "lo"), filt(svf_ba(f, "lo"), x)); hi = filt(svf_ba(f, "hi"), filt(svf_ba(f, "hi"), x))
    return lo, hi
def ap(x, f): return filt(svf_ba(f, "ap"), x)


def c_hp(f, q):
    w = 2 * np.pi * f / SR; c = np.cos(w); s = np.sin(w); al = s / (2 * q); a0 = 1 + al
    return [(1 + c) / 2 / a0, -(1 + c) / a0, (1 + c) / 2 / a0], [1, -2 * c / a0, (1 - al) / a0]
def c_bell(f, g, q=0.8):
    w = 2 * np.pi * min(f, SR * 0.45) / SR; c = np.cos(w); s = np.sin(w); al = s / (2 * q)
    A = 10 ** (g / 40); a0 = 1 + al / A
    return [(1 + al * A) / a0, -2 * c / a0, (1 - al * A) / a0], [1, -2 * c / a0, (1 - al / A) / a0]
def filt(ba, x): return lfilter(ba[0], ba[1], x, axis=0)


def crossovers(p):
    nb = int(p[1]); c = [p[2], p[3], p[4]][:nb - 1]
    c = sorted(c)
    return nb, c


def split(x, p):
    nb, c = crossovers(p)
    if nb == 1: return [x]
    if nb == 2: return list(lr4(x, c[0]))
    if nb == 3:
        lo, hi = lr4(x, c[0]); b1, b2 = lr4(hi, c[1]); return [ap(lo, c[1]), b1, b2]
    lo, hi = lr4(x, c[1]); b0, b1 = lr4(ap(lo, c[2]), c[0]); b2, b3 = lr4(ap(hi, c[0]), c[2])
    return [b0, b1, b2, b3]


def comp_gain(g, ty, bias, stg):
    """compensacion de volumen: rms de un seno de -18 dBFS contra el mismo seno saturado (sin la continua)"""
    A = 0.125; xx = A * np.sin(2 * np.pi * np.arange(64) / 64)
    y = chain(g * xx, ty, bias, stg) / g; y = y - y.mean()
    return float(np.clip(A / np.sqrt(2) / np.sqrt((y * y).mean()), 0.25, 63))


def band_out(xb, q, L, K, autog):
    """un canal o par de canales de una banda con sus 13 ajustes q; devuelve (salida, seca)"""
    dcR = np.exp(-2 * np.pi * 10 / SR); dry = delay(xb, K)
    if q[12]: return dry, dry
    ty, bias, stg = int(q[1]), q[2], int(q[3]); g = 10 ** (q[0] / 20)
    harm = int(q[8])
    comp = comp_gain(g, ty, bias, stg) if autog and not harm else 1.0
    v = xb
    if q[5] != 0: v = filt(c_bell(q[4], q[5]), v)
    s = saturate(g * v, lambda u: chain(u, ty, bias, stg), L) * (comp / g)
    if q[5] != 0: s = filt(c_bell(q[4], -q[5]), s)
    if harm:
        if harm == 2: hh = filt(c_hp(q[9], 1.3065630), filt(c_hp(q[9], 0.5411961), s))
        else: hh = filt(c_hp(q[9], 0.70710678), s)
        out = dry + 10 ** (q[10] / 20) * hh
    else:
        if bias > 0 or ty in (2, 4, 5): s = lfilter([1, -1], [1, -dcR], s, axis=0)
        wm = q[6] / 100; out = dry * (1 - wm) + s * wm
    return out * 10 ** (q[7] / 20), dry


def zona(x, f, oct_, fo):
    """lo que toma un punto: pasa-banda x 2 (campana), pasa-bajos (graves) o pasa-altos (agudos) de 2o orden"""
    w = 2 * np.pi * min(f, SR * 0.45) / SR; c, sn = np.cos(w), np.sin(w)
    if fo == 0:
        al = sn / (2 * np.sqrt(np.sqrt(2) - 1) / (2 ** (oct_ / 2) - 2 ** (-oct_ / 2))); ba = ([al, 0, -al], [1 + al, -2 * c, 1 - al]); return filt(ba, filt(ba, x))
    al = sn / np.sqrt(2); k = 1 - c if fo == 1 else 1 + c; g = 1 if fo == 1 else -1
    return filt(([k / 2, g * k, k / 2], [1 + al, -2 * c, 1 - al]), x)
def modo(p, b): return p[117 + b] == 2 if p[117 + b] else p[63] > 0
def model(x, p_):
    """en una banda Mid/Side sus ajustes valen para el mid y los de SS(b, k) para el side"""
    p = dict(DEF); p.update(p_)
    if p[121]:      # desde aqui los ajustes de cada punto se leen como los de una banda
        for k in range(52): p[11 + k] = p[138 + k]; p[65 + k] = p[190 + k]
        for b in range(4): p[117 + b] = 1 + p[242 + b]
    L = {0: 0, 1: 4, 2: 8}[int(p[5])]; K = OSLAT if L else 0
    n0 = len(x); x = np.concatenate([x, np.zeros((K, 2))]); par = p[121] > 0
    act = [b for b in range(4) if p[122 + 4 * b]] if par else list(range(int(p[1])))
    zonas = [(b, zona(x, p[123 + 4 * b], p[124 + 4 * b], p[125 + 4 * b])) for b in act] if par else list(enumerate(split(x, p)))
    anysolo = any(p[S(b, 11)] or (modo(p, b) and p[SS(b, 11)]) for b in act)
    y = np.zeros_like(x); d = np.zeros_like(x)
    for b, xb in zonas:
        l, r = xb[:, :1], xb[:, 1:]
        # cada parte: senal, sus ajustes y como vuelve a (L, R)
        for xc, f, w in ([((l + r) / 2, S, (1, 1)), ((l - r) / 2, SS, (1, -1))] if modo(p, b) else [(xb, S, (1, 1))]):
            q = [p[f(b, k)] for k in range(BW)]
            if par: q[5] = 0
            if anysolo and not q[11]: continue
            out, dry = band_out(xc, q, L, K, p[8]); y += out * w; d += dry * w
    if par and not anysolo: e = delay(x, K); y = y + e - d; d = e      # entrada + lo que cada punto cambia
    G = 10 ** (p[7] / 20); y = y * G
    if p[6]: y = y - d * G
    return y[K:K + n0]


# ------------------------------------------------------------------ presets (mismos que load_preset del JSFX)
NAMES = ["Pies en la arena - kick largo", "808 - que se oiga en el celular", "808 drill - armonicos fuertes",
         "808 reggaeton / dembow - calido", "Bajo / reese - presencia", "Bus de bajos (kick + 808)",
         "Master - cinta suave", "Master lo-fi / chill", "Voz rap - valvula", "Voz drill - agresiva",
         "Bus de bateria - cinta", "Snare / clap - crunch", "Melodia - calidez",
         "808 - grave limpio, medios rotos", "808 rage - distorsion total", "808 rage - foldback",
         "Voz - cuerpo limpio, presencia saturada", "Voz distorsionada", "Guitarra / synth sucio", "Overdrive - pedal",
         "Fuzz - total", "Master multibanda - pegamento", "Por defecto",
         "Master - centro limpio, lados cinta", "Synth ancho - lados sucios",
         "Bus de bateria - centro pegado, aire a los lados", "Voces dobladas - lados valvula", "Parametrico: voz - presencia", "Parametrico: 808 - medios que se oyen",
         "Parametrico: master - brillo en los lados", "Parametrico: bateria - cuerpo y aire"]


def preset(n):
    p = dict(DEF)
    def band(b, e=6, t=0, a=0, st=1, ff=1000, fd=0, mx=100, vol=0, hm=0, hp=90, hd=0):
        p.update({S(b, 0): e, S(b, 1): t, S(b, 2): a, S(b, 3): st, S(b, 4): ff, S(b, 5): fd, S(b, 6): mx, S(b, 7): vol,
                  S(b, 8): hm, S(b, 9): hp, S(b, 10): hd})
    def byp(b): p[S(b, 12)] = 1
    def glob(nb=1, c1=150, c2=1500, c3=6000, out=0, comp=1): p.update({1: nb, 2: c1, 3: c2, 4: c3, 7: out, 8: comp})
    def side(b, *v):
        p[63] = 1; p.update({SS(b, k): x for k, x in enumerate(v)}); p[SS(b, 12)] = 0
    # armonicos del sub: banda de abajo saturada, solo armonicos; la de arriba intacta
    def sub(c, t, e, a, hp, sl, hd): glob(2, c); band(0, e, t, a, hm=1 + sl, hp=hp, hd=hd); byp(1)
    T = {1: lambda: sub(150, 0, 6, 0.4, 90, 0, 0),
         2: lambda: sub(140, 2, 12, 0.2, 100, 1, 7),
         3: lambda: sub(150, 3, 12, 0.2, 110, 1, 6),
         4: lambda: sub(140, 2, 9, 0.2, 90, 1, -2),
         5: lambda: sub(250, 1, 9, 0.4, 150, 1, 0),
         6: lambda: sub(130, 1, 8, 0.3, 100, 1, -1),
         7: lambda: (glob(out=0), band(0, 3, 1, 0.1)),
         8: lambda: (glob(out=-1), band(0, 8, 1, 0.2, mx=60)),
         9: lambda: (glob(), band(0, 6, 2, 0, mx=40)),
         10: lambda: (glob(out=-1), band(0, 12, 3, 0, mx=30)),
         11: lambda: (glob(out=-1), band(0, 6, 1, 0.1, mx=70)),
         12: lambda: (glob(out=-1), band(0, 9, 3, 0, mx=50)),
         13: lambda: (glob(), band(0, 4, 2, 0)),
         14: lambda: (glob(2, 100), byp(0), band(1, 24, 4, 0.1, ff=800, fd=6)),
         15: lambda: (glob(2, 120, out=-2), band(0, 6, 1, 0.1), band(1, 30, 5, 0, 2, 1200, 6)),
         16: lambda: (glob(2, 120, out=-2), band(0, 3, 1), band(1, 18, 6, 0.1, mx=80)),
         17: lambda: (glob(2, 2000), byp(0), band(1, 12, 2, 0, mx=50)),
         18: lambda: (glob(out=-1), band(0, 30, 4, 0, 2, 1500, 9)),
         19: lambda: (glob(out=-2), band(0, 24, 5, 0, 1, 800, 6)),
         20: lambda: (glob(out=-1), band(0, 24, 4, 0.1, 1, 900, 6)),
         21: lambda: (glob(out=-3), band(0, 36, 5, 0, 2)),
         22: lambda: (glob(4, 120, 1000, 6000), band(0, 3, 1, 0.1), band(1, 2, 1), band(2, 3, 2, mx=70), band(3, 2, 1, mx=60)),
         23: lambda: None,
         24: lambda: (glob(2, 250), byp(0), byp(1), side(1, 20, 1, .1, 1, 2500, 3, 100, -1.5)),
         25: lambda: (glob(2, 250), byp(0), band(1, 4, 2), side(1, 28, 4, .1, 1, 1800, 4, 65, -1.5)),
         26: lambda: (glob(2, 3000), band(0, 6, 1, .1, mx=70), band(1, 3, 1, mx=70), side(1, 24, 2, 0, 1, 7000, 3, 70, -2)),
         27: lambda: (glob(2, 300), byp(0), byp(1), side(1, 24, 2, 0, 1, 2500, 4, 70, -1))}
    T[n](); return p
