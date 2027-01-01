"""Genera el oversampling de nube_satura.jsfx (os_step y sus constantes) entre las marcas. Uso: python3 tests/gen_os.py
(necesita numpy: los coeficientes salen de tests/proto.py, el mismo modelo con el que se comparan los renders).

Etapas de 2x con filtros de medio-banda (N = 51 / 23 / 15, ver proto.py): la mitad de los coeficientes es cero y la otra
mitad simetrica, asi que cada salida cuesta pocos productos. En polifase: al subir, una de cada dos muestras es la
entrada misma (retrasada) y la otra un FIR de pares; al bajar solo se calculan las muestras que quedan. Todo va escrito
entero (en EEL2 un loop() con indices calculados cuesta mucho mas); la curva queda en un solo loop() porque copiarla
muchas veces en el codigo lo hace mas lento. Latencia 33 con 4x y con 8x: el residuo se retrasa PAD muestras.

Memoria por banda (B) y canal (+O_CH): anillos con escritura doble (v en i y en i + S: se lee p[-k] sin mascara)
  O_A (32, 48 kHz) entrada | O_B (32, 96 kHz) salida de la etapa 1 | O_C (32, 192 kHz) salida de la etapa 2
  O_D (64, frecuencia alta) residuo | O_E (64, 192 kHz) bajada 8x->4x | O_F (64, 96 kHz) entrada de la ultima bajada"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from proto import hb, HB, PAD, OSLAT
F = ROOT / "nube_satura.jsfx"
HEAD = "// ---------------------------------------------------------------- oversampling 4x / 8x\n"
BEGIN = "// ---- oversampling: generado por tests/gen_os.py (no editar a mano) ----"
END = "// ---- fin de lo generado ----"
H = [hb(N, b) for N, b in HB]


def num(x): return repr(float(x))


def pairs(h):
    """[(coef, d)] de las distancias impares d = 1, 3, ... al centro (el coeficiente de -d y +d es el mismo)"""
    c = (len(h) - 1) // 2
    return [(h[c - d], d) for d in range(1, c + 1, 2)]


def wrap(expr, indent="    "):
    out, line = [], indent
    for k, tok in enumerate(expr.split(" + ")):
        s = tok if k == 0 else " + " + tok
        if len(line) + len(s) > 118: out.append(line); line = indent + "  "; s = "+ " + tok
        line += s
    out.append(line)
    return "\n".join(out)


def up_stage(s, src, ring, idx, dst):
    """etapa s (0..2) de subida: escribe src en el anillo y deja 2 muestras en dst[0], dst[1]"""
    h = H[s]; c = (len(h) - 1) // 2; k0 = (c - 1) // 2            # la otra salida es la entrada retrasada k0
    terms = " + ".join(f"{num(2 * a)} * (p[{-((c - d) // 2)}] + p[{-((c + d) // 2)}])" for a, d in pairs(h))
    return [f"    i = {idx} & 31; p = {ring} + i; p[0] = {src}; p[32] = {src}; p += 32;",
            wrap(f"{dst[0]} = {terms};"), f"    {dst[1]} = p[{-k0}];"]


def down_out(s, back_c, dst):
    """una salida de la etapa s de bajada; back_c = cuantas muestras atras (desde la ultima escrita) esta el centro"""
    h = H[s]
    terms = [f"0.5 * p[{-back_c}]"] + [f"{num(a)} * (p[{-(back_c - d)}] + p[{-(back_c + d)}])" for a, d in pairs(h)]
    assert all(0 <= back_c + e < 64 for e in (-pairs(h)[-1][1], pairs(h)[-1][1]))
    return wrap(f"{dst} = {' + '.join(terms)};")


def channel(ch, L):
    """subida de un canal: deja las L muestras en OSU[8 ch ...]"""
    b = "bL" if ch == 0 else "bR"; v = "vL" if ch == 0 else "vR"
    U = lambda k: f"OSU[{8 * ch + k}]"
    a = [f"    // canal {'L' if ch == 0 else 'R'}: subida"]
    a += up_stage(0, v, f"{b} + O_A", "cw", ("y0", "y1"))
    out = []
    for m, val in enumerate(["y0", "y1"]):
        dst = (f"z{2 * m}", f"z{2 * m + 1}") if L == 8 else (U(2 * m), U(2 * m + 1))
        a += up_stage(1, val, f"{b} + O_B", f"(2 * cw + {m})", dst); out += dst
    if L == 8:
        for q, val in enumerate(out):
            a += up_stage(2, val, f"{b} + O_C", f"(4 * cw + {q})", (U(2 * q), U(2 * q + 1)))
    return a


def down(ch, L):
    b = "bL" if ch == 0 else "bR"; o = "os_dL" if ch == 0 else "os_dR"
    a = [f"    // canal {'L' if ch == 0 else 'R'}: bajada (el residuo va retrasado {PAD[L]} muestras a {48 * L} kHz)"]
    a.append(f"    p = {b} + O_D + (({L} * cw + {L - 1}) & 63) + 64;")     # ultima muestra del residuo escrita
    c1, c2, c3 = [(len(h) - 1) // 2 for h in H]
    if L == 8:
        for s in range(4):   # salida q = 4 cw + s: centro en el residuo 2q - c3 - PAD
            a.append(down_out(2, 7 - 2 * s + c3 + PAD[8], "t"))
            a.append(f"    i = (4 * cw + {s}) & 63; {b}[O_E + i] = t; {b}[O_E + i + 64] = t;")
        a.append(f"    p = {b} + O_E + ((4 * cw + 3) & 63) + 64;")
        for s in range(2):
            a.append(down_out(1, 3 - 2 * s + c2, "t"))
            a.append(f"    i = (2 * cw + {s}) & 63; {b}[O_F + i] = t; {b}[O_F + i + 64] = t;")
    else:
        for s in range(2):
            a.append(down_out(1, 3 - 2 * s + c2 + PAD[4], "t"))
            a.append(f"    i = (2 * cw + {s}) & 63; {b}[O_F + i] = t; {b}[O_F + i + 64] = t;")
    a.append(f"    p = {b} + O_F + ((2 * cw + 1) & 63) + 64;")
    a.append(down_out(0, 1 + c1, o))
    return a


def branch(L):
    a = channel(0, L) + channel(1, L)
    a += ["    // la curva: residuo r = u - curva(u) de las L muestras; en Mid/Side el segundo canal cambia de curva",
          f"    t = 0; loop({L},",
          f"      i = ({L} * cw + t) & 63; r = OSU[t] - chain(OSU[t]); bL[O_D + i] = r; bL[O_D + i + 64] = r;",
          "      t += 1;", "    );", "    a_ms ? side_curve();",
          f"    t = 0; loop({L},",
          f"      i = ({L} * cw + t) & 63; r = OSU[8 + t] - chain(OSU[8 + t]); bR[O_D + i] = r; bR[O_D + i + 64] = r;",
          "      t += 1;", "    );"]
    a += down(0, L) + down(1, L)
    return "\n".join(a)


def code():
    return f"""{BEGIN}
