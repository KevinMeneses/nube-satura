"""Compara los renders de tests/out con el modelo en numpy (mismo algoritmo) y con la teoria; mide el aliasing.
Sale con codigo 1 si algo falla. Los parametros de cada caso salen de tests/out/log.txt (los que REAPER tenia)."""
import numpy as np, soundfile as sf, pathlib, sys
from scipy import signal as sg
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from proto import SS, model, saturate, saturate_kaiser, chain, NAMES, TYPES, SR, OSLAT
D = pathlib.Path(__file__).parent / "out"; S = pathlib.Path(__file__).parent / "signals"
def a(db): return 10 ** (db / 20)
def db(x): return 20 * np.log10(np.abs(x) + 1e-15)
def load(name, d=D):
    x, sr = sf.read(d / f"{name}.wav", always_2d=True); assert sr == SR; return x
def has(name): return (D / f"{name}.wav").exists()
def sig(name): return load(name, S)
def tone(x, f, t0=0.5, t1=1.5):
    seg = x[int(t0 * SR):int(t1 * SR)]; tt = np.arange(int(t0 * SR), int(t1 * SR)) / SR
    M = np.stack([np.sin(2 * np.pi * f * tt), np.cos(2 * np.pi * f * tt)], 1)
    c, *_ = np.linalg.lstsq(M, seg, rcond=None); return db(np.hypot(*c))
def rel(e, r): return 10 * np.log10((e ** 2).mean() / (r ** 2).mean() + 1e-30)
def rms_db(x): return 10 * np.log10((x ** 2).mean() + 1e-30)
def lufs(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1, -2, 1], [1, -1.99004745483398, 0.99007225036621]
    y = sg.lfilter(b2, a2, sg.lfilter(b1, a1, x, axis=0), axis=0)
    n, h = int(0.4 * SR), int(0.1 * SR)
    z = np.array([np.mean(y[i:i + n] ** 2, 0).sum() for i in range(0, len(y) - n + 1, h)])
    l = -0.691 + 10 * np.log10(z + 1e-20); z = z[l > -70]
    r_ = -0.691 + 10 * np.log10(z.mean()) - 10
    return -0.691 + 10 * np.log10(z[-0.691 + 10 * np.log10(z) > r_].mean())
