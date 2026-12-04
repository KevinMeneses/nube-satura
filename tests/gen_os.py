"""Genera os_step() de nube_satura.jsfx con los filtros de oversampling desenrollados. Uso: python3 tests/gen_os.py
En EEL2 un loop() con indices calculados cuesta mucho mas que la misma suma escrita entera. Las sumas quedan en el mismo
orden que el bucle original: el audio es identico bit a bit. Medido con tests/run.sh var (4 bandas, 2 instancias):
8x 52.5 -> 36.8 %, 4x 25.5 -> 18.7 % de un nucleo. Desenrollar tambien el bucle de las fases de subida empeoraba 8x
(59.5 %): la curva quedaba copiada 16 veces en el codigo; por eso las fases siguen en un loop() y solo se escriben
enteros los 24 coeficientes de cada fase y el filtro de bajada (uno para 4x y otro para 8x). Partir las sumas en
sentencias mas cortas no mejora nada (NUBE_CHUNK, para probar)."""
import pathlib, os
F = pathlib.Path(__file__).resolve().parent.parent / "nube_satura.jsfx"
BEGIN = "// ---- os_step: generado por tests/gen_os.py (no editar a mano) ----"
END = "// ---- fin de lo generado ----"


CHUNK = int(os.environ.get("NUBE_CHUNK", "24"))   # terminos por sentencia (como lo medido)


def sum_terms(var, terms):
    """var = t0 + t1 + ...; en tramos de CHUNK: var = var + tk + ... (mismo orden de suma que el bucle)"""
    out = []
    for c in range(0, len(terms), CHUNK):
        part = terms[c:c + CHUNK]
        head = f"{var} = " if c == 0 else f"{var} = {var} + "
        line = "    " + head
        for i, s in enumerate(part):
            s = s if i == 0 else " + " + s
            if len(line) + len(s) > 118: out.append(line); line = "      "
            line += s
        out.append(line + ";")
    return "\n".join(out)


def up_loop():
    """subida: bucle sobre las fases (la curva queda una sola vez en el codigo), 24 coeficientes escritos enteros"""
    a = ["  p = 1; cp = upc;", "  loop(OSL - 1,"]
    for ch in "LR":
        a.append(sum_terms(f"a{ch}", [f"cp[{j}] * p{ch}[{-j}]" for j in range(24)]))
    a += ["    i = (cw + p) & 255; os_put(aL, cbL, i); os_put(aR, cbR, i);", "    p += 1; cp += 24;", "  );"]
    return "\n".join(a)


def down(L):
    C = 12 * L; ks = [k for k in range(C) if k % L]; a = []
    for ch in "LR":
        terms = [f"dhc * p{ch}[{-C}]"] + [f"os_dh[{i}] * (p{ch}[{-k}] + p{ch}[{k - 2 * C}])" for i, k in enumerate(ks)]
        a.append(sum_terms(f"os_d{ch}", terms))
    return "\n".join(a)


def code():
    return f"""{BEGIN}
// Un paso a la frecuencia original (L y R juntos) para la banda con bloque B. Sube v a L x (fases 1..L-1 con 24
// coeficientes; la fase 0 es la muestra retrasada 12), pasa cada muestra por la curva y deja en os_dL/os_dR el residuo
// (v - curva(v)) ya filtrado y bajado; la salida es v retrasado - residuo. La parte lineal pasa intacta y todo lo que
// la curva genera queda limitado a 20 kHz antes de volver a 48 kHz.
function os_step(vL, vR, B) local(xhL xhR cbL cbR aL aR pL pR i p cp)
(
  xhL = B + O_XHL; xhR = B + O_XHR; cbL = B + O_CBL; cbR = B + O_CBR;
  xhL[xw] = vL; xhL[xw + 32] = vL; xhR[xw] = vR; xhR[xw + 32] = vR;
  pL = xhL + xw + 32; pR = xhR + xw + 32;
  i = cw & 255;
  os_put(pL[-12], cbL, i); os_put(pR[-12], cbR, i);
{up_loop()}
  pL = cbL + (cw & 255) + 256; pR = cbR + (cw & 255) + 256;
  OSL == 4 ? (
{down(4)}
  ) : (
{down(8)}
  );
);
{END}
"""


t = F.read_text()
if BEGIN in t:
    a, b = t.index(BEGIN), t.index(END) + len(END) + 1
else:  # primera vez: reemplaza el os_step con bucles (desde su comentario hasta os_reset)
    a = t.index("// Un paso a la frecuencia original (L y R juntos)")
    b = t.index("function os_reset()")
F.write_text(t[:a] + code() + t[b:])
print("ok", F)