// Etapas de 2x con filtros de medio-banda de fase lineal (Kaiser; 96 kHz N=51: plano hasta 20 kHz y -64 dB desde
// 28 kHz; 192 / 384 kHz N=23 / N=15). Sube v a L x, pasa cada muestra por la curva y deja en os_dL/os_dR el residuo
// (v - curva(v)) ya filtrado y bajado; la salida es v retrasado OSLAT - residuo. La parte lineal pasa intacta y todo lo
// que la curva genera queda limitado a 20 kHz antes de volver a 48 kHz. Latencia {OSLAT} con 4x y con 8x.
OSLAT = {OSLAT};
O_A = 0; O_B = 64; O_C = 128; O_D = 192; O_E = 320; O_F = 448; O_CH = 576;
O_DVL = 1152; O_DVR = 1216; O_DXL = 1280; O_DXR = 1344; O_N = 1408;
OSU = 21400;                         // las L muestras subidas de cada canal (8 + 8)
function os_step(vL, vR, B) local(bL bR p i t r y0 y1 z0 z1 z2 z3)
(
  bL = B; bR = B + O_CH;
  os == 1 ? (
{branch(4)}
  ) : (
{branch(8)}
  );
);
{END}
"""


t = F.read_text()
a = t.index(HEAD)
b = t.index("function os_reset()")
F.write_text(t[:a] + HEAD + code() + t[b:])
print("ok", F)