def alias(x, f0):
    """energia que no es armonico de f0 (20 Hz - 20 kHz) relativa a la fundamental, en dB; y la linea mas alta"""
    seg = x[SR // 2:SR // 2 + SR, 0]; X = np.abs(np.fft.rfft(seg * np.blackman(SR))) ** 2; fr = np.fft.rfftfreq(SR, 1 / SR)
    harm = np.zeros(len(fr), bool)
    for k in range(0, 60): harm |= np.abs(fr - k * f0) < 4
    band = (fr > 20) & (fr < 20000) & ~harm; ref = X[np.abs(fr - f0) < 4].sum()
    return 10 * np.log10(X[band].sum() / ref + 1e-30), 10 * np.log10(X[band].max() / ref + 1e-30)

# parametros que REAPER tenia en cada caso (despues de cargar el preset)
PARAMS, SRC = {}, {}
for line in (D / "log.txt").read_text().splitlines():
    if line.startswith("caso "):
        f = line.split(); PARAMS[f[1]] = {int(k): float(v) for k, v in (t.split("=") for t in f[2:])}

fails = 0
def scalar(name, got, want, tol):
    global fails
    ok = abs(got - want) <= tol; fails += not ok
    print(f"{'OK ' if ok else 'MAL'} {name:62s} {got:+9.2f}   (esperado {want:+.2f} ± {tol})")
def inrange(name, got, lo, hi):
    global fails
    ok = lo <= got <= hi; fails += not ok
    print(f"{'OK ' if ok else 'MAL'} {name:62s} {got:+9.2f}   (entre {lo:+.2f} y {hi:+.2f})")

for p in sorted(D.glob("*.wav")):
    if p.stem.startswith(("perf_", "_")): continue
    x = load(p.stem)
    if not np.all(np.isfinite(x)) or np.abs(x).max() > 4:
        fails += 1; print("MAL", p.stem, "tiene NaN o pasa de +12 dBFS")

def src_of(name):
    if name.startswith("demo"): return {"24": "f_master", "25": "f_synth", "26": "f_bateria", "27": "f_voces"}[name[4:6]]
    return "808" if name in ("m_harm12", "m_harm24", "phone808") or name.startswith("ms_mono") else "s50_m6" if name.startswith("fund") else \
        "burst" if name.startswith(("latency", "ms_latency", "pq_latency")) else "s7019_m6" if name.startswith("alias") and "7019" in name else "music"

print("\n-- contra el modelo en numpy (mismo algoritmo, muestra a muestra)")
worst, nm, wname = -400, 0, ""
for name, p in PARAMS.items():
    if not has(name) or name.startswith("alias"): continue
    y = load(name); x = sig(src_of(name))[:len(y)]; m = model(x, p)
    e = db(np.abs(y - m)[:-100].max()); nm += 1
    if e > worst: worst, wname = e, name
    if e > -100: fails += 1; print(f"MAL {name}: difiere del modelo {e:.1f} dB")
if nm: print(f"{'OK ' if worst <= -100 else 'MAL'} {nm} renders contra el modelo: peor diferencia {worst:.1f} dB ({wname})")

print("\n-- teoria")
for name in ("latency_os", "latency_off", "latency_b4", "ms_latency"):
    if not has(name): continue
    # desfase contra la entrada por correlacion (el filtro de fase lineal deja un pre-eco minimo antes del borde)
    y, x = load(name)[SR - 2000:SR + 4000, 0], sig("burst")[SR - 2000:SR + 4000, 0]
    lag = np.argmax(sg.correlate(y, x, "full", method="fft")) - (len(x) - 1)
    on = np.argmax(np.abs(load(name)[:, 0]) > 1e-3)
    print(f"    {name}: desfase {lag} muestras; supera -60 dBFS en la muestra {on} (la rafaga empieza en 48000)")
    # con bandas, los cruces giran la fase (pasa-todo): la correlacion se corre aunque no haya latencia; vale el inicio
    if (name not in ("latency_b4", "ms_latency") and lag != 0) or on != 48000:
        fails += 1; print("MAL", name, "la latencia no se compensó")
if has("null_mix0"): inrange("1 banda con mezcla 0 = entrada (dB)", db(np.abs(load("null_mix0") - sig("music")[:len(load("null_mix0"))]).max()), -400, -140)
if has("null_bypass4"):
    y = load("null_bypass4"); x = sig("music")[:len(y)]
    scalar("4 bandas en bypass: mismo nivel que la entrada (dB)", rms_db(y) - rms_db(x), 0, 0.01)
    # el render ya coincide con el modelo; la respuesta exacta de los cruces sale del modelo con un impulso (con musica
    # de 8 s la estimacion espectral tiene mas error que lo que se quiere medir)
    imp = np.zeros((1 << 16, 2)); imp[0] = 1
    byp = {1: 4, 2: 120, 3: 1000, 4: 6000, 5: 0, **{11 + 13 * b + 12: 1 for b in range(4)}}   # las 4 bandas en bypass
    H = np.abs(np.fft.rfft(model(imp, byp)[:, 0]))
    inrange("4 bandas en bypass: respuesta plana (desvio maximo dB, todo el espectro)", np.max(np.abs(db(H[1:]))), 0, 0.001)
if has("ms_null"):
    y = load("ms_null"); inrange("Mid/Side con todo en bypass = entrada (dB)", db(np.abs(y - sig("music")[:len(y)]).max()), -400, -140)
for n in ("pq_null", "pq_null_byp"):
    if has(n): y = load(n); inrange(f"Parametrico, {'sin puntos' if n == 'pq_null' else 'puntos en bypass o mezcla 0'} = entrada (dB)", db(np.abs(y - sig("music")[:len(y)]).max()), -400, -140)
if has("mb_null"):
    y = load("mb_null"); inrange("una banda en Mid/Side en bypass = entrada (dB)", db(np.abs(y - sig("music")[:len(y)]).max()), -400, -140)
if has("mb_todas") and has("ms_b4"): inrange("las 4 bandas en Mid/Side = Mid/Side general (dB)", db(np.abs(load("mb_todas") - load("ms_b4")).max()), -400, -300)
if has("ms_mono_ms"):
    y, z = load("ms_mono_ms"), load("ms_mono_lr"); x = sig("808")[:len(y)]
    inrange("la fuente de la prueba mono es mono (dB)", db(np.abs(x[:, 0] - x[:, 1]).max()), -400, -200)
    inrange("mono: Mid/Side = L/R aunque el side sature a +36 dB", db(np.abs(y - z).max()), -400, -140)
if has("ms_1") and "ms_1" in PARAMS:   # la suma mono de la salida solo depende del mid: cambiar el side no la mueve
    y = load("ms_1"); x = sig("music")[:len(y)]; q = dict(PARAMS["ms_1"]); q[SS(0, 12)] = 1
    inrange("saturar el side no cambia la suma mono (dB)", db(np.abs((y - model(x, q)).mean(1))[:-100].max()), -400, -140)
x = sig("s50_m6")
if has("fund_24"):
    y = load("fund_24"); df = tone(y[:, 0], 50) - tone(x[:, 0], 50)
    hs = "  ".join(f"{k}o {tone(y[:, 0], 50 * k) - tone(y[:, 0], 50):.1f}" for k in range(2, 7))
    print(f"    armonicos 24 dB/oct: fundamental {df:+.2f} dB; armonicos (dB bajo la fundamental): {hs}")
    inrange("solo armonicos 24 dB/oct: la fundamental cambia menos de 0.5 dB", df, -0.5, 0.5)
if has("phone808"):
    x, y = sig("808"), load("phone808")
    hp = sg.butter(4, 150, "highpass", fs=SR, output="sos")   # parlante de celular: casi nada bajo 150 Hz
    gp = rms_db(sg.sosfilt(hp, y, axis=0)) - rms_db(sg.sosfilt(hp, x, axis=0)); gf = rms_db(y) - rms_db(x)
    lp = sg.butter(4, 80, fs=SR, output="sos"); g80 = rms_db(sg.sosfilt(lp, y, axis=0)) - rms_db(sg.sosfilt(lp, x, axis=0))
    print(f"    preset '808 - que se oiga en el celular': >150 Hz {gp:+.1f} dB; total {gf:+.1f} dB; bajo 80 Hz {g80:+.2f} dB")
    inrange("808: se oye mas en el celular (dB por encima de 150 Hz)", gp, 5, 60)
    inrange("808: el sub (bajo 80 Hz) casi igual (dB)", g80, -0.6, 0.6)

print("\n-- aliasing (tono de 7019 Hz a -6 dBFS; dB bajo la fundamental, 20 Hz-20 kHz)")
print(f"    {'':10s} {'+9 dB sin OS':>16s} {'+9 dB 4x':>16s}   {'+18 dB 8x':>16s}")
for t in range(7):
    if not has(f"alias_7019_t{t}_os1"): continue
    r = [alias(load(f"alias_7019_t{t}_os{o}"), 7019) if has(f"alias_7019_t{t}_os{o}") else (np.nan, np.nan) for o in range(2)]
    r18 = alias(load(f"alias18_7019_t{t}_os2"), 7019) if has(f"alias18_7019_t{t}_os2") else (np.nan, np.nan)
    print(f"    {TYPES[t]:10s}" + "".join(f" {v[0]:7.1f} ({v[1]:6.1f})" for v in r) + f"   {r18[0]:7.1f} ({r18[1]:6.1f})")
    if t < 6:   # foldback pliega a proposito: solo se informa
        inrange(f"{TYPES[t]}, +9 dB, 4x: aliasing total (dB)", r[1][0], -400, -80)
        inrange(f"{TYPES[t]}, +18 dB, 8x: aliasing total (dB)", r18[0], -400, -70)
    inrange(f"{TYPES[t]}, +9 dB: el 4x lo baja (dB)", r[0][0] - r[1][0], 20, 400)
if has("alias_pq"): inrange("Parametrico, duro +9 dB, 4x: aliasing total (dB)", alias(load("alias_pq"), 7019)[0], -400, -80)
print("    (entre parentesis: la linea plegada mas alta)")
if has("alias_music_os") and has("alias_music_off"):
    # referencia sin aliasing: los mismos filtros de 4x, pero la curva se evalua 8 veces mas arriba (32x) y vuelve a 4x
    # filtrada; la diferencia con el render es solo el aliasing de evaluar la curva a 4x
    def f_hi(U):
        y = saturate_kaiser(U, lambda u: chain(u, 3, 0.0, 1), 8)
        return np.concatenate([y[24:], np.zeros((24,) + y.shape[1:])])
    x = sig("music")[:8 * SR]; g = a(12); ref = saturate(g * x, f_hi, 4) / g
    ref = np.concatenate([ref[OSLAT:], np.zeros((OSLAT, 2))])
    b = sg.butter(8, 20000, fs=SR, output="sos")
    for name in ("alias_music_off", "alias_music_os"):
        y = load(name)[:8 * SR]; e = sg.sosfiltfilt(b, (y - ref)[SR // 10:-SR // 10], axis=0)
        print(f"    musica, duro +12 dB, {'sin OS' if name.endswith('off') else '4x    '}: aliasing {rel(e, ref[SR // 10:-SR // 10]):6.1f} dB bajo la senal")
    e = sg.sosfiltfilt(b, (load("alias_music_os")[:8 * SR] - ref)[SR // 10:-SR // 10], axis=0)
    inrange("musica, duro +12 dB, 4x: aliasing (dB bajo la senal)", rel(e, ref[SR // 10:-SR // 10]), -400, -80)

print("\n-- presets (musica)")
xm = sig("music")
for k in range(1, 32):
    if not has(f"preset{k}"): continue
    y = load(f"preset{k}"); x = xm[:len(y)]
    print(f"    {k:2d} {NAMES[k - 1]:40s} pico {db(np.abs(y).max()):6.1f} dBFS   LUFS {lufs(y) - lufs(x):+5.1f} (contra la entrada)")
    inrange(f"preset {k}: pico (dBFS)", db(np.abs(y).max()), -40, 0)
    inrange(f"preset {k}: volumen parecido a la entrada (LUFS)", lufs(y) - lufs(x), -4, 4)
print("\nFALLAS:", fails)
sys.exit(1 if fails else 0)
